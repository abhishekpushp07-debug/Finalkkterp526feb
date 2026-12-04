"""Keep the auto-created stock receipt aligned with its edited source document."""
from datetime import datetime, timezone
import uuid
from decimal import Decimal

from deps import db
from stock_service import update_stock, UNIT_FAMILY
from stock_units import unit_table, stock_unit, stock_line
from feature_flags import flag_enabled


def receipt_items(source, document, table=None):
    return [stock_line(table or {}, {"item_id": line.get("item_id") or "", "item_name": line["item_name"],
             "unit": line.get("unit", "nos"), "quantity": line["quantity"],
             "rate": line.get("rate", 0), "amount": line.get("amount", 0),
             "wp_stage_id": line.get("wp_stage_id")})
            for line in document.get("line_items", []) if line.get("quantity", 0) > 0 and
            (source == "challan" or (line.get("track_inventory") if line.get("track_inventory") is not None else bool(line.get("item_id"))))]


async def apply_receipt_change(company_id, before, after):
    """Apply only the net receipt correction, preserving already-issued quantity.

    A receipt reversal removes its own original cost, not the current average.
    Negative stock/value is rejected rather than silently clamped to zero.
    """
    from stock_rejects import removed
    if before.get("checked_status") == "rejected" and await removed(company_id, before):
        before = {**before, "line_items": []}   # a final Rejected entry's material already left stock; its correction adds it back fresh
    changes = {}
    table = await unit_table(company_id)
    by_unit = flag_enabled(UNIT_FAMILY)
    for sign, doc in [(-1, before), (1, after)]:
        for line in doc.get("line_items", []):
            if "bill_date" in doc and not (line.get("track_inventory") if line.get("track_inventory") is not None else bool(line.get("item_id"))):
                continue
            if not line.get("item_name"):
                continue
            symbol, factor = stock_unit(table, line.get("unit", "nos"))
            key = (doc["site_id"], line.get("item_id") or f"__name__{line['item_name']}", line.get("wp_stage_id"), symbol if by_unit else None)
            entry = changes.setdefault(key, {"qty": Decimal(0), "value": Decimal(0), "unit": symbol})
            entry["name"] = line["item_name"]
            entry["item_id"] = line.get("item_id") or ""
            qty = Decimal(str(line.get("quantity", 0)))
            entry["qty"] += sign * qty * Decimal(str(factor))
            entry["value"] += sign * Decimal(str(line.get("amount", qty * Decimal(str(line.get("rate", 0))))))
    for (site_id, _, stage, _unit), change in changes.items():
        if change["qty"] or change["value"]:
            await update_stock(company_id, site_id, change["item_id"], change["name"], change["unit"], float(change["qty"]),
                               wp_stage_id=stage, value_delta=float(change["value"]))


async def sync_stock_receipt(company_id, source, source_id, document, user_id):
    now = datetime.now(timezone.utc).isoformat()
    prefix = "challan" if source == "challan" else "bill"
    source_key = f"source_{prefix}_id"
    items = receipt_items(source, document, await unit_table(company_id))
    # A service-only edit must zero the old receipt, preserving its identity.
    # A service-only creation must not invent an empty physical receipt.
    query = {"company_id": company_id, source_key: source_id}
    previous = await db.stock_transactions.find_one(query, {"_id": 0, "txn_date": 1})
    if not items and not previous:
        return
    physical_date = document[f"{prefix}_date"]
    if source == "bill":
        physical_date = document.get("physical_receipt_date") or (previous or {}).get("txn_date") or physical_date
    await db.stock_transactions.update_one(
        query,
        {"$set": {"site_id": document["site_id"], "project_id": document.get("project_id"),
                  "party_id": document.get("party_id"), "items": items,
                  "txn_date": physical_date, "txn_no": document.get(f"{prefix}_no", ""),
                  "txn_type": "grn_receive" if source == "challan" else "bill_receive",
                  "total_amount": float(sum((Decimal(str(line["amount"])) for line in items), Decimal(0))),
                  "invoice_total_amount": document.get("grand_total", document.get("total_amount", 0)),
                  "checked_status": "unchecked",
                  "updated_at": now, "updated_by": user_id},
         "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": "", "source_rejected": ""},
         "$setOnInsert": {"id": str(uuid.uuid4()), "created_at": now, "created_by": user_id,
                          "remarks": f"Receipt from {source} {source_id}"}},
        upsert=bool(items),
    )