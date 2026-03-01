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
"""
from typing import Optional
from collections import defaultdict
from deps import db, get_payable_party_types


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
    loan_ids = [l["id"] for l in await db.loans_v2.find(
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


async def calculate_profit(
    company_id,
    site_ids=None,
    project_ids=None,
    date_from=None,
    date_to=None,
    checked="all",
    include_internal_transfers=False,
):
    """Canonical profit calculation used by ALL reports."""
    sites = site_ids or []

    # ── REVENUE ──────────────────────────────────────────────────────────────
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
    net_revenue   = sum(r.get("net_amount",   0) for r in receipts)

    oiq = {"company_id": company_id}
    if sites:
        oiq["site_id"] = {"$in": sites}
    _dq(oiq, "income_date", date_from, date_to)
    oi_docs = await db.other_income.find(oiq, {"_id": 0, "total_amount": 1}).to_list(10000)
    other_income_total = sum(d.get("total_amount", 0) for d in oi_docs)

    total_revenue = net_revenue + other_income_total

    # ── BILLS (excl. site_transfer_bill for P&L) ─────────────────────────────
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
    # ALL bill types for analysis
    bq_all = {"company_id": company_id}
    if sites:
        bq_all["site_id"] = {"$in": sites}
    _dq(bq_all, "bill_date", date_from, date_to)
    all_bills = await db.bills.find(
        bq_all, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}
    ).to_list(10000)
    for b in all_bills:
        bills_by_type[b.get("bill_type", "other")] += b.get("grand_total", b.get("total_amount", 0))

    # ── NON-SUPPLIER PAYMENTS ─────────────────────────────────────────────────
    # FIX D013: Dynamic party types instead of hardcoded "supplier"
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

    # ── DAILY KHARCH (non-salary) ─────────────────────────────────────────────
    eq = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
    if sites:
        eq["site_id"] = {"$in": sites}
    _dq(eq, "expense_date", date_from, date_to)
    exps = await db.expenses.find(eq, {"_id": 0, "amount": 1, "category": 1}).to_list(10000)
    daily_kharch_total = sum(e.get("amount", 0) for e in exps)
    dk_by_cat = defaultdict(float)
    for e in exps:
        dk_by_cat[e.get("category", "Other")] += e.get("amount", 0)

    # ── SALARY (Salary Module) ────────────────────────────────────────────────
    sal_by_site_map, sal_company_level = await _salary_by_site(company_id, date_from, date_to)
    if sites:
        sal_for_sites = sum(sal_by_site_map.get(sid, 0) for sid in sites)
    else:
        sal_for_sites = sum(sal_by_site_map.values())
    total_salary = sal_for_sites + sal_company_level

    # ── ROZNAMCHA ─────────────────────────────────────────────────────────────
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

    # ── P2 COMMISSION ─────────────────────────────────────────────────────────
    p2q = {"company_id": company_id}
    if sites:
        p2q["site_id"] = {"$in": sites}
    _dq(p2q, "deal_date", date_from, date_to)
    p2_docs = await db.p2_deals.find(p2q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    p2_commission = sum(d.get("commission_amount", 0) for d in p2_docs)

    # ── LOAN INTEREST (accrual, loan_schedule_v2) ─────────────────────────────
    # Interest is a COMPANY-LEVEL cost (not site-attributed).
    # When calculating per-site P&L (site_ids provided), interest = 0.
    # Interest is included only at company level (site_ids=None).
    if sites:
        interest_accrued = 0.0   # not distributed to individual sites
    else:
        interest_accrued = await _loan_interest(company_id, date_from, date_to)

    # ── BG CHARGES (site-tagged — from FD/BG module) ────────────────────────
    # BG charges are site-tagged, date-filtered by expense_date
    bgq = {"company_id": company_id}
    if sites:
        bgq["site_id"] = {"$in": sites}
    _dq(bgq, "expense_date", date_from, date_to)
    bg_docs = await db.bg_expenses.find(bgq, {"_id": 0, "amount": 1}).to_list(10000)
    bg_charges = sum(b.get("amount", 0) for b in bg_docs)

    # ── TOTALS ────────────────────────────────────────────────────────────────
    other_expense  = daily_kharch_total + total_salary + roznamcha_total + p2_commission + interest_accrued + bg_charges
    overhead       = daily_kharch_total + total_salary + roznamcha_total + p2_commission + bg_charges
    total_expense  = supplier_bill_expense + non_supplier_payments + other_expense

    gross_profit   = net_revenue - supplier_bill_expense - non_supplier_payments - overhead
    net_profit     = total_revenue - total_expense

    return {
        "revenue": {
            "basis":          "net",
            "gross_receipts": gross_revenue,
            "net_receipts":   net_revenue,
            "other_income":   other_income_total,
            "total":          total_revenue,
        },
        "expenses": {
            "supplier_bills":        supplier_bill_expense,
            "non_supplier_payments": non_supplier_payments,
            "daily_kharch":          daily_kharch_total,
            "salary":                total_salary,
            "roznamcha":             roznamcha_total,
            "p2_commission":         p2_commission,
            "interest_accrued":      interest_accrued,
            "bg_charges":            bg_charges,
            "other_expense":         other_expense,
            "total":                 total_expense,
        },
        "cost_breakdown": {
            "direct_cost":  supplier_bill_expense,
            "overhead":     overhead,
            "interest":     interest_accrued,
            "other_expense": other_expense,
        },
        "cashflow_only": {
            "supplier_payments": supplier_payments_cashflow,
        },
        "profit": {
            "gross_profit":     gross_profit,
            "gross_margin_pct": round(gross_profit * 100 / net_revenue, 1) if net_revenue else 0,
            "net_profit":       net_profit,
            "net_margin_pct":   round(net_profit * 100 / total_revenue, 1) if total_revenue else 0,
        },
        "bills_by_type":  dict(bills_by_type),
        "dk_by_category": dict(dk_by_cat),
    }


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
