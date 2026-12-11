"""Client Portal: the collections and the small shared rules."""
from datetime import UTC, datetime

from fastapi import HTTPException

from deps import db, raw_db

clients = db.client_companies          # the master; portal settings live in its "portal" field
switch = raw_db.client_portal          # {_id: company_id, enabled}
keys = raw_db.client_portal_keys       # {id, company_id, client_id, hash, prefix, created_at, expires_at, revoked_at}
codes = raw_db.client_portal_codes     # one-time open links: {hash, company_id, client_id, key_id, staff_name, expires_at, used}
sessions = raw_db.client_portal_sessions
log = raw_db.client_portal_log         # access log: open / report / download / alert / block
LIVE = {"deleted": {"$ne": True}}
NOT_GONE = {"$nin": ["deleted"]}       # a client's band (inactive) site still shows, marked "Band"


async def ensure_indexes():
    await keys.create_index("hash", unique=True)
    await codes.create_index("hash", unique=True)
    await codes.create_index("created_at", expireAfterSeconds=86400)   # one-time links are 5 minutes; their rows go after a day
    await sessions.create_index("id", unique=True)
    await log.create_index([("company_id", 1), ("client_id", 1), ("at", -1)])
    await log.create_index([("client_id", 1), ("kind", 1), ("at", -1)])   # R-BUG-236: the per-minute count on every report / download
    await codes.create_index([("key_id", 1), ("created_at", -1)])   # the links-a-minute count
    await raw_db.sites.create_index([("company_id", 1), ("client_company_id", 1)])   # R-BUG-239: the client's sites, on every request


def now():
    return datetime.now(UTC)


def iso(value):
    return value.replace(tzinfo=UTC).isoformat() if isinstance(value, datetime) else value


def boss(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


def need_boss(user):
    if not boss(user):
        raise HTTPException(403, "Client Portal sirf Owner ya Super Admin sambhal sakte hain")
    return user


def actor(user):
    return user["id"], user.get("name") or ""


async def client_of(cid, client_id):
    row = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0})
    if not row:
        raise HTTPException(404, "Client company nahi mili")
    return row


async def site_ids_of(cid, client_id):
    return await raw_db.sites.distinct("id", {"company_id": cid, "client_company_id": client_id, "status": NOT_GONE})


async def history(cid, client_id, what, user_id, user_name, **data):
    """One line in Global History, marked "Client Portal" (opens, downloads, guard stops, keys, switch). Never a key."""
    import uuid
    values = {"Client Portal": what, **{k: v for k, v in data.items() if v not in (None, "", [], {})}}
    await raw_db.audit_logs.insert_one({
        "id": str(uuid.uuid4()), "company_id": cid, "audit_version": 2, "user_id": user_id, "user_name": user_name, "action": "created",
        "actor_type": "client_portal", "deletion_mode": None, "module_name": "client_portal", "collection": "client_portal", "record_id": client_id,
        "site_id": None, "old_values": None, "new_values": values, "changed_fields": {k: {"old": None, "new": v} for k, v in values.items()},
        "ip_address": None, "request_id": None, "command_id": None, "created_at": now().isoformat()})


def portal_of(client):
    p = client.get("portal") or {}
    return {"enabled": bool(p.get("enabled")), "reports": list(p.get("reports") or []), "downloads": p.get("downloads", True) is not False,
            "website": p.get("website") or "", "paused": {k.replace("~", "."): v for k, v in (p.get("paused") or {}).items()}, "check": p.get("check")}
