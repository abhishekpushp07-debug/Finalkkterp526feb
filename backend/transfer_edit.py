"""Edit of a site transfer (owner 2026-12: "Har ek mein Edit button jodo"). Same sites and materials; quantity of each line, date,
remarks and vehicle change. Before dispatch nothing moved: the request is saved again and needs approval again. Dispatched and nothing
received / returned yet: the dispatch leaves the source stock at its recorded value and is costed and dispatched again (movement and
transit challan follow). Once anything is received or returned, the transfer journey (receive / return) corrects it."""
from typing import Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from deps import create_audit_log, db
from ledger_periods import validate_period
from material_movements import carrying_lines, move_lines, valid_site
from rejected_rule import REJECTED
from transfer_models import TransferLineItem
from transfer_service import fetch_transfer, now

UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}
JOURNEY = ("approved_by", "approved_at", "challan_id", "dispatch_movement_id", "dispatched_at", "dispatched_by", "received_at", "received_by", "closed_at")


class TransferLineEdit(BaseModel):
    quantity: float = Field(gt=0, allow_inf_nan=False)


class SiteTransferEdit(BaseModel):
    transfer_date: str
    lines: list[TransferLineEdit] = Field(min_length=1, max_length=100)
    remarks: Optional[str] = Field(None, max_length=1000)
    vehicle_no: Optional[str] = Field(None, max_length=40)
    correction_reason: str = Field(default="", max_length=500)

    @field_validator("transfer_date")
    @classmethod
    def valid_date(cls, value):
        validate_period(None, value)
        return value


async def edit_site_transfer(transfer_id, req, user):
    cid = user["company_id"]
    t = await fetch_transfer(transfer_id, user, "source")
    await valid_site(user, t["source_site_id"])
    if len(req.lines) != len(t["line_items"]):
        raise HTTPException(400, "Send one line for each material of the transfer (materials stay the same)")
    if any(round(x.quantity, 4) != x.quantity for x in req.lines):
        raise HTTPException(400, "Material quantity must use at most 4 decimal places")
    reason = req.correction_reason.strip()
    if t.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    wanted = [{**line, "quantity": new.quantity} for line, new in zip(t["line_items"], req.lines)]
    common = {"transfer_date": req.transfer_date, "remarks": req.remarks, "vehicle_no": " ".join(str(req.vehicle_no or "").split()).upper() or None,
              "checked_status": "unchecked", "correction_reason": reason or None, "revision": int(t.get("revision") or 1) + 1,
              "updated_by": user["id"], "updated_at": now()}
    push = None
    if t.get("checked_status") == REJECTED:
        # its legs and transit challan already left stock with the Reject: it starts again as a fresh request
        fresh = [{k: v for k, v in line.items() if k in TransferLineItem.model_fields} for line in wanted]
        await carrying_lines(user, t["source_site_id"], fresh, "source_wp_stage_id")
        update = {**common, "line_items": fresh, "status": "requested", "total_amount": 0, "receipts": [], "returns": []}
        update_unset = {**UNCHECK, **{k: "" for k in JOURNEY}}
        push = {"rejected_journeys": {"at": now(), "by": user["id"], "status": t["status"], "total_amount": t.get("total_amount", 0),
                                      **{k: t.get(k) for k in ("challan_id", "dispatch_movement_id", "receipts", "returns")}}}
        message = "Rejected transfer theek hua: nayi request bani, ab dobara Approve / Dispatch / Receive kariye"
    elif t["status"] in ("requested", "approved"):
        await carrying_lines(user, t["source_site_id"], wanted, "source_wp_stage_id")
        update = {**common, "line_items": wanted, "status": "requested"}
        update_unset = {**UNCHECK, "approved_by": "", "approved_at": ""}
        message = "Transfer updated; approve it again before dispatch"
    elif t["status"] == "dispatched" and not any(x.get("received_quantity") or x.get("returned_quantity") for x in t["line_items"]):
        movement = await db.stock_transactions.find_one({"company_id": cid, "id": t.get("dispatch_movement_id")}, {"_id": 0})
        challan = await db.challans.find_one({"company_id": cid, "id": t.get("challan_id")}, {"_id": 0})
        if not movement or not challan:
            raise HTTPException(409, "This dispatch has no stock movement / transit challan; it needs a reviewed reconciliation")
        await move_lines(user, t["source_site_id"], movement["items"], 1)        # the old dispatch comes back to the source
        costed = await carrying_lines(user, t["source_site_id"], wanted, "source_wp_stage_id")
        await move_lines(user, t["source_site_id"], costed, -1)
        lines = [{**old, "quantity": costed[i]["quantity"], "rate": costed[i]["rate"], "carrying_rate": costed[i]["rate"], "amount": costed[i]["amount"]}
                 for i, old in enumerate(t["line_items"])]
        total = round(sum(line["amount"] for line in costed), 2)
        await db.stock_transactions.update_one({"company_id": cid, "id": movement["id"]}, {"$set": {
            "items": costed, "total_amount": total, "txn_date": req.transfer_date, "updated_at": now(), "checked_status": "unchecked"}, "$unset": UNCHECK})
        await db.challans.update_one({"company_id": cid, "id": challan["id"]}, {"$set": {
            "line_items": lines, "total_amount": total, "grand_total": total, "challan_date": req.transfer_date, "updated_at": now(),
            "checked_status": "unchecked"}, "$unset": UNCHECK})
        update, update_unset = {**common, "line_items": lines, "total_amount": total}, UNCHECK
        message = "Dispatch updated at current carrying value; goods are in transit"
    else:
        raise HTTPException(409, "Kuch maal receive / return ho chuka hai: is transfer ko Receive / Return journey se theek kariye")
    await db.site_transfers_v2.update_one({"company_id": cid, "id": transfer_id}, {"$set": update, "$unset": update_unset, **({"$push": push} if push else {})})
    after = {**{k: v for k, v in t.items() if k not in update_unset}, **update}
    await create_audit_log(cid, "site_transfer", transfer_id, "update", user["id"], user.get("name", ""), t, after)
    return {"message": message, "transfer": after}
