"""Phase 2.6 Govt receipts (owner rule, same as payments): a final Rejected receipt counts nowhere; a receipt or settlement that
already has a live follow-up (settlement / reverse) is not rejected (fix the follow-up first); a rejected reverse never happened
(its receipt / settlement is live again), unless that would break the receipt's own timeline."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting

HAS_NEXT = ("Is receipt par aage ki entry khadi hai ({ref}). Reject nahi hota: pehle us entry ko theek / Reject kariye, "
            "ya receipt ko Approve kariye.")
REVERSED = ("Yeh settlement reverse ho chuka hai ({ref}), isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reverse entry ko Reject kariye.")
TIMELINE = ("Is reverse ko Reject karne se receipt ka hisaab ulta ho jaata (baad ki entries isi par tiki hain). "
            "Final Reject tab tak ruka hai: pehle baad ki entries theek kariye.")
SETTLEMENTS = ("Receipt ka reverse ({ref}) khada hai; is settlement reverse ko Reject karne se settlement dobara khada ho jaata. "
               "Pehle receipt ke reverse ko theek kariye.")


def ref_of(doc):
    return " ".join(filter(None, [doc.get("receipt_no"), (doc.get("record_type") or "").replace("_", " ")])) or "entry"


async def guard(user, entry, outcome):
    if outcome != REJECTED:
        return
    cid = user["company_id"]
    kind = entry.get("record_type") or "original"
    if kind == "original":
        later = await db.govt_receipts.find_one(counting({"company_id": cid, "source_receipt_id": entry["id"]}), {"_id": 0, "receipt_no": 1, "record_type": 1})
        if later:
            raise HTTPException(409, HAS_NEXT.format(ref=ref_of(later)))
        return
    event = entry.get("source_event_id") and await db.govt_receipt_events.find_one({"company_id": cid, "id": entry["source_event_id"]}, {"_id": 0})
    if not event:
        return
    if kind in ("collection", "writeoff"):
        undo = await db.govt_receipt_events.find_one(counting({"company_id": cid, "reverses_event_id": event["id"]}), {"_id": 0, "mirror_receipt_id": 1})
        if undo:
            mirror = await db.govt_receipts.find_one({"company_id": cid, "id": undo.get("mirror_receipt_id")}, {"_id": 0, "receipt_no": 1, "record_type": 1})
            raise HTTPException(409, REVERSED.format(ref=ref_of(mirror or {})))
        return
    from receipt_service import calculate_receipt, events_for, receipt_record
    source = await receipt_record(event["receipt_id"], user)
    rest = [e for e in await events_for(source) if e["id"] != event["id"]]
    undone = {e.get("reverses_event_id") for e in rest}
    cancel = next((e for e in rest if e["kind"] == "receipt_reversal"), None)
    if cancel and any(e["kind"] in ("collection", "writeoff") and e["id"] not in undone for e in rest):
        mirror = await db.govt_receipts.find_one({"company_id": cid, "id": cancel.get("mirror_receipt_id")}, {"_id": 0, "receipt_no": 1, "record_type": 1})
        raise HTTPException(409, SETTLEMENTS.format(ref=ref_of(mirror or {})))
    try:
        calculate_receipt(source, rest, "9999-12-31")
    except HTTPException as error:
        raise HTTPException(409, TIMELINE) from error


async def follow(user, entry, outcome):
    """A final Rejected settlement / reverse: its event leaves the receipt's timeline too (positions, retention, pending)."""
    if outcome != REJECTED or not entry.get("source_event_id"):
        return
    await db.govt_receipt_events.update_one({"company_id": user["company_id"], "id": entry["source_event_id"]},
                                            {"$set": {"checked_status": REJECTED, "source_rejected": True}})
