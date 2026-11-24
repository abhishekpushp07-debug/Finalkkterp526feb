from datetime import datetime, timezone
import uuid
import re
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from deps import db, raw_db, get_current_user, auth_cache_invalidate
from access_control.catalog import CATALOG, POLICIES
from access_control.service import load_access, validate_keys, ensure_roles, require_super

router = APIRouter(prefix="/api/access-control", tags=["Access Control"])


class AccessSave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role_ids: list[str] = Field(default_factory=list, max_length=100)
    direct_permission_keys: list[str] = Field(default_factory=list, max_length=2000)
    expected_revision: int = Field(ge=0)
    confirm_super_admin: bool = False


class RoleSave(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=80)
    permission_keys: list[str] = Field(default_factory=list, max_length=2000)
    expected_revision: Optional[int] = None


class DataResponse(BaseModel):
    model_config = ConfigDict(extra="allow")


async def admin(user=Depends(get_current_user)):
    require_super(user); return user


@router.get("/me", response_model=DataResponse)
async def my_access(user=Depends(get_current_user)):
    return {"user_id": user["id"], **{k: user.get(k) for k in ("permission_keys", "permissions", "roles", "role_ids", "direct_permission_keys", "is_super_admin", "legacy_access", "access_revision")}}


@router.get("/catalog", response_model=DataResponse)
async def catalogue(user=Depends(admin)):
    return {"permissions": list(CATALOG.values()), "route_coverage": {
        "total": len(POLICIES),
        "protected": sum(p["kind"] == "business" for p in POLICIES.values()),
        "unreviewed": sum(bool(p.get("review_required")) for p in POLICIES.values()),
        "basis": "Exact method/template inventory; not handler/site-scope or full ERP certification"}}


@router.get("/sections", response_model=DataResponse)
async def section_layout(user=Depends(admin)):
    """Section access grid: 18 main sections (each with its parts) x View / Add / Edit / Check / Export, with the keys a tick gives."""
    from access_control.sections import layout
    return {"sections": layout()}


@router.get("/matrix", response_model=DataResponse)
async def who_has_what(user=Depends(admin)):
    """Kiske paas kya hai: every approved employee x every section, from the access that is really in force."""
    from access_control.sections import ticks, COLUMNS
    people = await db.users.find({"company_id": user["company_id"], "status": "approved", "ca_only": {"$ne": True}}, {"_id": 0, "password_hash": 0}).sort("name", 1).to_list(2000)
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)}
    rows = []
    for person in people:
        access = await load_access(raw_db, person)
        boss = bool(access["is_super_admin"] or person.get("is_owner"))
        own = person.get("assigned_site_ids") or []
        rows.append({"user_id": person["id"], "name": person.get("name", ""), "phone": person.get("phone", ""), "all_access": boss,
                     "roles": [r["name"] for r in access.get("roles") or []], "legacy_access": bool(access.get("legacy_access")),
                     "sites": "Sab sites" if boss or not own else ", ".join(sites.get(s, "?") for s in own),
                     "sections": ticks(access["permission_keys"]) if not boss else None})
    return {"columns": list(COLUMNS), "employees": rows}


@router.get("/users", response_model=DataResponse)
async def users(search: str = Query("", max_length=100), after: Optional[str] = None, limit: int = Query(25, ge=1, le=100), user=Depends(admin)):
    q = {"company_id": user["company_id"], "ca_only": {"$ne": True}}   # a CA's sign-in is managed only from Audit (CA) > Share with CA
    if search: q["name"] = {"$regex": re.escape(search), "$options": "i"}
    if after: q["id"] = {"$gt": after}
    rows = await db.users.find(q, {"_id": 0, "id": 1, "name": 1, "phone": 1, "status": 1, "is_owner": 1, "access_revision": 1}).sort("id", 1).limit(limit + 1).to_list(limit + 1)
    more, rows = len(rows) > limit, rows[:limit]
    return {"users": rows, "next_cursor": rows[-1]["id"] if more else None}


@router.get("/users/{user_id}", response_model=DataResponse)
async def user_access(user_id: str, user=Depends(admin)):
    target = await db.users.find_one({"id": user_id, "company_id": user["company_id"]}, {"_id": 0, "password_hash": 0})
    if not target: raise HTTPException(404, "User not found")
    return {"user": {k: target.get(k) for k in ("id", "name", "status", "is_owner", "assigned_site_ids")}, **await load_access(raw_db, target)}


@router.put("/users/{user_id}", response_model=DataResponse)
async def save_access(user_id: str, request: AccessSave, user=Depends(admin)):
    cid = user["company_id"]
    target = await db.users.find_one({"id": user_id, "company_id": cid}, {"_id": 0})
    if not target: raise HTTPException(404, "User not found")
    current = await load_access(raw_db, target)
    if current["is_super_admin"]: raise HTTPException(409, "Super Admin access cannot be restricted or reassigned")
    if target.get("access_revision", 0) != request.expected_revision: raise HTTPException(409, "Access changed since this screen loaded; reload before saving")
    keys = validate_keys(request.direct_permission_keys)
    role_ids = sorted(set(request.role_ids))
    roles = await db.roles.find({"company_id": cid, "id": {"$in": role_ids}, "active": True}, {"_id": 0, "id": 1, "protected": 1}).to_list(101)
    if len(roles) != len(role_ids): raise HTTPException(400, "A role is missing, inactive or belongs to another company")
    if any(r.get("protected") for r in roles) and not request.confirm_super_admin: raise HTTPException(409, "Confirm the irreversible protected Super Admin grant")
    now = datetime.now(timezone.utc).isoformat()
    await db.user_has_roles.update_one({"company_id": cid, "user_id": user_id}, {"$set": {"id": f"{cid}:{user_id}:roles", "role_ids": role_ids, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    await db.user_has_direct_permissions.update_one({"company_id": cid, "user_id": user_id}, {"$set": {"id": f"{cid}:{user_id}:grants", "permission_keys": keys, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    fields = {"rbac_version": 2, "updated_at": now}
    # Giving access to a sign-up that is still waiting is the approval: otherwise login keeps saying "pending" (EG9708 incident).
    if target.get("status") == "pending" and (role_ids or keys):
        fields.update({"status": "approved", "approved_by": user["id"], "approved_at": now})
    await db.users.update_one({"id": user_id, "company_id": cid}, {"$set": fields, "$inc": {"access_revision": 1}})
    auth_cache_invalidate(user_id)
    return {"message": "Access saved; effective on the next request", "access_revision": request.expected_revision + 1,
            "status": fields.get("status", target.get("status"))}


@router.get("/roles", response_model=DataResponse)
async def roles(user=Depends(admin)):
    await ensure_roles(raw_db, user["company_id"])
    rows = await db.roles.find({"company_id": user["company_id"]}, {"_id": 0}).sort("name", 1).limit(501).to_list(501)
    if len(rows) > 500: raise HTTPException(409, "Role catalogue exceeds500; archive unused roles")
    grants = await db.role_has_permissions.find({"company_id": user["company_id"]}, {"_id": 0}).limit(501).to_list(501)
    mapped = {g["role_id"]: g.get("permission_keys", []) for g in grants}
    for row in rows: row["permission_keys"] = list(CATALOG) if row.get("protected") else mapped.get(row["id"], [])
    return {"roles": rows}


async def save_role(request, user, role_id=None):
    cid, now = user["company_id"], datetime.now(timezone.utc).isoformat()
    name = request.name.strip()
    existing = await db.roles.find_one({"company_id": cid, "id": role_id}, {"_id": 0}) if role_id else None
    if role_id and not existing: raise HTTPException(404, "Role not found")
    if existing and existing.get("protected"): raise HTTPException(409, "Super Admin role cannot be edited")
    if len(name) < 2 or name.lower() == "super admin": raise HTTPException(400, "Use a distinct role name")
    keys = validate_keys(request.permission_keys)
    if existing and request.expected_revision != existing.get("revision", 1): raise HTTPException(409, "Role changed; reload before saving")
    if await db.roles.find_one({"company_id": cid, "name_key": name.casefold(), "id": {"$ne": role_id}}, {"_id": 0, "id": 1}): raise HTTPException(409, "Role name already exists")
    role_id = role_id or str(uuid.uuid4())
    await db.roles.update_one({"company_id": cid, "id": role_id}, {"$set": {"name": name, "name_key": name.casefold(), "active": True, "updated_at": now}, "$setOnInsert": {"protected": False, "created_at": now}, "$inc": {"revision": 1}}, upsert=True)
    await db.role_has_permissions.update_one({"company_id": cid, "role_id": role_id}, {"$set": {"id": f"{cid}:{role_id}", "permission_keys": keys, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    return {"message": "Role saved", "id": role_id}


@router.post("/roles", response_model=DataResponse)
async def create_role(request: RoleSave, user=Depends(admin)):
    return await save_role(request, user)


@router.put("/roles/{role_id}", response_model=DataResponse)
async def update_role(role_id: str, request: RoleSave, user=Depends(admin)):
    return await save_role(request, user, role_id)


@router.delete("/roles/{role_id}", response_model=DataResponse)
async def delete_role(role_id: str, user=Depends(admin)):
    cid = user["company_id"]
    role = await db.roles.find_one({"company_id": cid, "id": role_id}, {"_id": 0})
    if not role: raise HTTPException(404, "Role not found")
    if role.get("protected"): raise HTTPException(409, "Super Admin role cannot be deleted")
    if await db.user_has_roles.find_one({"company_id": cid, "role_ids": role_id}, {"_id": 0, "user_id": 1}): raise HTTPException(409, "Remove assignments before deleting this role")
    await db.role_has_permissions.delete_one({"company_id": cid, "role_id": role_id})
    await db.roles.delete_one({"company_id": cid, "id": role_id})
    return {"message": "Role deleted"}