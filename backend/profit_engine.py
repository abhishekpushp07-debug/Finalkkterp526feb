"""
Profit Calculation Engine — Oracle-Only
Reference: /app/backend/report_logic_canonical/oracle.py

Delegates ALL financial computations to oracle.py canonical_snapshot.
Source contracts already provide salary allocation and dated cost by site.

S3_PROFIT_ENGINE_ORACLE_V1 = ENABLED (legacy path removed).
"""
from collections import defaultdict
from deps import db, get_payable_party_types
from rejected_rule import counting
from site_status import counted_sites
from report_logic_canonical.oracle import canonical_snapshot


async def calculate_profit(
    company_id,
    site_ids=None,
    project_ids=None,
    date_from=None,
    date_to=None,
    checked="all",
    include_internal_transfers=False,
):
    """Canonical source costs, including the original slip's site allocations."""
    sites = site_ids or []
    snap = await canonical_snapshot(company_id, date_from, date_to, sites or None)
    v = snap["values"]

    # V2 salary is gross accrual at immutable slip allocations, not today's staff
    # allocation or payout. Legacy cost stays explicitly cash-based in the oracle.
    total_salary = v["salary"]
    interest_accrued = v["interest"]

    # Bills by type breakdown (oracle doesn't break these down in snapshot)
    bq_all = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if sites: bq_all["site_id"] = {"$in": sites}
    if date_from or date_to:
        bq_all["bill_date"] = {}
        if date_from: bq_all["bill_date"]["$gte"] = date_from
        if date_to:   bq_all["bill_date"]["$lte"] = date_to
    all_bills = await db.bills.find(
        counting(bq_all), {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}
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
    exps = await db.expenses.find(counting(eq), {"_id": 0, "amount": 1, "category": 1}).to_list(None)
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
    sup_pmts = await db.payments.find(counting(spq), {"_id": 0, "amount": 1}).to_list(None)
    supplier_payments_cashflow = sum(p.get("amount", 0) for p in sup_pmts)

    # Gross revenue (oracle gives net_receipts; we also need gross for display)
    rq = {"company_id": company_id}
    if sites: rq["site_id"] = {"$in": sites}
    if date_from or date_to:
        rq["receipt_date"] = {}
        if date_from: rq["receipt_date"]["$gte"] = date_from
        if date_to:   rq["receipt_date"]["$lte"] = date_to
    receipts = await db.govt_receipts.find(counting(rq), {"_id": 0, "gross_amount": 1}).to_list(None)
    gross_revenue = sum(r.get("gross_amount", 0) for r in receipts)

    # Use oracle values for core financial metrics
    net_revenue = v["net_receipts"]
    other_income_total = v["other_income"]
    total_revenue = v["total_revenue"]
    supplier_bill_expense = v["bills_external"]
    non_supplier_payments = v["non_supplier_cash_cost"]
    daily_kharch_total = v["daily_kharch"]
    roznamcha_total = v["roznamcha"]
    p2_commission = v["p2_commission"]
    bg_charges = v["bg_charges"]

    overhead = v["overhead"]
    other_expense = round(overhead + interest_accrued, 2)
    total_expense = round(supplier_bill_expense + non_supplier_payments + other_expense, 2)

    gross_profit = v["gross_profit"]
    net_profit = v["net_profit"]
    govt_expense, pc, salary_basis = v["govt_expense"], v["pc"], snap["definitions"]["salary"]
    from old_pl_kharcha import card_kharcha, old_pl_rule, with_card_kharcha
    if old_pl_rule(company_id):   # Kharcha Pocket 6: the card's kharcha (same period, same sites); revenue and FD loss unchanged
        _, card = await card_kharcha(company_id, date_from, date_to, sites or None)
        k = with_card_kharcha({"revenue": net_revenue, "recognized_revenue": v["effective_revenue"], "total_revenue": total_revenue,
                               "fd_principal_loss": v["fd_principal_loss"]}, card)
        (supplier_bill_expense, non_supplier_payments, daily_kharch_total, total_salary, roznamcha_total, p2_commission, bg_charges,
         govt_expense, pc, interest_accrued) = (k[n] for n in ("supplier_bills", "non_supplier_payments", "daily_kharch", "salary", "roznamcha",
                                                                "p2_commission", "bg_charges", "govt_expense", "pc", "interest"))
        overhead, other_expense, total_expense = k["overhead"], k["other_expense"], k["total_expense"]
        gross_profit, net_profit = k["gross_profit"], k["net_profit"]
        salary_basis = {"basis": "salary paid + Salary TDS jama (Current Status card)"}

    return {
        "revenue": {
            "basis": "net",
            "gross_receipts": gross_revenue,
            "net_receipts": net_revenue,
            "recognized_revenue": v["effective_revenue"],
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
            "govt_expense": govt_expense,
            "fd_principal_loss": v["fd_principal_loss"],
            "pc": pc,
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
        "salary_basis": salary_basis,
    }


async def calculate_profit_by_site(company_id, date_from=None, date_to=None, checked="all", site_ids=None):
    """Per-site profit using canonical logic."""
    sites = await db.sites.find(
        counted_sites({"company_id": company_id, **({"id": {"$in": site_ids}} if site_ids else {})}), {"_id": 0}
    ).to_list(500)
    from feature_flags import flag_enabled
    if flag_enabled("SITE_PROFIT_ONE_PASS_V1", company_id=company_id):
        # Every source is read once for all the sites (was the whole oracle once per site); same figures.
        from profit_site_batch import site_profit_values
        values = await site_profit_values(company_id, [site["id"] for site in sites], date_from, date_to)
        results = [{"site_id": site["id"], "site_name": site["name"], "is_office": site.get("is_office", False),
                    "project_id": site.get("project_id"), **values[site["id"]]} for site in sites]
        return sorted(results, key=lambda x: x["net_profit"], reverse=True)
    return await profit_by_site_per_site(company_id, sites, date_from, date_to, checked)


async def profit_by_site_per_site(company_id, sites, date_from=None, date_to=None, checked="all"):
    """The oracle run once per site: the rollback path of SITE_PROFIT_ONE_PASS_V1 and the reference of its parity test."""
    # Step 14 audit: sites are independent, so they are worked out side by side (same formula, same order).
    import asyncio
    gate = asyncio.Semaphore(6)

    async def one(site):
        async with gate:
            return await calculate_profit(company_id, site_ids=[site["id"]],
                                          date_from=date_from, date_to=date_to, checked=checked)

    profits = await asyncio.gather(*(one(site) for site in sites))
    results = []
    for site, p in zip(sites, profits):
        results.append({
            "site_id":               site["id"],
            "site_name":             site["name"],
            "is_office":             site.get("is_office", False),
            "project_id":            site.get("project_id"),
            "revenue":               p["revenue"]["net_receipts"],
            "gross_receipts":        p["revenue"]["gross_receipts"],
            "recognized_revenue":    p["revenue"]["recognized_revenue"],
            "other_income":          p["revenue"]["other_income"],
            "total_revenue":         p["revenue"]["total"],
            "supplier_bills":        p["expenses"]["supplier_bills"],
            "non_supplier_payments": p["expenses"]["non_supplier_payments"],
            "daily_kharch":          p["expenses"]["daily_kharch"],
            "salary":                p["expenses"]["salary"],
            "roznamcha":             p["expenses"]["roznamcha"],
            "p2_commission":         p["expenses"]["p2_commission"],
            "interest_accrued":      p["expenses"]["interest_accrued"],
            "bg_charges":            p["expenses"]["bg_charges"],
            "govt_expense":          p["expenses"]["govt_expense"],
            "fd_principal_loss":     p["expenses"]["fd_principal_loss"],
            "pc":                    p["expenses"]["pc"],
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
