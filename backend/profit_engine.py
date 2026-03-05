"""
Profit Calculation Engine — Canonical Source of Truth
Reference: /app/memory/canonical_logic.md

Rules aligned with Company Report KPIs:
- Revenue   = Net Govt Receipt (net_amount) + Other Income
- Bills     = grand_total WHERE bill_type != site_transfer_bill
- Non-Sup   = payments WHERE party_type != supplier
- DK        = expenses WHERE expense_type != salary
- Salary    = salary_payments distributed by salary_staff.site_allocations
- Interest  = loan_schedule_v2.interest_due_final (accrual, active loans)
- BG        = bg_expenses
- Roznamcha = roznamcha_expenses
- P2 Comm   = p2_deals.commission_amount

REFACTORED: Delegates to oracle.py canonical_snapshot when checked="all" (most common).
Falls back to direct queries when checked filter is active.
Gated by S3_PROFIT_ENGINE_ORACLE_V1 feature flag.
"""
import logging
from typing import Optional
from collections import defaultdict
from deps import db, get_payable_party_types
from feature_flags import flag_enabled, flag_is_shadow, flag_state

_logger = logging.getLogger("profit_engine.shadow")


def _dq(q, field, date_from, date_to):
    if date_from or date_to:
        q[field] = {}
        if date_from:
            q[field]["$gte"] = date_from
        if date_to:
            q[field]["$lte"] = date_to


async def _salary_by_site(company_id, date_from=None, date_to=None):
    """Returns (salary_by_site dict, company_level_salary).
    Source: salary_payments distributed by salary_staff.site_allocations."""
    q = {"company_id": company_id}
    _dq(q, "payment_date", date_from, date_to)
    pmts = await db.salary_payments.find(q, {"_id": 0, "amount": 1, "staff_id": 1}).to_list(10000)

    staff_ids = {p["staff_id"] for p in pmts if p.get("staff_id")}
    alloc_map = {}
    if staff_ids:
        docs = await db.salary_staff.find(
            {"id": {"$in": list(staff_ids)}, "company_id": company_id},
            {"_id": 0, "id": 1, "site_allocations": 1}
        ).to_list(500)
        alloc_map = {d["id"]: d.get("site_allocations", []) for d in docs}

    by_site = defaultdict(float)
    company_level = 0.0
    for p in pmts:
        amt    = p.get("amount", 0) or 0
        allocs = alloc_map.get(p.get("staff_id", ""), [])
        if not allocs:
            company_level += amt
        else:
            total_pct = sum(a.get("allocation_pct", 0) for a in allocs) or 100
            for a in allocs:
                by_site[a.get("site_id", "")] += amt * a.get("allocation_pct", 0) / total_pct
    return by_site, company_level


async def _loan_interest(company_id, date_from=None, date_to=None):
    """Accrued interest from sidebar Loans module (loan_schedule_v2)."""
    loan_ids = [loan["id"] for loan in await db.loans_v2.find(
        {"company_id": company_id, "status": "active"}, {"_id": 0, "id": 1}
    ).to_list(500)]
    if not loan_ids:
        return 0.0
    q = {"loan_id": {"$in": loan_ids}}
    _dq(q, "period_end_date", date_from, date_to)
    agg = await db.loan_schedule_v2.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}}}
    ]).to_list(1)
    return round(agg[0]["total"] if agg else 0, 2)


async def _calculate_profit_via_oracle(company_id, site_ids, date_from, date_to):
    """Use oracle.py canonical_snapshot as the base, then layer profit_engine extras."""
    from report_logic_canonical.oracle import canonical_snapshot
    snap = await canonical_snapshot(company_id, date_from, date_to, site_ids or None)
    v = snap["values"]

    # Oracle salary is company-level total — we also need site-distributed salary
    sal_by_site_map, sal_company_level = await _salary_by_site(company_id, date_from, date_to)
    if site_ids:
        sal_for_sites = sum(sal_by_site_map.get(sid, 0) for sid in site_ids)
    else:
        sal_for_sites = sum(sal_by_site_map.values())
    total_salary = sal_for_sites + sal_company_level

    # Interest is company-level: 0 when filtering by site
    interest_accrued = 0.0 if site_ids else v["interest"]

    # Fetch bills_by_type and dk_by_category (oracle doesn't break these down)
    bq_all = {"company_id": company_id}
    if site_ids:
        bq_all["site_id"] = {"$in": site_ids}
    _dq(bq_all, "bill_date", date_from, date_to)
    all_bills = await db.bills.find(
        bq_all, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}
    ).to_list(10000)
    bills_by_type = defaultdict(float)
    for b in all_bills:
        bills_by_type[b.get("bill_type", "other")] += b.get("grand_total", b.get("total_amount", 0))

    eq = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
    if site_ids:
        eq["site_id"] = {"$in": site_ids}
    _dq(eq, "expense_date", date_from, date_to)
    exps = await db.expenses.find(eq, {"_id": 0, "amount": 1, "category": 1}).to_list(10000)
    dk_by_cat = defaultdict(float)
    for e in exps:
        dk_by_cat[e.get("category", "Other")] += e.get("amount", 0)

    # Supplier payments cashflow
    payable_types = await get_payable_party_types(company_id)
    spq = {"company_id": company_id, "party_type": {"$in": payable_types}}
    if site_ids:
        spq["site_id"] = {"$in": site_ids}
    _dq(spq, "payment_date", date_from, date_to)
    sup_pmts = await db.payments.find(spq, {"_id": 0, "amount": 1}).to_list(10000)
    supplier_payments_cashflow = sum(p.get("amount", 0) for p in sup_pmts)

    # Gross revenue (oracle gives net_receipts separately)
    rq = {"company_id": company_id}
    if site_ids:
        rq["site_id"] = {"$in": site_ids}
    _dq(rq, "receipt_date", date_from, date_to)
    receipts = await db.govt_receipts.find(rq, {"_id": 0, "gross_amount": 1}).to_list(10000)
    gross_revenue = sum(r.get("gross_amount", 0) for r in receipts)

    # Use oracle values for core financial metrics
    net_revenue = v["net_receipts"]
    other_income_total = v["other_income"]
    total_revenue = v["total_revenue"]
    supplier_bill_expense = v["bills_external"]
    non_supplier_payments = v["payments_nonsup"]
    daily_kharch_total = v["daily_kharch"]
    roznamcha_total = v["roznamcha"]
    p2_commission = v["p2_commission"]
    bg_charges = v["bg_charges"]

    other_expense = daily_kharch_total + total_salary + roznamcha_total + p2_commission + interest_accrued + bg_charges
    overhead = daily_kharch_total + total_salary + roznamcha_total + p2_commission + bg_charges
    total_expense = supplier_bill_expense + non_supplier_payments + other_expense

    gross_profit = net_revenue - supplier_bill_expense - non_supplier_payments - overhead
    net_profit = total_revenue - total_expense

    return {
        "revenue": {
            "basis": "net",
            "gross_receipts": gross_revenue,
            "net_receipts": net_revenue,
            "other_income": other_income_total,
            "total": total_revenue,
        },
        "expenses": {
            "supplier_bills": supplier_bill_expense,
            "non_supplier_payments": non_supplier_payments,
            "daily_kharch": daily_kharch_total,
            "salary": total_salary,
            "roznamcha": roznamcha_total,
            "p2_commission": p2_commission,
            "interest_accrued": interest_accrued,
            "bg_charges": bg_charges,
            "other_expense": other_expense,
            "total": total_expense,
        },
        "cost_breakdown": {
            "direct_cost": supplier_bill_expense,
            "overhead": overhead,
            "interest": interest_accrued,
            "other_expense": other_expense,
        },
        "cashflow_only": {
            "supplier_payments": supplier_payments_cashflow,
        },
        "profit": {
            "gross_profit": gross_profit,
            "gross_margin_pct": round(gross_profit * 100 / net_revenue, 1) if net_revenue else 0,
            "net_profit": net_profit,
            "net_margin_pct": round(net_profit * 100 / total_revenue, 1) if total_revenue else 0,
        },
        "bills_by_type": dict(bills_by_type),
        "dk_by_category": dict(dk_by_cat),
        "_source": "oracle",
    }


async def _calculate_profit_legacy(
    company_id, site_ids, date_from, date_to, checked, include_internal_transfers
):
    """Original direct-query profit calculation (pre-oracle)."""
    sites = site_ids or []

    rq = {"company_id": company_id}
    if sites:
        rq["site_id"] = {"$in": sites}
    _dq(rq, "receipt_date", date_from, date_to)
    if checked not in ("all", ""):
        rq["checked_status"] = checked

    receipts = await db.govt_receipts.find(
        rq, {"_id": 0, "gross_amount": 1, "net_amount": 1}
    ).to_list(10000)
    gross_revenue = sum(r.get("gross_amount", 0) for r in receipts)
    net_revenue = sum(r.get("net_amount", 0) for r in receipts)

    oiq = {"company_id": company_id}
    if sites:
        oiq["site_id"] = {"$in": sites}
    _dq(oiq, "income_date", date_from, date_to)
    oi_docs = await db.other_income.find(oiq, {"_id": 0, "total_amount": 1}).to_list(10000)
    other_income_total = sum(d.get("total_amount", 0) for d in oi_docs)

    total_revenue = net_revenue + other_income_total

    bq = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if sites:
        bq["site_id"] = {"$in": sites}
    _dq(bq, "bill_date", date_from, date_to)
    if checked not in ("all", ""):
        bq["checked_status"] = checked
    bills = await db.bills.find(
        bq, {"_id": 0, "grand_total": 1, "total_amount": 1, "bill_type": 1}
    ).to_list(10000)
    supplier_bill_expense = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)

    bills_by_type = defaultdict(float)
    bq_all = {"company_id": company_id}
    if sites:
        bq_all["site_id"] = {"$in": sites}
    _dq(bq_all, "bill_date", date_from, date_to)
    all_bills = await db.bills.find(
        bq_all, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}
    ).to_list(10000)
    for b in all_bills:
        bills_by_type[b.get("bill_type", "other")] += b.get("grand_total", b.get("total_amount", 0))

    payable_types = await get_payable_party_types(company_id)
    pq = {"company_id": company_id, "party_type": {"$nin": payable_types}}
    if sites:
        pq["site_id"] = {"$in": sites}
    _dq(pq, "payment_date", date_from, date_to)
    if checked not in ("all", ""):
        pq["checked_status"] = checked
    ns_pmts = await db.payments.find(pq, {"_id": 0, "amount": 1, "party_type": 1}).to_list(10000)
    non_supplier_payments = sum(p.get("amount", 0) for p in ns_pmts)

    spq = {"company_id": company_id, "party_type": {"$in": payable_types}}
    if sites:
        spq["site_id"] = {"$in": sites}
    _dq(spq, "payment_date", date_from, date_to)
    sup_pmts = await db.payments.find(spq, {"_id": 0, "amount": 1}).to_list(10000)
    supplier_payments_cashflow = sum(p.get("amount", 0) for p in sup_pmts)

    eq = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
    if sites:
        eq["site_id"] = {"$in": sites}
    _dq(eq, "expense_date", date_from, date_to)
    exps = await db.expenses.find(eq, {"_id": 0, "amount": 1, "category": 1}).to_list(10000)
    daily_kharch_total = sum(e.get("amount", 0) for e in exps)
    dk_by_cat = defaultdict(float)
    for e in exps:
        dk_by_cat[e.get("category", "Other")] += e.get("amount", 0)

    sal_by_site_map, sal_company_level = await _salary_by_site(company_id, date_from, date_to)
    if sites:
        sal_for_sites = sum(sal_by_site_map.get(sid, 0) for sid in sites)
    else:
        sal_for_sites = sum(sal_by_site_map.values())
    total_salary = sal_for_sites + sal_company_level

    rzq = {"company_id": company_id}
    if sites:
        rzq["site_id"] = {"$in": sites}
    roz_all_docs = await db.roznamcha_expenses.find(
        rzq, {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}
    ).to_list(10000)
    if date_from or date_to:
        def in_range(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        roz_all_docs = [r for r in roz_all_docs if in_range(r)]
    roznamcha_total = sum(r.get("amount", 0) for r in roz_all_docs)

    p2q = {"company_id": company_id}
    if sites:
        p2q["site_id"] = {"$in": sites}
    _dq(p2q, "deal_date", date_from, date_to)
    p2_docs = await db.p2_deals.find(p2q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    p2_commission = sum(d.get("commission_amount", 0) for d in p2_docs)

    if sites:
        interest_accrued = 0.0
    else:
        interest_accrued = await _loan_interest(company_id, date_from, date_to)

    bgq = {"company_id": company_id}
    if sites:
        bgq["site_id"] = {"$in": sites}
    _dq(bgq, "expense_date", date_from, date_to)
    bg_docs = await db.bg_expenses.find(bgq, {"_id": 0, "amount": 1}).to_list(10000)
    bg_charges = sum(b.get("amount", 0) for b in bg_docs)

    other_expense = daily_kharch_total + total_salary + roznamcha_total + p2_commission + interest_accrued + bg_charges
    overhead = daily_kharch_total + total_salary + roznamcha_total + p2_commission + bg_charges
    total_expense = supplier_bill_expense + non_supplier_payments + other_expense

    gross_profit = net_revenue - supplier_bill_expense - non_supplier_payments - overhead
    net_profit = total_revenue - total_expense

    return {
        "revenue": {
            "basis": "net",
            "gross_receipts": gross_revenue,
            "net_receipts": net_revenue,
            "other_income": other_income_total,
            "total": total_revenue,
        },
        "expenses": {
            "supplier_bills": supplier_bill_expense,
            "non_supplier_payments": non_supplier_payments,
            "daily_kharch": daily_kharch_total,
            "salary": total_salary,
            "roznamcha": roznamcha_total,
            "p2_commission": p2_commission,
            "interest_accrued": interest_accrued,
            "bg_charges": bg_charges,
            "other_expense": other_expense,
            "total": total_expense,
        },
        "cost_breakdown": {
            "direct_cost": supplier_bill_expense,
            "overhead": overhead,
            "interest": interest_accrued,
            "other_expense": other_expense,
        },
        "cashflow_only": {
            "supplier_payments": supplier_payments_cashflow,
        },
        "profit": {
            "gross_profit": gross_profit,
            "gross_margin_pct": round(gross_profit * 100 / net_revenue, 1) if net_revenue else 0,
            "net_profit": net_profit,
            "net_margin_pct": round(net_profit * 100 / total_revenue, 1) if total_revenue else 0,
        },
        "bills_by_type": dict(bills_by_type),
        "dk_by_category": dict(dk_by_cat),
        "_source": "legacy",
    }


def _compare_results(legacy, oracle, company_id):
    """Log differences between legacy and oracle results for shadow mode."""
    diffs = []
    for section in ("revenue", "expenses", "profit"):
        if section not in legacy or section not in oracle:
            continue
        for key in legacy[section]:
            old_val = legacy[section].get(key, 0)
            new_val = oracle[section].get(key, 0)
            if isinstance(old_val, (int, float)) and isinstance(new_val, (int, float)):
                diff = abs(old_val - new_val)
                if diff > 0.01:
                    diffs.append(f"{section}.{key}: legacy={old_val} oracle={new_val} diff={diff}")
    if diffs:
        _logger.warning(f"[S3-SHADOW] company={company_id} diffs={len(diffs)}: {'; '.join(diffs[:10])}")
    else:
        _logger.info(f"[S3-SHADOW] company={company_id} PARITY OK")


async def calculate_profit(
    company_id,
    site_ids=None,
    project_ids=None,
    date_from=None,
    date_to=None,
    checked="all",
    include_internal_transfers=False,
):
    """Canonical profit calculation used by ALL reports.

    When S3_PROFIT_ENGINE_ORACLE_V1 is ENABLED and checked='all',
    delegates to oracle.py canonical_snapshot for core financial values.
    When SHADOW: runs both, logs diffs, returns legacy.
    When DISABLED or checked != 'all': uses legacy direct queries.
    """
    sites = site_ids or []
    use_oracle = checked in ("all", "") and not include_internal_transfers
    state = flag_state("S3_PROFIT_ENGINE_ORACLE_V1")

    if use_oracle and state == "ENABLED":
        return await _calculate_profit_via_oracle(company_id, sites, date_from, date_to)

    if use_oracle and state == "SHADOW":
        legacy_result = await _calculate_profit_legacy(
            company_id, sites, date_from, date_to, checked, include_internal_transfers
        )
        try:
            oracle_result = await _calculate_profit_via_oracle(company_id, sites, date_from, date_to)
            _compare_results(legacy_result, oracle_result, company_id)
        except Exception as e:
            _logger.error(f"[S3-SHADOW] oracle failed company={company_id}: {e}")
        return legacy_result

    return await _calculate_profit_legacy(
        company_id, sites, date_from, date_to, checked, include_internal_transfers
    )


async def calculate_profit_by_site(company_id, date_from=None, date_to=None, checked="all"):
    """Per-site profit using canonical logic."""
    sites = await db.sites.find(
        {"company_id": company_id, "status": "active"}, {"_id": 0}
    ).to_list(500)
    results = []
    for site in sites:
        p = await calculate_profit(
            company_id, site_ids=[site["id"]],
            date_from=date_from, date_to=date_to, checked=checked
        )
        results.append({
            "site_id":               site["id"],
            "site_name":             site["name"],
            "is_office":             site.get("is_office", False),
            "revenue":               p["revenue"]["net_receipts"],
            "gross_receipts":        p["revenue"]["gross_receipts"],
            "other_income":          p["revenue"]["other_income"],
            "total_revenue":         p["revenue"]["total"],
            "supplier_bills":        p["expenses"]["supplier_bills"],
            "non_supplier_payments": p["expenses"]["non_supplier_payments"],
            "daily_kharch":          p["expenses"]["daily_kharch"],
            "salary":                p["expenses"]["salary"],
            "roznamcha":             p["expenses"]["roznamcha"],
            "p2_commission":         p["expenses"]["p2_commission"],
            "interest_accrued":      p["expenses"]["interest_accrued"],
            "other_expense":         p["expenses"]["other_expense"],
            "total_expense":         p["expenses"]["total"],
            "direct_cost":           p["cost_breakdown"]["direct_cost"],
            "overhead":              p["cost_breakdown"]["overhead"],
            "interest":              p["cost_breakdown"]["interest"],
            "gross_profit":          p["profit"]["gross_profit"],
            "gross_margin_pct":      p["profit"]["gross_margin_pct"],
            "net_profit":            p["profit"]["net_profit"],
            "net_margin_pct":        p["profit"]["net_margin_pct"],
        })
    return sorted(results, key=lambda x: x["net_profit"], reverse=True)


# Backward compat stubs
async def get_profit_settings(company_id):
    return {"company_id": company_id, "revenue_basis": "net"}


async def get_payment_type_config(company_id):
    return {}
