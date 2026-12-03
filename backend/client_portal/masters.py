"""Client Companies master (Data Masters → Client Companies) and the client tag on sites and Individuals.
Only Owner / Super Admin add, change or remove; every change goes to History. The tag is read only by the Client Portal."""
import re
import uuid
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db

from .store import LIVE, NOT_GONE, actor, boss, client_of, clients, iso, need_boss, now

MASTER = ("name", "portal_name", "contact_name", "contact_phone", "status")
TAGGED = {"site": ("sites", "site", "Site"), "party": ("parties", "party", "Individual")}


class ClientBody(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    portal_name: str = Field(default="", max_length=120)
    contact_name: str = Field(default="", max_length=120)
    contact_phone: str = Field(default="", max_length=20)
    status: Literal["active", "inactive"] = "active"


class TagBody(BaseModel):
    client_id: str | None = None


def clean(body):
    out = {k: " ".join(str(getattr(body, k) or "").split()) for k in MASTER}
    if len(out["name"]) < 2:
        raise HTTPException(400, "Client company ka naam likhiye")
    if out["contact_phone"] and not re.fullmatch(r"[0-9+\- ]{6,20}", out["contact_phone"]):
        raise HTTPException(400, "Phone sahi nahi hai")
    return out


async def same_name(cid, name, not_id=None):
    query = {"company_id": cid, "name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}, **LIVE}
    if not_id:
        query["id"] = {"$ne": not_id}
    if await clients.find_one(query, {"_id": 1}):
        raise HTTPException(409, f"'{name}' naam ki client company pehle se hai")


def shown(row, full):
    keep = ("id", "name", "portal_name", "status") + (("contact_name", "contact_phone", "created_at", "updated_at") if full else ())
    return {k: iso(row.get(k)) for k in keep}


async def listing(user):
    cid, full = user["company_id"], boss(user)
    rows = await clients.find({"company_id": cid, **LIVE}, {"_id": 0}).sort("name", 1).to_list(500)
    out = [shown(r, full) for r in rows]
    if full:
        for r in out:
            r["sites"] = await db.sites.count_documents({"company_id": cid, "client_company_id": r["id"], "status": NOT_GONE})
            r["individuals"] = await db.parties.count_documents({"company_id": cid, "client_company_id": r["id"]})
    return {"clients": out}


async def create(user, body):
    need_boss(user)
    cid, data = user["company_id"], clean(body)
    await same_name(cid, data["name"])
    uid, name = actor(user)
    row = {"id": str(uuid.uuid4()), "company_id": cid, **data, "portal_name": data["portal_name"] or data["name"],
           "created_at": now(), "created_by": uid, "updated_at": now(), "updated_by": uid}
    await clients.insert_one({**row})
    await create_audit_log(cid, "client_companies", row["id"], "create", uid, name, after_data={k: row[k] for k in MASTER})
    return {"message": f"'{row['name']}' ban gayi", "client": shown(row, True)}


async def update(user, client_id, body):
    need_boss(user)
    cid, data = user["company_id"], clean(body)
    before = await client_of(cid, client_id)
    await same_name(cid, data["name"], client_id)
    data["portal_name"] = data["portal_name"] or data["name"]
    uid, name = actor(user)
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {**data, "updated_at": now(), "updated_by": uid}})
    await create_audit_log(cid, "client_companies", client_id, "update", uid, name,
                           before_data={k: before.get(k) for k in MASTER}, after_data=data)
    note = " · iska portal ab band hai" if data["status"] == "inactive" and before.get("status") != "inactive" else ""
    return {"message": f"'{data['name']}' badal gayi{note}"}


async def remove(user, client_id):
    need_boss(user)
    cid = user["company_id"]
    row = await client_of(cid, client_id)
    used = (await db.sites.count_documents({"company_id": cid, "client_company_id": client_id, "status": NOT_GONE}),
            await db.parties.count_documents({"company_id": cid, "client_company_id": client_id}))
    if any(used):
        raise HTTPException(409, f"'{row['name']}' se {used[0]} site aur {used[1]} Individual jude hain. Pehle unse client hatao.")
    from .store import keys, sessions
    uid, name = actor(user)
    await create_audit_log(cid, "client_companies", client_id, "delete", uid, name, before_data={k: row.get(k) for k in MASTER})
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {"deleted": True, "is_deleted": True, "deleted_at": now(),
                                                                             "deleted_by": uid, "portal.enabled": False}})
    await keys.update_many({"company_id": cid, "client_id": client_id, "revoked_at": None}, {"$set": {"revoked_at": now()}})
    await sessions.update_many({"company_id": cid, "client_id": client_id, "status": "open"}, {"$set": {"status": "closed", "closed_at": now()}})
    return {"message": f"'{row['name']}' hata di"}


async def tag(user, kind, record_id, body):
    """Put / change / remove the client on one site or Individual. Owner / Super Admin only; History keeps every change."""
    need_boss(user)
    if kind not in TAGGED:
        raise HTTPException(404, "Sirf site ya Individual par client lagta hai")
    collection, entity, word = TAGGED[kind]
    cid, wanted = user["company_id"], body.client_id or None
    record = await db[collection].find_one({"company_id": cid, "id": record_id}, {"_id": 0, "id": 1, "name": 1, "client_company_id": 1})
    if not record:
        raise HTTPException(404, f"{word} nahi mila")
    client = await client_of(cid, wanted) if wanted else None
    was = record.get("client_company_id") or None
    if was == wanted:
        return {"message": "Koi badlav nahi", "client_id": wanted}
    uid, name = actor(user)
    change = {"$set": {"client_company_id": wanted, "updated_at": now().isoformat()}} if wanted else {"$unset": {"client_company_id": ""}}
    await db[collection].update_one({"company_id": cid, "id": record_id}, change)
    await create_audit_log(cid, entity, record_id, "update", uid, name, before_data={"client_company_id": was}, after_data={"client_company_id": wanted})
    text = f"'{record['name']}' ab {client['name']} ki" if client else f"'{record['name']}' se client hata"
    return {"message": text, "client_id": wanted}
