"""An internal transfer relocates assets; it does not buy stock or earn income."""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from material_movements import valid_site, carrying_lines, move_lines, record_movement, validate_stages
from supplier_settlement import money
from entry_days import checked_day
from transaction_queries import assert_site_access, site_scope


def now():
    return datetime.now(timezone.utc).isoformat()


def pending(line):
    return round(line["quantity"] - line.get("received_quantity", 0) - line.get("returned_quantity", 0), 4)


def live(transfer):
    from transfer_rejects import refuse_rejected
    refuse_rejected(transfer)
    return transfer


async def fetch_transfer(transfer_id, user, side=None):
    transfer = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not transfer:
        raise HTTPException(404, "Transfer not found")
    if side:
        assert_site_access(user, transfer[f"{side}_site_id"])
    elif site_scope(user):
        if not set(user.get("assigned_site_ids", [])) & {transfer["source_site_id"], transfer["destination_site_id"]}:
            raise HTTPException(403, "No access to either transfer site")
    return transfer


async def create_transfer(request, user):
    if request.source_site_id == request.destination_site_id:
        raise HTTPException(400, "Source and destination must differ")
    source = await valid_site(user, request.source_site_id)
    # Destination master is validated in the same company. A source-site store
    # keeper may dispatch to another site but cannot impersonate its receiver.
    destination = await db.sites.find_one({"id": request.destination_site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not destination or destination.get("status") not in (None, "active"):
        raise HTTPException(400, "Destination site is unavailable")
    lines = [line.model_dump() for line in request.line_items]
    await validate_stages(user, request.destination_site_id, lines)
    await carrying_lines(user, request.source_site_id, lines, "source_wp_stage_id")
    transfer = {"id": str(uuid.uuid4()), "company_id": user["company_id"],
        "transfer_no": await get_next_number(user["company_id"], "site_transfer", "ST"),
        **request.model_dump(), "line_items": lines, "source_site_name": source["name"],
        "destination_site_name": destination["name"], "document_type": "site_to_site",
        "status": "requested", "checked_status": "unchecked", "total_amount": 0,
        "created_by": user["id"], "created_at": now(), "updated_at": now(),
        "financial_effect": "none", "receipts": [], "returns": []}
    await db.site_transfers_v2.insert_one(dict(transfer))
    await create_audit_log(user["company_id"], "site_transfer", transfer["id"], "create", user["id"], user["name"], after_data=transfer)
    return {"message": "Transfer requested; no stock moved yet", "transfer": transfer}


async def approve_transfer(transfer_id, user):
    t = live(await fetch_transfer(transfer_id, user, "source"))
    if t["status"] != "requested":
        raise HTTPException(409, "Only requested transfers can be approved")
    await db.site_transfers_v2.update_one({"id": transfer_id, "company_id": user["company_id"]},
        {"$set": {"status": "approved", "approved_by": user["id"], "approved_at": now(), "updated_at": now()}})
    await create_audit_log(user["company_id"], "site_transfer", transfer_id, "approve", user["id"], user["name"])
    return {"message": "Transfer approved"}


async def dispatch_transfer(transfer_id, user):
    t = live(await fetch_transfer(transfer_id, user, "source"))
    if t["status"] != "approved":
        raise HTTPException(409, "Approve the transfer before dispatch")
    await valid_site(user, t["source_site_id"])
    costed = await carrying_lines(user, t["source_site_id"], t["line_items"], "source_wp_stage_id")
    await move_lines(user, t["source_site_id"], costed, -1)
    movement = await record_movement(user, t["source_site_id"], "transfer_out", t["transfer_date"], costed,
                                    transfer_id=transfer_id, remarks=f"In transit to {t['destination_site_name']}")
    lines = [{**original, "item_id": costed[i]["item_id"], "item_name": costed[i]["item_name"], "unit": costed[i]["unit"], "rate": costed[i]["rate"], "carrying_rate": costed[i]["rate"],
              "amount": costed[i]["amount"], "received_quantity": 0, "returned_quantity": 0,
              "disputed_quantity": 0, "settled_value": 0} for i, original in enumerate(t["line_items"])]
    challan = {"id": str(uuid.uuid4()), "company_id": user["company_id"],
        "challan_no": await get_next_number(user["company_id"], "challan", "CH"),
        "challan_date": t["transfer_date"], "site_id": t["destination_site_id"], "project_id": None,
        "source_site_id": t["source_site_id"], "destination_site_id": t["destination_site_id"],
        "document_type": "site_to_site", "financial_effect": "none", "transfer_id": transfer_id,
        "line_items": lines, "party_id": None, "party_type": "internal",
        "total_amount": movement["total_amount"], "grand_total": movement["total_amount"],
        "status": "in_transit", "checked_status": "unchecked", "attachments": [],
        "created_by": user["id"], "created_at": now(), "updated_at": now()}
    await db.challans.insert_one(dict(challan))
    await db.site_transfers_v2.update_one({"id": transfer_id, "company_id": user["company_id"]}, {"$set": {
        "status": "dispatched", "line_items": lines, "total_amount": movement["total_amount"],
        "challan_id": challan["id"], "dispatch_movement_id": movement["id"],
        "dispatched_at": now(), "dispatched_by": user["id"], "updated_at": now()}})
    await create_audit_log(user["company_id"], "site_transfer", transfer_id, "dispatch", user["id"], user["name"], after_data=movement)
    return {"message": "Dispatched at carrying value; goods are in transit", "challan_no": challan["challan_no"]}


async def receive_or_return(transfer_id, request, user, *, returning=False):
    t = live(await fetch_transfer(transfer_id, user, "source" if returning else "destination"))
    if t["status"] not in ("dispatched", "partially_received"):
        raise HTTPException(409, "Transfer has no open dispatched cargo")
    if any("carrying_rate" not in line for line in t["line_items"]):
        raise HTTPException(409, "Legacy dispatched cargo needs a verified carrying-value review before receipt")
    if len(t.get("receipts", [])) + len(t.get("returns", [])) >= 100:
        raise HTTPException(409, "Transfer movement limit reached; operator review required")
    date = request.receipt_date if request else checked_day(user, f"/api/site-transfers/{{transfer_id}}/{'return' if returning else 'receive'}", t["transfer_date"])
    if date < t["transfer_date"]:
        raise HTTPException(400, "Receipt/return cannot precede dispatch date")
    wanted = ([i.model_dump() for i in request.items] if request else
              [{"line_index": i, "quantity": pending(line), "disputed_quantity": 0}
               for i, line in enumerate(t["line_items"]) if pending(line) > 0])
    if not wanted or len({x["line_index"] for x in wanted}) != len(wanted):
        raise HTTPException(400, "Choose distinct open cargo lines")
    reason = request.reason if request else None
    if returning and (not reason or len(reason.strip()) < 3):
        raise HTTPException(400, "A source-return reason is required")
    lines = [dict(line) for line in t["line_items"]]
    movements = []
    for selected in wanted:
        index = selected["line_index"]
        if index >= len(lines):
            raise HTTPException(400, "Unknown transfer line")
        line = lines[index]
        qty, disputed = round(selected["quantity"], 4), round(selected.get("disputed_quantity", 0), 4)
        if qty + disputed <= 0 or qty + disputed > pending(line):
            raise HTTPException(409, "Receipt/return exceeds open cargo")
        if (disputed or line.get("disputed_quantity")) and (not reason or len(reason.strip()) < 3):
            raise HTTPException(400, "Disputed cargo needs a condition/resolution reason")
        if qty:
            value = money(line["amount"] - line.get("settled_value", 0)) if qty == pending(line) else money(line["amount"] * qty / line["quantity"])
            movements.append({"item_id": line["item_id"], "item_name": line["item_name"],
                "unit": line["unit"], "quantity": qty, "rate": value / qty, "amount": value,
                "transfer_line_index": index,
                "wp_stage_id": line.get("source_wp_stage_id") if returning else line.get("wp_stage_id")})
            field = "returned_quantity" if returning else "received_quantity"
            line[field] = round(line.get(field, 0) + qty, 4)
            line["settled_value"] = money(line.get("settled_value", 0) + value)
        line["disputed_quantity"] = min(pending(line), max(line.get("disputed_quantity", 0) - qty, 0) + disputed)
    site_id = t["source_site_id"] if returning else t["destination_site_id"]
    await valid_site(user, site_id)
    await move_lines(user, site_id, movements, 1)
    movement = await record_movement(user, site_id, "return_in" if returning else "transfer_in", date, movements,
        transfer_id=transfer_id, movement_kind="in_transit_return" if returning else "transfer_receipt", remarks=reason)
    all_settled = all(pending(line) == 0 for line in lines)
    changes = {"line_items": lines, "status": "received" if all_settled else "partially_received",
               "updated_at": now(), "checked_status": "unchecked"}
    if not returning:
        changes.update({"received_at": now(), "received_by": user["id"]})
    record = {"id": movement["id"], "date": date, "items": wanted,
              "amount": movement["total_amount"], "actor_id": user["id"], "reason": reason}
    await db.site_transfers_v2.update_one({"id": transfer_id, "company_id": user["company_id"]},
        {"$set": changes, "$push": {"returns" if returning else "receipts": record},
         "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": ""}})
    if t.get("challan_id"):
        await db.challans.update_one({"id": t["challan_id"], "company_id": user["company_id"]},
            {"$set": {"status": "received" if all_settled else "in_transit", "updated_at": now()}})
    await create_audit_log(user["company_id"], "site_transfer", transfer_id,
                          "return_to_source" if returning else "receive", user["id"], user["name"], after_data=record)
    return {"message": "Cargo movement recorded; no supplier bill or company income created",
            "movement": movement, "pending_quantity": sum(pending(line) for line in lines)}


async def close_transfer(transfer_id, user):
    t = live(await fetch_transfer(transfer_id, user))
    if t["status"] != "received" or any(pending(line) or line.get("disputed_quantity", 0) for line in t["line_items"]):
        raise HTTPException(409, "Receive or return all cargo and resolve disputes before closing")
    await db.site_transfers_v2.update_one({"id": transfer_id, "company_id": user["company_id"]},
        {"$set": {"status": "closed", "closed_at": now(), "updated_at": now()}})
    await create_audit_log(user["company_id"], "site_transfer", transfer_id, "close", user["id"], user["name"])
    return {"message": "Transfer closed; company quantity/value conserved"}