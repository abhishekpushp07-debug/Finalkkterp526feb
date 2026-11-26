"""Owner switch for the direct "New Bill" (guideline 2026-11-26): OFF by default, bills come from a challan or the
Labour Register. Turning it on/off is kept as history; a linked receipt adjustment is never blocked."""
from fastapi import HTTPException

from deps import db

KEY = "direct_bill"


def is_owner(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


async def direct_bill_on(company_id):
    doc = await db.company_switches.find_one({"company_id": company_id, "key": KEY}, {"_id": 0, "on": 1})
    return bool(doc and doc.get("on"))


async def guard_direct_bill(user, request):
    if request.adjustment_of_bill_id or await direct_bill_on(user["company_id"]):
        return
    raise HTTPException(409, "Seedha New Bill band hai. Bill challan se (Convert to bill) ya Labour Register se banaiye. Owner Bills page par ise chalu kar sakte hain.")


async def state(user):
    doc = await db.company_switches.find_one({"company_id": user["company_id"], "key": KEY}, {"_id": 0}) or {}
    return {"direct_bill": bool(doc.get("on")), "can_change": is_owner(user), "updated_at": doc.get("updated_at"),
            "updated_by_name": doc.get("updated_by_name")}


async def set_state(user, on):
    from datetime import datetime, timezone
    if not is_owner(user):
        raise HTTPException(403, "Sirf owner New Bill chalu/band kar sakte hain")
    now = datetime.now(timezone.utc).isoformat()
    await db.company_switches.update_one(
        {"company_id": user["company_id"], "key": KEY},
        {"$set": {"on": bool(on), "updated_at": now, "updated_by": user["id"], "updated_by_name": user.get("name", "")},
         "$push": {"history": {"$each": [{"on": bool(on), "at": now, "by": user["id"], "by_name": user.get("name", "")}], "$slice": -100}}},
        upsert=True)
    return await state(user)


async def ensure_indexes():
    await db.company_switches.create_index([("company_id", 1), ("key", 1)], unique=True, name="company_switch_key")
