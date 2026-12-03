"""The client's door (wall 1 and 2): a key on the client's server asks for a 5-minute, one-time open link; the link opens a
read-only session; the session reads as a site-limited person of only the client's sites and ticked reports. The client never
becomes a SitePe user: no users row, no PIN, no phone, nothing in staff lists or counts."""
import asyncio
import hashlib
import re
import secrets
import uuid
from datetime import timedelta

from fastapi import HTTPException

import emergency_lock
from access_control.catalog import aliases_for
from auth import create_access_token
from deps import raw_db
from owner_app.phone import INNER

from . import ready
from .store import (
    LIVE,
    client_of,
    clients,
    codes,
    history,
    keys,
    log,
    now,
    portal_of,
    sessions,
    site_ids_of,
    switch,
)

DOOR = "/api/client-portal/v1/"
CODE_MINUTES, IDLE_MINUTES, SESSION_HOURS, LINKS_A_MINUTE = 5, 60, 12, 30
ENDED = "Session khatam. Apni website se dobara kholiye."
CLOSED = "Portal abhi band hai."
NO_SITE = "Abhi aapki koi site nahi."
NO_REPORT = "Is person ki koi report abhi On nahi."
MOST_REPORTS = 100


def digest(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def staff_name(text):
    return " ".join(re.sub(r"[^\w .,@()'-]", "", str(text or ""), flags=re.UNICODE).split())[:80]


def base_url(request):
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "https").split(",")[0].strip()
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc).split(",")[0].strip()
    return f"{proto}://{host}"


async def is_open(cid, client):
    on = await switch.find_one({"_id": cid}, {"_id": 0, "enabled": 1})
    return bool(on and on.get("enabled")) and client.get("status") == "active" and portal_of(client)["enabled"]


async def key_row(raw_key):
    if not raw_key or not raw_key.startswith("spk_"):
        return None
    row = await keys.find_one({"hash": digest(raw_key), "revoked_at": None}, {"_id": 0})
    if not row or (row.get("expires_at") and row["expires_at"].replace(tzinfo=now().tzinfo) <= now()):
        return None
    return row


def asked_reports(body):
    """The person's own reports, as the client's website sends them (its admin's role setup). None = every report the Owner ticked."""
    asked = (body or {}).get("reports")
    if asked is None:
        return None
    if not isinstance(asked, list) or len(asked) > MOST_REPORTS or not all(isinstance(r, str) for r in asked):
        raise HTTPException(400, "reports: report ID ki list bhejiye (guide: 04-REPORTS.md)")
    unknown = sorted(set(asked) - set(ready.tickable()) - {ready.BOOK_ID})
    if unknown:
        raise HTTPException(400, f"Yeh report ID SitePe me nahi: {', '.join(unknown[:5])}")
    return sorted(set(asked))


async def make_code(cid, client_id, key_id, who, preview=False, role="", reports=None):
    code = secrets.token_urlsafe(24)
    await codes.insert_one({"hash": digest(code), "company_id": cid, "client_id": client_id, "key_id": key_id, "staff_name": who, "role": role, "reports": reports,
                            "preview": preview, "created_at": now(), "expires_at": now() + timedelta(minutes=CODE_MINUTES), "used": False})
    return code


async def open_link(request, raw_key, body):
    """Called by the client's own server (never a browser): key → a one-time link that opens within 5 minutes."""
    row = await key_row(raw_key)
    if not row:
        raise HTTPException(401, "Key sahi nahi hai, ya band ho chuki hai")
    client = await clients.find_one({"company_id": row["company_id"], "id": row["client_id"], **LIVE}, {"_id": 0})
    if not client or not await is_open(row["company_id"], client):
        raise HTTPException(403, CLOSED)
    if await codes.count_documents({"key_id": row["id"], "created_at": {"$gte": now() - timedelta(minutes=1)}}) >= LINKS_A_MINUTE:
        raise HTTPException(429, "Thoda ruk kar kholiye.", headers={"Retry-After": "60"})
    if not await site_ids_of(row["company_id"], row["client_id"]):
        raise HTTPException(403, NO_SITE)
    reports = asked_reports(body)
    if reports is not None and not set(reports) & {*portal_of(client)["reports"], ready.BOOK_ID}:
        raise HTTPException(403, NO_REPORT)
    code = await make_code(row["company_id"], row["client_id"], row["id"], staff_name((body or {}).get("staff_name")),
                           role=staff_name((body or {}).get("role"))[:60], reports=reports)
    await keys.update_one({"id": row["id"]}, {"$set": {"last_used_at": now()}})
    return {"url": f"{base_url(request)}/api/client-portal/app?c={code}", "expires_in": CODE_MINUTES * 60, "one_time": True}


async def code_client(code):
    """The client a link belongs to, without using it up (the page needs it to allow the client's website frame)."""
    row = await codes.find_one({"hash": digest(code), "used": False, "expires_at": {"$gt": now()}}, {"_id": 0, "company_id": 1, "client_id": 1})
    return row and await clients.find_one({"company_id": row["company_id"], "id": row["client_id"], **LIVE}, {"_id": 0})


async def start(code):
    """The page trades the one-time code for a session (once; the code is gone after this)."""
    row = await codes.find_one_and_update({"hash": digest(code or ""), "used": False, "expires_at": {"$gt": now()}},
                                          {"$set": {"used": True, "used_at": now()}})
    if not row:
        raise HTTPException(401, "Link purana ho gaya ya pehle khul chuka. Apni website se dobara kholiye.")
    cid, client_id = row["company_id"], row["client_id"]
    client = await client_of(cid, client_id)
    if not row.get("preview") and not await is_open(cid, client):
        raise HTTPException(403, CLOSED)
    sid = str(uuid.uuid4())
    await sessions.insert_one({"id": sid, "company_id": cid, "client_id": client_id, "key_id": row.get("key_id"), "staff_name": row.get("staff_name") or "",
                               "role": row.get("role") or "", "reports": row.get("reports"),
                               "preview": bool(row.get("preview")), "status": "open", "created_at": now(), "last_seen": now()})
    token = create_access_token({"cps": sid, "user_id": f"client:{client_id}", "company_id": cid, "ce": await emergency_lock.epoch(cid)},
                                timedelta(hours=SESSION_HOURS))
    await log.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "client_id": client_id, "session_id": sid, "kind": "open",
                          "staff_name": row.get("staff_name") or "", "role": row.get("role") or "", "preview": bool(row.get("preview")), "at": now()})
    await history(cid, client_id, "Owner ne client ki tarah dekha" if row.get("preview") else "Portal khula", f"client:{client_id}",
                  f"Client Portal · {row.get('staff_name') or client['portal_name']}", client=client["name"], staff_name=row.get("staff_name"),
                  role=row.get("role") or None, reports=row.get("reports"))
    return {"token": token, "client": client_id, "expires_in": SESSION_HOURS * 3600}


async def live_session(payload):
    s = await sessions.find_one({"id": payload.get("cps"), "company_id": payload.get("company_id"), "status": "open"}, {"_id": 0})
    if not s:
        raise HTTPException(401, ENDED)
    t, created, seen = now(), s["created_at"].replace(tzinfo=now().tzinfo), s["last_seen"].replace(tzinfo=now().tzinfo)
    if t - created > timedelta(hours=SESSION_HOURS) or t - seen > timedelta(minutes=IDLE_MINUTES):
        await sessions.update_one({"id": s["id"]}, {"$set": {"status": "closed", "closed_at": t}})
        raise HTTPException(401, ENDED)
    return s


async def session_user(payload, context):
    """Every client request (the portal's own, and the pipeline's inner reads of the website): who the client is, right now."""
    context = context if context is not None else {}
    if not ((context.get("path") or "").startswith(DOOR) or context.get("app_inner") == INNER):
        raise HTTPException(403, "Client Portal sirf apni reports padh sakta hai")
    if context.get("method") != "GET":
        raise HTTPException(403, "Client Portal sirf padh sakta hai")
    cached = context.get("resolved_user") or {}
    if cached.get("id") == payload.get("user_id") and cached.get("client_portal"):
        return cached
    await emergency_lock.session_gate(payload, context)
    s = await live_session(payload)
    cid = s["company_id"]
    client = await clients.find_one({"company_id": cid, "id": s["client_id"], **LIVE}, {"_id": 0})
    if not client:
        raise HTTPException(401, ENDED)
    key_ok = s.get("preview") or await keys.find_one({"id": s.get("key_id"), "revoked_at": None,   # a rotated key's pages end with the key
                                                      "$or": [{"expires_at": None}, {"expires_at": {"$gt": now()}}]}, {"_id": 1})
    if not s.get("preview") and (not key_ok or not await is_open(cid, client)):
        raise HTTPException(403, CLOSED)
    sites, wallets = await asyncio.gather(site_ids_of(cid, client["id"]),
                                          raw_db.roznamcha_wallets.distinct("id", {"company_id": cid, "is_factory_cash": {"$ne": True}}))
    if not sites:   # never an empty list: an empty site list means "every site" on the website
        raise HTTPException(403, NO_SITE)
    if s["last_seen"].replace(tzinfo=now().tzinfo) < now() - timedelta(seconds=60):
        await sessions.update_one({"id": s["id"]}, {"$set": {"last_seen": now()}})
    p = portal_of(client)
    allowed = s.get("reports")   # the person's role, from the client's website; None = every ticked report
    ticks = [r for r in p["reports"] if r in ready.READY and (allowed is None or r in allowed)]
    rights = ready.rights(ticks, p["downloads"])
    user = {"id": f"client:{client['id']}", "name": f"Client Portal · {client.get('portal_name') or client['name']}", "company_id": cid,
            "status": "approved", "is_owner": False, "is_admin": False, "is_super_admin": False, "rbac_version": 2, "legacy_access": False,
            "permission_keys": rights, "permissions": sorted(set(aliases_for(rights))), "assigned_site_ids": sorted(sites), "roles": [], "role_ids": [],
            "direct_permission_keys": [], "phone": "",
            "client_portal": {"client_id": client["id"], "session_id": s["id"], "staff_name": s.get("staff_name") or "", "role": s.get("role") or "",
                              "book": allowed is None or ready.BOOK_ID in allowed,
                              "preview": bool(s.get("preview")),
                              "ticks": ticks, "downloads": p["downloads"], "paused": p["paused"]}}
    context["resolved_user"] = user
    context["actor"] = {"id": user["id"], "name": user["name"], "company_id": cid}
    context["wallet_grant"] = (user["id"], {"use": set(wallets), "balance": set()})   # entries of every wallet, only on the client's sites; no balance
    return user


async def report_list(raw_key):
    """For the client's website admin (server, with the key): every client-ready report, which are On for this client, and role examples."""
    row = await key_row(raw_key)
    if not row:
        raise HTTPException(401, "Key sahi nahi hai, ya band ho chuki hai")
    client = await client_of(row["company_id"], row["client_id"])
    on = set(portal_of(client)["reports"])
    return {"client": client.get("portal_name") or client["name"], "portal_on": await is_open(row["company_id"], client),
            "reports": [{**r, "on": r["id"] in on} for r in ready.catalog()], "role_examples": ready.ROLE_EXAMPLES}

