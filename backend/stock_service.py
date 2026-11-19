"""Atomic quantity/value movements for the inventory materialized view."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import uuid

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from feature_flags import flag_enabled

UNIT_FAMILY = "FF_STOCK_UNIT_FAMILY_V1"
STAGE_KEYS = [("company_id", 1), ("site_id", 1), ("item_id", 1), ("wp_stage_id", 1)]


def amount(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


async def ensure_stock_index(db):
    """One position per site + item + stage (+ stock unit when unit families are on); data is preserved."""
    by_unit = flag_enabled(UNIT_FAMILY)
    keys = STAGE_KEYS + [("unit", 1)] if by_unit else STAGE_KEYS
    name = "stock_identity_stage_unit" if by_unit else "stock_identity_stage"
    await db.inventory_stock.create_index(keys, name=name, unique=True)
    obsolete = (STAGE_KEYS[:3], STAGE_KEYS, STAGE_KEYS + [("unit", 1)])
    for existing, info in (await db.inventory_stock.index_information()).items():
        if existing != name and info.get("unique") and list(info.get("key", [])) in obsolete:
            await db.inventory_stock.drop_index(existing)


async def update_stock(company_id, site_id, item_id, item_name, unit, qty_change,
                       rate=0, wp_stage_id=None, *, value_delta=None):
    from deps import db

    key = {"company_id": company_id, "site_id": site_id,
           "item_id": item_id or f"__name__{item_name}", "wp_stage_id": wp_stage_id}
    if flag_enabled(UNIT_FAMILY):
        from stock_units import unit_table, stock_unit
        symbol, factor = stock_unit(await unit_table(company_id), unit)
        if factor != 1.0:
            if value_delta is None and qty_change >= 0:  # keep the entered value to the paisa
                value_delta = amount(Decimal(str(round(qty_change, 4))) * Decimal(str(rate)))
            qty_change, rate = qty_change * factor, rate / factor
        unit = key["unit"] = symbol
    query = dict(key)
    delta = round(qty_change, 4)
    if delta < 0:
        query["quantity"] = {"$gte": -delta}
    if value_delta is not None and value_delta < 0:
        query["value"] = {"$gte": -amount(value_delta)}
    old_qty = {"$ifNull": ["$quantity", 0]}
    old_value = {"$ifNull": ["$value", {"$multiply": [old_qty, {"$ifNull": ["$avg_rate", 0]}]}]}
    new_qty = {"$round": [{"$add": [old_qty, delta]}, 4]}
    if value_delta is not None:
        change = amount(value_delta)
    elif delta >= 0:
        change = amount(Decimal(str(delta)) * Decimal(str(rate)))
    else:
        change = {"$cond": [{"$gt": [old_qty, 0]}, {"$multiply": [{"$divide": [old_value, old_qty]}, delta]}, 0]}
    new_value = {"$cond": [{"$eq": [new_qty, 0]}, 0, {"$round": [{"$add": [old_value, change]}, 2]}]}
    now = datetime.now(timezone.utc).isoformat()
    pipeline = [{"$set": {
        "id": {"$ifNull": ["$id", str(uuid.uuid4())]},
        **{field: {"$literal": value} for field, value in key.items()},
        "item_name": {"$literal": item_name}, "unit": {"$literal": unit},
        "quantity": new_qty, "value": new_value, "updated_at": now,
        "created_at": {"$ifNull": ["$created_at", now]},
        "min_stock": {"$ifNull": ["$min_stock", 0]}, "reorder_level": {"$ifNull": ["$reorder_level", 0]},
    }}, {"$set": {"avg_rate": {"$cond": [{"$gt": ["$quantity", 0]}, {"$round": [{"$divide": ["$value", "$quantity"]}, 8]}, 0]}}}]
    upsert = delta >= 0 and (value_delta is None or value_delta >= 0)
    try:
        result = await db.inventory_stock.update_one(query, pipeline, upsert=upsert)
    except DuplicateKeyError:
        # Concurrent first receipt: the winner created the key; atomically add to it.
        result = await db.inventory_stock.update_one(query, pipeline, upsert=False)
    if result.matched_count == 0 and result.upserted_id is None:
        raise HTTPException(409, "Insufficient stock quantity/value for this movement; review linked issues before editing")
