"""Whole salary records may expose several sites; require access to every site."""
from fastapi import HTTPException
from transaction_queries import site_scope


def salary_scope(user, requested=None, field="site_costs"):
    scope = site_scope(user, requested)
    selected = scope.get("site_id")
    allowed = user.get("assigned_site_ids") if not (user.get("is_owner") or user.get("is_admin")) else None
    clauses = []
    if allowed:
        # A whole slip exposes all allocations, not just the requested site's share.
        clauses.append({f"{field}.0.site_id": {"$exists": True}})
        clauses.append({field: {"$not": {"$elemMatch": {"site_id": {"$nin": allowed}}}}})
    if selected:
        clauses.append({f"{field}.site_id": selected})
    return {"$and": clauses} if clauses else {}


def restricted_salary_sites(user):
    return user.get("assigned_site_ids") if user and not (user.get("is_owner") or user.get("is_admin")) else None


def salary_share_scope(user, field="site_costs"):
    """Site aggregates may count a mixed-site slip, but only its permitted sites' shares."""
    allowed = restricted_salary_sites(user)
    return {f"{field}.site_id": {"$in": allowed}} if allowed else {}


def assert_salary_record(user, slip, field="site_costs"):
    allowed = user.get("assigned_site_ids") if not (user.get("is_owner") or user.get("is_admin")) else None
    if allowed:
        sites = {row.get("site_id") for row in slip.get(field, [])}
        if not sites or None in sites or not sites.issubset(allowed):
            raise HTTPException(403, "Salary record includes sites outside your access")


async def validate_staff_allocations(user, allocations):
    """Validate authority before any staff/master dual-write or payroll batch."""
    from deps import db
    from payment_sources import allocate_salary_cost
    assert_salary_record(user, {"site_costs": allocations})
    if not allocations:
        return  # Company-wide staff may be unallocated; payroll still rejects it.
    if len({row.get("site_id") for row in allocations}) != len(allocations):
        raise HTTPException(400, "Duplicate salary allocation site")
    allocate_salary_cost(0, allocations)
    ids = [row.get("site_id") for row in allocations]
    if not all(isinstance(s, str) and s for s in ids):
        raise HTTPException(400, "Every allocation needs a site")
    count = await db.sites.count_documents({"company_id": user["company_id"], "id": {"$in": ids}})
    if count != len(ids):
        raise HTTPException(400, "Allocation site not found in this company")


def salary_payment_pipeline(user, query, requested=None, share=False):
    """Visibility follows the real parent slip, not a copied primary site."""
    scope = salary_share_scope(user) if share else salary_scope(user, requested)
    if not scope:
        return [{"$match": {**query, "company_id": user["company_id"]}}]
    return [
        {"$match": {**query, "company_id": user["company_id"]}},
        {"$lookup": {"from": "salary_slips", "let": {"source": "$slip_id"}, "pipeline": [
            {"$match": {"company_id": user["company_id"], **scope,
                        "$expr": {"$eq": ["$id", "$$source"]}}}, {"$project": {"_id": 0, "id": 1}}
        ], "as": "_authorized_source"}},
        {"$lookup": {"from": "opening_balances", "let": {"source": "$slip_id"}, "pipeline": [
            {"$match": {"company_id": user["company_id"], "kind": "salary_arrears", "status": "posted",
                **site_scope(user, requested), "$expr": {"$eq": ["$id", "$$source"]}}},
            {"$project": {"_id": 0, "id": 1}}], "as": "_opening_source"}},
        {"$match": {"$or": [{"_authorized_source.0.id": {"$exists": True}}, {"_opening_source.0.id": {"$exists": True}}]}},
        {"$unset": ["_authorized_source", "_opening_source"]},
    ]


async def bounded_salary_rows(cursor, maximum=5000):
    rows = await cursor.limit(maximum + 1).to_list(maximum + 1)
    if len(rows) > maximum:
        raise HTTPException(409, "Narrow payroll filters; maximum 5000 complete records per report")
    return rows