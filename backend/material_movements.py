"""Validated physical movements and carrying-value attribution."""
import math
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException

from deps import db, get_next_number, update_stock
from supplier_settlement import money
from transaction_queries import assert_site_access
from routers.site_lifecycle import guard_site_active
from ledger_periods import validate_period


def split_carrying_value(*, amount, quantity, settled_value, movement_quantity, remaining_quantity):
    """Allocate a partial movement without spending more than the source value."""
    total = Decimal(str(amount))
    remaining = money(total - Decimal(str(settled_value)))
    if remaining < 0:
        raise HTTPException(409, "Previously settled value exceeds source value; review linked movements")
    if movement_quantity == remaining_quantity:
        return remaining
    share = money(total * Decimal(str(movement_quantity)) / Decimal(str(quantity)))
    return min(share, remaining)


async def valid_site(user, site_id):
    assert_site_access(user, site_id)
    site = await db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    guard_site_active(site)
    return site


async def carrying_lines(user, site_id, items, stage_field="wp_stage_id"):
    if not items or len(items) > 100:
        raise HTTPException(400, "Use1–100 material lines")
    seen, result = set(), []
    for item in items:
        qty = float(item.get("quantity", 0))
        if not math.isfinite(qty) or qty <= 0 or round(qty, 4) != qty:
            raise HTTPException(400, "Material quantity must be positive with at most4 decimal places")
        iid = item.get("item_id") or f"__name__{item.get('item_name', '')}"
        stage = item.get(stage_field) or None
        # One material can be stocked in more than one unit (kg and pieces): the line's unit picks the position.
        rows = await db.inventory_stock.find({"company_id": user["company_id"],
            "site_id": site_id, "item_id": iid, "wp_stage_id": stage}, {"_id": 0}).to_list(50)
        wanted = (item.get("unit") or "").strip().lower()
        if wanted and rows:
            rows = [r for r in rows if r["unit"].strip().lower() == wanted]
            if not rows:
                raise HTTPException(400, "Use the stock position's unit; an explicit unit conversion is required")
        elif len(rows) > 1:
            rows = [r for r in rows if r.get("quantity", 0) > 0] or rows[:1]
            if len(rows) > 1:
                raise HTTPException(400, "This material is stocked in more than one unit; choose the unit")
        stock = rows[0] if rows else None
        key = (iid, stage, stock["unit"] if stock else None)
        if key in seen:
            raise HTTPException(400, "Combine duplicate item/stage lines")
        seen.add(key)
        if not stock or stock.get("quantity", 0) < qty:
            raise HTTPException(409, "Insufficient stock at the selected site/work-package stage")
        value = money(stock["value"] if qty == stock["quantity"] else stock["value"] * qty / stock["quantity"])
        result.append({**item, "item_id": stock["item_id"], "item_name": stock["item_name"],
            "unit": stock["unit"], "quantity": qty, "rate": value / qty, "amount": value,
            "wp_stage_id": stage})
    return result


async def validate_stages(user, site_id, items, field="wp_stage_id"):
    ids = {item.get(field) for item in items if item.get(field)}
    if not ids:
        return
    count = await db.wp_stage.count_documents({"company_id": user["company_id"], "site_id": site_id,
                                               "id": {"$in": list(ids)}, "is_active": True})
    if count != len(ids):
        raise HTTPException(400, "Work-package stage does not belong to the active selected site")


async def record_movement(user, site_id, kind, effective_date, items, **links):
    validate_period(None, effective_date)
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": await get_next_number(user["company_id"], kind, "STK"),
        "site_id": site_id, "txn_type": kind, "txn_date": effective_date,
        "items": items, "total_amount": money(sum(i.get("amount", 0) for i in items)),
        "checked_status": "unchecked", "created_by": user["id"], "created_at": now, "updated_at": now, **links}
    await db.stock_transactions.insert_one(dict(doc))
    return doc


async def move_lines(user, site_id, lines, direction):
    for line in lines:
        await update_stock(user["company_id"], site_id, line.get("item_id"), line["item_name"], line["unit"],
                           direction * line["quantity"], line.get("rate", 0), line.get("wp_stage_id"),
                           value_delta=direction * line["amount"])
