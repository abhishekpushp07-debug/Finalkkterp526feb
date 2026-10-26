"""
Profit Calculation Engine — Oracle-Only
Reference: /app/backend/report_logic_canonical/oracle.py

Delegates ALL financial computations to oracle.py canonical_snapshot.
Site-level salary distribution is the only extra logic here (oracle gives company-level totals).

S3_PROFIT_ENGINE_ORACLE_V1 = ENABLED (legacy path removed).
"""
from collections import defaultdict
from deps import db, get_payable_party_types
from report_logic_canonical.oracle import canonical_snapshot


async def _salary_by_site(company_id, date_from=None, date_to=None):
    """Returns (salary_by_site dict, company_level_salary).
    Source: salary_payments distributed by salary_staff.site_allocations.
    Oracle gives company-level total; this distributes to sites."""
    q = {"company_id": company_id}
    if date_from or date_to:
        q["payment_date"] = {}
        if date_from: q["payment_date"]["$gte"] = date_from
        if date_to:   q["payment_date"]["$lte"] = date_to
    pmts = await db.salary_payments.find(q, {"_id": 0, "amount": 1, "staff_id": 1}).to_list(None)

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


async def calculate_profit(
    company_id,
    site_ids=None,
    project_ids=None,
    date_from=None,
    date_to=None,
    checked="all",
    include_internal_transfers=False,
):
    """Canonical profit calculation — delegates to oracle.py snapshot.
    Site-level salary distribution is layered on top."""
    sites = site_ids or []
    snap = await canonical_snapshot(company_id, date_from, date_to, sites or None)
    v = snap["values"]

    # Oracle salary is company-level — distribute to sites
    sal_by_site_map, sal_company_level = await _salary_by_site(company_id, date_from, date_to)
    if sites:
        sal_for_sites = sum(sal_by_site_map.get(sid, 0) for sid in sites)
    else:
        sal_for_sites = sum(sal_by_site_map.values())
    total_salary = sal_for_sites + (sal_company_level if not sites else 0)

    # Interest is company-level: 0 when filtering by site
    interest_accrued = 0.0 if sites else v["interest"]

    # Bills by type breakdown (oracle doesn't break these down in snapshot)
    bq_all = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if sites: bq_all["site_id"] = {"$in": sites}
    if date_from or date_to:
        bq_all["bill_date"] = {}
        if date_from: bq_all["bill_date"]["$gte"] = date_from
        if date_to:   bq_all["bill_date"]["$lte"] = date_to
    all_bills = await db.bills.find(
        bq_all, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}
    ).to_list(None)
    bills_by_type = defaultdict(float)
    for b in all_bills:
        bills_by_type[b.get("bill_type", "other")] += b.get("grand_total", b.get("total_amount", 0))

    # DK by category breakdown
    eq = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
    if sites: eq["site_id"] = {"$in": sites}
    if date_from or date_to:
        eq["expense_date"] = {}
        if date_from: eq["expense_date"]["$gte"] = date_from
        if date_to:   eq["expense_date"]["$lte"] = date_to
    exps = await db.expenses.find(eq, {"_id": 0, "amount": 1, "category": 1}).to_list(None)
    dk_by_cat = defaultdict(float)
    for e in exps:
        dk_by_cat[e.get("category", "Other")] += e.get("amount", 0)

    # Supplier payments cashflow (excludes dual-write)
    payable_types = await get_payable_party_types(company_id)
    spq = {"company_id": company_id, "party_type": {"$in": payable_types},
           "source_module": {"$nin": ["salary", "loan"]}}
    if sites: spq["site_id"] = {"$in": sites}
    if date_from or date_to:
        spq["payment_date"] = {}
        if date_from: spq["payment_date"]["$gte"] = date_from
        if date_to:   spq["payment_date"]["$lte"] = date_to
    sup_pmts = await db.payments.find(spq, {"_id": 0, "amount": 1}).to_list(None)
    supplier_payments_cashflow = sum(p.get("amount", 0) for p in sup_pmts)

    # Gross revenue (oracle gives net_receipts; we also need gross for display)
    rq = {"company_id": company_id}
    if sites: rq["site_id"] = {"$in": sites}
    if date_from or date_to:
        rq["receipt_date"] = {}
        if date_from: rq["receipt_date"]["$gte"] = date_from
        if date_to:   rq["receipt_date"]["$lte"] = date_to
    receipts = await db.govt_receipts.find(rq, {"_id": 0, "gross_amount": 1}).to_list(None)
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


async def calculate_profit_by_site(company_id, date_from=None, date_to=None, checked="all", site_ids=None):
    """Per-site profit using canonical logic."""
    sites = await db.sites.find(
        {"company_id": company_id, "status": "active", **({"id": {"$in": site_ids}} if site_ids else {})}, {"_id": 0}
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
