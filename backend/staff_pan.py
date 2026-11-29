"""Staff PAN lives on the staff's linked Individual (parties): one PAN for TDS Register, CA books and the staff form."""
from datetime import datetime, timezone

from deps import db, create_audit_log
from feature_flags import flag_enabled


def clean_pan(value):
    """None = not sent; '' = no PAN; otherwise the PAN in capitals after the usual format check."""
    if value is None:
        return None
    pan = value.strip().upper()
    if pan and flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_pan
        validate_pan(pan)
    return pan


async def set_party_pan(cid, party_id, pan, user, clear=False):
    """Writes the PAN on the staff's own Individual; an empty PAN clears it only when the form asked (edit)."""
    if pan is None or not party_id or (not pan and not clear):
        return
    party = await db.parties.find_one({"id": party_id, "company_id": cid, "party_type": "staff"}, {"_id": 0, "pan": 1})
    if party is None or (party.get("pan") or "") == pan:
        return
    await db.parties.update_one({"id": party_id, "company_id": cid}, {"$set": {
        "pan": pan, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(cid, "party", party_id, "update", user["id"], user["name"],
                           {"pan": party.get("pan") or ""}, {"pan": pan, "changed_from": "Salary staff form"})


async def with_pans(cid, staff):
    """Adds each staff's PAN (read from the linked Individual) for the staff form."""
    ids = [s.get("masters_party_id") for s in staff if s.get("masters_party_id")]
    pans = {p["id"]: p.get("pan") or "" async for p in db.parties.find(
        {"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "pan": 1})} if ids else {}
    for s in staff:
        s["pan"] = pans.get(s.get("masters_party_id"), "")
    return staff
