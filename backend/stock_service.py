"""
Stock Service — Inventory stock materialized view management.
Extracted from deps.py for clean separation of concerns.
"""
from datetime import datetime, timezone
import uuid
import logging

logger = logging.getLogger("erp.stock")


async def update_stock(
    company_id: str,
    site_id: str,
    item_id: str,
    item_name: str,
    unit: str,
    qty_change: float,
    rate: float = 0,
    wp_stage_id: str = None,
):
    """Update inventory_stock materialized view.
    If wp_stage_id provided, stock is tracked per stage.
    """
    from deps import db

    effective_item_id = item_id if item_id else f"__name__{item_name}"

    query = {"company_id": company_id, "site_id": site_id, "item_id": effective_item_id}
    if wp_stage_id:
        query["wp_stage_id"] = wp_stage_id

    existing = await db.inventory_stock.find_one(query, {"_id": 0})
    if existing:
        new_qty = existing.get("quantity", 0) + qty_change
        if new_qty < 0:
            logger.warning(
                "Negative stock prevented: item=%s, site=%s, qty would be %s",
                item_id or item_name, site_id, new_qty,
            )
            new_qty = 0
        if qty_change > 0 and rate > 0:
            old_val = existing.get("quantity", 0) * existing.get("avg_rate", 0)
            new_val = qty_change * rate
            total_qty = existing.get("quantity", 0) + qty_change
            avg_rate = round((old_val + new_val) / total_qty, 2) if total_qty > 0 else rate
        else:
            avg_rate = existing.get("avg_rate", 0)
        await db.inventory_stock.update_one(
            query,
            {"$set": {
                "quantity": round(new_qty, 4),
                "avg_rate": avg_rate,
                "value": round(new_qty * avg_rate, 2),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }},
        )
    else:
        safe_qty = max(0, qty_change)
        await db.inventory_stock.insert_one({
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "site_id": site_id,
            "item_id": effective_item_id,
            "item_name": item_name,
            "unit": unit,
            "wp_stage_id": wp_stage_id,
            "quantity": round(safe_qty, 4),
            "avg_rate": round(rate, 2),
            "value": round(safe_qty * rate, 2),
            "min_stock": 0,
            "reorder_level": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
