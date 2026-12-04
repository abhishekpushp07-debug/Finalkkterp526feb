"""Work-package actual use = issues minus linked unused-material returns."""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db
from rejected_rule import counted


async def net_usage(company_id, site_id, item_id=None, stage_id=None, start=None, end=None):
    default = await db.wp_stage.find_one({"company_id": company_id, "site_id": site_id, "is_default": True}, {"_id": 0, "id": 1})
    query = {"company_id": company_id, "site_id": site_id, "$or": [
        {"txn_type": "consumption"}, {"txn_type": "return_in", "source_consumption_id": {"$exists": True}}]}
    if start: query["txn_date"] = {"$gte": start}
    if end: query.setdefault("txn_date", {})["$lte"] = end
    if item_id:
        query["$and"] = [{"$or": [{"items.item_id": item_id}, {"items.item_name": item_id}]}]
    match = {}
    if item_id: match["$or"] = [{"items.item_id": item_id}, {"items.item_name": item_id, "items.item_id": {"$in": [None, ""]}}]
    if stage_id: match["stage"] = stage_id
    rows = await db.stock_transactions.aggregate(counted([
        {"$match": query}, {"$unwind": "$items"},
        {"$set": {"stage": {"$ifNull": ["$items.wp_stage_id", (default or {}).get("id")]},
                  "sign": {"$cond": [{"$eq": ["$txn_type", "consumption"]}, 1, -1]}}},
        {"$match": match}, {"$group": {"_id": {"stage": "$stage", "item": {"$ifNull": ["$items.item_id", "$items.item_name"]}},
            "name": {"$first": "$items.item_name"}, "unit": {"$first": "$items.unit"},
            "quantity": {"$sum": {"$multiply": ["$sign", "$items.quantity"]}},
            "value": {"$sum": {"$multiply": ["$sign", {"$ifNull": ["$items.amount", {"$multiply": ["$items.quantity", "$items.rate"]}]}]}}}},
        {"$project": {"_id": 0, "stage_id": "$_id.stage", "item_id": "$_id.item", "item_name": "$name", "unit": 1, "quantity": 1, "value": 1}},
        {"$limit": 1001},
    ]), maxTimeMS=10000).to_list(1001)
    if len(rows) > 1000:
        raise HTTPException(413, "Narrow the work-package material scope")
    return rows


async def post_material_use(company_id, site_id, lines, direction):
    """O(affected positions) on a verified baseline; no recurring history scan."""
    now = datetime.now(timezone.utc).isoformat()
    default = await db.wp_stage.find_one({"company_id": company_id, "site_id": site_id, "is_default": True}, {"_id": 0, "id": 1})
    for line in lines:
        stage_id = line.get("wp_stage_id") or (default or {}).get("id")
        if not stage_id:
            continue  # Explicitly unassigned use stays visible in the material ledger.
        key = {"company_id": company_id, "site_id": site_id, "stage_id": stage_id, "item_id": line["item_id"]}
        prior = await db.wp_stage_material_exec.find_one(key, {"_id": 0, "basis_version": 1})
        await db.wp_stage_material_plan.update_one(key, {"$setOnInsert": {**key, "id": str(uuid.uuid4()),
            "item_name": line["item_name"], "uom": line["unit"], "planned_qty": 0, "planned_amt": 0,
            "target_qty": 0, "target_amt": 0, "notes": "Unplanned actual material use", "created_at": now}}, upsert=True)
        if prior and prior.get("basis_version") == 2:
            await db.wp_stage_material_exec.update_one(key, {"$inc": {
                "executed_qty": direction * line["quantity"], "executed_amt": direction * line["amount"]},
                "$set": {"updated_at": now, "as_of_date": now}})
        else:
            rows = await net_usage(company_id, site_id, line["item_id"], stage_id)
            await db.wp_stage_material_exec.update_one(key, {"$set": {**key, "item_name": line["item_name"],
                "executed_qty": round(sum(row["quantity"] for row in rows), 4),
                "executed_amt": round(sum(row["value"] for row in rows), 2),
                "source": "net_consumption", "basis_version": 2, "as_of_date": now, "updated_at": now}}, upsert=True)


async def refresh_material_use(company_id, site_id, item_ids=None):
    rows = await net_usage(company_id, site_id)
    now = datetime.now(timezone.utc).isoformat()
    updated = 0
    for row in rows:
        if not row["stage_id"] or (item_ids and row["item_id"] not in item_ids):
            continue
        key = {"company_id": company_id, "site_id": site_id, "stage_id": row["stage_id"], "item_id": row["item_id"]}
        await db.wp_stage_material_plan.update_one(key, {"$setOnInsert": {**key, "id": str(uuid.uuid4()),
            "item_name": row["item_name"], "uom": row["unit"], "planned_qty": 0, "planned_amt": 0,
            "target_qty": 0, "target_amt": 0, "notes": "Unplanned actual material use", "created_at": now}}, upsert=True)
        await db.wp_stage_material_exec.update_one(key, {"$set": {**key, "item_name": row["item_name"],
            "executed_qty": round(row["quantity"], 4), "executed_amt": round(row["value"], 2),
            "source": "net_consumption", "basis_version": 2, "as_of_date": now, "updated_at": now}}, upsert=True)
        updated += 1
    return updated