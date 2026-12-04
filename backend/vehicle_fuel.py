"""Vehicle allocation on existing physical stock movements, never a second expense."""
from fastapi import HTTPException
from deps import db
from stock_periods import IN_TYPES, OUT_TYPES
import math
from rejected_rule import counting

LITRES = {"l", "ltr", "ltrs", "litre", "litres", "liter", "liters"}


async def fuel_links(request, user):
    purpose = request.usage_type
    if purpose != "vehicle_fuel":
        if request.vehicle_id or request.meter_reading is not None:
            raise HTTPException(400, "Vehicle and meter require vehicle-fuel usage type")
        return {}
    vehicle = await db.vehicles.find_one({"company_id": user["company_id"], "id": request.vehicle_id, "status": "active"}, {"_id": 0})
    if not vehicle:
        raise HTTPException(400, "Select an active company vehicle")
    if not request.reference or not request.reference.strip():
        raise HTTPException(400, "Fuel issue needs a voucher/reference")
    if await db.stock_transactions.find_one(counting({"company_id": user["company_id"], "vehicle_id": vehicle["id"],
        "fuel_reference": request.reference.strip(), "txn_type": "consumption"}), {"_id": 0, "id": 1}):
        raise HTTPException(409, "This vehicle fuel reference is already recorded")
    if request.meter_reading is not None:
        meter_scope = counting({"company_id": user["company_id"], "vehicle_id": vehicle["id"], "meter_unit": request.meter_unit,
                       "meter_reading": {"$ne": None}, "txn_type": "consumption"})
        previous = await db.stock_transactions.find_one({**meter_scope, "txn_date": {"$lte": request.consumption_date}}, {"_id": 0, "meter_reading": 1}, sort=[("txn_date", -1), ("created_at", -1)])
        following = await db.stock_transactions.find_one({**meter_scope, "txn_date": {"$gt": request.consumption_date}}, {"_id": 0, "meter_reading": 1}, sort=[("txn_date", 1), ("created_at", 1)])
        if (previous and request.meter_reading < previous["meter_reading"]) or (following and request.meter_reading > following["meter_reading"]):
            raise HTTPException(409, "Meter reading conflicts with the dated vehicle history")
    for item in request.items:
        try:
            quantity = float(item.get("quantity", 0))
        except (TypeError, ValueError):
            raise HTTPException(400, "Fuel quantity must be numeric")
        if not math.isfinite(quantity) or quantity <= 0 or round(quantity, 4) != quantity:
            raise HTTPException(400, "Fuel quantity must be positive with at most four decimals")
        if not item.get("item_id"):
            raise HTTPException(400, "Select a stocked fuel item")
        match = {"item_id": item["item_id"], "wp_stage_id": item.get("source_wp_stage_id", item.get("wp_stage_id")) or None}
        rows = await db.inventory_stock.find({"company_id": user["company_id"], "site_id": request.site_id, **match}, {"_id": 0, "unit": 1}).to_list(50)
        stock = next((r for r in rows if (item.get("unit") and r["unit"] == item["unit"]) or (not item.get("unit") and str(r.get("unit", "")).lower().strip() in LITRES)), rows[0] if len(rows) == 1 else None)
        if not stock or str(stock.get("unit", "")).lower().strip() not in LITRES:
            raise HTTPException(400, "Fuel issues require actual stock in litres; convert stock explicitly before issue")
        if item.get("unit") and item["unit"] != stock["unit"]:
            raise HTTPException(400, "Fuel unit must match the selected stock unit; explicit conversion is required")
        if not item.get("unit"):
            item["unit"] = stock["unit"]
        if len(rows) > 1:
            match["unit"] = stock["unit"]
        q = counting({"company_id": user["company_id"], "site_id": request.site_id, "items": {"$elemMatch": match}})
        if await db.stock_transactions.find_one({**q, "txn_date": {"$gt": request.consumption_date}}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Fuel issue precedes later stock movements; use a current dated issue to preserve carrying value")
        rows = await db.stock_transactions.aggregate([
            {"$match": q}, {"$unwind": "$items"}, {"$match": {f"items.{k}": v for k, v in match.items()}},
            {"$group": {"_id": None, "quantity": {"$sum": {"$cond": [{"$in": ["$txn_type", IN_TYPES]}, "$items.quantity",
                {"$cond": [{"$in": ["$txn_type", OUT_TYPES]}, {"$multiply": [-1, "$items.quantity"]}, 0]}]}}}},
            {"$project": {"_id": 0, "quantity": 1}},
        ], maxTimeMS=10000).to_list(1)
        if not rows or round(rows[0]["quantity"], 4) < quantity:
            raise HTTPException(409, "Fuel quantity is not backed by dated stock receipt sources")
    return {"usage_type": purpose, "vehicle_id": vehicle["id"], "vehicle_no": vehicle["vehicle_no"],
            "fuel_reference": request.reference.strip(), "meter_reading": request.meter_reading, "meter_unit": request.meter_unit,
            "cost_basis": "Stock carrying value allocation; purchase expense is not posted again"}