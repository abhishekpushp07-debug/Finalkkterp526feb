"""4-digit sign-in PIN (owner rule 2026-11-24). Each person makes their own PIN; nobody can read it or change it themselves.
Lost PIN: the owner resets an employee's PIN after giving the owner's own PIN; an owner's PIN is reset only from the SitePe CEO panel.
After a reset the person makes a new PIN at the next sign-in and every session they had open stops at once."""
import asyncio
import math
import re
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from auth import hash_password, verify_password
from deps import raw_db, create_audit_log

TRIES, FIRST_LOCK_MINUTES, LONGEST_LOCK_MINUTES = 5, 15, 24 * 60


def key(user):
    return {"company_id": user["company_id"], "user_id": user["id"]}


def wait_text(minutes):
    return f"{minutes} minutes" if minutes < 120 else f"{math.ceil(minutes / 60)} hours"


def new_pin(pin, confirm):
    if not re.fullmatch(r"\d{4}", pin or ""):
        raise HTTPException(400, "PIN must be exactly 4 digits")
    if pin != confirm:
        raise HTTPException(400, "The two PINs do not match. Enter them again.")
    return pin


async def has_pin(user):
    return bool(await raw_db.user_pins.find_one({**key(user), "pin_hash": {"$type": "string"}}, {"_id": 1}))


async def create(user, pin, confirm):
    """First PIN, or the new one after a reset. Returns the person's new pin_version (it goes into the session token)."""
    hashed = await asyncio.to_thread(hash_password, new_pin(pin, confirm))
    try:
        await raw_db.user_pins.update_one({**key(user), "pin_hash": None}, {"$set": {
            "id": f"{user['company_id']}:{user['id']}", "pin_hash": hashed, "failures": 0, "locked_until": None,
            "set_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(409, "A PIN is already set. Sign in with your PIN.") from None
    person = await raw_db.users.find_one_and_update({"id": user["id"], "company_id": user["company_id"]}, {"$inc": {"pin_version": 1}},
                                                    projection={"_id": 0, "pin_version": 1}, return_document=ReturnDocument.AFTER)
    await create_audit_log(user["company_id"], "user_pin", user["id"], "create", user["id"], user.get("name", ""),
                           after_data={"event": "Sign-in PIN created"})
    return person["pin_version"]


async def check(user, pin, wrong=401):
    """Right PIN returns. A wrong PIN counts: 5 in a row lock the PIN for 15 minutes, then double each time, up to a day."""
    if not re.fullmatch(r"\d{4}", pin or ""):
        raise HTTPException(400, "Enter your 4-digit PIN")
    now = datetime.now(timezone.utc)
    tries = {"$add": [{"$ifNull": ["$failures", 0]}, 1]}
    minutes = {"$toLong": {"$min": [LONGEST_LOCK_MINUTES, {"$multiply": [
        FIRST_LOCK_MINUTES, {"$pow": [2, {"$subtract": [{"$divide": [tries, TRIES]}, 1]}]}]}]}}
    # The try is counted (and the lock set) before the PIN is compared, so parallel guesses cannot get extra tries.
    claimed = await raw_db.user_pins.find_one_and_update(
        {**key(user), "pin_hash": {"$type": "string"}, "$or": [{"locked_until": None}, {"locked_until": {"$lte": now}}]},
        [{"$set": {"failures": tries, "locked_until": {"$cond": [
            {"$eq": [{"$mod": [tries, TRIES]}, 0]}, {"$add": ["$$NOW", {"$multiply": [minutes, 60000]}]}, None]}}}],
        projection={"_id": 0, "pin_hash": 1, "failures": 1, "locked_until": 1}, return_document=ReturnDocument.AFTER)
    if not claimed:
        row = await raw_db.user_pins.find_one(key(user), {"_id": 0, "pin_hash": 1, "locked_until": 1})
        if not row or not row.get("pin_hash"):
            raise HTTPException(409, "No PIN is set yet. Sign in again to create one.")
        left = max(1, math.ceil((row["locked_until"].replace(tzinfo=timezone.utc) - now).total_seconds() / 60))
        raise HTTPException(429, f"Too many wrong PINs. Try again in {wait_text(left)}.", headers={"Retry-After": str(left * 60)})
    if await asyncio.to_thread(verify_password, pin, claimed["pin_hash"]):
        await raw_db.user_pins.update_one(key(user), {"$set": {"failures": 0, "locked_until": None}})
        return
    if claimed.get("locked_until"):
        left = max(1, round((claimed["locked_until"].replace(tzinfo=timezone.utc) - now).total_seconds() / 60))   # a fresh lock: the full length
        await create_audit_log(user["company_id"], "user_pin", user["id"], "lock", user["id"], user.get("name", ""),
                               after_data={"event": f"PIN locked for {wait_text(left)} after {claimed['failures']} wrong tries"})
        await raw_db.user_pins.update_one(key(user), {"$set": {"lock_alert": {"at": now.isoformat(), "wait": wait_text(left), "tries": claimed["failures"]}}})
        raise HTTPException(429, f"Wrong PIN {TRIES} times. The PIN is locked for {wait_text(left)}.", headers={"Retry-After": str(left * 60)})
    left = TRIES - claimed["failures"] % TRIES
    raise HTTPException(wrong, f"Wrong PIN. {left} {'try' if left == 1 else 'tries'} left.")


async def reset(target, actor_id, via):
    """Clear the PIN (the row stays): the person makes a new one at the next sign-in; their open sessions stop now."""
    await raw_db.user_pins.update_one(key(target), {"$set": {
        "id": f"{target['company_id']}:{target['id']}", "pin_hash": None, "failures": 0, "locked_until": None, "lock_alert": None,
        "reset_at": datetime.now(timezone.utc).isoformat(), "reset_by": actor_id, "reset_via": via}}, upsert=True)
    await raw_db.users.update_one({"id": target["id"], "company_id": target["company_id"]}, {"$inc": {"pin_version": 1}})


async def lock_alerts(company_id):
    """PIN locks the owner has not looked at yet (red strip on every screen). Never the PIN or its hash."""
    rows = await raw_db.user_pins.find({"company_id": company_id, "lock_alert.at": {"$type": "string"}},
                                       {"_id": 0, "user_id": 1, "lock_alert": 1}).sort("lock_alert.at", -1).to_list(50)
    if not rows:
        return []
    names = {u["id"]: u.get("name", "") async for u in raw_db.users.find(
        {"company_id": company_id, "id": {"$in": [r["user_id"] for r in rows]}}, {"_id": 0, "id": 1, "name": 1})}
    return [{"user_id": r["user_id"], "name": names.get(r["user_id"], ""), **r["lock_alert"]} for r in rows]


async def lock_alerts_seen(company_id):
    done = await raw_db.user_pins.update_many({"company_id": company_id, "lock_alert.at": {"$type": "string"}}, {"$set": {"lock_alert": None}})
    return done.modified_count


async def overview(owner):
    """Owner's list: who has a PIN, who is locked. Never the PIN or its hash."""
    cid, now = owner["company_id"], datetime.now(timezone.utc)
    rows = {r["user_id"]: r async for r in raw_db.user_pins.find(
        {"company_id": cid}, {"_id": 0, "user_id": 1, "pin_hash": 1, "locked_until": 1, "set_at": 1, "reset_at": 1})}
    people = []
    async for person in raw_db.users.find({"company_id": cid, "status": {"$in": ["approved", "pending"]}},
                                          {"_id": 0, "id": 1, "is_owner": 1}):
        row = rows.get(person["id"]) or {}
        locked = row.get("locked_until")
        people.append({"user_id": person["id"], "is_owner": bool(person.get("is_owner")), "has_pin": bool(row.get("pin_hash")),
                       "locked": bool(locked and locked.replace(tzinfo=timezone.utc) > now),
                       "set_at": row.get("set_at") if row.get("pin_hash") else None, "reset_at": row.get("reset_at")})
    return people
