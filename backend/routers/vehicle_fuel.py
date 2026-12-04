from typing import Optional, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from deps import db, require_permission
from ledger_periods import validate_period
from transaction_queries import site_scope, transaction_page
import re
from rejected_rule import counted

router = APIRouter(prefix="/api/inventory", tags=["Vehicle fuel"])


@router.get("/vehicle-options")
async def vehicle_options(search: str = Query("", max_length=100), q: str = Query("", max_length=100), include_inactive: bool = False, user=Depends(require_permission("challan_view"))):
    query = {"company_id": user["company_id"]}
    if not include_inactive: query["status"] = "active"
    if search or q: query["vehicle_no"] = {"$regex": re.escape(search or q), "$options": "i"}
    rows = await db.vehicles.find(query, {"_id": 0, "id": 1, "vehicle_no": 1}).sort("vehicle_no", 1).limit(25).to_list(25)
    return {"vehicles": rows}


@router.get("/fuel-stock-options")
async def fuel_stock_options(site_id: str, search: str = Query("", max_length=100), q: str = Query("", max_length=100), user=Depends(require_permission("challan_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id), "quantity": {"$gt": 0},
             "unit": {"$regex": "^(l|ltr|ltrs|litre|litres|liter|liters)$", "$options": "i"}}
    if search or q: query["item_name"] = {"$regex": re.escape(search or q), "$options": "i"}
    rows = await db.inventory_stock.find(query, {"_id": 0, "id": 1, "item_id": 1, "item_name": 1, "unit": 1, "quantity": 1, "wp_stage_id": 1}).sort([("item_name", 1), ("id", 1)]).limit(26).max_time_ms(5000).to_list(26)
    has_more, rows = len(rows) > 25, rows[:25]
    stages = {r["wp_stage_id"] for r in rows if r.get("wp_stage_id")}
    names = {r["id"]: r.get("stage_name", "Stage stock") for r in await db.wp_stage.find({"company_id": user["company_id"], "site_id": site_id, "id": {"$in": list(stages)}}, {"_id": 0, "id": 1, "stage_name": 1}).to_list(25)} if stages else {}
    for row in rows:
        row["location_label"] = names.get(row.get("wp_stage_id"), "Unassigned stock")
        row["label"] = f"{row['item_name']} · {row['quantity']:g} {row['unit']} · {row['location_label']}"
    return {"positions": rows, "has_more": has_more}


class FuelLedgerResponse(BaseModel):
    entries: list[dict[str, Any]]
    totals: dict[str, float]
    has_more: bool
    next_cursor: dict[str, str]
    cost_basis: str


@router.get("/vehicle-fuel", response_model=FuelLedgerResponse)
async def fuel_ledger(vehicle_id: Optional[str] = None, site_id: Optional[str] = None, from_date: Optional[str] = None,
                      to_date: Optional[str] = None, cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
                      limit: int = Query(25, ge=1, le=100), user=Depends(require_permission("challan_view"))):
    validate_period(from_date, to_date)
    scope = {"company_id": user["company_id"], "usage_type": "vehicle_fuel", **site_scope(user, site_id)}
    if vehicle_id:
        if not await db.vehicles.find_one({"company_id": user["company_id"], "id": vehicle_id}, {"_id": 0, "id": 1}):
            raise HTTPException(404, "Vehicle not found")
        scope["vehicle_id"] = vehicle_id
    if from_date: scope["txn_date"] = {"$gte": from_date}
    if to_date: scope.setdefault("txn_date", {})["$lte"] = to_date
    aggregate = await db.stock_transactions.aggregate(counted([
        {"$match": scope}, {"$unwind": "$items"}, {"$group": {"_id": "$txn_type", "quantity": {"$sum": "$items.quantity"}, "value": {"$sum": "$items.amount"}}},
        {"$project": {"_id": 0, "type": "$_id", "quantity": 1, "value": 1}},
    ]), maxTimeMS=10000).to_list(10)
    by_type = {r["type"]: r for r in aggregate}
    used, returned = by_type.get("consumption", {}), by_type.get("return_in", {})
    entries, meta = await transaction_page(db.stock_transactions, scope, "txn_date", 1, limit, cursor_date, cursor_id, False)
    return {"entries": entries, "has_more": meta["has_more"], "next_cursor": meta["next_cursor"],
        "totals": {"issued_litres": round(used.get("quantity", 0), 4), "returned_litres": round(returned.get("quantity", 0), 4),
                   "net_litres": round(used.get("quantity", 0) - returned.get("quantity", 0), 4),
                   "net_allocated_cost": round(used.get("value", 0) - returned.get("value", 0), 2)},
        "cost_basis": "Original stock issue value less source-linked returns; allocation only, not another company expense"}