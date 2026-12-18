"""Owner 2026-12-17 (Play Store), the staff side of account_close.py: the Owner approves or declines a staff ask with the Owner's PIN; an
account closed that way stays closed. One ask has one winner (R-BUG-587): approve, decline and the staff's take-back each move it only from
"waiting", so whichever is first decides. An approval stopped half way ("approving") is finished at the Owner's next look (R-BUG-558)."""
from fastapi import HTTPException

from account_close import HIDE, asks, now
from deps import create_audit_log, raw_db

CLOSED = "Yeh account band ho chuka hai (Owner ki manzoori se); ise badla ya dobara khola nahi ja sakta."
NOT_CLOSED = {"status": {"$ne": "closed"}}   # R-BUG-560: a Users screen write never reopens a closed account


def verdict(word: str) -> bool:
    if word not in ("approve", "decline"):
        raise HTTPException(404, "Not Found")
    return word == "approve"


def keep_closed(target: dict) -> None:
    """R-BUG-560: an account closed with the Owner's approval stays closed (user management cannot approve / reject / change it)."""
    if target.get("status") == "closed":
        raise HTTPException(409, CLOSED)


def stays_closed(result: object) -> object:
    """The Users screen's write found no open account: it was closed meanwhile (the write was made with NOT_CLOSED)."""
    if not result.matched_count:
        raise HTTPException(409, CLOSED)
    return result


def owner_only(user: dict) -> dict:
    if not user.get("is_owner"):
        raise HTTPException(403, "Sirf Owner staff ke account band karne ki maang dekh aur manzoor kar sakte hain.")
    return user


async def close_person(cid: str, uid: str, by: str) -> str:
    """The account closes (each write can be done again): no sign-in, every session and linked phone stops, the PIN goes. Returns its old status."""
    before = await raw_db.users.find_one_and_update({"company_id": cid, "id": uid, "is_owner": {"$ne": True}},
                                                    {"$set": {"status": "closed", "closed_at": now(), "closed_by": by}, "$inc": {"pin_version": 1}},
                                                    projection={"_id": 0, "status": 1})
    await raw_db.owner_app_links.update_many({"company_id": cid, "user_id": uid, "status": {"$in": ["waiting", "linked"]}}, {"$set": {
        "status": "unlinked", "unlinked_at": now(), "unlinked_via": "account_closed", "code_print": None, "device_print": None}})
    await raw_db.user_pins.update_one({"company_id": cid, "user_id": uid}, {"$set": {"pin_hash": None, "closed_at": now()}})
    return (before or {}).get("status") or ""


async def finish(row: dict, owner: dict) -> None:
    """The approval after the ask was taken: the account closes, it is logged (R-BUG-592: unless already in the history, so a failed write is written again), then the ask is approved."""
    before = await close_person(row["company_id"], row["user_id"], row.get("decided_by") or owner["id"])
    if not await raw_db.audit_logs.find_one({"company_id": row["company_id"], "entity_type": "account_close", "entity_id": row["id"], "action": "approve"}, {"_id": 1}):
        await create_audit_log(row["company_id"], "account_close", row["id"], "approve", owner["id"], owner.get("name", ""),
                               before_data={"ask": row["status"], "account": before},
                               after_data={"event": f"{row['user_name']} ka account band kiya (maang manzoor)", "ask": "approved", "account": "closed"})
    await asks.update_one({"id": row["id"]}, {"$set": {"status": "approved"}, "$unset": {"open": ""}})


async def waiting(user: dict) -> dict:
    """The staff asks waiting for this Owner, oldest first; an approval that stopped half way is finished first (R-BUG-558)."""
    cid = owner_only(user)["company_id"]
    mark = {"company_id": cid, "kind": "staff", "open": True}
    await asks.update_many({**mark, "status": {"$in": ["cancelled", "declined", "approved"]}}, {"$unset": {"open": ""}})   # R-BUG-599: decided, mark stayed
    for row in await asks.find({**mark, "status": "approving"}, {"_id": 0}).to_list(50):
        await finish(row, user)
    return {"asks": await asks.find({**mark, "status": "waiting"}, HIDE).sort("asked_at", 1).to_list(200)}


async def decide(user: dict, ask_id: str, approve: bool, pin: str) -> dict:
    """The Owner (own PIN) approves or declines a waiting ask; approving again finishes one that stopped half way."""
    cid = owner_only(user)["company_id"]
    import user_pin   # not at the top: user_pin needs the sign-in module (the server's secret)
    await user_pin.check(user, pin, wrong=403)
    row = await asks.find_one_and_update({"company_id": cid, "id": ask_id, "kind": "staff", "open": True, "status": {"$in": ["waiting", "approving"] if approve else ["waiting"]}},
                                         {"$set": {"status": "approving" if approve else "declined", "decided_at": now(), "decided_by": user["id"]}},
                                         projection={"_id": 0})
    if not row:
        raise HTTPException(404, "Yeh maang ab khuli nahi hai (staff ne wapas le li, ya pehle hi tay ho chuki).")
    if approve:
        await finish(row, user)
        return await waiting(user)
    await asks.update_one({"id": row["id"]}, {"$unset": {"open": ""}})
    await create_audit_log(cid, "account_close", row["id"], "decline", user["id"], user.get("name", ""), before_data={"ask": row["status"]},
                           after_data={"event": f"{row['user_name']} ki account band karne ki maang mana ki", "ask": "declined"})
    return await waiting(user)
