"""Live tenant grants. Existing designations are a compatibility bridge only."""
from datetime import datetime, timezone
from fastapi import HTTPException
from .catalog import CATALOG, legacy_keys, aliases_for


async def load_access(db, user):
    cid, uid = user["company_id"], user["id"]
    designation = None
    if user.get("designation_id"):
        designation = await db.designations.find_one({"company_id": cid, "id": user["designation_id"]}, {"_id": 0})
    super_admin = bool(user.get("is_owner"))
    legacy = user.get("rbac_version") != 2
    if legacy and designation and designation.get("name", "").strip().lower() == "super admin":
        super_admin = True
    assignments = await db.user_has_roles.find_one({"company_id": cid, "user_id": uid}, {"_id": 0}) or {}
    role_ids = assignments.get("role_ids", [])
    roles = await db.roles.find({"company_id": cid, "id": {"$in": role_ids}, "active": True}, {"_id": 0}).limit(101).to_list(101) if role_ids else []
    if len(roles) > 100:
        raise HTTPException(409, "Role assignment exceeds supported bound")
    super_admin = super_admin or any(r.get("protected") and r.get("key") == "super_admin" for r in roles)
    grant_rows = await db.role_has_permissions.find({"company_id": cid, "role_id": {"$in": [r["id"] for r in roles]}}, {"_id": 0, "permission_keys": 1}).to_list(100) if roles else []
    direct = await db.user_has_direct_permissions.find_one({"company_id": cid, "user_id": uid}, {"_id": 0}) or {}
    keys = {p for row in grant_rows for p in row.get("permission_keys", [])}
    keys.update(direct.get("permission_keys", []))
    old_codes = (designation or {}).get("permissions", []) if legacy else []
    if legacy:
        keys.update(legacy_keys(old_codes, bool((designation or {}).get("is_admin"))))
    keys.intersection_update(CATALOG)
    if super_admin: keys = set(CATALOG)
    return {"permission_keys": sorted(keys), "permissions": sorted(set(old_codes if legacy else aliases_for(keys))),
        "is_super_admin": super_admin, "is_admin": super_admin or (legacy and bool((designation or {}).get("is_admin"))), "rbac_version": user.get("rbac_version", 1),
        "access_revision": user.get("access_revision", 0), "roles": [{"id": r["id"], "name": r["name"], "protected": r.get("protected", False)} for r in roles],
        "role_ids": [r["id"] for r in roles], "direct_permission_keys": direct.get("permission_keys", []),
        "legacy_access": legacy, "legacy_designation": (designation or {}).get("name"),
        "legacy_is_admin": legacy and bool((designation or {}).get("is_admin"))}


def require_super(user):
    if not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Only Super Admin can manage access or browse the global audit log")


def validate_keys(keys):
    unknown = set(keys) - set(CATALOG)
    if unknown:
        raise HTTPException(400, f"Unknown permission: {sorted(unknown)[0]}")
    if any(CATALOG[key].get("review_required") for key in keys):
        raise HTTPException(409, "New endpoint policy needs review before it can be assigned")
    return sorted(set(keys))


async def ensure_roles(db, cid):
    # Add definitions only; never give default grants to any employee.
    now = datetime.now(timezone.utc).isoformat()
    await db.roles.update_one({"company_id": cid, "key": "super_admin"}, {"$setOnInsert": {
        "id": f"{cid}:super_admin", "name": "Super Admin", "protected": True, "active": True, "revision": 1, "created_at": now}}, upsert=True)


async def protect_user(db, target, actor):
    access = await load_access(db, target)
    if access["is_super_admin"]:
        raise HTTPException(409, "Super Admin access/status/site scope cannot be restricted")