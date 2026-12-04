"""
Market / Rate Intelligence router
GET /api/market/item-rates  — Latest 3 purchase rates per item, with supplier + site
"""
from fastapi import APIRouter, Depends
from typing import Optional
from deps import db, get_current_user
from rejected_rule import counting

router = APIRouter(prefix="/api/market", tags=["Market Intelligence"])


@router.get("/item-rates")
async def get_item_rates(
    # Filters
    item_search:   Optional[str] = None,   # search by item name
    site_id:       Optional[str] = None,
    supplier_id:   Optional[str] = None,
    from_date:     Optional[str] = None,
    to_date:       Optional[str] = None,
    sort_by:       str = "name",           # name | latest_rate_desc | latest_rate_asc
    page:          int = 1,
    limit:         int = 40,
    user: dict = Depends(get_current_user),
):
    """
    Returns latest 3 bill rates per item (from bills with non-zero rate).
    Single MongoDB aggregation — no N+1.
    """
    company_id = user["company_id"]
    skip = (page - 1) * limit

    # Build bill-level match
    bill_match: dict = {"company_id": company_id}
    # Step 13 audit: a site user sees rates only from his own sites' bills.
    from transaction_queries import site_scope
    bill_match.update(site_scope(user, site_id))
    if supplier_id: bill_match["party_id"] = supplier_id
    if from_date:   bill_match.setdefault("bill_date", {})["$gte"] = from_date
    if to_date:     bill_match.setdefault("bill_date", {})["$lte"] = to_date

    # Item-name search (applied after unwind, pre-group)
    item_match: dict = {"line_items.rate": {"$gt": 0}}
    if item_search:
        item_match["line_items.item_name"] = {"$regex": item_search, "$options": "i"}

    sort_stage = {"item_name": 1}
    if sort_by == "latest_rate_desc":  sort_stage = {"latest_rate": -1, "item_name": 1}
    if sort_by == "latest_rate_asc":   sort_stage = {"latest_rate":  1, "item_name": 1}

    pipeline = [
        {"$match": counting(bill_match)},

        # Project only fields needed BEFORE unwind — reduces memory usage significantly
        {"$project": {
            "_id": 0, "company_id": 1, "bill_no": 1, "bill_date": 1,
            "site_id": 1, "party_id": 1,
            "line_items": 1,  # needed for unwind
        }},

        # Unwind line_items so we get one doc per item-in-bill
        {"$unwind": "$line_items"},
        {"$match": item_match},

        # Sort descending by date so $first picks the LATEST rate in the group
        {"$sort": {"bill_date": -1, "_id": -1}},

        # Group by item — collect up to 100 rate docs (we'll $slice to 3 in project)
        {"$group": {
            "_id": {
                "item_id":   "$line_items.item_id",
                "item_name": "$line_items.item_name",
                "unit":      "$line_items.unit",
            },
            "rates": {"$push": {
                "rate":          "$line_items.rate",
                "quantity":      "$line_items.quantity",
                "unit":          "$line_items.unit",
                "date":          "$bill_date",
                "bill_no":       "$bill_no",
                "supplier_name": "$party_name",
                "supplier_id":   "$party_id",
                "site_name":     "$site_name",
                "site_id":       "$site_id",
            }},
        }},

        # Project to clean shape + take first 3 rates
        {"$project": {
            "_id": 0,
            "item_id":     "$_id.item_id",
            "item_name":   "$_id.item_name",
            "unit":        "$_id.unit",
            "latest_rate": {"$arrayElemAt": ["$rates", 0]},
            "prev_rate":   {"$arrayElemAt": ["$rates", 1]},
            "rates":       {"$slice": ["$rates", 3]},
            "total_entries": {"$size": "$rates"},
        }},

        {"$sort": sort_stage},

        # Count facet (for pagination)
    ]

    # Run count + data in parallel using facet
    facet_pipeline = pipeline + [
        {"$facet": {
            "total":  [{"$count": "n"}],
            "items":  [{"$skip": skip}, {"$limit": limit}],
        }}
    ]

    result = await db.bills.aggregate(facet_pipeline).to_list(1)
    if not result:
        return {"items": [], "total": 0, "page": page, "limit": limit}

    data   = result[0]
    items  = data.get("items", [])
    total  = data["total"][0]["n"] if data.get("total") else 0

    # Batch-resolve party_id → name and site_id → name (single query each)
    all_party_ids = {r["supplier_id"] for it in items for r in it.get("rates", []) if r.get("supplier_id")}
    all_site_ids  = {r["site_id"]     for it in items for r in it.get("rates", []) if r.get("site_id")}

    party_map = {}
    site_map  = {}
    if all_party_ids:
        parties = await db.parties.find({"id": {"$in": list(all_party_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)
        party_map = {p["id"]: p["name"] for p in parties}
    if all_site_ids:
        sites = await db.sites.find({"id": {"$in": list(all_site_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
        site_map = {s["id"]: s["name"] for s in sites}

    # Enrich rates with resolved names
    for item in items:
        for r in item.get("rates", []):
            r["supplier_name"] = party_map.get(r.get("supplier_id"), r.get("supplier_name") or "Unknown")
            r["site_name"]     = site_map.get(r.get("site_id"),     r.get("site_name")     or "Unknown")
        if item.get("latest_rate"):
            lr = item["latest_rate"]
            lr["supplier_name"] = party_map.get(lr.get("supplier_id"), lr.get("supplier_name") or "Unknown")
            lr["site_name"]     = site_map.get(lr.get("site_id"),     lr.get("site_name")     or "Unknown")

    # Attach rate trend (up/down/same)
    for item in items:
        lr = item.get("latest_rate", {})
        pr = item.get("prev_rate", {})
        if lr and pr:
            if lr["rate"] > pr["rate"]:   item["trend"] = "up"
            elif lr["rate"] < pr["rate"]: item["trend"] = "down"
            else:                         item["trend"] = "same"
        else:
            item["trend"] = "new"

    return {"items": items, "total": total, "page": page, "limit": limit, "pages": max(1, -(-total // limit))}
