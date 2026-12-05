"""Read-only historical commission reconciliation; no deal creation or migration."""
from deps import db
from supplier_settlement import money
from rejected_rule import COUNTS


def _commission_stages(company_id, date_from, date_to, site_ids):
    """The commission filters, shared by the single total and the per-site totals (everything up to the final sum)."""
    match = {"company_id": company_id, **COUNTS}   # a final Rejected deal / commission posting counts nowhere
    if site_ids:
        # This module's original contract assigns commissions to OFFICE, not an execution site.
        match["office_site_id"] = {"$in": site_ids}
    period = {}
    if date_from:
        period["$gte"] = date_from
    if date_to:
        period["$lte"] = date_to
    pipeline = [
        {"$match": match},
        {"$lookup": {"from": "p2_expenses", "let": {"deal": "$id"}, "pipeline": [
            {"$match": {"company_id": company_id, **COUNTS, "$expr": {"$eq": ["$p2_deal_id", "$$deal"]}}},
            {"$facet": {
                "exists": [{"$limit": 1}, {"$project": {"_id": 0, "id": 1}}],
                "period": [*([{ "$match": {"expense_date": period}}] if period else []),
                    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}, {"$project": {"_id": 0, "total": 1}}]
            }}], "as": "postings"}},
        {"$set": {"postings": {"$arrayElemAt": ["$postings", 0]}}},
        {"$set": {"linked": {"$gt": [{"$size": "$postings.exists"}, 0]}}},
    ]
    in_period = [{"$ne": ["$status", "CANCELLED"]}]
    if date_from:
        in_period += [{"$gte": ["$deal_date", date_from]}]
    if date_to:
        in_period += [{"$lte": ["$deal_date", date_to]}]
    sums = {
        "linked_cost": {"$sum": {"$ifNull": [{"$arrayElemAt": ["$postings.period.total", 0]}, 0]}},
        "legacy_cost": {"$sum": {"$cond": [{"$and": [{"$not": ["$linked"]}, *in_period]}, "$commission_amount", 0]}},
        "unlinked_legacy_count": {"$sum": {"$cond": [{"$and": [{"$not": ["$linked"]}, *in_period]}, 1, 0]}}}
    return pipeline, sums


async def commission_cost(company_id, date_from=None, date_to=None, site_ids=None):
    pipeline, sums = _commission_stages(company_id, date_from, date_to, site_ids)
    pipeline += [{"$group": {"_id": None, **sums}}, {"$project": {"_id": 0}}]
    rows = await db.p2_deals.aggregate(pipeline, maxTimeMS=10000).to_list(1)
    result = rows[0] if rows else {"linked_cost": 0, "legacy_cost": 0, "unlinked_legacy_count": 0}
    return money(result["linked_cost"] + result["legacy_cost"]), {
        **result, "basis": "office_commission_postings_including_contras_plus_explicit_unlinked_legacy_fallback",
        "cash_effect": "No commission cash posting; commission is withheld from gross receivable."}


async def commission_cost_by_site(company_id, site_ids, date_from=None, date_to=None):
    """commission_cost of every office site, read together (one read in all, not one per site)."""
    pipeline, sums = _commission_stages(company_id, date_from, date_to, list(site_ids))
    rows = await db.p2_deals.aggregate(pipeline + [{"$group": {"_id": "$office_site_id", **sums}}], maxTimeMS=10000).to_list(None)
    found = {r["_id"]: money(r["linked_cost"] + r["legacy_cost"]) for r in rows}
    return {s: found.get(s, 0.0) for s in site_ids}
