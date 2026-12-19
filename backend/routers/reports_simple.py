"""
Simple Reports: 5 sections x 5 reports = 25 total.
Phase 5: Dynamic multi-select filtering. Phase 6: Simple UI reports.
All labels in simple English. Unchecked items flagged.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone
from collections import defaultdict
from zoneinfo import ZoneInfo
import asyncio

from deps import db, get_current_user, get_payable_party_types, get_labour_party_types
from site_status import counted_sites
from status_transfers import transfer_components
import kharcha_live
from cache import report_cache, cache_key
from feature_flags import flag_enabled
from supplier_reports import supplier_report, SupplierReport
from rejected_rule import counting

DUES_FORMULA = "SUM of what we still owe each party, from his own ledger (from the beginning to today). An advance is never netted against another party's dues."
DUES_SOURCE = "Party ledgers (same engine and figures as the Dues & Advance Book)"
DUES_NOTE = ("Bill side: bills, opening due, salary earned, loan principal, loan interest. Paid side: money paid, TDS (to Govt), "
             "advance, salary recovery, opening advance. TDS goes to the Govt, so it is not owed to the party.")


def dues_sections(group):
    """Dues and advance (never netted) of one party type or of all; a lender's dues split into principal, interest, other."""
    if not group:
        return [{"title": "Position", "rows": [{"label": "Dues (0 parties)", "value": 0.0}]}]
    t = group["subtotal"]
    rows = [{"label": f"Dues ({t['dues_count']} parties)", "value": t["dues"]},
            {"label": f"Advance with them ({t['advance_count']} parties, not netted)", "value": t["advance"]}]
    if "principal_due" in t:
        rows += [{"label": "Loan principal due", "value": t["principal_due"]}, {"label": "Loan interest due", "value": t["interest_due"]},
                 {"label": "Other due (opening / other payments)", "value": t["other_due"]}]
    return [{"title": "Position", "rows": rows}]


def dues_unread(view):
    names = [u["party_name"] for u in view["unread"]]
    return f" Not counted, ledger could not be read: {', '.join(names[:10])}." if names else ""

router = APIRouter(prefix="/api/simple-reports", tags=["Simple Reports"])


# ── Reusable filter parser ──────────────────────────────────
def parse_multi(val: Optional[str]) -> list:
    """Parse comma-separated IDs into list. Empty/None = ALL."""
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def apply_date_range(query: dict, field: str, date_from: Optional[str], date_to: Optional[str]):
    if date_from:
        query[field] = {"$gte": date_from}
    if date_to:
        query.setdefault(field, {})["$lte"] = date_to


async def site_name_map(company_id):
    sites = await db.sites.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


# ══════════════════════════════════════════════════════════════
# SECTION A: SUPPLIERS (5 reports)
# ══════════════════════════════════════════════════════════════

SUPPLIER_ONLY = ["supplier"]     # Phase 2.7: the Insights supplier reports hold only the Supplier type

@router.get("/suppliers/due-summary", response_model=SupplierReport)
async def a1_supplier_due_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    item_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q01: cutoff obligations, separate period movements and advances."""
    return await supplier_report(user, date_from, date_to, site_ids,
        parse_multi(supplier_ids), checked=checked, item_ids=parse_multi(item_ids))


@router.get("/suppliers/transactions")
async def a2_supplier_transactions(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from supplier_ledger_report import supplier_ledger_report
    if checked and checked.lower() not in ("all", ""):
        from fastapi import HTTPException
        raise HTTPException(400, "A running ledger needs all settlement events; use Due Summary for checked-invoice filtering")
    return await supplier_ledger_report(user, date_from, date_to, site_ids, parse_multi(supplier_ids))


@router.get("/suppliers/item-spend")
async def a3_supplier_item_spend(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    item_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from purchase_item_reports import item_purchase_report
    return await item_purchase_report(user, date_from, date_to, site_ids, supplier_ids, item_ids)


@router.get("/suppliers/rate-compare")
async def a4_supplier_rate_compare(
    item_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from purchase_item_reports import item_purchase_report
    return await item_purchase_report(user, date_from, date_to, site_ids, supplier_ids, item_ids, rates=True)


@router.get("/suppliers/unchecked")
async def a5_supplier_unchecked(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q05: supplier / contractor entries not yet passed by the checker (Batch15 control population)."""
    from checking_reports import supplier_unchecked
    return await supplier_unchecked(user, date_from, date_to, site_ids, parse_multi(supplier_ids))


# ══════════════════════════════════════════════════════════════
# SECTION B: SITES / PROJECTS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/sites/money-snapshot")
async def b1_site_money_snapshot(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q06: recognised cost, site money movements and cutoff balances, side by side."""
    from site_money_report import site_money_report
    if checked and checked.lower() not in ("all", ""):
        from fastapi import HTTPException
        raise HTTPException(400, "Money snapshot needs every source; use Site Unchecked Control for checking status")
    return await site_money_report(user, site_ids, date_from, date_to)


@router.get("/sites/cost-split")
async def b2_site_cost_split(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q07: recognised site cost (Q06/E02 population) split by kind; columns add to total."""
    from site_cost_split_report import site_cost_split_report
    return await site_cost_split_report(user, site_ids, date_from, date_to)


@router.get("/sites/material-summary")
async def b3_site_material_summary(
    site_ids: Optional[str] = None, item_ids: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q08: dated opening → movements → closing per site/item/unit; transit separate."""
    from material_site_report import material_summary_report
    return await material_summary_report(user, site_ids, item_ids, date_from, date_to)


@router.get("/sites/due-snapshot")
async def b4_site_due_snapshot(
    site_ids: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B4: Site Due Snapshot"""
    from site_due_report import site_due_report
    return await site_due_report(user, site_ids, date_from, date_to)



@router.get("/sites/unchecked-control")
async def b5_site_unchecked_control(
    site_ids: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q10: count of not-yet-checked records per register and site, within the user's site scope."""
    from financial_report_common import scoped
    cid = user["company_id"]
    scope = scoped(user, site_ids)
    site_q = counted_sites({"company_id": cid, **({"id": scope["site_id"]} if "site_id" in scope else {})})
    all_sites = await db.sites.find(site_q, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    registers = (("challans", "challan_date"), ("bills", "bill_date"), ("payments", "payment_date"), ("stock_transactions", "txn_date"))

    async def counts(coll, field):
        q = {"company_id": cid, "site_id": {"$in": [s["id"] for s in all_sites]}, "checked_status": {"$ne": "checked"}}
        apply_date_range(q, field, date_from, date_to)
        return {r["_id"]: r["n"] for r in await db[coll].aggregate([{"$match": q}, {"$group": {"_id": "$site_id", "n": {"$sum": 1}}}]).to_list(None)}

    found = dict(zip((c for c, _ in registers), await asyncio.gather(*(counts(c, f) for c, f in registers))))
    rows = []
    for site in all_sites:
        sid = site["id"]
        row = {"site": site["name"], "challans": found["challans"].get(sid, 0), "bills": found["bills"].get(sid, 0),
               "payments": found["payments"].get(sid, 0), "inventory": found["stock_transactions"].get(sid, 0)}
        row["total"] = row["challans"] + row["bills"] + row["payments"] + row["inventory"]
        rows.append(row)
    rows.sort(key=lambda x: (-x["total"], x["site"]))
    return {"table": rows, "tiles": {f"unchecked_{k}_count": sum(r[k] for r in rows) for k in ("challans", "bills", "payments", "inventory", "total")},
            "period": {"from": date_from, "to": date_to}}


# ══════════════════════════════════════════════════════════════
# SECTION C: PEOPLE / INDIVIDUALS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/people/party-summary")
async def c1_party_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_type: Optional[str] = None, party_ids: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from liability_reports import balance_report
    if checked and checked != "all":
        from fastapi import HTTPException
        raise HTTPException(400, "A checking subset is not a complete party balance; use the source checking reports")
    return await balance_report(user, date_from, date_to, site_ids, party_type=party_type, party_ids=party_ids)


@router.get("/people/transactions")
async def c2_party_transactions(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_ids: Optional[str] = None, site_ids: Optional[str] = None,
    party_type: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C2: every party's own ledger rows, so the register equals each individual ledger."""
    if checked and checked.lower() not in ("all", ""):
        from fastapi import HTTPException
        raise HTTPException(400, "A running party register needs every source event; use the source checking reports")
    from party_transactions_report import party_transactions_report
    return await party_transactions_report(user, date_from, date_to, site_ids, parse_multi(party_ids), parse_multi(party_type))


@router.get("/people/staff-advance")
async def c3_staff_advance(
    site_ids: Optional[str] = None, party_ids: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C3: Staff Salary & Advance"""
    from staff_summary_report import staff_salary_advance_report
    return await staff_salary_advance_report(user, site_ids, party_ids, date_from, date_to)



@router.get("/people/labour-subcontract", response_model=SupplierReport)
async def c4_labour_subcontract(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_ids: Optional[str] = None, site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q14: contractor invoice positions, not a second expense at payment."""
    payload = await supplier_report(user, date_from, date_to, site_ids, parse_multi(party_ids),
        party_types=await get_labour_party_types(user["company_id"]))
    payload["report_name"] = "Labour/Subcontract Summary"
    return payload


@router.get("/people/lender-interest")
async def c5_lender_interest(date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    from loan_reports import loan_report
    return await loan_report(user, date_from, date_to, site_ids)


# ══════════════════════════════════════════════════════════════
# SECTION D: COMPANY PROFIT & SUMMARY (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/company/money-summary")
async def d1_company_money_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """D1: Dated bank/cash positions and native trade liabilities."""
    from company_money_report import company_money_report
    return await company_money_report(user, site_ids, date_from, date_to)



@router.get("/company/gross-profit")
async def d2_gross_profit(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                          checked: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Q17: recognised revenue − non-interest source cost, by original site."""
    from company_profit_report import gross_profit
    return await gross_profit(user, date_from, date_to, site_ids)


@router.get("/company/net-profit")
async def d3_net_profit(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                        checked: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Q18: recognised revenue + other income − every source cost incl. accrued interest, with a contribution bridge."""
    from company_profit_report import net_profit
    return await net_profit(user, date_from, date_to, site_ids)


@router.get("/company/where-money-went")
async def d4_where_money_went(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                              checked: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Q19: actual external money out (bank books + cash wallets) by purpose; wallet transfers are custody moves."""
    from company_cash_report import where_money_went
    return await where_money_went(user, date_from, date_to, site_ids)


@router.get("/company/cashflow")
async def d5_cashflow(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                      checked: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Q20: per account and consolidated opening + in − out ± transfers = closing."""
    from company_cash_report import cashflow_simple
    return await cashflow_simple(user, date_from, date_to, site_ids)


@router.get("/payments/summary")
async def e1_payment_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, payment_types: Optional[str] = None,
    party_types: Optional[str] = None, party_ids: Optional[str] = None,
    bank_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q22: Payment Summary — scoped, signed (reversals/refunds net), same rows as every Batch10 payment register."""
    from register_reports import payment_report
    return await payment_report("Payment Summary", user, date_from, date_to, site_ids, payment_types=payment_types,
                                party_types=party_types, party_ids=party_ids, bank_ids=bank_ids, checked=checked)


@router.get("/payments/by-bank")
async def e2_by_bank(
    date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
    bank_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q23: Payments by Bank Account (cash shown as its own row so the total equals Q22)."""
    from register_reports import payment_report
    return await payment_report("Payments by Bank Account", user, date_from, date_to, site_ids, lead="by_bank_account",
                                bank_ids=bank_ids, checked=checked)


@router.get("/payments/by-party-type")
async def e3_by_party_type(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Q24: Payments by Party Type."""
    from register_reports import payment_report
    return await payment_report("Payments by Party Type", user, date_from, date_to, site_ids, lead="by_party_type", checked=checked)


@router.get("/payments/due-vs-paid")
async def e4_due_vs_paid(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, party_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from supplier_reports import supplier_report
    result = await supplier_report(user, date_from, date_to, site_ids, party_ids)
    result["report_name"] = "Supplier Due vs Paid — Source Settlement Bridge"
    return result


@router.get("/payments/recent")
async def e5_recent_payments(
    party_types: Optional[str] = None, site_ids: Optional[str] = None,
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """Q26: Recent Payments (newest first, site-scoped)."""
    from register_reports import recent_payments
    return await recent_payments(user, site_ids, party_types, limit)


# ═══════════════════════════════════════════════════════════════
# COMPANY DETAILED — 40-POINT ANALYSIS + SITE SUMMARY TABLE
# ═══════════════════════════════════════════════════════════════

RECEIPT_SUMS = {"gross": "gross_amount", "tds": "tds_deduction", "gst": "gst_deduction", "retention": "retention_deduction", "other": "other_deduction",
                "net": "net_amount"}


def detail(formula: str, data_source: str, note: str, site_breakdown: list, extra_sections: Optional[list] = None) -> dict:
    return {"formula": formula, "data_source": data_source, "note": note, "site_breakdown": site_breakdown, "extra_sections": extra_sections or []}


def section(title: str, *rows: tuple) -> dict:
    return {"title": title, "rows": [{"label": label, "value": value} for label, value in rows]}


def loan_summary(loan: dict, reads: tuple, bank_names: dict, lender_names: dict) -> dict:
    """One active loan for the Loan Aggregate card: principal, schedule interest, outstanding, next due."""
    sched_sum, disb_agg, pay_agg, nxt = reads
    lt = loan.get("lender_type", "PARTY")
    sm = sched_sum[0] if sched_sum else {}
    disb_total = round((disb_agg[0]["total"] if disb_agg else 0) or loan.get("principal_amount", 0), 2)
    prin_repaid = round(pay_agg[0]["prin"] if pay_agg else 0, 2)
    return {
        "loan_id": loan["id"], "loan_no": loan.get("loan_no", ""), "loan_name": loan.get("loan_name", ""),
        "lender_name": bank_names.get(loan.get("lender_bank_id", ""), "Unknown Bank") if lt == "BANK"
        else lender_names.get(loan.get("lender_party_id", ""), loan.get("lender_name", "Unknown")),
        "lender_type": lt, "start_date": loan.get("start_date", ""), "principal_amount": loan.get("principal_amount", 0),
        "interest_rate": loan.get("interest_rate", 0), "interest_frequency": loan.get("interest_frequency", "MONTHLY"),
        "day_count_convention": loan.get("day_count_convention", "ACTUAL/365"), "tenure_months": loan.get("tenure_months"),
        "repayment_type": loan.get("repayment_type", "INTEREST_ONLY"), "principal_disbursed": disb_total,
        "principal_outstanding": round(max(0, disb_total - prin_repaid), 2), "principal_repaid": prin_repaid,
        "total_interest_accrued": round(sm.get("total_accrued", 0), 2), "interest_due_unpaid": round(sm.get("due_unpaid", 0), 2),
        "interest_paid_total": round(sm.get("total_paid", 0), 2), "payments_made_total": round(pay_agg[0]["total"] if pay_agg else 0, 2),
        "periods_due": sm.get("periods_due", 0), "periods_total": sm.get("periods_total", 0),
        "next_due_date": nxt["due_date"] if nxt else None, "next_due_amount": nxt["interest_due_final"] if nxt else 0,
        "status": loan.get("status", "active"), "notes": loan.get("notes", ""),
    }


@router.get("/company/detailed-analysis")
async def company_detailed_analysis(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    party_types: Optional[str] = None,   # comma-sep: supplier,subcontractor,labour_contractor
    include_office: str = "true",
    view: Optional[str] = None,          # "report" = Q21 elite report (Insights figures + itemised bridge to source profit)
    user: dict = Depends(get_current_user),
):
    """Company Analysis: Redesigned KPIs + 9-Column Site Summary."""
    from fastapi import HTTPException
    if view == "report":
        from company_analysis_report import analysis_report
        return await analysis_report(user, date_from, date_to, site_ids, include_office)
    if user.get("assigned_site_ids") and not (user.get("is_owner") or user.get("is_admin")):
        # Most of the 40 points are company-wide (loans, dues, payroll); a site-limited user must use site reports.
        raise HTTPException(403, "Company detailed analysis needs company-wide access; use the site reports for your sites")
    cid = user["company_id"]
    now = datetime.now(ZoneInfo("Asia/Kolkata"))   # IST 'today', same as Current Status
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")
    sites_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else None
    party_type_filter = [p.strip() for p in party_types.split(",") if p.strip()] if party_types else None
    show_office = include_office.lower() != "false"

    # FIX C001: Dynamic payable type codes from DB (replaces hardcoded "supplier")
    _payable_types = await get_payable_party_types(cid)

    # ── CACHING: 3 minute TTL for repeated requests ────────────────────
    ck = cache_key("company:detailed-v9", cid, sites=sites_filter or [], df=df, dt=dt, pt=party_type_filter or [], office=show_office)
    cached = await report_cache.get(ck)
    if cached:
        return cached

    # ── All counted sites (inactive sites keep counting) ───────────────
    # Speed: the sites and the active loans (they were read four separate times below) are asked together.
    all_sites, active_loans_v2 = await asyncio.gather(
        db.sites.find(counted_sites({"company_id": cid}), {"_id": 0}).to_list(500),
        db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500))
    target_sites = all_sites
    if sites_filter:
        target_sites = [s for s in all_sites if s["id"] in sites_filter]
    if not show_office:
        target_sites = [s for s in target_sites if not s.get("is_office")]

    active_site_ids = [s["id"] for s in target_sites]

    # ── Speed: the sources below do not wait for one another, so they are asked together (a few at a time)
    #    and used further down exactly where each one was read before. Same filters, same figures. ──
    from profit_rules import advance_rows, pc_by_site, supplier_payments_by_site, supplier_advance_rows, independent_payment_query
    from status_salary import salary_components
    from status_commission import commission_components
    from expense_interest_rows import interest_kharcha_rows, interest_paid_rule
    from special_expenses import special_summary
    from p2_reporting import sources as p2_sources
    _sites_csv = ",".join(active_site_ids) if active_site_ids else None
    _loan_ids = [l["id"] for l in active_loans_v2]
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    on_sites = {"site_id": {"$in": active_site_ids}} if active_site_ids else {}

    def dated(field: str, **more: object) -> dict:
        return {"company_id": cid, field: {"$gte": df, "$lte": dt}, **on_sites, **more}
    rec_q = dated("receipt_date")
    # Exclude dual-write payments (salary/loan already in Other Cost/Interest)
    pay_q = dated("payment_date", source_module={"$nin": ["salary", "loan"]}, **({"party_type": {"$in": party_type_filter}} if party_type_filter else {}))
    dk_q = dated("expense_date", expense_type={"$ne": "salary"})
    # Owner rule 2026-11-23: wallet cost = category kharch only (money given to a party from a wallet is a payment).
    roz_q = {"company_id": cid, "party_id": {"$in": [None, ""]}, **on_sites}
    sal_q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
    tr_q = {"company_id": cid, "transfer_date": {"$gte": df, "$lte": dt},
            **({"$or": [{"source_site_id": {"$in": active_site_ids}}, {"destination_site_id": {"$in": active_site_ids}}]} if active_site_ids else {})}
    oi_q = dated("income_date", auto_source={"$ne": "fd_interest"})
    if on_sites and not sites_filter:   # owner 10 Dec: the company's own other income (no site) counts in the company's profit only
        oi_q["site_id"] = {"$in": [*active_site_ids, "", None]}
    fd_q = dated("income_date")
    bg_q_site = dated("expense_date")
    fdl_q = {"company_id": cid, "movement_date": {"$gte": df, "$lte": dt}, **({"site_id": {"$in": sites_filter}} if sites_filter else {})}
    bill_q2 = dated("bill_date", bill_type={"$ne": "site_transfer_bill"})
    bank_ids_loan   = {l["lender_bank_id"]  for l in active_loans_v2 if l.get("lender_bank_id")}
    party_ids_loan  = {l["lender_party_id"] for l in active_loans_v2 if l.get("lender_party_id")}

    async def _dues():
        # Party dues (owner rule 2026-11-30): every individual's own ledger from the beginning to today, the
        # Dues & Advance Book way: what we owe is added, an advance is never netted against someone else's dues.
        import party_dues_card
        codes = [p["code"] for p in await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1}).sort("sort_order", 1).to_list(100)]
        return codes, await party_dues_card.view(user)

    async def _interest():
        # Owner rule: interest that BECAME due day by day on every loan (active or closed, paid or not) is kharcha.
        # Loans without a dated interest contract keep their schedule interest (old basis).
        rows_, missing_ = await interest_kharcha_rows(user, df, dt, ",".join(sites_filter) if sites_filter else None)   # Pocket 5: byaaj diya
        legacy_ = [m["source_id"] for m in missing_ if m.get("source_type") == "loan"]
        lg_ = await db.loan_schedule_v2.aggregate([{"$match": {"loan_id": {"$in": legacy_}, "period_end_date": {"$gte": df, "$lte": dt}}},
                                                   {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}}}]).to_list(1) if legacy_ else []
        return rows_, legacy_, lg_

    _loan_gate = asyncio.Semaphore(4)

    async def _loan_reads(lid):
        # The same four reads per loan as before, taken together; a few loans at a time.
        async with _loan_gate:
            return await asyncio.gather(
                db.loan_schedule_v2.aggregate([
                    {"$match": {"loan_id": lid}},
                    {"$group": {
                        "_id": None,
                        "total_accrued":  {"$sum": "$interest_due_final"},
                        "total_paid":     {"$sum": "$interest_paid"},
                        "due_unpaid":     {"$sum": {"$cond": [{"$in": ["$status",["DUE","PARTIAL"]]},
                                                     {"$subtract": ["$interest_due_final","$interest_paid"]}, 0]}},
                        "periods_due":    {"$sum": {"$cond": [{"$in": ["$status",["DUE","PARTIAL"]]}, 1, 0]}},
                        "periods_total":  {"$sum": 1},
                    }}
                ]).to_list(1),
                db.loan_disbursements_v2.aggregate([
                    {"$match": counting({"loan_id": lid})},
                    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
                ]).to_list(1),
                db.loan_payments_v2.aggregate([
                    {"$match": counting({"loan_id": lid})},
                    {"$group": {"_id": None, "total": {"$sum": "$amount_total"}, "prin": {"$sum": "$allocation_principal"}}}
                ]).to_list(1),
                # Next due date from schedule
                db.loan_schedule_v2.find_one(
                    {"loan_id": lid, "status": {"$in": ["DUE","UPCOMING"]}, "due_date": {"$gte": today_str}},
                    {"_id": 0, "due_date": 1, "interest_due_final": 1},
                    sort=[("due_date", 1)]
                ))

    _jobs = {
        "receipts": lambda: db.govt_receipts.find(counting(rec_q), {"_id": 0,
            "site_id": 1, "gross_amount": 1, "tds_deduction": 1, "gst_deduction": 1,
            "retention_deduction": 1, "other_deduction": 1, "net_amount": 1, "record_type": 1, "earned_before": 1, "time_extension_held": 1}).to_list(None),
        "payments": lambda: db.payments.find(counting(pay_q), {"_id": 0, "amount": 1, "party_type": 1, "site_id": 1}).to_list(None),
        "dues": _dues,
        "expenses": lambda: db.expenses.find(counting(dk_q), {"_id": 0, "amount": 1, "site_id": 1}).to_list(None),
        "wallet": lambda: db.roznamcha_expenses.find(
            counting(roz_q), {"_id": 0, "amount": 1, "site_id": 1, "entry_date": 1, "expense_date": 1}).to_list(None),
        "salary_paid": lambda: db.salary_payments.find(counting(sal_q), {"_id": 0, "amount": 1}).to_list(None),
        "salary": lambda: salary_components(cid, df, dt, active_site_ids, user),
        "advances": lambda: advance_rows(user, df, dt, _sites_csv),
        "pc": lambda: pc_by_site(cid, df, dt, active_site_ids),
        "supplier_paid": lambda: supplier_payments_by_site(cid, _payable_types if party_type_filter else kharcha_live.info_payment_types(_payable_types),
                                                           df, dt, active_site_ids),
        "supplier_advances": lambda: supplier_advance_rows(user, df, dt, _sites_csv),
        "commission": lambda: commission_components(cid, df, dt, active_site_ids),
        "transfers": lambda: db.site_transfers_v2.find(counting(tr_q), {"_id": 0,
            "source_site_id": 1, "destination_site_id": 1, "total_amount": 1}).to_list(None),
        "other_income": lambda: db.other_income.find(counting(oi_q), {"_id": 0, "total_amount": 1, "site_id": 1, "income_source": 1}).to_list(None),
        "fd_income": lambda: db.fd_income.find(counting(fd_q), {"_id": 0, "amount": 1, "site_id": 1}).to_list(None),
        "bg_site": lambda: db.bg_expenses.find(counting(bg_q_site), {"_id": 0, "amount": 1, "site_id": 1}).to_list(None),
        "interest": _interest,
        "fd_moves": lambda: db.fd_cash_movements.find(counting(fdl_q), {"_id": 0, "principal_loss": 1}).to_list(None),
        "bg_all": lambda: db.bg_expenses.find(counting({"company_id": cid}), {"_id": 0, "amount": 1}).to_list(1000),
        "fds": lambda: db.fd_master.find(counting({"company_id": cid, "status": "ACTIVE"}), {"_id": 0, "principal_amount": 1}).to_list(500),
        "bgs": lambda: db.bg_master.find(counting({"company_id": cid, "status": "ACTIVE"}), {"_id": 0, "bg_amount": 1}).to_list(500),
        "rate_bills": lambda: db.bills.find(counting(bill_q2), {"_id": 0,
            "bill_date": 1, "site_id": 1, "line_items": 1}).to_list(None),
        # Phase 2.7 (owner 2026-12-07 §8): Concurrent Supplier = only the Supplier type; Except Suppliers = every other type
        "supplier_count": lambda: db.parties.count_documents({"company_id": cid, "party_type": {"$in": SUPPLIER_ONLY}, "status": "active"}),
        "other_party_count": lambda: db.parties.count_documents({"company_id": cid, "party_type": {"$nin": SUPPLIER_ONLY}}),
        "other_party_types": lambda: db.parties.distinct("party_type", {"company_id": cid, "party_type": {"$nin": SUPPLIER_ONLY}}),
        "loan_reads": lambda: asyncio.gather(*[_loan_reads(lid) for lid in _loan_ids]),
        "p2": lambda: p2_sources(user, None, dt),
    }
    if active_site_ids:   # the per-site rows of Part B (one read per collection for ALL sites)
        _jobs["site_bills"] = lambda: db.bills.find(counting({"company_id": cid, "site_id": {"$in": active_site_ids}, "bill_date": {"$gte": df, "$lte": dt},
                                                     "bill_type": {"$ne": "site_transfer_bill"}}), {"_id": 0, "site_id": 1, "grand_total": 1, "total_amount": 1}).to_list(None)
        _jobs["site_payments"] = lambda: db.payments.find(counting({"company_id": cid, "site_id": {"$in": active_site_ids}, "payment_date": {"$gte": df, "$lte": dt},
                                                           **independent_payment_query(_payable_types)}), {"_id": 0, "site_id": 1, "amount": 1}).to_list(None)
        if not party_type_filter:   # owner rule 2026-11-26 (kharcha_live), same reads as the Current Status card
            _jobs["live_parts"] = lambda: kharcha_live.live_parts(cid, df, dt, active_site_ids)
            _jobs["transfer_moves"] = lambda: transfer_components(cid, df, dt, active_site_ids)
    if _loan_ids:
        _jobs["interest_agg"] = lambda: db.loan_schedule_v2.aggregate([
            {"$match": {"loan_id": {"$in": _loan_ids}, "period_end_date": {"$gte": df, "$lte": dt}}},
            {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}, "paid": {"$sum": "$interest_paid"}}}
        ]).to_list(1)
    if bank_ids_loan:
        _jobs["loan_banks"] = lambda: db.bank_accounts.find({"company_id": cid, "id": {"$in": list(bank_ids_loan)}}, {"_id":0,"id":1,"name":1,"bank_name":1,"account_name":1}).to_list(100)
    if party_ids_loan:
        _jobs["loan_parties"] = lambda: db.parties.find({"company_id": cid, "id": {"$in": list(party_ids_loan)}}, {"_id":0,"id":1,"name":1}).to_list(100)
    if flag_enabled("SPECIAL_EXPENSE_SEPARATE_V1", company_id=cid) and not site_ids:
        _jobs["special"] = lambda: special_summary(cid, df, dt)
    if sites_filter or dt < now.strftime("%Y-%m-%d"):   # Phase 3: Cumulative dues of these sites up to the period's last day (else the Dues KPIs' own read)
        async def _cumulative_dues():
            import party_dues_card
            return await party_dues_card.view(user, ",".join(sites_filter) if sites_filter else None, end=dt)
        _jobs["cumulative_dues"] = _cumulative_dues
    _gate = asyncio.Semaphore(8)

    async def _one(job):
        async with _gate:
            return await job()

    pre = dict(zip(_jobs, await asyncio.gather(*[_one(job) for job in _jobs.values()])))
    live = (await kharcha_live.assemble(cid, pre["live_parts"], active_site_ids, pre["transfer_moves"][1], {s_["id"]: s_.get("name") or "" for s_ in all_sites})
            if "live_parts" in pre else None)
    live_transfer = pre["transfer_moves"][0] if live is not None else {}
    part_b_supplier_advance = live_net_excl_office = 0.0
    adv_in_total = kharcha_live.advance_in_total()   # owner 2026-12-07: False = Advance to Supplier only shown

    # ── 1. Govt Receipts aggregation (Group 1 KPIs) ───────────────────
    all_receipts = pre["receipts"]
    # Owner rule (profit_rules): income = gross − retention; retention / refund that comes later is income on its own date.
    from profit_rules import CASH_IN, govt_income, held_part
    gr_refunds = round(sum(govt_income(r) for r in all_receipts if r.get("record_type") in CASH_IN), 2)   # R-BUG-191: already-earned retention back = 0

    gr_gross, gr_tds, gr_gst, gr_retention, gr_other_ded, gr_net = (round(sum(r.get(k, 0) for r in all_receipts), 2) for k in RECEIPT_SUMS.values())
    # Owner 9 Dec: a held Time Extension (inside other_deduction) is like retention: neither income nor kharcha until it comes back / is zabt
    gr_held = round(sum(held_part(r) for r in all_receipts), 2)
    gr_other_cost = round(gr_other_ded - gr_held, 2)

    # ── 3. Dynamic Payments by party_type (dual-write salary/loan payments excluded) ──
    payments_by_type: dict = defaultdict(float)
    for p in pre["payments"]:
        pt = p.get("party_type") or "other"
        payments_by_type[pt] += p.get("amount", 0)

    total_payments_all = round(sum(payments_by_type.values()), 2)

    # ── 4. Supplier outstanding dues ──────────────────────────────────
    # Party-type dues: each party's own ledger (party_dues_card), every master type plus any type a party carries
    all_party_types, dues_view = pre["dues"]
    dues_types = {t["party_type"]: t for t in dues_view["types"]}
    dues_by_type: dict = {pt: (dues_types[pt]["subtotal"]["dues"] if pt in dues_types else 0.0) for pt in dict.fromkeys([*all_party_types, *dues_types])}
    total_dues_all = dues_view["grand_total"]["dues"]

    # ── 5. Daily Kharch (non-salary expenses) ─────────────────────────
    dk_entries = pre["expenses"]
    total_daily_kharch = round(sum(e.get("amount", 0) for e in dk_entries), 2)

    # ── 6. Roznamcha/Wallet expenses ──────────────────────────────────
    # Owner rule 2026-11-23: wallet cost = category kharch only (money given to a party from a wallet is a payment).
    roz_entries = pre["wallet"]

    # ── 7. Salary paid (cash card only — salary COST is earned, below) ──
    sal_entries = pre["salary_paid"]
    salary_paid_total = round(sum(s.get("amount", 0) for s in sal_entries), 2)

    # ── 8. Part-B per-site aggregation ───────────────────────────────
    # (used for Part-B cards AND for Total Expense / Other Cost KPIs)
    site_rows = []
    part_b_total_bills      = 0.0
    part_b_total_payments   = 0.0
    part_b_other_cost       = 0.0

    # Salary = EARNED on the slip date (paid or not), original slip site split; legacy cash fallback; no-site slips are company-level.
    _sal = pre["salary"]
    salary_by_site: dict = defaultdict(float, {sid_: round(v["kharcha"], 2) for sid_, v in _sal["by_site"].items()})   # Pocket 4: paid + TDS deposited
    salary_company_level = round(_sal["company_level_cost"], 2)
    paid_rule = _sal["paid_rule"]
    sal_word = "Salary (di + TDS jama)" if paid_rule else "Salary Earned"
    int_word = "Interest paid (byaaj diya)" if interest_paid_rule() else "Interest Earned (all loans)"
    total_salary = round(sum(salary_by_site.values()) + salary_company_level, 2)

    # Advances given and not yet adjusted against a bill / salary = kharcha on the day given (owner rule).
    advance_by_site: dict = defaultdict(float)
    for a in pre["advances"]:
        advance_by_site[a.get("site_id") or ""] += a["amount"]
    total_advance = round(sum(advance_by_site[s_["id"]] for s_ in target_sites), 2)
    # PC (govt officers) is its own kharcha tab; supplier payment / advance are showcase only.
    pc_sites = pre["pc"]
    sup_paid_sites = pre["supplier_paid"]
    sup_advance_by_site: dict = defaultdict(float)
    for a in pre["supplier_advances"]:
        sup_advance_by_site[a.get("site_id") or ""] += a["amount"]
    part_b_pc = 0.0
    # Kharcha Pocket 5: byaaj diya sits on the loan's site (inside that site's Total expense excl suppl, like the card)
    interest_by_site = defaultdict(float)
    for r_ in pre["interest"][0] if interest_paid_rule() else []:
        interest_by_site[r_.get("site_id") or ""] += r_["amount"]

    # P2 commission = dated Office postings incl. cancellation contras, in the period (same source as Current Status).
    p2_by_site, _p2_rows = pre["commission"]

    # Site transfers for Part-B
    all_transfers = pre["transfers"]
    transfer_sent_by_site: dict = defaultdict(float)
    transfer_recv_by_site: dict = defaultdict(float)
    for t in all_transfers:
        val = t.get("total_amount", 0)
        src, dst = t.get("source_site_id", ""), t.get("destination_site_id", "")
        if not active_site_ids or src in active_site_ids:
            transfer_sent_by_site[src] += val
        if not active_site_ids or dst in active_site_ids:
            transfer_recv_by_site[dst] += val

    # Other income by site
    oi_entries = pre["other_income"]
    other_income_by_site: dict = defaultdict(float)
    other_income_by_source: dict = defaultdict(float)
    for e in oi_entries:
        other_income_by_site[e.get("site_id", "")] += e.get("total_amount", 0)
        src = e.get("income_source") or "Other"
        other_income_by_source[src] += e.get("total_amount", 0)
    # Actual FD interest is income on its own date (same as Current Status / source profit).
    for e in pre["fd_income"]:
        other_income_by_site[e.get("site_id", "")] += e.get("amount", 0)
        other_income_by_source["FD interest"] += e.get("amount", 0)
    total_other_income = round(sum(other_income_by_source.values()), 2)

    target_sites_sorted = sorted(target_sites, key=lambda x: (1 if x.get("is_office") else 0, x.get("name") or ""))

    # ── Pre-compute Other Expense per site — same definition as "Other Expenses" sidebar module ─
    # Components (site-tagged): Daily Kharch + Salary (Salary Module) + Wallet/Roznamcha + P2 Commission
    # Company-level (not site-tagged): Loan Interest + BG Charges + salary_company_level
    other_expense_by_site: dict = defaultdict(float)

    # Per-component copies (same values) so Q21 can itemise Insights vs source profit; Insights totals unchanged.
    parts_by_site: dict = defaultdict(lambda: defaultdict(float))

    # Wallet / Roznamcha (date-filtered)
    roz_date_entries = [e for e in roz_entries if (e.get("entry_date") or e.get("expense_date") or "") >= df
                        and (e.get("entry_date") or e.get("expense_date") or "9999") <= dt]
    # Govt Expense per site = TDS + GST + Other deductions (permanent, real expense); Retention is a receivable, not expense.
    govt_expense_by_site: dict = defaultdict(float)
    for r in all_receipts:
        govt_expense_by_site[r.get("site_id", "")] += r.get("tds_deduction", 0) + r.get("gst_deduction", 0) + r.get("other_deduction", 0) - held_part(r)
    total_govt_expense = round(gr_tds + gr_gst + gr_other_cost, 2)

    def entries(rows: list) -> list[tuple]:
        return [(e.get("site_id", ""), e.get("amount", 0)) for e in rows]
    # Same order as always (the sums are float): DK, salary, wallet, P2, BG, govt; then byaaj diya (Other cost only, like the card).
    for part, amounts in (("daily_kharch", entries(dk_entries)), ("salary", salary_by_site.items()), ("wallet", entries(roz_date_entries)),
                          ("commission", [(k, v["total"]) for k, v in p2_by_site.items()]), ("bg_charges", entries(pre["bg_site"])),
                          ("government", govt_expense_by_site.items()), (None, interest_by_site.items())):
        for sid_, amount in amounts:
            other_expense_by_site[sid_] += amount
            if part:
                parts_by_site[part][sid_] += amount

    # Round
    for k in other_expense_by_site:
        other_expense_by_site[k] = round(other_expense_by_site[k], 2)

    # One read per collection for ALL sites, grouped by site here (was three reads for every single site).
    _row_site_ids = [s_["id"] for s_ in target_sites_sorted]
    bills_of_site: dict = defaultdict(list)
    pays_of_site: dict = defaultdict(list)
    recs_of_site: dict = defaultdict(list)
    if _row_site_ids:
        _all_site_bills, _all_site_pays = pre["site_bills"], pre["site_payments"]
        for b_ in _all_site_bills:
            bills_of_site[b_.get("site_id")].append(b_)
        for p_ in _all_site_pays:
            pays_of_site[p_.get("site_id")].append(p_)
        for r_ in all_receipts:   # same company + date filter as the old per-site read
            recs_of_site[r_.get("site_id")].append(r_)

    for idx, site in enumerate(target_sites_sorted):
        sid = site["id"]
        # Bills
        site_bills = bills_of_site.get(sid, [])
        lv = live.get(sid) if live is not None else None
        s_bills = lv["bill_value"] if lv else round(sum(b.get("grand_total", b.get("total_amount", 0)) for b in site_bills), 2)

        # Payments — NON-SUPPLIER ONLY
        # Supplier payments settle supplier bills (already in Bill Value) — not double-counted
        # Exclude dual-write payments (salary/loan already in Other Cost/Interest)
        # Owner rule: salary / loan / advance mirrors and bill settlements are payments, not kharcha; unadjusted advances are added.
        site_pays = pays_of_site.get(sid, [])
        s_pay_only = lv["payments"] if lv else round(sum(p.get("amount", 0) for p in site_pays), 2)
        s_advance = round(advance_by_site.get(sid, 0), 2)
        s_payments = round(s_pay_only + s_advance, 2)
        parts_by_site["payments"][sid] += s_pay_only
        parts_by_site["advance"][sid] += s_advance

        # Other Expense — from pre-computed dict (same definition as Other Expenses sidebar module)
        # Site-tagged: DK + Salary + Wallet + P2 Commission
        s_other_expense = other_expense_by_site.get(sid, 0.0)

        # Transfer net
        if lv:
            s_sent = round((live_transfer.get(sid) or {}).get("sent", 0), 2)
            s_recv = round((live_transfer.get(sid) or {}).get("received", 0), 2)
        else:
            s_sent = round(transfer_sent_by_site.get(sid, 0), 2)
            s_recv = round(transfer_recv_by_site.get(sid, 0), 2)
        s_transfer_net = round(s_sent - s_recv, 2)

        # Receipts
        site_recs = recs_of_site.get(sid, [])
        s_gross_recv = round(sum(r.get("gross_amount", 0) for r in site_recs), 2)
        s_cheque     = round(sum(r.get("net_amount", 0)   for r in site_recs), 2)
        s_retention  = round(sum(r.get("retention_deduction", 0) or 0 for r in site_recs), 2)   # retention held back, same as the Current Status card (was gross − cheque = every deduction)
        # Effective Revenue = Gross − Retention (+ retention / refund received in the period) — owner rule, govt deductions are in Other Cost
        s_effective_revenue = round(sum(govt_income(r) for r in site_recs), 2)
        s_govt_expense = round(govt_expense_by_site.get(sid, 0), 2)

        s_income_src = round(other_income_by_site.get(sid, 0), 2)

        # Data #5 — Total expense excl suppl = Non-supplier payments (Data #2) + Other cost (Data #3) + PC
        s_pc = round(pc_sites.get(sid, {}).get("total", 0), 2)
        part_b_pc += s_pc
        parts_by_site["pc"][sid] += s_pc
        s_interest = round(interest_by_site.get(sid, 0), 2)   # Pocket 5: already inside s_other_expense (shown for information)
        total_cost = round(s_payments + s_other_expense + s_pc, 2)

        # Data #10 — Total Expense = Bill Value (Data #1) + Total Cost (Data #5)
        s_total_expense = round(s_bills + total_cost, 2)
        s_sup_advance = round(sup_advance_by_site.get(sid, 0), 2)
        s_t_kharcha = s_t_income = 0.0
        if lv:   # site-transfer kharcha is inside Total Expense; transfer income is its own line; supplier advance only shown (owner 2026-12-07)
            s_sup_advance, s_t_kharcha, s_t_income = lv["advance"], lv["transfer_kharcha"], lv["transfer_income"]
            s_adv_counted = s_sup_advance if adv_in_total else 0.0
            s_total_expense = round(s_total_expense + s_adv_counted + s_t_kharcha, 2)
            s_transfer_net = round(s_t_income - s_t_kharcha, 2)
            part_b_supplier_advance += s_adv_counted
            if not site.get("is_office", False):
                live_net_excl_office += s_adv_counted + s_t_kharcha - s_t_income

        # Status formula: Use Effective Revenue (Gross-Retention) because Other Cost now
        # includes govt deductions. This keeps status mathematically identical to before.
        if lv:
            status_val = round(s_effective_revenue + s_income_src + s_t_income - s_total_expense, 2)
        elif s_transfer_net >= 0:
            status_val = round((s_effective_revenue + s_income_src + s_transfer_net) - s_total_expense, 2)
        else:
            status_val = round((s_effective_revenue + s_income_src) - (s_total_expense + abs(s_transfer_net)), 2)

        part_b_total_bills    += s_bills
        part_b_total_payments += s_payments
        part_b_other_cost     += s_other_expense

        site_rows.append({
            "sl_no": idx + 1,
            "site_id": sid,
            "site_name": site.get("name") or "",
            "is_office": site.get("is_office", False),
            "total_bill_value":    s_bills,
            "non_supplier_cost":   s_payments,       # Data #2: independent payments + advances not yet adjusted
            "advance_not_adjusted": s_advance,
            "other_cost":          s_other_expense,  # Data #3: from Other Expenses module definition (now incl. Govt Expense)
            "govt_expense":        s_govt_expense,   # Govt deduction component (subset of other_cost)
            "transfer_sent":       s_sent,
            "transfer_received":   s_recv,
            "transfer_net_effect": s_transfer_net,
            "pc_cost":             s_pc,
            "interest_paid":       s_interest,        # Pocket 5: byaaj diya, part of other_cost
            "supplier_payment":    round(sup_paid_sites.get(sid, {}).get("total", 0), 2),   # showcase only
            "advance_to_supplier": s_sup_advance,   # shown on the card; in Total Expense only under the 26 Nov rule (owner 2026-12-07: sirf jaankari)
            "transfer_kharcha":    s_t_kharcha,
            "transfer_income":     s_t_income,
            "transfer_pairs":      lv["pairs"] if lv else [],
            "total_cost":          total_cost,        # Data #5: #2 + #3 + PC
            "total_expense":       s_total_expense,   # Data #10: #1 + #5
            "gross_received":      s_gross_recv,
            "cheque_received":     s_cheque,
            "effective_revenue":   s_effective_revenue,  # Gross - Retention (for profit calc)
            "retention_money":     s_retention,
            "income_from_source":  s_income_src,
            "status_value":        status_val,
            "status":              "green" if status_val >= 0 else "red",
            "status_label":        "Surplus" if status_val >= 0 else "Deficit",
        })

    part_b_total_bills    = round(part_b_total_bills, 2)
    part_b_total_payments = round(part_b_total_payments, 2)
    part_b_other_cost     = round(part_b_other_cost, 2)  # site-level Other Expense (DK+Sal+Wallet+P2/site)

    # ── Interest cost — use ACCRUED interest due from new loan module (v2) ───
    # Fetch from loan_schedule_v2 (new module) — interest_due_final for period_end within FY
    # Interest cost — ALWAYS from sidebar Loans module (loan_schedule_v2). No old fallback.
    total_interest_paid = round((pre["interest_agg"] or [{}])[0].get("paid", 0), 2) if _loan_ids else 0.0
    # Owner rule: interest that BECAME due day by day on every loan (active or closed, paid or not) is kharcha.
    # Loans without a dated interest contract keep their schedule interest (old basis).
    _int_rows, _legacy_loans, _lg = pre["interest"]
    _legacy_int = (_lg[0]["total"] if _lg else 0.0) if _legacy_loans else 0.0
    total_interest_cost = round(sum(r["amount"] for r in _int_rows) + _legacy_int, 2)
    if interest_paid_rule():   # Pocket 5: the same sites as the Other cost that carries it
        total_interest_cost = round(sum(interest_by_site.get(s_["id"], 0) for s_ in target_sites), 2)

    # FD principal lost on an early close is kharcha on that day.
    total_fd_loss = round(sum(m.get("principal_loss", 0) or 0 for m in pre["fd_moves"]), 2)

    # BG Charges — now site-tagged (in other_expense_by_site), keep for grand_totals reporting
    # total_bg_charges is used for KPI labels/display; NOT added separately to company_other_cost
    bg_expense_entries = pre["bg_all"]
    total_bg_charges = round(sum(e.get("amount", 0) for e in bg_expense_entries), 2)

    # ── Company Other Expense = site-level OE + company-level items ──────────────────────
    # site-level (in part_b_other_cost): DK + Salary(allocated) + Wallet + P2 + BG + Govt Expense(TDS+GST+Other) — all site-tagged
    # company-level: Loan Interest Accrued + salary_company_level (staff with no site allocation)
    # NOTE: BG is now site-tagged → already inside part_b_other_cost, NOT added here separately
    # NOTE: Govt Expense (Rule 3) is now site-tagged → already inside part_b_other_cost
    total_p2_commission = round(sum(v["total"] for v in p2_by_site.values()), 2)
    part_b_pc = round(part_b_pc, 2)
    int_outside = 0.0 if interest_paid_rule() else total_interest_cost   # Pocket 5: paid interest already sits in the sites' Other cost
    company_other_cost = round(part_b_other_cost + int_outside + salary_company_level + total_fd_loss, 2)
    _target_ids = [s_["id"] for s_ in target_sites]
    def _part(key):
        return round(sum(parts_by_site[key].get(t, 0) for t in _target_ids), 2)
    total_wallet_period, total_bg_period, total_pay_only = _part("wallet"), _part("bg_charges"), _part("payments")

    # ── 9. Profit calculations ─────────────────────────────────────────────────────────────
    # Revenue base for profit = Effective Revenue = Gross - Retention (NOT Net)
    # because govt deductions (TDS+GST+Other) are now included in Other Cost.
    # Using Net would double-count them. Using (Gross - Retention) keeps profit identical.
    effective_revenue_all = round(gr_gross - gr_retention - gr_held + gr_refunds, 2)

    # Non-office totals for Gross Profit
    bills_excl_office      = sum(r["total_bill_value"]  for r in site_rows if not r["is_office"])
    payments_excl_office   = sum(r["non_supplier_cost"] for r in site_rows if not r["is_office"])
    other_cost_excl_office = sum(r["other_cost"]        for r in site_rows if not r["is_office"])
    int_excl_office = round(sum(r.get("interest_paid", 0) for r in site_rows if not r["is_office"]), 2)

    pc_excl_office  = sum(r["pc_cost"] for r in site_rows if not r["is_office"])
    company_t_kharcha, company_t_income = kharcha_live.company_transfer(site_rows, active_site_ids) if live is not None else (0.0, 0.0)
    rule_extra = round(part_b_supplier_advance + company_t_kharcha - company_t_income, 2)   # 0 under the old rule
    gross_profit    = round(effective_revenue_all - bills_excl_office - payments_excl_office - other_cost_excl_office - pc_excl_office - int_outside - salary_company_level - total_fd_loss - live_net_excl_office, 2)
    gross_margin_pct= round((gross_profit / effective_revenue_all * 100) if effective_revenue_all else 0, 2)

    # Total revenue = Effective Revenue + Other Income
    total_revenue   = round(effective_revenue_all + total_other_income, 2)
    net_profit      = round(total_revenue - part_b_total_bills - part_b_total_payments - company_other_cost - part_b_pc - rule_extra, 2)
    net_margin_pct  = round((net_profit / total_revenue * 100) if total_revenue else 0, 2)

    # ── 10. Bills as % of Net Receipt ─────────────────────────────────
    bills_pct_of_receipt = round((part_b_total_bills / gr_net * 100) if gr_net else 0, 1)

    # ── 11. Total Expense (from Part B + company-level) ───────────────
    # Company Total Expense = Bills + Non-Supplier Payments + Company Other Expense
    # Company Other Expense = site-level (DK+Sal+Wallet+P2) + Loan Interest + BG Charges
    total_expense = round(part_b_total_bills + part_b_total_payments + company_other_cost + part_b_pc + part_b_supplier_advance + company_t_kharcha, 2)

    # Company-level Total expense excl suppl (Data #5 for company card) = Non-supplier payments + Company Other cost + PC
    company_total_cost = round(part_b_total_payments + company_other_cost + part_b_pc, 2)

    # Company-level Total Expense (Data for company card) = Bills + Company Total Cost
    company_total_expense = round(part_b_total_bills + company_total_cost + part_b_supplier_advance + company_t_kharcha, 2)

    # ── 12. FD / BG / Loans ──────────────────────────────────────────
    active_fds = pre["fds"]
    fd_count      = len(active_fds)
    fd_total_val  = round(sum(f.get("principal_amount", 0) for f in active_fds), 2)

    active_bgs = pre["bgs"]
    bg_count    = len(active_bgs)
    bg_total_val= round(sum(b.get("bg_amount", 0) for b in active_bgs), 2)

    # Active Loans — use canonical loans_v2 module ONLY (no fallback to legacy db.loans)
    active_loans_count = len(active_loans_v2)
    total_loan_amount  = round(sum(loan.get("principal_amount", 0) for loan in active_loans_v2), 2)

    # ── 13. Material Recent Rates (from supplier bills line items) ─────
    # ── Site name map (needed for all drilldowns below) ──────────────
    site_name_map = {s["id"]: s.get("name") or "" for s in all_sites}

    # ── Per-site receipt breakdown for drilldown ─────────────────────
    site_receipt_breakdown: dict = {}
    for r in all_receipts:
        sid = r.get("site_id", "")
        row = site_receipt_breakdown.setdefault(sid, {"site": site_name_map.get(sid, sid), **dict.fromkeys(RECEIPT_SUMS, 0)})
        for k, src in RECEIPT_SUMS.items():
            row[k] += r.get(src, 0)
    site_receipt_list = sorted(({**v, **{k: round(v[k], 2) for k in RECEIPT_SUMS}} for v in site_receipt_breakdown.values()), key=lambda x: -x["gross"])

    # ── 13. Material Recent Rates (from supplier bills line items) ─────
    recent_rates: dict = {}
    rate_bills = pre["rate_bills"]
    for bill in sorted(rate_bills, key=lambda x: x.get("bill_date", ""), reverse=True):
        bdate = bill.get("bill_date", "")
        for li in bill.get("line_items", []):
            iid = li.get("item_id")
            if not iid or iid in recent_rates:
                continue
            recent_rates[iid] = {
                "item_id":   iid,
                "item_name": li.get("item_name", ""),
                "rate":      li.get("rate", 0),
                "unit":      li.get("unit", ""),
                "site_id":   bill.get("site_id", ""),
                "site_name": site_name_map.get(bill.get("site_id", ""), ""),
                "date":      bdate,
            }
    material_rates = sorted(recent_rates.values(), key=lambda x: x["item_name"])

    # ── BUILD KPIs (dynamic) ──────────────────────────────────────────
    kpis: list[dict] = []

    def add(group: str, label: str, value: object, drill: Optional[str], details: dict, kind: str = "currency", **more: object) -> dict:
        kpis.append({"no": len(kpis) + 1, "group": group, "label": label, "value": value, "type": kind, "drilldown_type": drill, "details": details, **more})
        return kpis[-1]

    def by_site(key: str) -> list[dict]:
        return [{"site": r["site_name"], "value": r[key]} for r in sorted(site_rows, key=lambda x: -x[key])]

    def receipts_by_site(key: str) -> list[dict]:
        return [{"site": v["site"], "value": v[key]} for v in site_receipt_list]

    paid_interest = interest_paid_rule()
    # Group 1: Revenue / Receipts
    gr = "Govt Receipts module"
    add("Revenue", "Gross Govt Receipt", gr_gross, "revenue_gross",
        detail("SUM(gross_amount) from Govt Receipts", gr, "Total government payment received before any deductions.", receipts_by_site("gross")))
    add("Revenue", "Retention Held (not income yet)", gr_retention, "revenue_retention",
        detail("SUM(retention_deduction) from Govt Receipts", gr, "Amount held back by government as security/retention. Not income until it comes back (then it counts on that date).",
               receipts_by_site("retention")))
    add("Revenue", "Net Govt Receipt", gr_net, "revenue_net",
        detail("SUM(net_amount) from Govt Receipts = Gross − TDS − GST − Retention − Other Deductions", gr, "Actual amount received in hand after all deductions.",
               receipts_by_site("net"), [section("Deduction Breakdown", ("TDS Deduction", gr_tds), ("GST Deduction", gr_gst), ("Retention Amount", gr_retention),
                                                 ("Other Deductions", gr_other_ded), ("Total Deductions", round(gr_tds + gr_gst + gr_retention + gr_other_ded, 2)))]))
    add("Revenue", "GST Deduction", gr_gst, "revenue_gst", detail("SUM(gst_deduction) from Govt Receipts", gr, "GST amount deducted by government at source.", receipts_by_site("gst")))
    add("Revenue", "TDS Deduction", gr_tds, "revenue_tds", detail("SUM(tds_deduction) from Govt Receipts", gr, "Tax Deducted at Source by the government client.", receipts_by_site("tds")))
    add("Revenue", "Other Deductions", gr_other_ded, "revenue_other_ded",
        detail("SUM(other_deduction) from Govt Receipts", gr, "Miscellaneous deductions not classified as TDS/GST/Retention.", receipts_by_site("other")))

    # Group 2: Bills
    bills_site_bd = by_site("total_bill_value")
    add("Bills", "Total Supplier Bills (excl. Transfer)", part_b_total_bills, "supplier_aggregate",
        detail("SUM(grand_total) from Bills WHERE bill_type ≠ 'site_transfer_bill'", "Bills module",
               "All supplier bills across active sites, excluding internal site-to-site transfers to prevent double counting.", bills_site_bd))

    # Group 3: Dynamic payments by party type
    pay_site_bd = by_site("non_supplier_cost")
    for pt in sorted(payments_by_type):
        add("Payments", f"Total Payment — {pt.title()}", round(payments_by_type[pt], 2), "payment_by_type",
            detail(f"SUM(amount) from Payments WHERE party_type = '{pt}'", "Payments module", f"All payments made to {pt.title()} parties across active sites.", pay_site_bd),
            drilldown_party_type=pt)
    add("Payments", "Total Payments (All Party Types)", total_payments_all, "payment_all",
        detail("SUM of all party-type payment totals", "Payments module", "Grand total of all payments made to all party types.", pay_site_bd,
               [section("By Party Type", *((pt.title(), round(v, 2)) for pt, v in sorted(payments_by_type.items())))]))

    # Group 4: Other Costs
    def site_values(values: dict) -> list[dict]:
        return sorted([{"site": r["site_name"], "value": round(values.get(r["site_id"], 0), 2)} for r in site_rows], key=lambda x: -x["value"])

    dk_by_site: dict = defaultdict(float)
    for e in dk_entries:
        dk_by_site[e.get("site_id")] += e.get("amount", 0)
    add("Cost", "Daily Kharch (Total)", total_daily_kharch, "cost_dk",
        detail("SUM(amount) from Expenses WHERE expense_type ≠ 'salary' (Daily Kharch module)", "Daily Kharch / Expenses module",
               "Day-to-day operational expenses across all active sites.", site_values(dk_by_site)))
    add("Cost", "Wallet / Roznamcha Expenses", total_wallet_period, "cost_wallet",
        detail("SUM(amount) from Roznamcha Expenses dated in the period", "Roznamcha / Wallet module",
               "Petty cash and wallet-based expense entries across active sites, on their own dates.", site_values(parts_by_site["wallet"])))
    _tds_dep = round(sum(v.get("tds_deposited", 0) for v in _sal["by_site"].values()), 2)
    _earned = round(sum(v.get("earned", 0) for v in _sal["by_site"].values()) + _sal["unallocated_earned_cost"], 2)
    salary_split = (section("Paid vs earned", ("Salary paid (cost)", round(total_salary - _tds_dep, 2)), ("Salary TDS deposited (cost)", _tds_dep),
                            ("Salary earned (sirf baaki, kharcha nahi)", _earned)) if paid_rule else
                    section("Earned vs paid", ("Salary earned (cost)", total_salary), ("  ↳ of which no-site (company-level)", salary_company_level),
                            ("Salary paid in the period (cash)", salary_paid_total)))
    add("Cost", "Salary Cost (Paid + TDS jama)" if paid_rule else "Salary Cost (Earned)", total_salary, "cost_salary",
        detail("Salary PAID in the period (payment's own site split) + Salary TDS deposited with the Govt (slip's site)" if paid_rule
               else "Salary EARNED on the slip date (paid or not), split by the slip's own sites; no-site slips are company-level",
               "Salary Module (salary payments, Salary TDS deposits)" if paid_rule else "Salary Module (salary slips)",
               "Owner 2026-12-07: staff ka kharcha = jo diya (salary + Salary TDS jama); salary jo bani sirf staff ka baaki hai." if paid_rule
               else "Kharcha = salary that became due. Paying it later (or not) does not change the cost; paid salary is a separate card.",
               site_values(salary_by_site), [salary_split]))
    p2_site_bd = [{"site": site_name_map.get(sid_, sid_) or sid_, "value": v["total"]} for sid_, v in p2_by_site.items() if v["total"]]
    add("Cost", "Total P2 Commission", total_p2_commission, "cost_p2",
        detail("Dated P2 commission postings in the period, minus cancellation contras", "P2 Module (commission postings)",
               "Commission withheld on P2 deals is a non-cash Office cost on the deal date; a cancelled uncollected deal reverses it on the cancellation date.",
               sorted(p2_site_bd, key=lambda x: -x["value"]), [section("Note", ("P2 Commission is an Office cost", "Included in the OFFICE card Other Cost only"))]))
    add("Cost", "Other Cost to Company", company_other_cost, "cost_other",
        detail("Site-level Other Cost (DK+Salary+Wallet+P2+BG+Govt Expense) + Interest + Unalloc Salary",
               "Expenses + Salary + Roznamcha + P2 + BG + Govt Receipts + Loans + FD modules",
               "Kharcha = what became due: TDS / GST / other deducted from a govt receipt are kharcha that day (a later refund is income). Retention is not kharcha. "
               + ("Interest = byaaj diya (loan payment ka byaaj hissa), already in the sites' Other Cost." if paid_interest else "Interest = earned day by day on every loan."),
               by_site("other_cost"),
               [section("Formula Breakdown", ("Daily Kharch (all sites)", total_daily_kharch), (f"{sal_word} (sites)", round(total_salary - salary_company_level, 2)),
                        ("Wallet / Roznamcha (dated)", total_wallet_period), ("P2 Commission (company)", total_p2_commission), ("BG Charges (dated)", total_bg_period),
                        ("Govt Expense (TDS+GST+Other)", total_govt_expense), ("  ↳ TDS Deduction", gr_tds), ("  ↳ GST Deduction", gr_gst),
                        ("  ↳ Other Deductions", gr_other_cost), (int_word, total_interest_cost), ("FD Principal Loss", total_fd_loss),
                        ("Unallocated Salary (no site)", salary_company_level), ("= OTHER COST TO COMPANY", company_other_cost))]))
    spent = lambda r: r["total_bill_value"] + r["non_supplier_cost"] + r["other_cost"] + r["pc_cost"]  # noqa: E731
    add("Cost", "Total Expense (Bills + Payments + Other Cost)", total_expense, "cost_total_expense",
        detail("Bills raised + Independent payments + Advances not yet adjusted + Other Cost to Company",
               "Bills + Payments + Advances + Expenses + Salary + Govt Receipts + Loans modules",
               "Kharcha = what was raised / earned, never what was paid. An advance counts until a bill / salary replaces it.",
               [{"site": r["site_name"], "value": spent(r)} for r in sorted(site_rows, key=lambda x: -spent(x))],
               [section("Formula Breakdown", ("Total Supplier Bills", part_b_total_bills), ("Independent Payments", total_pay_only),
                        ("Staff advances (not yet adjusted)", total_advance), ("Other Cost to Company", company_other_cost), ("PC", part_b_pc),
                        ("  ↳ incl. Govt Expense (TDS+GST+Other)", total_govt_expense), ("= TOTAL EXPENSE", total_expense))]))

    # Group 5: Profit
    def _rule_part(r: dict) -> float:   # site-transfer kharcha − transfer income (+ supplier advance only under the 26 Nov rule)
        return (r["advance_to_supplier"] if adv_in_total else 0.0) + r["transfer_kharcha"] - r["transfer_income"] if live is not None else 0.0

    def site_profit(r: dict, income: bool) -> float:
        return r["effective_revenue"] + (r.get("income_from_source", 0) if income else 0) - spent(r) - _rule_part(r)

    profit_bd_excl = [{"site": r["site_name"], "value": round(site_profit(r, False), 2)}
                      for r in sorted(site_rows, key=lambda x: -site_profit(x, False)) if not r["is_office"]]
    add("Profit", "Gross Profit (Office Excluded)", gross_profit, "profit_gross",
        detail("Effective Revenue (Gross − Retention + retention / refund received) − Bills − Payments & Advances − Other Cost − Interest − FD Loss − Unalloc Salary",
               "Govt Receipts + Bills + Payments + Expenses + P2 + Loan Module",
               "Profitability of field operations. Office site costs excluded. Govt deductions (TDS+GST+Other) are in Other Cost; Revenue adjusted to Gross−Retention to avoid double-counting.",
               profit_bd_excl,
               [section("Formula Components", ("Gross Govt Receipt", gr_gross), ("− Retention (income only when it comes)", -gr_retention),
                        *([("− Time Extension rok (income only when it comes)", -gr_held)] if gr_held else []),
                        ("+ Retention / refund received", gr_refunds), ("= Effective Revenue", effective_revenue_all),
                        ("− Bills (excl. office site)", -round(bills_excl_office, 2)), ("− Payments & Advances (excl. office site)", -round(payments_excl_office, 2)),
                        ("− Other Cost (excl. office, incl. Govt Exp)", -round(other_cost_excl_office, 2)), ("  ↳ of which Govt Expense (TDS+GST+Other)", total_govt_expense),
                        ("− PC (excl. office site)", -round(pc_excl_office, 2)),
                        (f"  ↳ of which {int_word} (in Other Cost above)", int_excl_office) if paid_interest else (f"− {int_word}", -total_interest_cost),
                        ("− FD Principal Loss", -total_fd_loss), ("− Unallocated Salary (no site)", -salary_company_level),
                        ("− Advance to Supplier & site transfer (net, excl. office)" if adv_in_total else "− Site transfer (net, excl. office)", -round(live_net_excl_office, 2)),
                        ("= GROSS PROFIT", gross_profit))]))
    add("Profit", "Gross Margin %", gross_margin_pct, "profit_gross_pct",
        detail("Gross Profit ÷ Effective Revenue × 100", "Derived from Gross Profit and Effective Revenue (Gross − Retention)",
               "Percentage of effective revenue retained as gross profit after all field costs including govt deductions.", [],
               [section("Calculation", ("Gross Profit", gross_profit), ("Effective Revenue", effective_revenue_all), ("= Gross Margin %", f"{gross_margin_pct}%"))]), "percent")
    profit_bd_incl = [{"site": r["site_name"], "value": round(site_profit(r, True), 2)} for r in sorted(site_rows, key=lambda x: -site_profit(x, True))]
    add("Profit", "Net Profit (All Income − All Cost)", net_profit, "profit_net",
        detail("(Effective Revenue + Other Income) − Bills − Payments & Advances − Other Cost to Company (incl. Govt Expense, Interest, FD Loss)", "All modules",
               "Owner's rule: kharcha = what was raised / earned; income = gross − retention (retention / refund counts when it comes). Includes Office, P2, interest.",
               profit_bd_incl,
               [section("Formula Components", ("Effective Revenue (Gross − Retention + received)", effective_revenue_all),
                        ("+ Other Income (incl. FD interest)", total_other_income), ("= Total Revenue", total_revenue), ("− Total Bills (incl. office)", -part_b_total_bills),
                        ("− Independent Payments", -total_pay_only), ("− Staff advances (not yet adjusted)", -total_advance),
                        ("− Other Cost (DK+Wallet+Salary+P2+BG+Govt)", -part_b_other_cost), ("  ↳ of which Govt Expense (TDS+GST+Other)", total_govt_expense),
                        ("− PC", -part_b_pc),
                        (f"  ↳ of which {int_word} (in Other Cost above)", total_interest_cost) if paid_interest else (f"− {int_word}", -total_interest_cost),
                        ("− FD Principal Loss", -total_fd_loss), ("− Unallocated Salary", -salary_company_level),
                        *([("− Advance to Supplier (not yet absorbed by a bill)", -round(part_b_supplier_advance, 2))] if adv_in_total else []),
                        ("− Site transfer kharcha (from sites outside the selection)", -company_t_kharcha),
                        ("+ Site transfer income (to sites outside the selection)", company_t_income), ("= NET PROFIT", net_profit))]))
    add("Profit", "Net Margin %", net_margin_pct, "profit_net_pct",
        detail("Net Profit ÷ Total Revenue × 100", "Derived from Net Profit and Total Revenue (Effective Revenue + Other Income)",
               "Percentage of total revenue retained after all costs including govt deductions, office overhead, P2 and interest.", [],
               [section("Calculation", ("Net Profit", net_profit), ("Total Revenue", total_revenue), ("  (Effective Revenue + Other Income)", ""),
                        ("= Net Margin %", f"{net_margin_pct}%"))]), "percent")

    # Group 6: Dynamic dues by party type — each party's own ledger (same as the Dues & Advance Book)
    for pt in sorted(dues_by_type):
        add("Dues", f"Dues — {pt.title()}", dues_by_type[pt], "dues_by_type", detail(DUES_FORMULA, DUES_SOURCE, DUES_NOTE, [], dues_sections(dues_types.get(pt))),
            drilldown_party_type=pt)
    add("Dues", "Total Dues (All Party Types)", total_dues_all, "total_party_dues",
        detail(DUES_FORMULA + " Added for every party type.", DUES_SOURCE, DUES_NOTE + dues_unread(dues_view), [],
               [section("By Party Type", *((pt.title(), v) for pt, v in sorted(dues_by_type.items()))), *dues_sections({"subtotal": dues_view["grand_total"]})]))

    # Group 7: Salary
    add("Salary", "Salary Paid — Cash (All Staff)", salary_paid_total, "salary_all",
        detail("SUM(amount) from Salary Payments across all staff and all sites", "Salary Payments module",
               "Cash paid as salary in the period. This is money movement — the salary COST is the earned card.", []))

    # Group 8: Analysis
    add("Analysis", "Bills as % of Net Receipt", bills_pct_of_receipt, "analysis_bill_pct",
        detail("(Total Supplier Bills ÷ Net Receipt) × 100", "Bills + Govt Receipts modules",
               "Indicates what proportion of received money was spent on supplier bills. >100% means bills exceed receipts.", bills_site_bd,
               [section("Calculation", ("Total Supplier Bills", part_b_total_bills), ("Net Receipt", gr_net), ("= Bills as % of Receipt", f"{bills_pct_of_receipt}%"))]),
        "percent")

    # Group 9: FD / BG / Loans
    add("Finance", f"Active Fixed Deposits ({fd_count} FDs) · recorded principal", fd_total_val, "finance_fd",
        detail("COUNT + SUM(principal_amount) from FD Master WHERE status = 'ACTIVE'", "Fixed Deposit module",
               f"Company has {fd_count} active Fixed Deposit(s) with a total locked principal.", [],
               [section(f"{fd_count} Active FD(s)", *((f"FD #{i + 1}", f.get("principal_amount", 0)) for i, f in enumerate(active_fds)))]))
    add("Finance", f"Active Bank Guarantees ({bg_count} BGs)", bg_total_val, "finance_bg",
        detail("COUNT + SUM(bg_amount) from BG Master WHERE status = 'ACTIVE'", "Bank Guarantee module", f"Company has {bg_count} active Bank Guarantee(s) issued.", [],
               [section(f"{bg_count} Active BG(s)", *((f"BG #{i + 1}", b.get("bg_amount", 0)) for i, b in enumerate(active_bgs)))]))
    active_loans_kpi = add("Finance", f"Active Loans ({active_loans_count} Loans)", total_loan_amount, "loan_aggregate",
                           detail("COUNT + SUM(principal_amount) from Loans WHERE status ≠ 'closed'", "Loans module",
                                  f"Company has {active_loans_count} active loan(s) with total principal amount.", [],
                                  [section(f"{active_loans_count} Active Loan(s)",
                                           *((f"Loan #{i + 1}", loan.get("principal_amount", 0)) for i, loan in enumerate(active_loans_v2)))]))
    add("Finance", "Interest Expense (Byaaj diya — Loan Module)" if paid_interest else "Interest Expense (Accrued — Loan Module)", total_interest_cost, "finance_interest",
        detail("Interest part of every loan payment in the period (reversal / lender refund minus), at the loan's site" if paid_interest
               else "Interest earned day by day on every loan in the period (active or closed); old loans without a dated contract use their schedule",
               "Loan Module v2",
               "Kharcha = sirf diya hua byaaj. Loan ka mool lena ya lautana kabhi kharcha nahi. Included in Other Cost and Gross/Net Profit." if paid_interest
               else "Kharcha = interest that became due, paid or not. Loan principal taken or repaid is never kharcha. Included in Other Cost and Gross/Net Profit.", []))

    # Group 10: Other Income
    oi = "Income from Other Source module"
    add("Income", "Total Income from Other Source", total_other_income, "income_total",
        detail("SUM(total_amount) from Other Income module", oi,
               "Non-government income such as FD interest, rental, consultancy etc. Internal site-transfer entries excluded.", by_site("income_from_source"),
               [section("By Income Source", *((src, round(v, 2)) for src, v in sorted(other_income_by_source.items(), key=lambda x: -x[1]))),
                section("Company ki apni (kisi site ka nahi)", ("Company Other Income", round(other_income_by_site.get("", 0) + other_income_by_site.get(None, 0), 2)))]))
    for src in sorted(other_income_by_source):
        add("Income", f"Other Income — {src}", round(other_income_by_source[src], 2), "income_by_source",
            detail(f"SUM(total_amount) from Other Income WHERE income_source = '{src}'", oi, f"Total income received from source: {src}.", []), drilldown_source_key=src)

    # Group 11: Material Recent Rates (click-to-view)
    add("Materials", f"Material Recent Rates ({len(material_rates)} items)", len(material_rates), "material_rates",
        detail("Most recent purchase rate per item from supplier bills across all active sites", "Bills module (line_items)",
               "Shows the latest purchase rate for each material. If same item is bought on different dates across sites, only the most recent is shown.", [],
               [section("Recent Material Rates", *((f"{m['item_name']} ({m['unit']}) — {m['site_name']} [{m['date']}]", m["rate"]) for m in material_rates))]),
        "number")

    # Concurrent reports (supplier = Supplier type only; parties = every other type)
    sup_count, all_party_count = pre["supplier_count"], pre["other_party_count"]
    add("Suppliers", f"Concurrent Supplier Report ({sup_count} suppliers)", sup_count, "supplier_aggregate",
        detail("Site-wise Bills vs Payments per supplier — click to view full report", "Bills + Payments modules (party_type = supplier only)",
               "Shows each supplier's total bills, payments, outstanding due or advance for every active site. Supplier subtotals and grand total included.",
               bills_site_bd, [section("How to Read", ("Status = Payment − Bill", ""), ("Status < 0 → DUE", ""), ("Status > 0 → ADVANCE", ""), ("Status = 0 → SETTLED", ""))]),
        "number")
    add("Parties", f"Concurrent Party (Except Suppliers) ({all_party_count} parties)", all_party_count, "party_individual_aggregate",
        detail("Party Type → Individual → Site-wise Bill vs Paid from each party's own ledger (excludes suppliers)",
               "Party ledgers: bills, payments, salary, advances, loans, interest, openings (every type except Supplier)",
               "Lender: loan received + interest vs repayments. Staff: salary earned vs salary paid + advance. Status = Paid − Bill.", [],
               [section("Party Types Included", *((pt.title(), 0) for pt in sorted(pre["other_party_types"])))]), "number")
    add("Suppliers", "Concurrent Site Report (Site-wise)", 0, "concurrent_suppliers",
        detail("Select sites → See all suppliers active on those sites with bill/payment/status", "Bills + Payments modules (supplier party type)",
               "Site-filter driven supplier view. Select one/multiple/all sites to see which suppliers worked there and their outstanding status.", bills_site_bd,
               [section("How to Use", ("Select site(s) in the report", ""), ("Grand total shows at top", ""))]), "number")
    add("Parties", "Concurrent Party Report (Site-wise)", 0, "concurrent_parties",
        detail("Select sites → See all parties (all types) active on those sites with bill/payment/status", "Bills + Payments modules (all party types)",
               "Site-filter driven all-party view. Select one/multiple/all sites to see who worked there and their outstanding status.", [],
               [section("How to Use", ("Select site(s) in the report", ""), ("Party type shown as sub-label", ""))]), "number")

    # Loan Aggregate Report: the loans, their lenders' names and each loan's schedule figures were read at the top.
    bank_names = {b["id"]: b.get("bank_name") or b.get("account_name") or b.get("name") or "Unknown Bank" for b in pre.get("loan_banks", [])}
    lender_names = {p["id"]: p.get("name") or "Unknown" for p in pre.get("loan_parties", [])}
    loan_summaries = [loan_summary(loan, reads, bank_names, lender_names) for loan, reads in zip(active_loans_v2, pre["loan_reads"])]
    total_outstanding_all = sum(x["principal_outstanding"] for x in loan_summaries)
    total_int_due_all = sum(x["interest_due_unpaid"] for x in loan_summaries)
    add("Loans", f"Loan Aggregate Report ({len(loan_summaries)} active loans)", len(loan_summaries), "loan_aggregate",
        detail("All active loans from Loan Module — principal, interest schedule, outstanding, next due", "Loan Module v2 (loans_v2 + loan_schedule_v2)",
               f"{len(loan_summaries)} active loan(s). Total outstanding principal: ₹{total_outstanding_all:,.2f}. Total interest due unpaid: ₹{total_int_due_all:,.2f}.", [],
               [section("Summary", ("Active Loans", len(loan_summaries)), ("Total Principal Outstanding", total_outstanding_all),
                        ("Total Interest Due Unpaid", total_int_due_all))]), "number", loan_summaries=loan_summaries)
    active_loans_kpi["loan_summaries"] = loan_summaries   # the Active Loans card opens the same Loan Aggregate modal

    # Aggregate All Expense: the same population as Total Expense, split into its parts (the parts add up exactly).
    _info_types = kharcha_live.info_payment_types(_payable_types) if live is not None else _payable_types   # Pocket 3: Supplier type only
    supplier_payments_excl = round(sum(v for pt, v in payments_by_type.items() if pt in _info_types), 2)
    agg_expense_total = total_expense
    supplier_advance_info = round(sum(r["advance_to_supplier"] for r in site_rows), 2)
    expense_breakdown = {
        "total": agg_expense_total, "bills": round(part_b_total_bills, 2), "payments_non_supplier": total_pay_only, "advance": total_advance, "pc": part_b_pc,
        "supplier_payments_excl": supplier_payments_excl,   # info only, not in total
        "advance_to_supplier": supplier_advance_info,   # information only since 2026-12-07 (see the next line)
        "supplier_advance_in_total": round(part_b_supplier_advance, 2),   # the part of the line above that the total carries (0 since 2026-12-07)
        "transfer_kharcha": company_t_kharcha, "p2_commission": round(total_p2_commission, 2), "interest": round(total_interest_cost, 2),
        "daily_kharch": round(total_daily_kharch, 2), "wallet": total_wallet_period, "salary": round(total_salary, 2), "bg_charges": total_bg_period,
        "fd_loss": total_fd_loss, "govt_expense": total_govt_expense, "govt_expense_tds": gr_tds, "govt_expense_gst": gr_gst, "govt_expense_other": gr_other_cost,
        "period": {"from": df, "to": dt},
    }
    live_adv = live is not None and adv_in_total
    add("Expense", "Aggregate All Expense Report", agg_expense_total, "expense_aggregate",
        detail(f"Bills + Independent Payments + Advances + P2 + Interest + DK + Wallet + {sal_word} + BG + FD Loss + Govt Expense",
               "Bills + Payments + Advances + P2 + Loans + Expenses + Roznamcha + Salary + BG + FD + Govt Receipts modules",
               "Same total as Total Expense. Kharcha = what was raised / earned. Supplier payments excluded (the bill is the cost). Retention is not kharcha.",
               by_site("total_expense"),
               [section("Expense Breakdown (No Double Count)", ("2. Bills (excl. site-to-site transfer)", round(part_b_total_bills, 2)),
                        *([("2a. Advance to Supplier (not yet absorbed by a bill)", round(part_b_supplier_advance, 2))] if live_adv else []),
                        *([("2b. Site transfer kharcha (from sites outside the selection)", company_t_kharcha)] if live is not None else []),
                        ("3. Independent Payments", total_pay_only), ("3a. Staff advances (not yet adjusted)", total_advance), ("3b. PC", part_b_pc),
                        ("4. P2 Commission", round(total_p2_commission, 2)), (f"5. {int_word}", round(total_interest_cost, 2)),
                        ("6. Daily Kharch", round(total_daily_kharch, 2)), ("7. Wallet kharch (category, dated)", total_wallet_period),
                        (f"8. {sal_word}", round(total_salary, 2)), ("8a. BG Charges", total_bg_period), ("8b. FD Principal Loss", total_fd_loss),
                        ("9. Govt Expense (TDS+GST+Other)", total_govt_expense), ("   ↳ TDS Deduction", gr_tds), ("   ↳ GST Deduction", gr_gst),
                        ("   ↳ Other Deductions", gr_other_cost), ("= 1. TOTAL EXPENSE", agg_expense_total), ("--- Excluded ---", ""),
                        ("Supplier Payments (already in Bills)", supplier_payments_excl),
                        *([] if live_adv else [("Advance to Supplier (kharcha nahi; sirf jaankari)", supplier_advance_info)]),
                        ("Retention (income when it comes, not kharcha)", gr_retention))]),
        expense_breakdown=expense_breakdown)

    # Owner-rule cards (appended so earlier card numbers stay the same).
    add("Cost", "Staff Advance (Diya − Wapsi)" if paid_rule else "Advances Given (Not Yet Adjusted)", total_advance, None,
        detail("Staff advance given in the period minus advance returned in the period" if paid_rule
               else "Advance given in the period and not yet adjusted against a bill / salary (as of today)",
               "Staff advance payments (refunds minus)" if paid_rule else "Staff advances + supplier / contractor payments above their bills",
               "Owner 2026-12-07: advance usi din kharcha jis din diya, wapsi usi din minus. Salary se kata hissa salary payment me pehle se kam hai, isliye kabhi do baar nahi." if paid_rule
               else "Advance is kharcha on the day it is given. When a bill / salary later absorbs it, the bill / salary counts instead and the advance drops out — never both.",
               sorted([{"site": r["site_name"], "value": r["advance_not_adjusted"]} for r in site_rows if r["advance_not_adjusted"]], key=lambda x: -x["value"])))
    add("Revenue", "Retention / Refund Received (Income)", gr_refunds, None,
        detail("Retention released or TDS / GST / other refund received in the period", "Govt Receipts — 'Retention received' / 'Refund received' actions",
               "Retention is income only on the day it actually comes; a deduction refund is income on the day it comes. Already inside Effective Revenue.", []))

    # Special Expense (Budget, typed by hand): its own cards beside the totals, never inside them (owner rule 2026-11-20).
    if flag_enabled("SPECIAL_EXPENSE_SEPARATE_V1", company_id=cid):
        special = pre["special"] if not site_ids else {"total": 0.0, "heads": []}
        total_with_special = round(agg_expense_total + special["total"], 2)
        expense_breakdown.update({"special_expense": special["total"], "special_heads": special["heads"], "total_with_special": total_with_special})
        add("Expense", "Special Expense (Budget, alag se)", special["total"], None,
            detail("Sum of Special Expense entries in the period, head-wise", "Budget → Special Expense",
                   "Budget page par haath se dala kharcha (jaise zameen, FD, agreement). Total Expense mein nahi juda, kyunki aisa kharcha asset bhi ho sakta hai."
                   + (" Site filter laga hai: Special Expense company level ka hai, isliye yahan 0 hai." if site_ids else ""), [],
                   [section("Special Expense head-wise", *((h.get("name") or "Special Expense", h["amount"]) for h in special["heads"]), ("= SPECIAL EXPENSE", special["total"]))]))
        add("Expense", "Total Expense with Special Expense", total_with_special, None,
            detail("Total Expense + Special Expense", "Aggregate All Expense + Budget → Special Expense",
                   "Grand total sirf dekhne ke liye. Total Expense aur profit ke figures jaise the waise hi hain.", [],
                   [section("Grand Total", ("Total Expense", agg_expense_total), ("+ Special Expense (alag se)", special["total"]),
                            ("= TOTAL WITH SPECIAL EXPENSE", total_with_special))]))

    # Phase 2.1c (owner 2026-12-07 §4): Jama (wapas lena hai), type-wise and party-wise; sirf jaankari, kisi jod mein nahi.
    from jama_book import jama_rows
    jama = await jama_rows(cid, [s_["id"] for s_ in target_sites], dt)
    jama_total = round(sum(r["amount"] for r in jama), 2)

    def jama_by(key: str) -> list[tuple]:
        sums: dict = defaultdict(float)
        for r in jama:
            sums[r[key]] += r["amount"]
        return [(k or "—", round(v, 2)) for k, v in sorted(sums.items(), key=lambda kv: -kv[1])]
    site_names = {s_["id"]: s_["name"] for s_ in target_sites}
    jama_sites: dict = defaultdict(float)
    for r in jama:
        jama_sites[site_names.get(r["site_id"], "")] += r["amount"]
    add("Dues", "Jama (wapas lena hai)", jama_total, None,
        detail("Har jama jo diya (usi din kharcha) − jitna wapas aaya = baaki, aaj tak",
               "Payments / Wallet: prakar 'Jama' (Security, EMD, Kiraye ka jama, Doosra) · 'Jama wapas' entries",
               "Sirf jaankari: Total Expense mein alag se nahi judta, kyunki jama dene ke din hi kharcha mein aa chuka hai. Wapas aane par usi din minus kharcha.",
               sorted([{"site": k, "value": round(v, 2)} for k, v in jama_sites.items()], key=lambda x: -x["value"]),
               [section("Type-wise", *jama_by("party_type"), ("= JAMA BAAKI", jama_total)), section("Party-wise", *jama_by("party")),
                section("Kis cheez ka", *jama_by("kind"))]))

    # Phase 3 (owner 2026-12-07 §9): Cumulative real kharcha = aaj ka kharcha + har non-supplier individual ka due. Sirf dikhane ke liye.
    import baaki_lines
    cum_types = (pre.get("cumulative_dues") or pre["dues"][1])["types"]
    cum_due = baaki_lines.card(cum_types)["due"]
    cumulative = round(agg_expense_total + cum_due["total"], 2)
    site_due = {r["site_id"]: baaki_lines.card(cum_types, r["site_id"])["due"]["total"] for r in site_rows}
    cum_note = ("Sirf dikhane ke liye: kisi kharcha, profit, ledger ya export ke jod mein nahi. Har party ka due alag (sirf jahan dena payment se zyada), "
                "phir type-wise jod. Supplier ka due nahi judta (woh uske bill mein pehle se hai). Ek party ka advance doosri ka due kam nahi karta. Lender: sirf byaaj baaki; mool baaki sirf jaankari.")
    due_rows = [(f"{t['label']}: dena baaki", t["due"]) for t in cum_due["types"]]
    cum_sites = sorted([{"site": r["site_name"], "value": round(r["total_expense"] + site_due[r["site_id"]], 2)} for r in site_rows], key=lambda x: -x["value"])
    add("Cumulative", "Cumulative real kharcha", cumulative, None,
        detail("Aaj ka kharcha (Total Expense) + har non-supplier individual ka due", f"Total Expense + har party ka apna ledger, shuru se {dt} tak", cum_note,
               cum_sites + ([{"site": "Company level (kisi ek site ka nahi / site transfer ka farak)", "value": gap}] if (gap := round(cumulative - sum(x["value"] for x in cum_sites), 2)) else []),   # W-32: adds up to the card
               [section("Cumulative", ("Aaj ka kharcha (Total Expense)", agg_expense_total), *due_rows, ("= CUMULATIVE REAL KHARCHA", cumulative)),
                section("Sirf jaankari (jod mein nahi)", ("Lender mool baaki", cum_due["principal_info"]))]))
    add("Cumulative", "Non-supplier due (Cumulative ka hissa)", cum_due["total"], None,
        detail("Har non-supplier individual ka 'dena hai' jahan payment se zyada, type-wise", f"Har party ka apna ledger, shuru se {dt} tak",
               cum_note, sorted([{"site": r["site_name"], "value": site_due[r["site_id"]]} for r in site_rows], key=lambda x: -x["value"]),
               [section("Type-wise due", *due_rows, ("= NON-SUPPLIER DUE", cum_due["total"]))]))

    # ── Grand totals ─────────────────────────────────────────────────
    # P2 net receivables (pending_amount = net_receivable - received so far)
    from p2_reporting import position as p2_position
    p2_receivables = round(sum(p2_position(d, dt)["pending"] or 0 for d in pre["p2"][0]), 2)

    grand = {
        **{k: sum(r[k] for r in site_rows) for k in ("total_bill_value", "non_supplier_cost", "transfer_sent", "transfer_received", "transfer_net_effect",
                                                     "gross_received", "cheque_received", "retention_money", "income_from_source")},
        "other_cost":            company_other_cost,   # Data #3: FULL = site OE + Interest + BG (matches Other Expenses sidebar)
        "other_cost_site_only":  sum(r["other_cost"]   for r in site_rows),  # site-tagged portion only
        "pc_cost":               part_b_pc,
        "supplier_payment":      round(sum(r["supplier_payment"] for r in site_rows), 2),      # showcase only
        "advance_to_supplier":   round(sum(r["advance_to_supplier"] for r in site_rows), 2),   # information only since 2026-12-07
        "transfer_kharcha":      company_t_kharcha,   # transfers between two counted sites cancel on the company card
        "transfer_income":       company_t_income,
        "calculation_basis":     kharcha_live.RULE if live is not None else "earned_source_cost_v163",
        "total_cost":            company_total_cost,           # Data #5: Non-SupPmt + CompanyOtherExp + PC
        "total_expense":         company_total_expense,        # Data for company card = Bills + Total Cost
        # Company-level fields
        "p2_receivables":        p2_receivables,
        "bg_amount":             bg_total_val,
        "total_loan_amount":     total_loan_amount,
        "total_interest_paid":   total_interest_paid,
        "total_interest_accrued": total_interest_cost,
        "total_bg_charges":      total_bg_charges,
        "total_other_income":    total_other_income,
        "total_revenue":         total_revenue,
        "net_govt_receipt":      gr_net,
        "company_other_cost":    company_other_cost,
        "total_expense_kpi":     total_expense,   # KPI #15 (bills + non-sup pmts + company other cost)
        "net_profit":            net_profit,
        "gross_profit":          gross_profit,
        "p2_commission":         total_p2_commission,
    }

    target_ids = {r["site_id"] for r in site_rows}
    profit_components = {
        "revenue": effective_revenue_all, "other_income": total_other_income, "supplier_bills": part_b_total_bills,
        "supplier_advance": round(part_b_supplier_advance, 2), "site_transfer": company_t_kharcha, "site_transfer_income": company_t_income,
        **{k: round(sum(v for sid_, v in parts_by_site[k].items() if sid_ in target_ids), 2)
           for k in ("payments", "advance", "daily_kharch", "salary", "wallet", "commission", "bg_charges", "government", "pc")},
        "salary_company_level": salary_company_level, "interest": total_interest_cost, "fd_loss": total_fd_loss,
        "net_profit": net_profit, "total_expense": total_expense,
    }

    result = {
        "report_name": "Company Analysis — KPIs + Site Summary",
        "period": {"from": df, "to": dt},
        "site_count": len(site_rows),
        "kpis": kpis,
        "site_table": site_rows,
        "grand_totals": grand,
        "material_rates": material_rates,
        "profit_components": profit_components,
    }
    

    # Cache for 3 minutes (180 seconds)
    await report_cache.set(ck, result, ttl=180)
    return result


# ── Part B Drilldown Endpoint ─────────────────────────────────────────────────
DRILL_REFERENCE = {"p2_receivables", "bg_amount", "interest_accrued", "retention_outstanding", "jama_outstanding"}
DRILL_SOURCE = {"non_supplier_cost", "other_cost", "total_cost", "total_expense", "income_from_source", "pc_cost", "supplier_payment", "advance_to_supplier",
                "bill_value", "transfer_kharcha", "transfer_income", "interest_paid"}
RECEIPT_CELL = {"ref": lambda r: r["receipt_no"], "date": lambda r: r["receipt_date"], "ra_bill": lambda r: r.get("ra_bill_no", "—"),
                "gross": lambda r: r.get("gross_amount", 0), "tds": lambda r: r.get("tds_deduction", 0), "gst": lambda r: r.get("gst_deduction", 0),
                "retention": lambda r: r.get("retention_deduction", 0), "net": lambda r: r.get("net_amount", 0),
                "mode": lambda r: r.get("payment_mode", "—").title()}
RECEIPT_KEYS = {"_id": 0, "receipt_no": 1, "receipt_date": 1, "ra_bill_no": 1, "gross_amount": 1, "tds_deduction": 1, "gst_deduction": 1,
                "retention_deduction": 1, "net_amount": 1, "payment_mode": 1, "site_id": 1}


async def receipt_rows(cid: str, sites: list[str], df: str, dt: str, names: dict, spec: dict) -> list[dict]:
    recs = await db.govt_receipts.find(counting({"company_id": cid, "site_id": {"$in": sites}, "receipt_date": {"$gte": df, "$lte": dt}}),
                                       RECEIPT_KEYS).sort("receipt_date", -1).to_list(1000)
    rows = [{c: names.get(r.get("site_id", ""), "—") if c == "site" else RECEIPT_CELL[c](r) for c in spec["columns"]} for r in recs]
    return [x for x in rows if (x[spec["sum"]] or 0) != 0] if spec.get("nonzero") else rows


async def transfer_rows(cid: str, sites: list[str], df: str, dt: str, names: dict, _spec: dict) -> list[dict]:
    _, moves = await transfer_components(cid, df, dt, sites)
    return [{"ref": m["ref"] or "—", "date": m["date"], "from": names.get(m["from_site_id"], "—"), "to": names.get(m["to_site_id"], "—"),
             "site": names.get(m["site_id"], "—"), "side": "Sent (credit)" if m["side"] == "sent" else "Received (debit)",
             "amount": m["amount"], "source_id": m["source_id"], "transfer_id": m["transfer_id"]} for m in reversed(moves)]


DRILL_OWN = {
    "gross_received": {"read": receipt_rows, "label": "Gross Received — Govt Receipts (Before Deductions)", "sum": "gross",
                       "formula": "SUM(govt_receipts.gross_amount) WHERE site IN target AND date IN period",
                       "columns": ["ref", "date", "ra_bill", "site", "gross", "tds", "gst", "retention", "net", "mode"]},
    "cheque_received": {"read": receipt_rows, "label": "Cheque/Net Received — After TDS + GST Deductions", "sum": "net",
                        "formula": "SUM(govt_receipts.net_amount) = gross_amount − tds − gst − retention − other", "columns": ["ref", "date", "site", "gross", "tds", "net"]},
    "retention_money": {"read": receipt_rows, "label": "Retention Money — Amount withheld by client in receipts", "sum": "retention", "nonzero": True,
                        "formula": "SUM(govt_receipts.retention_deduction) WHERE site IN target", "columns": ["ref", "date", "site", "gross", "retention"]},
    "transfer_net": {"read": transfer_rows, "label": "Site Transfer Net — Materials sent/received between sites", "sum": "amount",
                     "formula": ("Value received at the destination on its receipt date. Sending site +value, receiving site −value. "
                                 "Positive = more sent than received. Goods still in transit or returned are not counted; company total stays zero."),
                     "columns": ["ref", "date", "from", "to", "site", "side", "amount"]},
}
DRILL_FIELDS = DRILL_REFERENCE | DRILL_SOURCE | DRILL_OWN.keys()


async def drill_sites(user: dict, site_id: Optional[str]) -> tuple[list[str], str]:
    """One site, else every counted site the person may see; and the name the drilldown shows."""
    from transaction_queries import site_scope
    permitted = site_scope(user, site_id).get("site_id", {}).get("$in")
    if site_id:
        doc = await db.sites.find_one({"company_id": user["company_id"], "id": site_id}, {"_id": 0, "name": 1})
        return [site_id], doc["name"] if doc else site_id
    docs = await db.sites.find(counted_sites({"company_id": user["company_id"], **({"id": {"$in": permitted}} if permitted else {})}),
                               {"_id": 0, "id": 1}).to_list(500)
    return [d["id"] for d in docs], "All permitted sites" if permitted else "All Sites"


@router.get("/company/partb-drilldown")
async def partb_drilldown(site_id: Optional[str] = None, field: str = "bill_value", date_from: Optional[str] = None, date_to: Optional[str] = None,
                          user: dict = Depends(get_current_user)) -> dict:
    """Deep drilldown for any data point in Part B (site cards & company card); None site = company level."""
    if field not in DRILL_FIELDS:
        return {"error": f"Invalid drilldown field: '{field}'. Allowed: {sorted(DRILL_FIELDS)}", "rows": [], "count": 0}
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    df = date_from or f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    dt = date_to or now.strftime("%Y-%m-%d")
    if field in DRILL_REFERENCE:
        from status_references import reference_drilldown
        return await reference_drilldown(user, field, df, dt, site_id)
    if field in DRILL_SOURCE:
        from status_drilldown import source_cost_detail
        return await source_cost_detail(user, field, df, dt, site_id)
    spec = DRILL_OWN[field]
    sites, site_name = await drill_sites(user, site_id)
    rows = await spec["read"](user["company_id"], sites, df, dt, await site_name_map(user["company_id"]), spec)
    meta = {"field": field, "site_name": site_name, "period": {"from": df, "to": dt}, "label": spec["label"], "formula": spec["formula"],
            "total": round(sum(r[spec["sum"]] for r in rows), 2), "columns": spec["columns"]}
    return {"meta": meta, "rows": rows, "count": len(rows)}








# ── Current Status comparisons (KPI #33-#36) ─────────────────────────────────
# Custom formula kept: Status = Paid − Bill. Bill/Paid come from each party's own
# ledger rows (current_status_comparisons), so Balance till end = −ledger closing.

def _comparison_meta(data):
    return {key: data[key] for key in ("period", "all_sites", "basis", "warnings", "incomplete_parties")}


def _serial_rows(rows, start):
    return [{"serial": start + i, **row} for i, row in enumerate(rows)], start + len(rows)


@router.get("/company/party-individual-aggregate")
async def party_individual_aggregate(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #34: every party type except Supplier → individual → site (Phase 2.7: contractors, transporters, govt... are here too)."""
    from current_status_comparisons import comparison, combine
    data = await comparison(user, date_from, date_to, site_ids, exclude=SUPPLIER_ONLY, keep_empty=True)
    groups, serial = defaultdict(list), 1
    for item in data["parties"]:
        rows, serial = _serial_rows(item["rows"], serial)
        groups[item["party"].get("party_type") or "other"].append({
            "party_id": item["party"]["id"], "party_name": item["party"]["name"],
            "rows": rows, "subtotal": item["subtotal"], "ledger_error": item.get("ledger_error")})
    import dues_book
    labels = await dues_book.type_labels(user["company_id"])   # the owner's own type name, not the code
    types = [{"party_type": pt, "label": dues_book.label_of(labels, pt), "individuals": inds, "type_subtotal": combine([i["subtotal"] for i in inds])}
             for pt, inds in sorted(groups.items())]
    return {**_comparison_meta(data), "party_types": types, "grand_total": data["grand_total"]}


async def _concurrent(user, date_from, date_to, site_ids, include, key, plural):
    from current_status_comparisons import comparison
    data = await comparison(user, date_from, date_to, site_ids, include=include)
    out = [{"serial": i, f"{key}_id": item["party"]["id"], f"{key}_name": item["party"]["name"],
            "party_type": item["party"].get("party_type") or "other", **item["subtotal"],
            "site_breakdown": item["rows"], "ledger_error": item.get("ledger_error")} for i, item in enumerate(data["parties"], 1)]
    out.sort(key=lambda x: (x["balance"], x["status"]))
    chosen = set(s.strip() for s in (site_ids or "").split(",") if s.strip() and s.strip().lower() != "all")
    selected = [s for s in data["all_sites"] if not chosen or s["id"] in chosen]
    return {**_comparison_meta(data), "selected_sites": selected, "grand_total": data["grand_total"], plural: out}


@router.get("/company/concurrent-suppliers")
async def concurrent_suppliers(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #35: Supplier-wise positions for selected sites, grand total at top (only the Supplier type)."""
    return await _concurrent(user, date_from, date_to, site_ids, SUPPLIER_ONLY, "supplier", "suppliers")


@router.get("/company/concurrent-parties")
async def concurrent_parties(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #36: All parties (all types) on selected sites."""
    return await _concurrent(user, date_from, date_to, site_ids, None, "party", "parties")


@router.get("/company/supplier-aggregate")
async def supplier_aggregate_report(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #33: Supplier → site positions with supplier subtotals and grand total (only the Supplier type)."""
    from current_status_comparisons import comparison
    data = await comparison(user, date_from, date_to, site_ids, include=SUPPLIER_ONLY)
    suppliers, serial = [], 1
    for item in data["parties"]:
        rows, serial = _serial_rows(item["rows"], serial)
        suppliers.append({"supplier_id": item["party"]["id"], "supplier_name": item["party"]["name"],
                          "party_type": item["party"].get("party_type"), "rows": rows, "subtotal": item["subtotal"],
                          "ledger_error": item.get("ledger_error")})
    return {**_comparison_meta(data), "suppliers": suppliers, "grand_total": data["grand_total"]}


# ── Report Catalog ──

@router.get("/catalog")
async def simple_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "sections": [
            {"id": "suppliers", "name": "Suppliers", "icon": "truck", "reports": [
                {"id": "due-summary", "name": "Supplier Due Summary", "endpoint": "/suppliers/due-summary"},
                {"id": "transactions", "name": "Supplier Transactions", "endpoint": "/suppliers/transactions", "hidden_filters": ["items", "checked"]},
                {"id": "item-spend", "name": "Supplier Item Spend", "endpoint": "/suppliers/item-spend"},
                {"id": "rate-compare", "name": "Supplier Rate Compare", "endpoint": "/suppliers/rate-compare"},
                {"id": "unchecked", "name": "Supplier Unchecked List", "endpoint": "/suppliers/unchecked", "description": "Challans, bills and payments the checker has not passed yet", "hidden_filters": ["checked", "items"]},
            ]},
            {"id": "sites", "name": "Sites / Projects", "icon": "building", "reports": [
                {"id": "money-snapshot", "name": "Site Money Snapshot", "endpoint": "/sites/money-snapshot", "hidden_filters": ["items", "checked"]},
                {"id": "cost-split", "name": "Site Cost Split", "endpoint": "/sites/cost-split"},
                {"id": "material-summary", "name": "Site Material Summary", "endpoint": "/sites/material-summary", "hidden_filters": ["checked"]},
                {"id": "due-snapshot", "name": "Site Due Snapshot", "endpoint": "/sites/due-snapshot"},
                {"id": "unchecked-control", "name": "Site Unchecked Control", "endpoint": "/sites/unchecked-control"},
            ]},
            {"id": "people", "name": "People / Individuals", "icon": "users", "reports": [
                {"id": "party-summary", "name": "Party Summary", "endpoint": "/people/party-summary", "hidden_filters": ["checked"]},
                {"id": "transactions", "name": "Party Transactions", "endpoint": "/people/transactions", "hidden_filters": ["checked"], "pick_one": ["party_types", "parties"]},
                {"id": "staff-advance", "name": "Staff Salary & Advance", "endpoint": "/people/staff-advance", "hidden_filters": ["checked", "party_type"]},
                {"id": "labour-subcontract", "name": "Labour / Subcontract Summary", "endpoint": "/people/labour-subcontract"},
                {"id": "lender-interest", "name": "Lender & Interest", "endpoint": "/people/lender-interest"},
            ]},
            {"id": "company", "name": "Company Profit & Summary", "icon": "building-2", "reports": [
                {"id": "money-summary", "name": "Company Money Summary", "endpoint": "/company/money-summary", "hidden_filters": ["checked"]},
                {"id": "gross-profit", "name": "Simple Gross Profit", "endpoint": "/company/gross-profit", "hidden_filters": ["checked"]},
                {"id": "net-profit", "name": "Simple Net Profit", "endpoint": "/company/net-profit", "hidden_filters": ["checked"]},
                {"id": "where-money-went", "name": "Where Money Went", "endpoint": "/company/where-money-went", "hidden_filters": ["checked"]},
                {"id": "cashflow", "name": "Cashflow Simple", "endpoint": "/company/cashflow", "hidden_filters": ["checked"]},
                {"id": "detailed-analysis", "name": "Detailed Company Analysis", "endpoint": "/company/detailed-analysis?view=report", "hidden_filters": ["checked"]},
            ]},
            {"id": "payments", "name": "Payments", "icon": "credit-card", "reports": [
                {"id": "summary", "name": "Payment Summary", "endpoint": "/payments/summary"},
                {"id": "by-bank", "name": "Payments by Bank", "endpoint": "/payments/by-bank"},
                {"id": "by-party-type", "name": "Payments by Party Type", "endpoint": "/payments/by-party-type"},
                {"id": "due-vs-paid", "name": "Due vs Paid", "endpoint": "/payments/due-vs-paid"},
                {"id": "recent", "name": "Recent Payments", "endpoint": "/payments/recent"},
            ]},
        ]
    }



# ═══════════════════════════════════════════════════════════════════════════════
# TOTAL PARTY DUES — Detailed drilldown for KPI #24
# ═══════════════════════════════════════════════════════════════════════════════
@router.get("/company/baaki-lines")
async def baaki_lines(sites: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Phase 2.7b: the Current Status card's baaki lines (sirf jaankari), company and each site, from the beginning to the card's last day
    (as_of, default today). Each card also carries Phase 3's Cumulative due (card['due'])."""
    import baaki_lines as bl
    return await bl.view(user, sites, as_of)


@router.get("/company/total-party-dues")
async def total_party_dues(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    party_types: Optional[str] = None,
    sites: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Every party's own ledger, from the beginning to today (owner rule 2026-11-30; same figures as the Dues & Advance Book).
    Type and grand totals keep dues and advance apart. date_from / date_to are accepted and not used (the card is as of today)."""
    import party_dues_card
    from dues_book import label_of
    cid = user["company_id"]
    chosen = [t.strip() for t in (party_types or "").split(",") if t.strip()]
    view = await party_dues_card.view(user, sites or None, chosen or None)
    master = [p["code"] for p in await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1}).sort("sort_order", 1).to_list(100)]
    found = {t["party_type"]: t for t in view["types"]}
    empty = party_dues_card.jod([])
    result_types = [found.get(code) or {"party_type": code, "label": label_of(view["labels"], code), "individuals": [], "subtotal": empty}
                    for code in dict.fromkeys([*master, *found]) if not chosen or code in chosen]   # party-type master order
    allowed = view["allowed_site_ids"]
    site_rows = await db.sites.find(counted_sites({"company_id": cid, **({"id": {"$in": allowed}} if allowed else {})}), {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {
        "party_types": result_types,
        "grand_total": view["grand_total"],
        "as_of": view["as_of"],
        "period": {"from": None, "to": view["as_of"]},
        "sites": [{"id": x["id"], "name": x["name"]} for x in site_rows],
        "bill_labels": view["bill_labels"], "paid_labels": view["paid_labels"],
        "unread": view["unread"],
    }
