"""Shared staff accrual/cash facts. Legacy sources remain explicitly labelled, not migrated silently."""

from deps import db
from rejected_rule import counting
from supplier_settlement import money
from access_control.salary_scope import salary_scope, salary_share_scope, restricted_salary_sites


def _salary_cost_stages(company_id, date_from, date_to, site_ids, staff_id, visibility):
    """The salary cost filters, shared by the single total and the per-site totals (everything up to the final sum)."""
    match = {"company_id": company_id, "financial_contract_version": 2, **visibility}
    if staff_id:
        match["staff_id"] = staff_id
    if date_from or date_to:
        match["salary_date"] = {}
        if date_from:
            match["salary_date"]["$gte"] = date_from
        if date_to:
            match["salary_date"]["$lte"] = date_to
    stages = [{"$match": counting(match)}]
    amount = "$salary_cost"
    if site_ids:
        stages += [{"$unwind": "$site_costs"}, {"$match": {"site_costs.site_id": {"$in": site_ids}}}]
        amount = "$site_costs.cost"
    # Original V1 payroll has no accrual contract; preserve documented old totals
    # and expose the basis, rather than rewriting all earlier company evidence.
    legacy_match = {"company_id": company_id, "financial_contract_version": {"$ne": 2}}
    if staff_id:
        legacy_match["staff_id"] = staff_id
    if date_from or date_to:
        legacy_match["payment_date"] = {}
        if date_from:
            legacy_match["payment_date"]["$gte"] = date_from
        if date_to:
            legacy_match["payment_date"]["$lte"] = date_to
    legacy_pipeline = [{"$match": counting(legacy_match)},
        {"$lookup": {"from": "salary_slips", "let": {"slip": "$slip_id"}, "pipeline": [
            {"$match": {"company_id": company_id, **visibility, "$expr": {"$eq": ["$id", "$$slip"]}}},
            {"$project": {"_id": 0, "financial_contract_version": 1, "site_costs": 1, "id": 1}}], "as": "slip"}},
        {"$match": {"slip.financial_contract_version": {"$ne": 2}}}]
    if visibility:
        legacy_pipeline += [{"$match": {"slip.0.id": {"$exists": True}}}]
    if site_ids:
        legacy_pipeline += [{"$unwind": "$slip"}, {"$unwind": "$slip.site_costs"},
            {"$match": {"slip.site_costs.site_id": {"$in": site_ids}}}]
        legacy_amount = {"$multiply": ["$amount", {"$divide": ["$slip.site_costs.allocation_pct", 100]}]}
    else:
        legacy_amount = "$amount"
    return stages, amount, legacy_pipeline, legacy_amount


async def salary_cost_total(company_id, date_from=None, date_to=None, site_ids=None, staff_id=None, user=None, share=False):
    # Payroll lists need whole-record visibility; site aggregates (share=True) count
    # only the permitted sites' shares of a mixed-site slip.
    from access_control.report_reader import report_context
    context = report_context.get()
    user = user or ((context or {}).get("user"))
    visibility = (salary_share_scope(user) if share else salary_scope(user)) if user else {}
    allowed = restricted_salary_sites(user) if share else None
    if allowed:
        site_ids = [s for s in (site_ids or allowed) if s in allowed] or ["__no_permitted_site__"]
    stages, amount, legacy_pipeline, legacy_amount = _salary_cost_stages(company_id, date_from, date_to, site_ids, staff_id, visibility)
    stages += [{"$group": {"_id": None, "total": {"$sum": amount}}}, {"$project": {"_id": 0, "total": 1}}]
    accrued = await db.salary_slips.aggregate(stages, maxTimeMS=10000).to_list(1)
    legacy_pipeline += [{"$group": {"_id": None, "total": {"$sum": legacy_amount}}}, {"$project": {"_id": 0, "total": 1}}]
    legacy = await db.salary_payments.aggregate(legacy_pipeline, maxTimeMS=10000).to_list(1)
    new_total, old_total = money(accrued[0]["total"] if accrued else 0), money(legacy[0]["total"] if legacy else 0)
    return money(new_total + old_total), {"accrued_salary_cost": new_total, "legacy_cash_basis_cost": old_total,
        "basis": "v2_gross_accrual_plus_explicit_legacy_cash", "excludes": ["advance_principal", "advance_refunds", "advance_recovery", "v2_salary_cash_mirrors"]}


async def salary_cost_by_site(company_id, site_ids, date_from=None, date_to=None):
    """salary_cost_total(share=True) of every site, read together (two reads in all, not two per site)."""
    import asyncio
    from access_control.report_reader import report_context
    user = (report_context.get() or {}).get("user")
    visibility = salary_share_scope(user) if user else {}
    allowed = restricted_salary_sites(user)
    selected = [s for s in site_ids if s in allowed] if allowed else list(site_ids)
    if not selected:
        return {s: 0.0 for s in site_ids}
    stages, amount, legacy_pipeline, legacy_amount = _salary_cost_stages(company_id, date_from, date_to, selected, None, visibility)
    accrued, legacy = await asyncio.gather(
        db.salary_slips.aggregate(stages + [{"$group": {"_id": "$site_costs.site_id", "total": {"$sum": amount}}}], maxTimeMS=10000).to_list(None),
        db.salary_payments.aggregate(legacy_pipeline + [{"$group": {"_id": "$slip.site_costs.site_id", "total": {"$sum": legacy_amount}}}], maxTimeMS=10000).to_list(None))
    new, old = {r["_id"]: r["total"] for r in accrued}, {r["_id"]: r["total"] for r in legacy}
    return {s: money(money(new.get(s, 0)) + money(old.get(s, 0))) for s in site_ids}


async def staff_party_ledger(user, party, from_date=None, to_date=None, site_ids=None, *, limit=500, page=1, newest=False):
    from staff_ledger import staff_ledger
    return await staff_ledger(user, party, from_date, to_date, site_ids, limit=limit, page=page, newest=newest)
