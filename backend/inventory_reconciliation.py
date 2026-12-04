"""Audited repair of receipt-only stock values from source ledger rows."""
from datetime import datetime, timezone

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import db, create_audit_log
from stock_service import amount
from rejected_rule import counted


class ReceiptReconcileRequest(BaseModel):
    site_id: str
    item_id: str
    wp_stage_id: str | None = None
    unit: str | None = None
    reason: str = Field(min_length=5)


async def reconcile_receipts(request, user):
    if not (user.get("is_owner") or user.get("is_admin")):
        raise HTTPException(403, "Only an administrator can reconcile stock values")
    key = {"company_id": user["company_id"], "site_id": request.site_id,
           "item_id": request.item_id, "wp_stage_id": request.wp_stage_id}
    rows = await db.inventory_stock.find(key, {"_id": 0}).to_list(50)
    if request.unit:
        rows = [r for r in rows if r["unit"].strip().lower() == request.unit.strip().lower()]
    if not rows:
        raise HTTPException(404, "Stock not found")
    if len(rows) > 1:
        raise HTTPException(409, "This material is stocked in more than one unit; choose the unit")
    before = rows[0]
    key["unit"] = before["unit"]
    result = await db.stock_transactions.aggregate(counted([
        {"$match": {"company_id": user["company_id"], "site_id": request.site_id, "items.item_id": request.item_id}},
        {"$unwind": "$items"},
        {"$match": {"items.item_id": request.item_id, "items.wp_stage_id": request.wp_stage_id, "items.unit": before["unit"]}},
        {"$group": {"_id": None, "quantity": {"$sum": "$items.quantity"},
                    "value": {"$sum": {"$ifNull": ["$items.amount", {"$multiply": ["$items.quantity", "$items.rate"]}]}},
                    "types": {"$addToSet": "$txn_type"}, "source_rows": {"$sum": 1}}},
        {"$project": {"_id": 0}},
    ])).to_list(1)
    if not result or not set(result[0]["types"]).issubset({"grn_receive", "bill_receive"}):
        raise HTTPException(409, "Automatic receipt-only repair is unavailable when issues/transfers/adjustments exist")
    source = result[0]
    if abs(source["quantity"] - before["quantity"]) > 0.0001:
        raise HTTPException(409, "Source quantity differs from stock; reconcile linked movements first")
    value = amount(source["value"])
    after = {"value": value, "avg_rate": round(value / source["quantity"], 8) if source["quantity"] else 0,
             "updated_at": datetime.now(timezone.utc).isoformat()}
    changed = await db.inventory_stock.update_one({**key, "updated_at": before.get("updated_at")}, {"$set": after})
    if not changed.matched_count:
        raise HTTPException(409, "Stock changed during reconciliation; try again")
    await create_audit_log(user["company_id"], "inventory_stock", before["id"], "reconcile_value",
                           user["id"], user["name"], before, {**before, **after, "reason": request.reason})
    return {"stock_id": before["id"], "quantity": source["quantity"], "value": value,
            "previous_value": before.get("value", 0), "source_rows": source["source_rows"]}