"""Emergency Lock (owner plan 2026-11-30, Phase 3). The 6-digit Lock code typed in the sign-in PIN box closes the whole company:
every screen, sign-in, CA link and the Android app get a blank answer. The 10-digit Open code opens it. Nothing is deleted.
A code is never stored: only a one-way print made with a key derived from the server's secret, which is not in the database."""
import asyncio
import hashlib
import hmac
import os
import re
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from account_close import ceo_current, session_current
from company_closing import closing_due, closing_kept
from deps import raw_db

BLANK = 451   # the blank answer: no words, the screen turns white (the app shows only Darshan)
SIZES = {"lock": 6, "open": 10}
ROUNDS = 200_000
TRIES, FIRST_WAIT_MINUTES, LONGEST_WAIT_MINUTES, CLASHES_A_DAY, KEEP_EVENTS = 5, 15, 24 * 60, 3, 50
box, guard = raw_db.company_emergency, raw_db.security_code_guard


def blank():
    return HTTPException(BLANK, "")


def _key(purpose):
    return hmac.new(os.environ["JWT_SECRET_KEY"].encode(), f"sitepe-emergency:{purpose}".encode(), hashlib.sha256).digest()


def print_of(code, purpose):
    """The same code always gives the same print (so a code alone finds its company), but only with the server's secret."""
    return hashlib.pbkdf2_hmac("sha256", code.encode(), _key(purpose), ROUNDS).hex()


def key_mark():
    """Tells whether the prints on file were made with today's server secret."""
    return hmac.new(_key("mark"), b"mark", hashlib.sha256).hexdigest()[:16]


def stamp():
    return datetime.now(UTC).isoformat()


async def is_locked(company_id):
    return bool(company_id) and bool(await box.find_one({"_id": company_id, "locked": True}, {"_id": 1}))


async def refuse_if_locked(company_id):   # sign-in, phone link / open, CA link: blank when locked; refused past the Owner's closing day (R-BUG-552 / 570)
    row = await box.find_one({"_id": company_id}, {"_id": 0, "locked": 1, "closes_at": 1}) if company_id else None
    if row and row.get("locked"):
        raise blank()
    await closing_kept(company_id, row)   # R-BUG-559: an Owner's closing ask that stopped half way gets its day here too


async def locked_ids():
    return set(await box.distinct("_id", {"locked": True}))


async def epoch(company_id):
    """Goes up at every Lock; a session carries the number it was made under, so sessions from before a lock stop."""
    row = await box.find_one({"_id": company_id}, {"_id": 0, "epoch": 1}) if company_id else None
    return int((row or {}).get("epoch") or 0)


UNREAD = object()


async def session_gate(payload, context, row=UNREAD):
    """Every signed-in request: blank when the company is closed; sign in again when the session is older than the last lock.
    `row` = this company's lock row already read in the same round trip as the user (ONE_TRIP_ACCESS_V1)."""
    cid = payload.get("company_id")
    if row is UNREAD:
        row = await box.find_one({"_id": cid}, {"_id": 0, "locked": 1, "epoch": 1, "closes_at": 1}) if cid else None
    if row and row.get("locked"):
        raise blank()
    await closing_due(cid, row)   # Owner 2026-12-17: the Owner asked the company to close and its day has come (checked against the ask)
    if row and int(payload.get("ce") or 0) != int(row.get("epoch") or 0):
        raise HTTPException(401, "Please sign in again.")
    if payload.get("oal"):
        from owner_app import phone
        await phone.session_ok(payload, context)


# ── wrong codes: 5 from one phone / computer and no code is taken from it for 15 minutes, then double each time ──

async def guard_open(key):
    row = await guard.find_one({"_id": key}, {"_id": 0, "locked_until": 1})
    until = (row or {}).get("locked_until")
    return not (until and until.replace(tzinfo=UTC) > datetime.now(UTC))


async def guard_miss(key):
    tries = {"$add": [{"$ifNull": ["$failures", 0]}, 1]}
    minutes = {"$toLong": {"$min": [LONGEST_WAIT_MINUTES, {"$multiply": [
        FIRST_WAIT_MINUTES, {"$pow": [2, {"$subtract": [{"$divide": [tries, TRIES]}, 1]}]}]}]}}
    await guard.update_one({"_id": key}, [{"$set": {"failures": tries, "last_at": "$$NOW", "locked_until": {"$cond": [
        {"$eq": [{"$mod": [tries, TRIES]}, 0]}, {"$add": ["$$NOW", {"$multiply": [minutes, 60000]}]}, {"$ifNull": ["$locked_until", None]}]}}}], upsert=True)


def guard_key(request):
    from shared_state import client_ip
    return f"code:{client_ip(request)}"


# ── the sign-in screen ──
async def by_sign_in(pin, request):
    """A Lock or Open code typed in the sign-in PIN box. "lock" / "open" when the code was taken; None and the sign-in carries on as always."""
    kind = {size: name for name, size in SIZES.items()}.get(len(pin)) if pin.isascii() and pin.isdigit() else None
    key = guard_key(request)
    if not kind or not await guard_open(key):
        return None
    found = await box.find_one({f"{kind}_print": await asyncio.to_thread(print_of, pin, kind)}, {"_id": 1})
    if not found:
        await guard_miss(key)
        return None
    at = stamp()
    note = {"$push": {"events": {"$each": [{"kind": kind, "at": at}], "$slice": -KEEP_EVENTS}}}
    if kind == "lock":
        await box.update_one({"_id": found["_id"], "locked": {"$ne": True}}, {"$set": {"locked": True, "locked_at": at}, "$inc": {"epoch": 1}, **note})
    else:
        await box.update_one({"_id": found["_id"], "locked": True}, {"$set": {"locked": False, "opened_at": at}, **note})
    return kind


# ── Settings > Security (Owner only) ──

def owner_only(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the Owner can open Security")
    return user


def _clash_key(company_id):
    return f"clash:{company_id}:{datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()}"


async def view(user):
    cid = owner_only(user)["company_id"]
    row = await box.find_one({"_id": cid}, {"_id": 0, "set_at": 1, "events": 1, "key_mark": 1, "lock_print": 1}) or {}
    used = (await guard.find_one({"_id": _clash_key(cid)}, {"_id": 0, "failures": 1}) or {}).get("failures", 0)
    return {"codes_set": bool(row.get("lock_print")), "set_at": row.get("set_at"),
            # the server's secret changed since the codes were set: they no longer work and are set again with the PIN alone
            "set_again": bool(row.get("lock_print")) and row.get("key_mark") != key_mark(),
            "tries_left_today": max(0, CLASHES_A_DAY - used), "events": list(reversed(row.get("events") or []))}


async def set_codes(user, body):
    """Both codes together, with the Owner's own PIN; a change also needs the Open code in use. The codes are never shown again."""
    cid = owner_only(user)["company_id"]
    for kind, label in (("lock", "Lock code"), ("open", "Open code")):
        if not re.fullmatch(rf"\d{{{SIZES[kind]}}}", body[f"{kind}_code"] or ""):
            raise HTTPException(400, f"{label} must be exactly {SIZES[kind]} digits")
        if body[f"{kind}_code"] != body[f"confirm_{kind}_code"]:
            raise HTTPException(400, f"The two {label}s do not match. Enter them again.")
    row = await box.find_one({"_id": cid}, {"_id": 0, "open_print": 1, "key_mark": 1}) or {}
    clash = _clash_key(cid)
    if (await guard.find_one({"_id": clash}, {"_id": 0, "failures": 1}) or {}).get("failures", 0) >= CLASHES_A_DAY:
        raise HTTPException(429, "No more tries today. Choose a different code tomorrow.")
    import user_pin
    await user_pin.check(user, body["pin"], wrong=403)
    prints = await asyncio.to_thread(lambda: {f"{kind}_print": print_of(body[f"{kind}_code"], kind) for kind in SIZES})
    changing, current = bool(row.get("open_print")) and row.get("key_mark") == key_mark(), body.get("current_open_code") or ""
    if changing and (not re.fullmatch(r"\d{10}", current) or not hmac.compare_digest(await asyncio.to_thread(print_of, current, "open"), row["open_print"])):
        raise HTTPException(403, "The Open code in use is wrong")
    at = stamp()
    try:
        await box.update_one({"_id": cid}, {
            "$set": {**prints, "company_id": cid, "key_mark": key_mark(), "set_at": at, "set_by": user["id"]},
            "$setOnInsert": {"locked": False, "epoch": 0},
            "$push": {"events": {"$each": [{"kind": "codes_changed" if row.get("open_print") else "codes_set", "at": at}], "$slice": -KEEP_EVENTS}}}, upsert=True)
    except DuplicateKeyError:
        await guard.update_one({"_id": clash}, {"$inc": {"failures": 1}, "$currentDate": {"last_at": True}}, upsert=True)
        raise HTTPException(409, "Choose a different code") from None
    return {"message": "Lock code and Open code are saved. They will never be shown again.", **await view(user)}


async def alive(request):
    """The lightest question a screen can ask every minute: is this sign-in still good? Blank when the company is closed."""
    from auth import decode_access_token
    from business_commands.context import request_context
    header = request.headers.get("authorization", "")
    payload = decode_access_token(header[7:]) if header.lower().startswith("bearer ") else None
    if not payload:
        raise HTTPException(401, "Not authenticated")
    await (ceo_current(payload) if payload.get("is_ceo") else session_gate(payload, request_context.get()))   # R-BUG-577: CEO sign-out counts too
    if not payload.get("is_ceo"):
        await session_current(payload)
    return {"ok": True}


async def ensure_indexes():
    for kind in SIZES:
        await box.create_index(f"{kind}_print", unique=True, partialFilterExpression={f"{kind}_print": {"$type": "string"}}, name=f"emergency_{kind}_print")
    await guard.create_index("last_at", expireAfterSeconds=86400, name="code_guard_forget")
