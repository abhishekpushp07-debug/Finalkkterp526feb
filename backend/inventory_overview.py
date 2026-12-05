from fastapi import HTTPException

from deps import db
from rejected_rule import counting
from transaction_queries import site_scope


async def inventory_overview(user, site_id):
    scope = site_scope(user, site_id)
    query = {"company_id": user["company_id"], **scope}
    result = await db.inventory_stock.aggregate([
        {"$match": query}, {"$facet": {
            "sites": [{"$group": {"_id": "$site_id", "item_count": {"$sum": 1},
                "total_value": {"$sum": "$value"}, "low_stock_count": {"$sum": {"$cond": [{"$and": [
                    {"$gt": ["$reorder_level", 0]}, {"$lte": ["$quantity", "$reorder_level"]}]}, 1, 0]}}}}, {"$limit": 501}],
            "totals": [{"$group": {"_id": "$item_id", "qty": {"$sum": "$quantity"}, "value": {"$sum": "$value"}}},
                {"$group": {"_id": None, "items": {"$sum": 1}, "quantity": {"$sum": "$qty"}, "value": {"$sum": "$value"}}}],
            "units": [{"$group": {"_id": "$unit", "quantity": {"$sum": "$quantity"}}}],
        }}], maxTimeMS=10000, allowDiskUse=True).to_list(1)
    summary = result[0]
    if len(summary["sites"]) > 500:
        raise HTTPException(413, "Select a site to narrow the inventory dashboard")
    ids = [s["_id"] for s in summary["sites"]]
    names = {s["id"]: s["name"] for s in await db.sites.find(
        {"company_id": user["company_id"], "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)}
    sites = [{"site_id": s["_id"], "site_name": names.get(s["_id"], ""),
              "item_count": s["item_count"], "total_value": s["total_value"], "low_stock_count": s["low_stock_count"]} for s in summary["sites"]]
    recent = await db.stock_transactions.find(query, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    for row in recent:
        row["site_name"] = names.get(row["site_id"], "")
    tq = {"company_id": user["company_id"], "status": {"$in": ["dispatched", "partially_received"]}}
    allowed = scope.get("site_id", {}).get("$in")
    if allowed is not None:
        tq["$or"] = [{"source_site_id": {"$in": allowed}}, {"destination_site_id": {"$in": allowed}}]
    transit = await db.site_transfers_v2.aggregate([
        {"$match": counting(tq)}, {"$unwind": "$line_items"}, {"$group": {"_id": None,
            "value": {"$sum": {"$subtract": ["$line_items.amount", {"$ifNull": ["$line_items.settled_value", 0]}]}}}},
    ]).to_list(1)
    totals = summary["totals"][0] if summary["totals"] else {}
    return {"sites": sites, "total_items": totals.get("items", 0), "total_value": totals.get("value", 0),
        "total_qty": totals.get("quantity", 0), "recent_transactions": recent,
        "quantities_by_unit": [{"unit": row["_id"], "quantity": row["quantity"]} for row in summary["units"]],
        "in_transit_value": transit[0]["value"] if transit else 0,
        "inclusion_policy": "Available stock and in-transit value are separate; quantities of different units must not be added."}