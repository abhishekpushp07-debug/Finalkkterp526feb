"""
Dashboard Widgets — Canonical Site Summary (Part-B) + Summary Wrapper
Single source of truth: compute_partb_site_table()
No N+1. Feature-flagged. Tenant-isolated.
"""
from fastapi import APIRouter, Depends, Query
from deps import db, get_current_user, get_payable_party_types
from feature_flags import flag_enabled
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional
from collections import defaultdict
from ledger_periods import validate_period
from transaction_queries import site_scope
from status_salary import salary_components
from status_commission import commission_components
from status_transfers import transfer_components
from status_references import reference_sources, reference_totals
from expense_interest_rows import interest_paid_rows, interest_paid_rule
from site_status import counted_sites, is_active
import kharcha_live
from profit_rules import (GOVT_INCOME_EXPR, GOVT_COST_EXPR, advance_rows, supplier_advance_rows, independent_payment_query,
                          is_wallet_kharch, wallet_move, pc_by_site, supplier_payments_by_site)
import asyncio
import copy
import time
import json
import logging
from rejected_rule import counted, counting

router = APIRouter(prefix="/api/dashboard/company-report", tags=["dashboard-widgets"])
logger = logging.getLogger("dashboard_widgets")

# ── Drilldown field enum (strict — reject unknown) ───────────────────────────
DRILLDOWN_FIELD_ENUM = {
    "bill_value",           # Data #1 total_bill_value
    "non_supplier_cost",    # Data #2
    "other_cost",           # Data #3
    "transfer_net",         # Data #4 transfer_net_effect
    "total_cost",           # Data #5
    "gross_received",       # Data #6
    "cheque_received",      # Data #7
    "income_from_source",   # Data #8
    "total_expense",        # Data #10
    "pc_cost",              # PC (govt officers) — kharcha
    "supplier_payment",     # showcase only
    "advance_to_supplier",  # paid beyond bill + unbilled challan; information only since 2026-12-07
    "transfer_kharcha",     # rule v26: per-counterpart received > sent
    "transfer_income",      # rule v26: per-counterpart sent > received (not Income from Source)
    "retention_money",      # Company KPI (from govt_receipts)
    "p2_receivables",       # Company KPI (from p2_deals)
    "bg_amount",            # Company KPI (from bg_master)
    "interest_accrued",     # Company KPI (from loan_schedule_v2)
    "interest_paid",        # Kharcha Pocket 5: byaaj diya, inside Other cost
}


def _rule_change(moved, supplier_advance, nsc, other, pc, bills, status):
    """Pehle / Baad: what each tab showed before the 2026-11-23 rule (same entries, only the counting place changed)."""
    moved = moved or {}
    to_supplier, to_staff, to_individual = (round(moved.get(k, 0), 2) for k in ("supplier", "staff", "individual"))
    old_nsc = round(nsc - to_individual + supplier_advance, 2)
    old_other = round(other + to_supplier + to_staff + to_individual, 2)
    old_total_cost = round(old_nsc + old_other, 2)
    new_total_cost = round(nsc + other + pc, 2)
    return {"wallet_to_supplier": to_supplier, "wallet_to_staff": to_staff, "wallet_to_individual": to_individual,
            "supplier_advance": supplier_advance, "pc": pc,
            "old": {"non_supplier_cost": old_nsc, "other_cost": old_other, "pc_cost": 0.0, "total_cost": old_total_cost,
                    "total_expense": round(bills + old_total_cost, 2), "status_value": round(status - (old_total_cost - new_total_cost), 2)}}


# ══════════════════════════════════════════════════════════════════════════════
# CANONICAL FUNCTION — single source of truth for Part-B Site Table
# ══════════════════════════════════════════════════════════════════════════════

async def compute_partb_site_table(company_id: str, from_date: str, to_date: str, site_ids: list = None, user: dict = None, rule: str = "v26"):
    """Same answer, worked out once per read: a GET that asks for the same table again (Site trace: once per traced line)
    gets its own copy of the first result. Saves never reuse it (GET reads only, and a read overlapped by a save is retried)."""
    from business_commands.context import request_context
    context = request_context.get()
    if context is None or context.get("method") != "GET" or "read_revision" not in context:
        return await _compute_partb_site_table(company_id, from_date, to_date, site_ids, user, rule)
    who = json.dumps(user, sort_keys=True, default=str) if user is not None else None   # the whole person: same rights, same answer
    key = ("partb_site_table", company_id, from_date, to_date, tuple(site_ids) if site_ids else None, who, rule)
    memo = context.setdefault("partb_memo", {})
    if key not in memo:
        memo[key] = asyncio.ensure_future(_compute_partb_site_table(company_id, from_date, to_date, site_ids, user, rule))
    return copy.deepcopy(await asyncio.shield(memo[key]))


async def _compute_partb_site_table(
    company_id: str,
    from_date: str,
    to_date: str,
    site_ids: list = None,
    user: dict = None,
    rule: str = "v26",
):
    """
    Compute Part-B Site Summary for a company.
    Returns (sites_list, company_totals, db_queries).
    All formulas are canonical Data #1-#10. Zero N+1.

    Args:
        company_id: Tenant ID from auth context
        from_date: YYYY-MM-DD
        to_date: YYYY-MM-DD
        site_ids: Optional list of site IDs to filter (None = all active sites)
    """
    db_queries = 0
    df, dt = from_date, to_date
    validate_period(df, dt)
    actor = user or {"company_id": company_id, "is_owner": True}
    scoped_ids = site_scope(actor, ",".join(site_ids) if site_ids else None).get("site_id", {}).get("$in")
    if scoped_ids:
        site_ids = scoped_ids

    # ── Resolve sites ────────────────────────────────────────────────────
    all_sites = await db.sites.find(
        counted_sites({"company_id": company_id}),
        {"_id": 0, "id": 1, "name": 1, "is_office": 1, "status": 1},
    ).to_list(500)
    db_queries += 1

    if site_ids:
        valid_ids = {s["id"] for s in all_sites}
        target_sites = [s for s in all_sites if s["id"] in set(site_ids) & valid_ids]
    else:
        target_sites = all_sites

    active_site_ids = [s["id"] for s in target_sites]

    # All source reads below are independent: run them concurrently (same queries, same formulas).
    def scoped(match, field="site_id"):
        if active_site_ids:
            match[field] = {"$in": active_site_ids}
        return match

    # ── Data #1: Bills ── Data #2: non-supplier payments (FIX D015/D016) ──
    bill_match = scoped({"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}})
    payable_types = await get_payable_party_types(company_id)
    # Owner rule 2026-11-23: a payment to a non-supplier individual is kharcha whether it came from bank, cash or a wallet.
    pay_match = scoped({"company_id": company_id, "payment_date": {"$gte": df, "$lte": dt}, **independent_payment_query(payable_types)})
    # ── Data #3: Other Cost (DK + Salary allocated + Wallet + P2 + BG) ───
    dk_match = scoped({"company_id": company_id, "expense_type": {"$ne": "salary"}, "expense_date": {"$gte": df, "$lte": dt}})
    roz_match = scoped({"company_id": company_id})
    bg_match = scoped({"company_id": company_id, "expense_date": {"$gte": df, "$lte": dt}})
    # ── Data #6 & #7: Govt Receipts ── Data #8: Other Income ─────────────
    rec_match = scoped({"company_id": company_id, "receipt_date": {"$gte": df, "$lte": dt}})
    oi_match = scoped({"company_id": company_id, "income_date": {"$gte": df, "$lte": dt}, "auto_source": {"$ne": "fd_interest"}})

    # Owner rule 2026-11-26 (kharcha_live): supplier challan → bill difference, supplier advance, every other individual's
    # payment and per-counterpart site transfers replace the old bill / payment reads; rule="v25" keeps the old card for the Pehle / Baad sheet.
    live_rule = rule != "v25"
    adv_in_total = kharcha_live.advance_in_total()
    (bills_agg, pays_agg, dk_agg, salary, roz_entries, (p2_by_site, p2_source_rows), bg_agg, (transfers_by_site, transfer_moves),
     rec_agg, oi_agg, fd_income, reference_rows, advances, supplier_advances, pc_sites, supplier_paid, live_parts, interest_paid) = await asyncio.gather(
        asyncio.sleep(0, []) if live_rule else db.bills.aggregate([
            {"$match": counting(bill_match)},
            {"$group": {"_id": "$site_id", "total_bill_value": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}},
        ]).to_list(500),
        asyncio.sleep(0, []) if live_rule else db.payments.aggregate(counted([
            {"$match": pay_match},
            {"$group": {"_id": "$site_id", "non_supplier_cost": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        ])).to_list(500),
        db.expenses.aggregate(counted([
            {"$match": dk_match},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        ])).to_list(500),
        # Earned cost and actual cash retain immutable original source allocations.
        salary_components(company_id, df, dt, active_site_ids, actor),
        db.roznamcha_expenses.find(counting(roz_match), {"_id": 0, "amount": 1, "site_id": 1, "entry_date": 1, "expense_date": 1,
                                               "party_id": 1, "party_type": 1}).to_list(None),
        commission_components(company_id, df, dt, active_site_ids),
        db.bg_expenses.aggregate([
            {"$match": counting(bg_match)},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        ]).to_list(500),
        # Data #4: transfer value once the destination receives it (same value both sides).
        transfer_components(company_id, df, dt, active_site_ids),
        db.govt_receipts.aggregate(counted([
            {"$match": rec_match},
            {"$group": {
                "_id": "$site_id",
                "gross_received": {"$sum": "$gross_amount"},
                "cheque_received": {"$sum": "$net_amount"},
                "retention": {"$sum": "$retention_deduction"},
                "tds": {"$sum": "$tds_deduction"},
                "gst": {"$sum": "$gst_deduction"},
                "other_ded": {"$sum": "$other_deduction"},
                "recognized": {"$sum": GOVT_INCOME_EXPR},  # owner rule: gross − retention; retention / refund received = income
                "deduction_expense": {"$sum": GOVT_COST_EXPR},  # every TDS / GST / other deduction is kharcha that day
                "count": {"$sum": 1},
            }},
        ])).to_list(500),
        db.other_income.aggregate(counted([
            {"$match": oi_match},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$total_amount"}}},
        ])).to_list(500),
        db.fd_income.aggregate([
            {"$match": counting({"company_id": company_id, "site_id": {"$in": active_site_ids}, "income_date": {"$gte": df, "$lte": dt}})},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}},
        ]).to_list(None),
        reference_sources(actor, df, dt, active_site_ids),
        advance_rows(actor, df, dt, ",".join(active_site_ids) if active_site_ids else None),
        asyncio.sleep(0, []) if live_rule else supplier_advance_rows(actor, df, dt, ",".join(active_site_ids) if active_site_ids else None),
        pc_by_site(company_id, df, dt, active_site_ids),
        supplier_payments_by_site(company_id, kharcha_live.info_payment_types(payable_types) if live_rule else payable_types, df, dt, active_site_ids),
        kharcha_live.live_parts(company_id, df, dt, active_site_ids) if live_rule and active_site_ids else asyncio.sleep(0, None),
        # Kharcha Pocket 5: interest actually paid on the site's loans (principal never kharcha)
        interest_paid_rows(actor, df, dt, ",".join(active_site_ids)) if active_site_ids and interest_paid_rule() else asyncio.sleep(0, []),
    )
    db_queries += 19
    live = (await kharcha_live.assemble(company_id, live_parts, active_site_ids, transfer_moves, {s["id"]: s["name"] for s in all_sites})
            if live_parts else {})
    advance_by_site, advance_count = defaultdict(float), defaultdict(int)
    for row in advances:
        advance_by_site[row["site_id"]] += row["amount"]
        advance_count[row["site_id"]] += 1
    interest_by_site, interest_count = defaultdict(float), defaultdict(int)
    for row in interest_paid:
        interest_by_site[row["site_id"]] += row["amount"]
        interest_count[row["site_id"]] += 1
    sup_advance_by_site, sup_advance_count = defaultdict(float), defaultdict(int)
    for row in supplier_advances:
        sup_advance_by_site[row["site_id"]] += row["amount"]
        sup_advance_count[row["site_id"]] += 1

    bills_by_site = {r["_id"]: r for r in bills_agg}
    pays_by_site = {r["_id"]: r for r in pays_agg}
    dk_by_site = {r["_id"]: r for r in dk_agg}
    salary_by_site = {sid: values["kharcha"] for sid, values in salary["by_site"].items()}   # Pocket 4: paid + Salary TDS deposited (flag off: earned)
    salary_count_by_site = {sid: values["count"] for sid, values in salary["by_site"].items()}
    salary_cash_by_site = {sid: values["cash"] for sid, values in salary["by_site"].items()}

    # 3c. Wallet: only category kharch is Other cost. A wallet payment to a party is judged as a payment (never twice).
    roz_by_site = defaultdict(float)
    roz_count_by_site = defaultdict(int)
    wallet_moved = defaultdict(lambda: {"supplier": 0.0, "staff": 0.0, "individual": 0.0})
    for e in roz_entries:
        edate = e.get("entry_date") or e.get("expense_date") or ""
        if edate < df or edate > dt:
            continue
        sid_ = e.get("site_id", "")
        if not is_wallet_kharch(e):
            wallet_moved[sid_][wallet_move(e, payable_types)] += e.get("amount", 0)
            continue
        roz_by_site[sid_] += e.get("amount", 0)
        roz_count_by_site[sid_] += 1

    bg_by_site = {r["_id"]: r for r in bg_agg}
    transfer_sent = {sid: v["sent"] for sid, v in transfers_by_site.items()}
    transfer_recv = {sid: v["received"] for sid, v in transfers_by_site.items()}
    transfer_count = {sid: v["count"] for sid, v in transfers_by_site.items()}

    rec_by_site = {r["_id"]: r for r in rec_agg}
    oi_by_site = {r["_id"]: r for r in oi_agg}
    for row in fd_income:
        oi_by_site.setdefault(row["_id"], {"total": 0})["total"] += row["total"]

    # ── Assemble per-site rows ───────────────────────────────────────────
    sites_result = []
    company_totals = {
        "total_bill_value": 0.0,
        "non_supplier_cost": 0.0,
        "other_cost": 0.0,
        "transfer_net_effect": 0.0,
        "pc_cost": 0.0,
        "total_cost": 0.0,
        "total_expense": 0.0,
        "supplier_payment": 0.0,
        "advance_to_supplier": 0.0,
        "gross_received": 0.0,
        "cheque_received": 0.0,
        "income_from_source": 0.0,
        "status_value": 0.0,
        "transfer_kharcha": 0.0,
        "transfer_income": 0.0,
        "effective_revenue": 0.0,
        "retention_money": 0.0,
        "interest_paid": 0.0,
        "salary_earned": 0.0,
        "salary_paid": 0.0,
        "salary_legacy_cash": 0.0,
        "salary_basis_difference": 0.0,
        "cash_salary_status_value": 0.0,
        "active_sites": sum(is_active(s) for s in target_sites),
    }

    for site in sorted(target_sites, key=lambda x: (not is_active(x), 1 if x.get("is_office") else 0, x["name"])):
        sid = site["id"]

        lv = live.get(sid) if live_rule else None
        s_bills = lv["bill_value"] if lv else round(bills_by_site.get(sid, {}).get("total_bill_value", 0), 2)
        s_bills_count = lv["bill_count"] if lv else bills_by_site.get(sid, {}).get("count", 0)

        # Data #2 = payments to non-supplier individuals (bank / cash / wallet) + staff advances not yet adjusted.
        # A supplier advance is NOT kharcha: it only shows in "Advance to Supplier".
        s_advance = round(advance_by_site.get(sid, 0), 2)
        s_sup_advance = lv["advance"] if lv else round(sup_advance_by_site.get(sid, 0), 2)
        s_sup_paid = round(supplier_paid.get(sid, {}).get("total", 0), 2)
        s_pc = round(pc_sites.get(sid, {}).get("total", 0), 2)
        s_paid_individuals = lv["payments"] if lv else pays_by_site.get(sid, {}).get("non_supplier_cost", 0)
        s_nsc = round(s_paid_individuals + s_advance, 2)
        s_nsc_count = (lv["payment_count"] if lv else pays_by_site.get(sid, {}).get("count", 0)) + advance_count.get(sid, 0)

        s_dk = dk_by_site.get(sid, {}).get("total", 0)
        s_sal = salary_by_site.get(sid, 0)
        s_roz = roz_by_site.get(sid, 0)
        s_p2 = p2_by_site.get(sid, {}).get("total", 0)
        s_bg = bg_by_site.get(sid, {}).get("total", 0)
        # Rule 3: Govt Expense (TDS+GST+Other) from receipts — NOT retention
        s_govt_exp = round(rec_by_site.get(sid, {}).get("deduction_expense", 0), 2)
        s_interest = round(interest_by_site.get(sid, 0), 2)   # Pocket 5: byaaj diya on the site's loans, inside Other cost (0 when the flag is off)
        s_other_cost = round(s_dk + s_sal + s_roz + s_p2 + s_bg + s_govt_exp + s_interest, 2)
        s_other_count = (
            dk_by_site.get(sid, {}).get("count", 0)
            + salary_count_by_site.get(sid, 0)
            + roz_count_by_site.get(sid, 0)
            + p2_by_site.get(sid, {}).get("count", 0)
            + bg_by_site.get(sid, {}).get("count", 0)
            + interest_count.get(sid, 0)
        )

        s_sent = round(transfer_sent.get(sid, 0), 2)
        s_recv = round(transfer_recv.get(sid, 0), 2)
        s_transfer_net = round(s_sent - s_recv, 2)
        s_transfer_count = transfer_count.get(sid, 0)

        s_total_cost = round(s_nsc + s_other_cost + s_pc, 2)  # "Total expense excl suppl"

        s_gross = round(rec_by_site.get(sid, {}).get("gross_received", 0), 2)
        s_cheque = round(rec_by_site.get(sid, {}).get("cheque_received", 0), 2)
        s_retention = round(rec_by_site.get(sid, {}).get("retention", 0), 2)
        s_rec_count = rec_by_site.get(sid, {}).get("count", 0)
        # Effective Revenue = Gross - Retention (Rule 2+3: avoids double-counting govt deductions)
        s_effective_revenue = round(rec_by_site.get(sid, {}).get("recognized", 0), 2)

        s_income = round(oi_by_site.get(sid, {}).get("total", 0), 2)

        s_total_expense = round(s_bills + s_total_cost, 2)
        s_t_kharcha = lv["transfer_kharcha"] if lv else 0.0
        s_t_income = lv["transfer_income"] if lv else 0.0

        # Data #9: status uses effective_revenue (Gross-Retention) since other_cost now includes govt deductions
        if lv is not None:
            # Total Expense = Bill Value + Total expense excl suppl + Site transfer kharcha (Advance to Supplier only shown, owner 2026-12-07);
            # Status = Recognised revenue + Income from Source + Site transfer income − Total Expense.
            s_total_expense = round(s_bills + (s_sup_advance if adv_in_total else 0) + s_total_cost + s_t_kharcha, 2)
            s_transfer_net = round(s_t_income - s_t_kharcha, 2)
            s_status = round(s_effective_revenue + s_income + s_t_income - s_total_expense, 2)
        elif s_transfer_net >= 0:
            s_status = round((s_effective_revenue + s_income + s_transfer_net) - s_total_expense, 2)
        else:
            s_status = round((s_effective_revenue + s_income) - (s_total_expense + abs(s_transfer_net)), 2)

        row = {
            "site_id": sid,
            "site_name": site["name"],
            "is_office": site.get("is_office", False),
            "site_status": "active" if is_active(site) else "inactive",
            "total_bill_value": s_bills,
            "non_supplier_cost": s_nsc,
            "other_cost": s_other_cost,
            "govt_expense": s_govt_exp,
            "transfer_sent": s_sent,
            "transfer_received": s_recv,
            "transfer_net_effect": s_transfer_net,
            "transfer_kharcha": s_t_kharcha,
            "transfer_income": s_t_income,
            "transfer_pairs": lv["pairs"] if lv else [],
            "pc_cost": s_pc,
            "interest_paid": s_interest,
            "total_cost": s_total_cost,
            "total_expense": s_total_expense,
            "supplier_payment": s_sup_paid,
            "advance_to_supplier": s_sup_advance,
            "gross_received": s_gross,
            "cheque_received": s_cheque,
            "effective_revenue": s_effective_revenue,
            "retention_money": s_retention,
            "income_from_source": s_income,
            "status_value": s_status,
            "salary_earned": salary["by_site"].get(sid, {}).get("earned", 0),
            "salary_legacy_cash": salary["by_site"].get(sid, {}).get("legacy_cash", 0),
            "salary_paid": salary_cash_by_site.get(sid, 0),
            "salary_basis_difference": round(s_sal - salary_cash_by_site.get(sid, 0), 2),
            "cash_salary_status_value": round(s_status + s_sal - salary_cash_by_site.get(sid, 0), 2),
            "advance_not_adjusted": s_advance,
            "cost_components": {"daily_kharch": round(s_dk, 2), "salary": round(s_sal, 2),
                "wallet": round(s_roz, 2), "p2_commission": round(s_p2, 2), "bg_charges": round(s_bg, 2), "govt_deductions": s_govt_exp,
                "interest_paid": s_interest, "pc": s_pc},
            "rule_change": _rule_change(wallet_moved.get(sid), s_sup_advance, s_nsc, s_other_cost, s_pc, s_bills, s_status),
            "counts": {
                "bills": s_bills_count,
                "payments": s_nsc_count,
                "other_cost_entries": s_other_count,
                "pc": pc_sites.get(sid, {}).get("count", 0),
                "interest_paid": interest_count.get(sid, 0),
                "supplier_payments": supplier_paid.get(sid, {}).get("count", 0),
                "supplier_advances": sup_advance_count.get(sid, 0),
                "govt_receipts": s_rec_count,
                "transfers": s_transfer_count,
                "transfer_sites": len(lv["pairs"]) if lv else 0,
            },
        }
        sites_result.append(row)

        for k in [
            "total_bill_value", "non_supplier_cost", "other_cost",
            "transfer_net_effect", "pc_cost", "interest_paid", "total_cost", "total_expense", "supplier_payment", "advance_to_supplier",
            "gross_received", "cheque_received", "income_from_source",
            "status_value", "effective_revenue", "retention_money", "salary_earned", "salary_paid", "salary_legacy_cash",
            "salary_basis_difference", "cash_salary_status_value", "transfer_kharcha", "transfer_income",
        ]:
            company_totals[k] += row[k]

    for k in company_totals:
        if k != "active_sites":
            company_totals[k] = round(float(company_totals[k]), 2)
    if live_rule:
        # Company card: a transfer between two counted sites is internal (kharcha on one, income on the other) and cancels.
        kh, inc = kharcha_live.company_transfer(sites_result, active_site_ids)
        company_totals["total_expense"] = round(company_totals["total_expense"] - company_totals["transfer_kharcha"] + kh, 2)
        company_totals["site_transfer_kharcha_sum"] = company_totals["transfer_kharcha"]
        company_totals["site_transfer_income_sum"] = company_totals["transfer_income"]
        company_totals["transfer_kharcha"], company_totals["transfer_income"] = kh, inc
        company_totals["transfer_net_effect"] = round(inc - kh, 2)

    # Active sites + Inactive sites = Company: the same per-site rows, only grouped by status.
    money_keys = [k for k in company_totals if k != "active_sites"]
    segments = {"active": dict.fromkeys(money_keys, 0.0), "inactive": dict.fromkeys(money_keys, 0.0)}
    for row in sites_result:
        for k in money_keys:
            segments[row["site_status"]][k] += row.get(k, 0)
    company_totals["inactive_sites"] = len(target_sites) - company_totals["active_sites"]
    company_totals["status_segments"] = {name: {k: round(v, 2) for k, v in bucket.items()} for name, bucket in segments.items()}
    company_totals["status_segments"]["inactive_sites"] = company_totals["inactive_sites"]

    company_totals["calculation_basis"] = kharcha_live.RULE if live_rule else "earned_source_cost_v163_one_rupee_one_tab"
    company_totals["salary_coverage"] = {"unresolved_source_count": salary["unresolved_source_count"],
        "unallocated_earned_cost": salary["unallocated_earned_cost"], "legacy_cash_basis": company_totals["salary_legacy_cash"]}
    company_totals["unresolved_commission_count"] = sum(r["basis"].startswith("Unlinked") for r in p2_source_rows)
    company_totals.update(reference_totals(reference_rows))
    for site in sites_result:
        site.update(reference_totals({key: [r for r in rows if r.get("site_id") == site["site_id"]]
            for key, rows in reference_rows.items()}))
    return sites_result, company_totals, db_queries


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: summary_v1 — Dashboard Summary Card (Part-B wrapper)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/summary_v1")
async def dashboard_summary_v1(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Dashboard Summary Card — canonical Part-B site table + company totals."""
    t0 = time.perf_counter()

    if not flag_enabled("FF_DASH_SUMMARY_V1"):
        return {"error": "FF_DASH_SUMMARY_V1 is DISABLED", "version": "summary_v1"}

    cid = user["company_id"]
    now = datetime.now(ZoneInfo("Asia/Kolkata"))   # same "today" as current_status_v1
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "summary_v1",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "site_table": sites_result,
        "drilldown_fields": sorted(DRILLDOWN_FIELD_ENUM),
        "drilldown_base": "/api/simple-reports/company/partb-drilldown",
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_v1 — Alias for summary_v1 (NO formula change)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/current_status_v1")
async def dashboard_current_status_v1(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Current Status Card — alias for summary_v1. Same canonical Part-B site table."""
    t0 = time.perf_counter()

    # The implemented source-cost view is a stable alias, not the old disabled
    # scaffold. Existing feature-flag settings are not rewritten.

    cid = user["company_id"]
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "current_status_v1",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "site_table": sites_result,
        "drilldown_fields": sorted(DRILLDOWN_FIELD_ENUM),
        "drilldown_base": "/api/simple-reports/company/partb-drilldown",
        "meta": {
            "alias_of": "summary_v1",
            "calculation_basis": "earned_source_cost_v162",
            "ignored_filters": ["party_type"] if party_type else [],
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: widget1_site_summary_v2 — kept for backward compat, calls canonical
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/widget1_site_summary_v2")
async def widget1_site_summary_v2(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Widget-1 (legacy name) — delegates to canonical compute_partb_site_table."""
    t0 = time.perf_counter()

    if not flag_enabled("FF_DASH_WIDGET1_V2"):
        return {"error": "FF_DASH_WIDGET1_V2 is DISABLED", "version": "widget1_site_summary_v2"}

    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "widget1_site_summary_v2",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "sites": sites_result,
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_contract_v1 — Read-only contract registry (CS4)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/current_status_contract_v1")
async def dashboard_current_status_contract_v1(
    user: dict = Depends(get_current_user),
):
    """Contract Registry for current_status_v1. Read-only. No DB queries."""
    if not flag_enabled("FF_DASH_CURRENT_STATUS_CONTRACT_V1"):
        return {"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V1 is DISABLED", "version": "current_status_contract_v1"}

    return {
        "version": "current_status_contract_v1",
        "applies_to": "current_status_v1",
        "alias_of": "summary_v1",
        "canonical_compute": "compute_partb_site_table(tenant, from_date, to_date, site_filter)",
        "endpoints": {
            "current_status_v1": "/api/dashboard/company-report/current_status_v1",
            "summary_v1": "/api/dashboard/company-report/summary_v1",
            "drilldown": "/api/simple-reports/company/partb-drilldown",
        },
        "fields": {
            "site_row_fields": [
                "total_bill_value",
                "non_supplier_cost",
                "other_cost",
                "transfer_sent",
                "transfer_received",
                "transfer_net_effect",
                "total_cost",
                "total_expense",
                "gross_received",
                "cheque_received",
                "income_from_source",
                "status_value",
            ],
            "company_totals_fields": [
                "total_bill_value",
                "non_supplier_cost",
                "other_cost",
                "transfer_net_effect",
                "total_cost",
                "total_expense",
                "gross_received",
                "cheque_received",
                "income_from_source",
                "status_value",
                "active_sites",
            ],
            "derived_fields": [
                {
                    "field": "status_value",
                    "rule": "income - expense (live rule 2026-11-26). No direct drilldown.",
                    "formula": "(recognised revenue + income_from_source + transfer_income) - total_expense",
                },
            ],
            "context_fields": [
                "site_id",
                "site_name",
                "is_office",
            ],
            "counts_fields": [
                "counts.bills",
                "counts.payments",
                "counts.other_cost_entries",
                "counts.govt_receipts",
                "counts.transfers",
            ],
        },
        "drilldown": {
            "allowed_fields": sorted(DRILLDOWN_FIELD_ENUM),
            "field_mapping_notes": {
                "bill_value": "Maps to total_bill_value in site_row. Source: bill records (grand_total).",
                "non_supplier_cost": "Direct. Source: payment records (non-supplier type).",
                "other_cost": "Aggregate of daily expense + salary + wage + receivable deals + guarantee entries.",
                "transfer_net": "Maps to transfer_net_effect. Source: inter-site transfer records (sent - received).",
                "total_cost": "Total expense excl suppl = non_supplier_cost + other_cost + pc_cost. Composite — drilldown shows all three.",
                "interest_paid": "Kharcha Pocket 5: loan payments ka byaaj hissa (reversal / lender refund minus), loan ki site par, Other cost ke andar. Mool kabhi kharcha nahi.",
                "pc_cost": "PC (govt officers) entries of the site. Names only with a PC right.",
                "supplier_payment": "Showcase only: all payments to bill-raising parties. Never in any total.",
                "advance_to_supplier": "Paid more than bill + un-billed challan. Information only since 2026-12-07: never in Total Expense or Status.",
                "gross_received": "Direct. Source: receipt records (gross_amount).",
                "cheque_received": "Direct. Source: receipt records (cheque_amount).",
                "income_from_source": "Direct. Source: other income records (total_amount).",
                "total_expense": "total_bill_value + total_cost + transfer_kharcha (owner rule 2026-12-07; Advance to Supplier is information only). Composite.",
                "retention_money": "Company KPI. Source: receipt records (retention field).",
                "p2_receivables": "Company KPI. Source: receivable deal records.",
                "bg_amount": "Company KPI. Source: guarantee records.",
                "interest_accrued": "Company KPI. Source: loan schedule records (interest).",
            },
        },
        "change_policy": {
            "add_field_rule": "Registry-first additive-only in v1",
            "deprecate_rule": "Deprecate in v1, remove only in v2/v3",
            "formula_change_rule": "FORBIDDEN in v1; must be v2 compute + v2 endpoint",
            "client_visibility_rule": "Future: tag fields for erp/app if needed",
        },
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_registry_v1 — UI Registry (CS5-S1, read-only)
# ══════════════════════════════════════════════════════════════════════════════

import hashlib as _hashlib

# Static UI spec — no formulas, no collection names, no tenant data
_BASE_SPEC = {
    "spec_version": "1.0.0",
    "card": {
        "id": "current_status",
        "title": "Current Status",
        "subtitle": "Site Summary · Drilldown",
        "icon": "ActivityPulse",
        "theme_hint": "status",
    },
    "filters_ui": {
        "allowed_filters": ["site_id", "from_date", "to_date"],
        "defaults": {
            "site_id": "all",
            "from_date": "FY_START",
            "to_date": "TODAY",
        },
        "notes": [
            "party_type accepted by APIs but intentionally not used in Part-B calculations",
            "filters are UI-only guidance; canonical computations remain unchanged",
        ],
    },
    "sections": [
        {
            "id": "company_card",
            "title": "Company",
            "icon": "Building2",
            "field_keys": [
                "total_bill_value", "non_supplier_cost", "other_cost",
                "transfer_net_effect", "total_cost", "total_expense",
                "gross_received", "cheque_received", "income_from_source",
                "status_value",
            ],
        },
        {
            "id": "site_cards",
            "title": "Sites",
            "icon": "MapPin",
            "field_keys": [
                "total_bill_value", "non_supplier_cost", "other_cost",
                "transfer_net_effect", "total_cost", "total_expense",
                "gross_received", "cheque_received", "income_from_source",
                "status_value",
            ],
        },
    ],
    "fields": [
        {"key": "total_bill_value", "label_en": "Bills", "format": "money", "order": 10, "clickable": True, "drilldown_key": "bill_value"},
        {"key": "non_supplier_cost", "label_en": "Non-supplier payments", "format": "money", "order": 20, "clickable": True, "drilldown_key": "non_supplier_cost"},
        {"key": "other_cost", "label_en": "Other cost", "format": "money", "order": 30, "clickable": True, "drilldown_key": "other_cost"},
        {"key": "pc_cost", "label_en": "PC", "format": "money", "order": 35, "clickable": True, "drilldown_key": "pc_cost"},
        {"key": "transfer_net_effect", "label_en": "Transfer Net", "format": "money", "order": 40, "clickable": True, "drilldown_key": "transfer_net"},
        {"key": "total_cost", "label_en": "Total expense excl suppl", "format": "money", "order": 50, "clickable": True, "drilldown_key": "total_cost"},
        {"key": "supplier_payment", "label_en": "Supplier payment", "format": "money", "order": 104, "clickable": True, "drilldown_key": "supplier_payment", "info_only": True},
        {"key": "advance_to_supplier", "label_en": "Advance to Supplier", "format": "money", "order": 106, "clickable": True, "drilldown_key": "advance_to_supplier", "info_only": True},
        {"key": "total_expense", "label_en": "Total Expense", "format": "money", "order": 60, "clickable": True, "drilldown_key": "total_expense"},
        {"key": "gross_received", "label_en": "Gross Received", "format": "money", "order": 70, "clickable": True, "drilldown_key": "gross_received"},
        {"key": "cheque_received", "label_en": "Cheque Received", "format": "money", "order": 80, "clickable": True, "drilldown_key": "cheque_received"},
        {"key": "income_from_source", "label_en": "Other Income", "format": "money", "order": 90, "clickable": True, "drilldown_key": "income_from_source"},
        {"key": "status_value", "label_en": "Status", "format": "money", "order": 100, "clickable": False, "drilldown_key": None},
        {"key": "transfer_sent", "label_en": "Transfer Sent", "format": "money", "order": 110, "clickable": False, "visibility": "context"},
        {"key": "transfer_received", "label_en": "Transfer Received", "format": "money", "order": 120, "clickable": False, "visibility": "context"},
        {"key": "is_office", "label_en": "Office Site", "format": "text", "order": 130, "clickable": False, "visibility": "context"},
        {"key": "counts", "label_en": "Counts", "format": "object", "order": 140, "clickable": False, "visibility": "context"},
    ],
}

_CHANGE_POLICY = {
    "allowed_without_version_bump": [
        "rename labels",
        "reorder fields",
        "change icons/theme hints",
        "hide/show fields (UI only)",
        "regroup fields into sections",
        "add UI-only fields (MUST map to an existing response key)",
    ],
    "requires_new_version": [
        "any formula change",
        "any new computed numeric field",
        "any DB query change",
        "any change to Part-B canonical meanings",
        "any change to drilldown semantics",
    ],
    "hard_blocked": [
        "expose tenant identifiers",
        "include DB collection names",
        "enable public caching",
    ],
    "enforcement_rule": "If any non-meta canonical field behavior diverges from compute_partb_site_table -> FAIL + rollback immediately.",
}


def _spec_hash(obj: dict) -> str:
    """Deterministic SHA-256 of a dict: sorted keys, compact separators, utf-8."""
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + _hashlib.sha256(raw).hexdigest()


@router.get("/current_status_registry_v1")
async def dashboard_current_status_registry_v1(
    user: dict = Depends(get_current_user),
):
    """Current Status UI Registry — pure static JSON, zero DB queries."""
    if not flag_enabled("FF_DASH_CURRENT_STATUS_REGISTRY_V1"):
        return {"error": "FF_DASH_CURRENT_STATUS_REGISTRY_V1 is DISABLED", "version": "current_status_registry_v1"}

    base_hash = _spec_hash(_BASE_SPEC)
    effective_spec = _BASE_SPEC  # S1: no overrides yet

    return {
        "version": "current_status_registry_v1",
        "base_spec_hash": base_hash,
        "effective_spec_hash": _spec_hash(effective_spec),
        "override_present": False,
        "base_spec": _BASE_SPEC,
        "effective_spec": effective_spec,
        "change_policy": _CHANGE_POLICY,
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "db_queries": 0,
            "hash_method": "sha256(json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False).encode('utf-8'))",
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# CS6 — Born-Versioned "Current Status v2" Skeleton
# v1 frozen forever. v2 is the ONLY path for future formula/meaning changes.
# ══════════════════════════════════════════════════════════════════════════════

# ── v2 Base Spec (skeleton: empty fields, stable schema) ─────────────────────
_V2_BASE_SPEC = {
    "spec_version": "2.0.0",
    "card": {
        "id": "current_status_v2",
        "title": "Current Status",
        "subtitle": "v2 — Born-Versioned Skeleton",
        "icon": "ActivityPulse",
        "theme_hint": "status",
    },
    "fields": [],
    "sections": [],
    "notes": "CS6-S1 skeleton. Fields and sections will be defined in CS6-S2+.",
}

# ── v2 Change Policy ─────────────────────────────────────────────────────────
_V2_CHANGE_POLICY = {
    "ui_only_changes_allowed": True,
    "formula_change_requires_new_version": True,
    "proof_gates": [
        "flag_off_by_default",
        "rollback",
        "parity",
        "golden_diff",
        "staged_rollout",
    ],
    "v1_is_frozen_forever": True,
    "v2_evolution_rules": [
        "v2 fields can be added (additive only) without new version",
        "v2 formula changes require CS6-S3+ stage with full parity proof",
        "v2 field removal requires deprecation cycle (hidden → removed in v3)",
        "v2 drilldown changes are BREAKING → require proof gate + flag",
    ],
}


@router.get("/current_status_v2")
async def dashboard_current_status_v2(
    user: dict = Depends(get_current_user),
):
    """
    Current Status v2 — Born-Versioned Skeleton.
    Returns minimal valid payload shape. No formulas, no computation.
    v1 stays frozen forever.
    """
    from fastapi.responses import JSONResponse

    if not flag_enabled("FF_DASH_CURRENT_STATUS_V2"):
        return JSONResponse(
            content={"error": "FF_DASH_CURRENT_STATUS_V2 is DISABLED", "version": "current_status_v2"},
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Vary": "Authorization, Cookie, X-Client",
            },
        )

    t0 = time.time()
    payload = {
        "version": "v2",
        "company_totals": {},
        "site_table": [],
        "drilldown_fields": [],
        "drilldown_base": {},
        "meta": {
            "perf_ms": round((time.time() - t0) * 1000, 1),
            "db_queries": 0,
            "source": "current_status_v2",
            "flags": {"FF_DASH_CURRENT_STATUS_V2": True},
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    return JSONResponse(
        content=payload,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Vary": "Authorization, Cookie, X-Client",
        },
    )


@router.get("/current_status_contract_v2")
async def dashboard_current_status_contract_v2(
    user: dict = Depends(get_current_user),
):
    """
    Current Status v2 Contract Registry — pure static JSON, zero DB queries.
    Governance doc: schema, hashes, change policy.
    """
    from fastapi.responses import JSONResponse

    if not flag_enabled("FF_DASH_CURRENT_STATUS_CONTRACT_V2"):
        return JSONResponse(
            content={"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V2 is DISABLED", "version": "current_status_contract_v2"},
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Vary": "Authorization, Cookie, X-Client",
            },
        )

    base_hash = _spec_hash(_V2_BASE_SPEC)
    policy_hash = _spec_hash(_V2_CHANGE_POLICY)

    contract = {
        "version": "v2",
        "base_spec": _V2_BASE_SPEC,
        "hashes": {
            "base_spec_sha256": base_hash,
            "change_policy_sha256": policy_hash,
        },
        "change_policy": _V2_CHANGE_POLICY,
        "meta": {
            "db_queries": 0,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    return JSONResponse(
        content=contract,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Vary": "Authorization, Cookie, X-Client",
        },
    )
