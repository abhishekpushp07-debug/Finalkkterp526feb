"""Whole salary records may expose several sites; require access to every site."""
from fastapi import HTTPException
from transaction_queries import site_scope


def salary_scope(user, requested=None):
    scope = site_scope(user, requested)
    selected = scope.get("site_id")
    allowed = user.get("assigned_site_ids") if not (user.get("is_owner") or user.get("is_admin")) else None
    clauses = []
    if allowed:
        # A whole slip exposes all allocations, not just the requested site's share.
        clauses.append({"site_costs.0.site_id": {"$exists": True}})
        clauses.append({"site_costs": {"$not": {"$elemMatch": {"site_id": {"$nin": allowed}}}}})
    if selected:
        clauses.append({"site_costs.site_id": selected})
    return {"$and": clauses} if clauses else {}


def assert_salary_record(user, slip):
    allowed = user.get("assigned_site_ids") if not (user.get("is_owner") or user.get("is_admin")) else None
    if allowed:
        sites = {row.get("site_id") for row in slip.get("site_costs", [])}
        if not sites or None in sites or not sites.issubset(allowed):
            raise HTTPException(403, "Salary record includes sites outside your access")