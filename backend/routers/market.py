"""
Market / Rate Intelligence router
GET /api/market/item-rates  — Latest 3 purchase rates per item, with supplier + site
"""
from fastapi import APIRouter, Depends
from typing import Optional
from deps import db, get_current_user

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
    if site_id:     bill_match["site_id"]  = site_id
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
        {"$match": bill_match},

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
