"""Linking a phone to the owner app "धर्म" (owner plan 2026-11-30, Phase 3). No new sign-in system: the Owner approves a person
of the company, the phone is joined once with an 8-digit Link code, and after that it opens with that person's own website PIN.
The phone sees exactly what that person sees on the website, through the read-only pipeline and nothing else."""
import asyncio
import hashlib
import os
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import emergency_lock
from auth import create_access_token, verify_password
from deps import create_audit_log, raw_db

from . import writes

MAX_PHONES, CODE_MINUTES, SESSION_HOURS = 5, 10, 8
TRIES, FIRST_WAIT_MINUTES, LONGEST_WAIT_MINUTES, TRIES_A_DAY = 5, 15, 24 * 60, 20
# known only inside this server: marks the pipeline's own reads of the website. Kept in this process's environment so the heavy-report
# helper process (report_lane, the same app started as a child) knows the same mark; never written anywhere, gone with the process.
INNER = os.environ.setdefault("SITEPE_PIPELINE_INNER_MARK", secrets.token_urlsafe(32))
DOOR = "/api/owner-app/v1/"
links = raw_db.owner_app_links
LIVE = ["linked", "waiting"]


def now():
    return datetime.now(UTC)


def iso(value):
    return value.replace(tzinfo=UTC).isoformat() if isinstance(value, datetime) else value


def device_print(device_key):
    return hashlib.sha256((device_key or "").encode()).hexdigest()


def closed():
    return HTTPException(401, "Not opened")


def unlinked():
    return HTTPException(403, "Unlinked")


def owner_only(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the Owner can approve or unlink a phone")
    return user


async def session_ok(payload, context):
    """A phone's session reads only through the pipeline, and saves only the pipeline's own Create / photo / Checking paths, while its link stands."""
    context = context or {}
    if not (context.get("path") or "").startswith(DOOR) and context.get("app_inner") != INNER:
        raise HTTPException(403, "The app can only read reports")
    if context.get("app_inner") == INNER and not writes.allowed(context.get("method") or "GET", context.get("path")):
        raise HTTPException(403, "The app cannot make this change; use the website")
    cid, uid = payload.get("company_id"), payload.get("user_id")
    link, person = await asyncio.gather(
        links.find_one({"id": payload["oal"], "company_id": cid, "user_id": uid, "status": "linked"}, {"_id": 1, "device_name": 1}),
        raw_db.users.find_one({"company_id": cid, "id": uid, "status": "approved"}, {"_id": 1}))
    if not link:
        raise HTTPException(401, "Unlinked")
    context["app_phone"] = link.get("device_name") or "Phone"   # 5.0: its saves say "App se · <phone>" in Global History
    if not person:   # the person was stopped on the website: the app closes at once (back to the first picture)
        raise closed()


# ── website: Settings > Android app (Owner only) ──

async def sweep(company_id):
    await links.update_many({"company_id": company_id, "status": "waiting", "code_expires_at": {"$lte": now()}},
                            {"$set": {"status": "expired", "code_print": None}})


async def overview(user):
    cid = owner_only(user)["company_id"]
    await sweep(cid)
    people = [p async for p in raw_db.users.find({"company_id": cid, "ca_only": {"$ne": True}},
                                                 {"_id": 0, "id": 1, "name": 1, "phone": 1, "status": 1, "is_owner": 1}).sort("name", 1)]
    names = {p["id"]: p for p in people}
    rows = await links.find({"company_id": cid, "status": {"$in": LIVE}}, {"_id": 0, "code_print": 0, "device_print": 0}).sort("approved_at", 1).to_list(MAX_PHONES * 4)
    phones = [{"id": r["id"], "user_id": r["user_id"], "name": names.get(r["user_id"], {}).get("name", ""), "phone": names.get(r["user_id"], {}).get("phone", ""),
               "person_active": names.get(r["user_id"], {}).get("status") == "approved", "status": r["status"], "approved_at": r.get("approved_at"),
               "code_expires_at": iso(r.get("code_expires_at")), "linked_at": r.get("linked_at"), "last_opened_at": r.get("last_opened_at")} for r in rows]
    return {"max": MAX_PHONES, "phones": phones, "checks_only": await checks_only(cid),
            "people": [{"id": p["id"], "name": p.get("name", ""), "phone": p.get("phone", ""), "owner": bool(p.get("is_owner"))} for p in people if p.get("status") == "approved"]}


async def checks_only(company_id) -> bool:
    """The Owner's company switch (plan 12 Dec B): Jaanch = only the form's own checks, no trial save through the website at all."""
    row = await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "owner_app_jaanch": 1})
    return bool(((row or {}).get("owner_app_jaanch") or {}).get("checks_only"))


async def set_checks_only(user, on: bool):
    cid = owner_only(user)["company_id"]
    before = await checks_only(cid)
    await raw_db.companies.update_one({"id": cid}, {"$set": {"owner_app_jaanch": {"checks_only": on, "by": user["id"], "at": now().isoformat()}}})
    if before != on:
        await create_audit_log(cid, "company", cid, "owner_app_jaanch", user["id"], user.get("name", ""), {"checks_only": before}, {"checks_only": on})
    return {"checks_only": on, "message": "Jaanch ab sirf form ki jaanch karega (trial save nahi)." if on else "Jaanch ab website ki poori trial save se hoga (phir undo)."}


async def approve(user, user_id):
    """One approval = one phone. The 8-digit Link code is shown once, works once and for 10 minutes."""
    cid = owner_only(user)["company_id"]
    person = await raw_db.users.find_one({"company_id": cid, "id": user_id, "status": "approved", "ca_only": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1})
    if not person:
        raise HTTPException(404, "Choose an approved person of your company")
    await sweep(cid)
    if await links.count_documents({"company_id": cid, "status": {"$in": LIVE}}) >= MAX_PHONES:
        raise HTTPException(409, f"{MAX_PHONES} phones are already linked or waiting. Unlink one first.")
    expires = now() + timedelta(minutes=CODE_MINUTES)
    for _ in range(8):
        code = f"{secrets.randbelow(10 ** 8):08d}"
        doc = {"id": str(uuid.uuid4()), "company_id": cid, "user_id": user_id, "status": "waiting", "approved_by": user["id"], "approved_at": now().isoformat(),
               "code_print": await asyncio.to_thread(emergency_lock.print_of, code, "link"), "code_expires_at": expires}
        try:
            await links.insert_one(doc)
            break
        except DuplicateKeyError:
            continue
    else:
        raise HTTPException(503, "A Link code could not be made. Try again.")
    await create_audit_log(cid, "owner_app_link", doc["id"], "approve", user["id"], user.get("name", ""),
                           after_data={"person": person.get("name", ""), "event": "Phone approved for the Android app"})
    return {"code": code, "expires_in": CODE_MINUTES * 60, "link_id": doc["id"], **await overview(user)}


async def _stop(query, via):
    done = await links.update_many({**query, "status": {"$in": LIVE}}, {"$set": {
        "status": "unlinked", "unlinked_at": now().isoformat(), "unlinked_via": via, "code_print": None, "device_print": None}})
    return done.modified_count


async def unlink(user, link_id):
    cid = owner_only(user)["company_id"]
    row = await links.find_one({"company_id": cid, "id": link_id, "status": {"$in": LIVE}}, {"_id": 0, "user_id": 1})
    if not row or not await _stop({"company_id": cid, "id": link_id}, "website"):
        raise HTTPException(404, "This phone is not linked any more")
    await create_audit_log(cid, "owner_app_link", link_id, "unlink", user["id"], user.get("name", ""), after_data={"event": "Phone unlinked from the Android app"})
    return {"message": "Unlinked. The app on that phone is closed.", **await overview(user)}


async def unlink_all(user):
    cid = owner_only(user)["company_id"]
    count = await _stop({"company_id": cid}, "website_all")
    if count:
        await create_audit_log(cid, "owner_app_link", cid, "unlink_all", user["id"], user.get("name", ""), after_data={"event": f"All phones unlinked from the Android app ({count})"})
    return {"message": f"{count} {'phone' if count == 1 else 'phones'} unlinked.", **await overview(user)}


# ── the app (no sign-in yet: the Link code, then the phone's own key + the person's PIN) ──

async def _pace(request, name, most):
    from shared_state import client_ip, hit_limit
    await hit_limit(f"{name}:{client_ip(request)}", most, 60, 300)


async def link(code, request, device_name=None):
    await _pace(request, "app-link", 10)
    refused, key = HTTPException(401, "Not linked"), emergency_lock.guard_key(request)
    if not re.fullmatch(r"\d{8}", code or "") or not await emergency_lock.guard_open(key):
        raise refused
    mark = await asyncio.to_thread(emergency_lock.print_of, code, "link")
    row = await links.find_one({"code_print": mark, "status": "waiting", "code_expires_at": {"$gt": now()}}, {"_id": 0, "id": 1, "company_id": 1, "user_id": 1})
    if not row:
        await emergency_lock.guard_miss(key)
        raise refused
    await emergency_lock.refuse_if_locked(row["company_id"])
    device_key = secrets.token_urlsafe(32)
    done = await links.update_one({"id": row["id"], "status": "waiting", "code_print": mark}, {"$set": {
        "status": "linked", "device_print": device_print(device_key), "linked_at": now().isoformat(), "code_print": None, "code_expires_at": None,
        "pin_failures": 0, "pin_locked_until": None, "device_name": " ".join((device_name or "").split())[:40] or None}})
    if not done.modified_count:
        raise refused
    await create_audit_log(row["company_id"], "owner_app_link", row["id"], "link", row["user_id"], "", after_data={"event": "Phone linked to the Android app"})
    return {"device_key": device_key}


async def open_phone(device_key, pin, request):
    """The phone's key + the approved person's own website PIN give a short session. A wrong PIN is answered with silence."""
    await _pace(request, "app-open", 20)
    row = await links.find_one({"device_print": device_print(device_key), "status": "linked"}, {"_id": 0}) if device_key else None
    if not row:
        raise unlinked()
    cid, uid = row["company_id"], row["user_id"]
    await emergency_lock.refuse_if_locked(cid)
    user = await raw_db.users.find_one({"company_id": cid, "id": uid}, {"_id": 0, "id": 1, "name": 1, "status": 1, "is_owner": 1, "pin_version": 1, "ca_only": 1})
    kept = await raw_db.user_pins.find_one({"company_id": cid, "user_id": uid, "pin_hash": {"$type": "string"}}, {"_id": 0, "pin_hash": 1})
    if not re.fullmatch(r"\d{4}", pin or "") or not user or user.get("status") != "approved" or user.get("ca_only") or not kept:
        raise closed()
    day = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    tries = {"$add": [{"$ifNull": ["$pin_failures", 0]}, 1]}
    minutes = {"$toLong": {"$min": [LONGEST_WAIT_MINUTES, {"$multiply": [
        FIRST_WAIT_MINUTES, {"$pow": [2, {"$subtract": [{"$divide": [tries, TRIES]}, 1]}]}]}]}}
    # The try is counted before the PIN is compared (as on the website), so parallel guesses get no extra tries.
    claimed = await links.find_one_and_update(
        {"id": row["id"], "status": "linked", "$or": [{"pin_locked_until": None}, {"pin_locked_until": {"$lte": now()}}]},
        [{"$set": {"pin_failures": tries, "pin_day": day,
                   "pin_day_failures": {"$add": [{"$cond": [{"$eq": ["$pin_day", day]}, {"$ifNull": ["$pin_day_failures", 0]}, 0]}, 1]},
                   "pin_locked_until": {"$cond": [{"$eq": [{"$mod": [tries, TRIES]}, 0]}, {"$add": ["$$NOW", {"$multiply": [minutes, 60000]}]}, None]}}}],
        projection={"_id": 0, "pin_day_failures": 1}, return_document=ReturnDocument.AFTER)
    if not claimed:
        raise closed()   # inside the quiet wait: no PIN is taken, right or wrong
    if await asyncio.to_thread(verify_password, pin, kept["pin_hash"]):
        await links.update_one({"id": row["id"]}, {"$set": {"pin_failures": 0, "pin_locked_until": None, "last_opened_at": now().isoformat()},
                                                   "$inc": {"pin_day_failures": -1, "opens": 1}})
        seal = await emergency_lock.epoch(cid)
        token = create_access_token({"user_id": uid, "company_id": cid, "pv": user.get("pin_version", 0), "oal": row["id"], **({"ce": seal} if seal else {})},
                                    timedelta(hours=SESSION_HOURS))
        return {"token": token, "expires_in": SESSION_HOURS * 3600, "person": {"name": user.get("name", ""), "owner": bool(user.get("is_owner"))}}
    if claimed["pin_day_failures"] >= TRIES_A_DAY and await _stop({"id": row["id"]}, "wrong_pin"):
        await create_audit_log(cid, "owner_app_link", row["id"], "unlink", uid, user.get("name", ""),
                               after_data={"event": f"Phone unlinked by itself after {TRIES_A_DAY} wrong PINs in one day"})
        raise unlinked()
    raise closed()


async def unlink_self(device_key, request):
    await _pace(request, "app-unlink", 10)
    row = await links.find_one({"device_print": device_print(device_key), "status": "linked"}, {"_id": 0, "id": 1, "company_id": 1, "user_id": 1}) if device_key else None
    if row and await _stop({"id": row["id"]}, "app"):
        await create_audit_log(row["company_id"], "owner_app_link", row["id"], "unlink", row["user_id"], "", after_data={"event": "Phone unlinked from inside the app"})
    return {"unlinked": True}


async def ensure_indexes():
    for field in ("code_print", "device_print"):
        await links.create_index(field, unique=True, partialFilterExpression={field: {"$type": "string"}}, name=f"owner_app_{field}")
    await links.create_index([("company_id", 1), ("status", 1)], name="owner_app_company_links")
    await links.create_index("id", unique=True, name="owner_app_link_id")
