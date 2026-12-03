"""Settings → Client Portal (Owner / Super Admin only): the switch, per client On/Off, ticks, Downloads, website address,
the secret key (Create / Rotate / Revoke), paused reports, the access log and "see it as the client"."""
import secrets
import uuid
from datetime import timedelta
from urllib.parse import urlparse

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import raw_db
from owner_app import registry

from . import ready
from .book import book_of
from .door import base_url, digest, make_code
from .logo import info as logo_info
from .pack import pack_of
from .store import (
    LIVE,
    actor,
    client_of,
    clients,
    history,
    iso,
    keys,
    log,
    need_boss,
    now,
    portal_of,
    sessions,
    site_ids_of,
    switch,
)

ROTATE_HOURS = 24


class PortalBody(BaseModel):
    enabled: bool = False
    reports: list[str] = Field(default_factory=list, max_length=60)
    downloads: bool = True
    website: str = Field(default="", max_length=200)


class SwitchBody(BaseModel):
    enabled: bool


def origin(text):
    text = (text or "").strip()
    if not text:
        return ""
    url = urlparse(text if "://" in text else f"https://{text}")
    if url.scheme != "https" or not url.netloc or any(ch in url.netloc for ch in " ;,'\""):
        raise HTTPException(400, "Website address https:// se shuru hona chahiye, jaise https://abcrealty.com")
    return f"https://{url.netloc.lower()}"


def tick_list():
    out = []
    for key, name in registry.GROUPS:
        items = [{"id": s["id"], "name": s["name"], "state": ready.state(s), "levels": [registry.REPORTS[x]["name"] for x in ready.READY.get(s["id"], {}).get("levels", [])]}
                 for s in registry.REPORTS.values() if s["group"] == key and s.get("read") and (not s.get("child_of") or ready.READY.get(s["id"], {}).get("own"))]
        if items:
            out.append({"key": key, "name": name, "reports": items})
    return out


def key_view(k):
    return {"id": k["id"], "prefix": k["prefix"], "created_at": iso(k.get("created_at")), "expires_at": iso(k.get("expires_at")),
            "revoked_at": iso(k.get("revoked_at")), "last_used_at": iso(k.get("last_used_at")),
            "live": not k.get("revoked_at") and (not k.get("expires_at") or k["expires_at"].replace(tzinfo=now().tzinfo) > now())}


async def overview(user):
    need_boss(user)
    cid = user["company_id"]
    on = await switch.find_one({"_id": cid}, {"_id": 0, "enabled": 1}) or {}
    rows = await clients.find({"company_id": cid, **LIVE}, {"_id": 0}).sort("name", 1).to_list(500)
    checks = {r["id"]: (r.get("portal") or {}).get("check") for r in await raw_db.client_companies.find(   # the Check writes outside History
        {"company_id": cid, **LIVE}, {"_id": 0, "id": 1, "portal.check": 1}).to_list(500)}
    out = []
    for c in rows:
        sites = await raw_db.sites.find({"company_id": cid, "id": {"$in": await site_ids_of(cid, c["id"])}}, {"_id": 0, "id": 1, "name": 1, "status": 1}).to_list(None)
        ks = await keys.find({"company_id": cid, "client_id": c["id"]}, {"_id": 0, "hash": 0}).sort("created_at", -1).to_list(10)
        last = await log.find_one({"company_id": cid, "client_id": c["id"], "kind": "open", "preview": False}, {"_id": 0, "at": 1, "staff_name": 1, "role": 1}, sort=[("at", -1)])
        p = {**portal_of(c), "check": checks.get(c["id"]), "logo": logo_info(c), "pack": {k: v for k, v in pack_of(c).items() if k != "base"}, "book": book_of(c)}
        out.append({"id": c["id"], "name": c["name"], "portal_name": c.get("portal_name") or c["name"], "status": c.get("status", "active"),
                    "portal": {**p, "paused": {k: {**v, "at": iso(v.get("at"))} for k, v in p["paused"].items()}},
                    "sites": [{"id": s["id"], "name": s["name"], "inactive": s.get("status") == "inactive"} for s in sites],
                    "individuals": await raw_db.parties.count_documents({"company_id": cid, "client_company_id": c["id"]}),
                    "keys": [key_view(k) for k in ks], "last_open": {"at": iso(last["at"]), "staff_name": last.get("staff_name"), "role": last.get("role") or ""} if last else None})
    return {"enabled": bool(on.get("enabled")), "clients": out, "reports": tick_list()}


async def set_switch(user, body):
    need_boss(user)
    cid, (uid, name) = user["company_id"], actor(user)
    await switch.update_one({"_id": cid}, {"$set": {"enabled": body.enabled, "updated_at": now(), "updated_by": uid}}, upsert=True)
    await history(cid, cid, "Company switch On" if body.enabled else "Company switch Off", uid, name)
    return {"message": "Client Portal On" if body.enabled else "Client Portal Off · har client ka portal band"}


async def set_portal(user, client_id, body):
    need_boss(user)
    cid = user["company_id"]
    client = await client_of(cid, client_id)
    wrong = [r for r in body.reports if r not in ready.READY]
    if wrong:
        raise HTTPException(400, f"'{wrong[0]}' client ke liye abhi taiyaar nahi")
    after = {"enabled": body.enabled, "reports": sorted(set(body.reports)), "downloads": body.downloads, "website": origin(body.website)}
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {**{f"portal.{k}": v for k, v in after.items()}, "portal.updated_at": now()}})
    # the client row's own History shows this change (portal.*)
    return {"message": f"{client['name']}: portal {'On' if body.enabled else 'Off'} · {len(after['reports'])} report"}


async def _new_key(cid, client_id):
    raw = "spk_" + secrets.token_urlsafe(32)
    row = {"id": str(uuid.uuid4()), "company_id": cid, "client_id": client_id, "hash": digest(raw), "prefix": raw[:10], "created_at": now(),
           "expires_at": None, "revoked_at": None}
    await keys.insert_one({**row})
    return raw, row


async def key_action(user, client_id, action):
    """create: the first key · rotate: a new key, the old one works 24 hours more · revoke: every key stops now."""
    need_boss(user)
    cid, (uid, name) = user["company_id"], actor(user)
    client = await client_of(cid, client_id)
    live = {"company_id": cid, "client_id": client_id, "revoked_at": None, "expires_at": None}
    if action == "create":
        if await keys.find_one(live, {"_id": 1}):
            raise HTTPException(409, "Key pehle se chal rahi hai. Nayi chahiye to Rotate dabaiye.")
    elif action == "rotate":
        await keys.update_many(live, {"$set": {"expires_at": now() + timedelta(hours=ROTATE_HOURS)}})
    elif action == "revoke":
        await keys.update_many({"company_id": cid, "client_id": client_id, "revoked_at": None}, {"$set": {"revoked_at": now()}})
        await sessions.update_many({"company_id": cid, "client_id": client_id, "status": "open", "preview": False}, {"$set": {"status": "closed", "closed_at": now()}})
        await history(cid, client_id, "Key revoke · saari keys aur khule portal band", uid, name, client=client["name"])
        return {"message": f"{client['name']}: saari keys band · khule portal bhi band"}
    else:
        raise HTTPException(404, "No such action")
    raw, row = await _new_key(cid, client_id)
    await history(cid, client_id, "Key bani" if action == "create" else "Key rotate · purani 24 ghante aur", uid, name, client=client["name"], key=f"{row['prefix']}…")
    return {"message": "Key bani. Yeh sirf ek baar dikhegi: abhi copy karke booking website ke server ke secret me rakhiye.", "key": raw,
            "prefix": row["prefix"], "old_key_until": iso(now() + timedelta(hours=ROTATE_HOURS)) if action == "rotate" else None}


async def resume(user, client_id, report_id):
    need_boss(user)
    cid = user["company_id"]
    client = await client_of(cid, client_id)
    if report_id not in portal_of(client)["paused"]:
        raise HTTPException(409, "Yeh report ruki hui nahi hai")
    await clients.update_one({"company_id": cid, "id": client_id}, {"$unset": {f"portal.paused.{report_id.replace('.', '~')}": ""}})
    return {"message": f"{registry.REPORTS.get(report_id, {}).get('name', report_id)} dobara On"}


async def access_log(user, client_id, limit=100):
    need_boss(user)
    cid = user["company_id"]
    await client_of(cid, client_id)
    rows = await log.find({"company_id": cid, "client_id": client_id}, {"_id": 0}).sort("at", -1).limit(max(1, min(limit, 500))).to_list(None)
    return {"log": [{**r, "at": iso(r["at"]), "report_name": registry.REPORTS.get(r.get("report") or "", {}).get("name")} for r in rows]}


async def preview(user, request, client_id):
    """Owner sees exactly what the client will see (works even while the portal is Off)."""
    need_boss(user)
    cid = user["company_id"]
    client = await client_of(cid, client_id)
    if not await site_ids_of(cid, client_id):
        raise HTTPException(409, f"{client['name']} ki koi site nahi. Pehle site par Client company lagaiye.")
    code = await make_code(cid, client_id, None, f"Owner preview · {user.get('name') or ''}"[:80], preview=True)
    return {"url": f"{base_url(request)}/api/client-portal/app?c={code}"}
