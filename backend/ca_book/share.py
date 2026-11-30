"""Sharing the Audit (CA) book with a Chartered Accountant, read-only, for the period and sites the Owner chooses.
Two ways: a secret link with an access code (no account), or the CA's own phone + PIN sign-in that opens only this book.
The app's normal sign-in is not changed: a link session is signed with its own key and can never be read as a sign-in token."""
import asyncio
import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import jwt
from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from audit_book import boss
from auth import ALGORITHM, SECRET_KEY, hash_password, verify_password
from deps import db, auth_cache_invalidate, create_audit_log
from ledger_periods import validate_period

from . import lens

IST = ZoneInfo("Asia/Kolkata")
TRIES, SESSION_HOURS, MAX_DAYS = 5, 8, 366
SESSION_KEY = f"{SECRET_KEY}|ca-share"
GONE = "This link is switched off or has expired. Ask the Owner for a new one."


def owner(user):
    if not boss(user):
        raise HTTPException(403, "Only the Owner or a Super Admin can share the Audit (CA) book")
    return user


def today():
    return datetime.now(IST).date().isoformat()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


async def checked(user, body):
    """The period, sites and last day of a share, checked against the company."""
    validate_period(body.date_from, body.date_to)
    if not body.date_from or not body.date_to:
        raise HTTPException(400, "Choose both the From and the To date")
    site_ids = list(dict.fromkeys(body.site_ids or []))
    if site_ids and await db.sites.count_documents({"company_id": user["company_id"], "id": {"$in": site_ids}}) != len(site_ids):
        raise HTTPException(400, "A chosen site is not in your company")
    return {"date_from": body.date_from, "date_to": body.date_to, "site_ids": site_ids, "download": bool(body.download)}


def link_view(doc):
    state = "off" if not doc.get("active") else "locked" if doc.get("locked") else "expired" if doc["expires_on"] < today() else "on"
    return {key: doc.get(key) for key in ("id", "label", "date_from", "date_to", "site_ids", "download", "expires_on", "opens", "downloads", "last_opened_at",
                                           "created_at", "created_by_name")} | {"state": state}


def login_view(doc):
    shared = doc.get("ca_access") or {}
    return {"id": doc["id"], "name": doc.get("name"), "phone": doc.get("phone"), "state": "on" if doc.get("status") == "approved" else "off",
            "date_from": shared.get("date_from"), "date_to": shared.get("date_to"), "site_ids": shared.get("site_ids") or [], "download": bool(shared.get("download", True)),
            "created_at": doc.get("created_at")}


async def everything(user):
    cid = owner(user)["company_id"]
    links = await db.ca_shares.find({"company_id": cid}, {"_id": 0}).sort("created_at", -1).to_list(200)
    logins = await db.users.find({"company_id": cid, "ca_only": True}, {"_id": 0, "password_hash": 0}).sort("created_at", -1).to_list(200)
    return {"links": [link_view(x) for x in links], "logins": [login_view(x) for x in logins]}


# ── secret link + access code ─────────────────────────────────────────────────

def secret():
    return secrets.token_urlsafe(32), f"{secrets.randbelow(10 ** 6):06d}"


async def create_link(user, body):
    cid, scope = owner(user)["company_id"], await checked(user, body)
    label = re.sub(r"\s+", " ", body.label or "").strip()[:60]
    if not label:
        raise HTTPException(400, "Write the CA's name, so you know later whose link this is")
    if not body.expires_on or body.expires_on < today() or body.expires_on > (datetime.now(IST).date() + timedelta(days=MAX_DAYS)).isoformat():
        raise HTTPException(400, "The last day of the link must be between today and one year from today")
    validate_period(body.expires_on, body.expires_on)
    token, code = secret()
    doc = {"id": str(uuid.uuid4()), "company_id": cid, "label": label, **scope, "expires_on": body.expires_on, "token_hash": digest(token),
           "code_hash": await asyncio.to_thread(hash_password, code), "active": True, "locked": False, "failed": 0, "sv": 1, "opens": 0, "downloads": 0,
           "last_opened_at": None, "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": stamp(), "updated_at": stamp()}
    await db.ca_shares.insert_one(dict(doc))
    await create_audit_log(cid, "ca_share", doc["id"], "create", user["id"], user.get("name", ""), after_data=link_view(doc))
    return {"share": link_view(doc), "token": token, "code": code}


async def own_link(user, share_id):
    doc = await db.ca_shares.find_one({"company_id": owner(user)["company_id"], "id": share_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "This link is not in your company")
    return doc


async def switch_link(user, share_id, active):
    """Off stops the link and every open session of it. On also clears a lock made by wrong codes."""
    doc = await own_link(user, share_id)
    await db.ca_shares.update_one({"company_id": doc["company_id"], "id": share_id}, {"$set": {"active": bool(active), "locked": False, "failed": 0, "updated_at": stamp()},
                                                                                     "$inc": {"sv": 1}})
    await create_audit_log(doc["company_id"], "ca_share", share_id, "switch_on" if active else "switch_off", user["id"], user.get("name", ""))
    return {"share": link_view(await own_link(user, share_id))}


async def renew_link(user, share_id):
    """A fresh link and code for the same share; the old link stops working at once."""
    doc = await own_link(user, share_id)
    token, code = secret()
    await db.ca_shares.update_one({"company_id": doc["company_id"], "id": share_id}, {"$set": {
        "token_hash": digest(token), "code_hash": await asyncio.to_thread(hash_password, code), "active": True, "locked": False, "failed": 0, "updated_at": stamp()},
        "$inc": {"sv": 1}})
    await create_audit_log(doc["company_id"], "ca_share", share_id, "new_link", user["id"], user.get("name", ""))
    return {"share": link_view(await own_link(user, share_id)), "token": token, "code": code}


def usable(doc):
    if not doc or not doc.get("active") or doc["expires_on"] < today():
        raise HTTPException(403, GONE)
    if doc.get("locked"):
        raise HTTPException(403, "Too many wrong codes were typed. Ask the Owner to switch this link on again.")
    return doc


async def site_choices(company_id, site_ids):
    """The sites a CA may pick from: the shared ones, or every site of the company when no site was fixed."""
    query = {"company_id": company_id, **({"id": {"$in": list(site_ids)}} if site_ids else {})}
    return [{"id": s["id"], "name": s.get("name") or ""} async for s in db.sites.find(query, {"_id": 0, "id": 1, "name": 1}).sort("name", 1)]


async def company_name(company_id):
    return (await db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1}) or {}).get("name") or ""


async def open_link(token, code, request):
    from shared_state import client_ip, hit_limit
    await hit_limit(f"ca-portal:{client_ip(request)}", 10, 60, 300)
    doc = usable(await db.ca_shares.find_one({"token_hash": digest(token or "")}, {"_id": 0}))
    import emergency_lock
    await emergency_lock.refuse_if_locked(doc["company_id"])   # Emergency Lock: the CA's link is blank too
    if not re.fullmatch(r"\d{6}", code or "") or not await asyncio.to_thread(verify_password, code, doc["code_hash"]):
        after = await db.ca_shares.find_one_and_update({"id": doc["id"]}, {"$inc": {"failed": 1}}, projection={"_id": 0, "failed": 1}, return_document=ReturnDocument.AFTER)
        left = TRIES - after["failed"]
        if left <= 0:
            await db.ca_shares.update_one({"id": doc["id"]}, {"$set": {"locked": True, "updated_at": stamp()}, "$inc": {"sv": 1}})
            await create_audit_log(doc["company_id"], "ca_share", doc["id"], "locked", f"ca-share:{doc['id']}", doc["label"])
            raise HTTPException(403, "Too many wrong codes were typed. Ask the Owner to switch this link on again.")
        raise HTTPException(401, f"Wrong access code. {left} {'try' if left == 1 else 'tries'} left.")
    await db.ca_shares.update_one({"id": doc["id"]}, {"$set": {"failed": 0, "last_opened_at": stamp()}, "$inc": {"opens": 1}})
    await create_audit_log(doc["company_id"], "ca_share", doc["id"], "open", f"ca-share:{doc['id']}", doc["label"])
    session = jwt.encode({"ca_share": doc["id"], "sv": doc["sv"], "exp": datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)}, SESSION_KEY, algorithm=ALGORITHM)
    return {"session": session, **await desk(doc)}


async def desk(doc):
    return {"label": doc["label"], "company": await company_name(doc["company_id"]), "expires_on": doc["expires_on"],
            "lens": lens.make(doc["date_from"], doc["date_to"], doc["site_ids"], doc["download"]), "sites": await site_choices(doc["company_id"], doc["site_ids"])}


async def reader(session):
    """(share, guest reader, lens) of a link session; every call checks the link again."""
    try:
        claims = jwt.decode(session or "", SESSION_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(401, "Open the link again and type the access code") from None
    doc = usable(await db.ca_shares.find_one({"id": claims.get("ca_share")}, {"_id": 0}))
    import emergency_lock
    await emergency_lock.refuse_if_locked(doc["company_id"])
    if claims.get("sv") != doc["sv"]:
        raise HTTPException(401, "Open the link again and type the access code")
    return doc, lens.guest(doc), lens.make(doc["date_from"], doc["date_to"], doc["site_ids"], doc["download"])


async def downloaded(doc, what, filters):
    await db.ca_shares.update_one({"id": doc["id"]}, {"$inc": {"downloads": 1}})
    await create_audit_log(doc["company_id"], "ca_share", doc["id"], f"download_{what}", f"ca-share:{doc['id']}", doc["label"], after_data=filters)


# ── the CA's own phone + PIN sign-in ──────────────────────────────────────────

def keys_of(scope):
    return [lens.VIEW, *([lens.EXPORT] if scope["download"] else [])]


async def grant(cid, user_id, scope, actor):
    await db.user_has_direct_permissions.update_one({"company_id": cid, "user_id": user_id}, {"$set": {
        "id": f"{cid}:{user_id}:grants", "permission_keys": keys_of(scope), "updated_by": actor["id"], "updated_at": stamp()}}, upsert=True)
    auth_cache_invalidate(user_id)


async def create_login(user, body):
    cid, scope = owner(user)["company_id"], await checked(user, body)
    name, phone = re.sub(r"\s+", " ", body.name or "").strip()[:60], re.sub(r"\D", "", body.phone or "")
    if not name:
        raise HTTPException(400, "Write the CA's name")
    if len(phone) != 10:
        raise HTTPException(400, "Write the CA's 10-digit mobile number")
    if await db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 1}):
        raise HTTPException(409, "This mobile number is already a person in your company. Use another number, or give the Audit (CA) right from Role Access.")
    now = stamp()
    doc = {"id": str(uuid.uuid4()), "company_id": cid, "phone": phone, "password_hash": "", "name": name, "designation_id": None, "assigned_site_ids": scope["site_ids"],
           "status": "approved", "is_owner": False, "rbac_version": 2, "access_revision": 0, "ca_only": True, "ca_access": scope, "approved_by": user["id"],
           "approved_at": now, "created_at": now, "updated_at": now}
    try:
        await db.users.insert_one(dict(doc))
    except DuplicateKeyError:
        raise HTTPException(409, "This mobile number is already a person in your company") from None
    await grant(cid, doc["id"], scope, user)
    await create_audit_log(cid, "ca_login", doc["id"], "create", user["id"], user.get("name", ""), after_data=login_view(doc))
    return {"login": login_view(doc)}


async def update_login(user, user_id, body):
    """Change the shared period / sites, or switch the CA's sign-in off or on."""
    cid, scope = owner(user)["company_id"], await checked(user, body)
    before = await db.users.find_one({"company_id": cid, "id": user_id, "ca_only": True}, {"_id": 0, "password_hash": 0})
    if not before:
        raise HTTPException(404, "This CA sign-in is not in your company")
    await db.users.update_one({"company_id": cid, "id": user_id, "ca_only": True}, {"$set": {
        "ca_access": scope, "assigned_site_ids": scope["site_ids"], "status": "approved" if body.active else "suspended", "updated_at": stamp()}, "$inc": {"access_revision": 1}})
    await grant(cid, user_id, scope, user)
    after = await db.users.find_one({"company_id": cid, "id": user_id}, {"_id": 0, "password_hash": 0})
    await create_audit_log(cid, "ca_login", user_id, "update", user["id"], user.get("name", ""), login_view(before), login_view(after))
    return {"login": login_view(after)}


async def ensure_indexes():
    await db.ca_shares.create_index([("token_hash", 1)], unique=True, name="ca_share_token")
    await db.ca_shares.create_index([("company_id", 1), ("created_at", -1)], name="ca_share_company")
    await db.ca_tally_ledgers.create_index([("company_id", 1), ("key", 1)], unique=True, name="ca_tally_ledger_key")
    await db.ca_book_settings.create_index([("company_id", 1)], unique=True, name="ca_book_settings_company")
