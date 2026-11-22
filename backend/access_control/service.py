"""Live tenant grants. Existing designations are a compatibility bridge only."""
import asyncio
from datetime import datetime, timezone
from fastapi import HTTPException
from .catalog import CATALOG, legacy_keys, aliases_for


async def _none():
    return None


async def _roles_with_grants(db, cid, role_ids):
    """Active roles + their grant rows in one round trip (classic $lookup works on every MongoDB version)."""
    if not role_ids:
        return [], []
    rows = await db.roles.aggregate([
        {"$match": {"company_id": cid, "id": {"$in": role_ids}, "active": True}}, {"$limit": 101},
        {"$lookup": {"from": "role_has_permissions", "localField": "id", "foreignField": "role_id", "as": "_grants"}},
        {"$project": {"_id": 0}}]).to_list(101)
    grants = [g for r in rows for g in r.pop("_grants") if g.get("company_id") == cid][:100]
    return rows, grants


async def fetch_user_access(db, cid, uid):
    """User row (+ its designation), role assignment (+ active roles and their grants) and direct grants,
    keyed only by the token's ids: one concurrent round trip. Same filters/limits as load_access."""
    user_rows, assigned, direct = await asyncio.gather(
        db.users.aggregate([
            {"$match": {"id": uid, "company_id": cid}}, {"$limit": 1}, {"$project": {"_id": 0, "password_hash": 0}},
            {"$lookup": {"from": "designations", "let": {"d": "$designation_id"}, "pipeline": [
                {"$match": {"company_id": cid, "$expr": {"$eq": ["$id", "$$d"]}}}, {"$limit": 1}, {"$project": {"_id": 0}}],
                "as": "_designation"}}]).to_list(1),
        db.user_has_roles.aggregate([
            {"$match": {"company_id": cid, "user_id": uid}}, {"$limit": 1},
            {"$lookup": {"from": "roles", "let": {"ids": {"$ifNull": ["$role_ids", []]}}, "pipeline": [
                {"$match": {"company_id": cid, "active": True, "$expr": {"$in": ["$id", "$$ids"]}}}, {"$limit": 101},
                {"$lookup": {"from": "role_has_permissions", "localField": "id", "foreignField": "role_id", "as": "_grants"}},
                {"$project": {"_id": 0}}], "as": "_roles"}}]).to_list(1),
        db.user_has_direct_permissions.find_one({"company_id": cid, "user_id": uid}, {"_id": 0}))
    user = user_rows[0] if user_rows else None
    designation = None
    if user:
        found = user.pop("_designation", [])
        designation = found[0] if found and user.get("designation_id") else None
    roles = assigned[0].get("_roles", []) if assigned else []
    grants = [g for r in roles for g in r.pop("_grants") if g.get("company_id") == cid][:100]
    return user, (designation, roles, grants, direct or {})


async def load_access(db, user, rows=None):
    # Fresh every request. `rows` = (designation, roles, grants, direct) prefetched by fetch_user_access.
    cid, uid = user["company_id"], user["id"]
    if rows is None:
        assignments, direct = await asyncio.gather(
            db.user_has_roles.find_one({"company_id": cid, "user_id": uid}, {"_id": 0}),
            db.user_has_direct_permissions.find_one({"company_id": cid, "user_id": uid}, {"_id": 0}))
        designation, (roles, grant_rows) = await asyncio.gather(
            db.designations.find_one({"company_id": cid, "id": user["designation_id"]}, {"_id": 0}) if user.get("designation_id") else _none(),
            _roles_with_grants(db, cid, (assignments or {}).get("role_ids", [])))
        direct = direct or {}
    else:
        designation, roles, grant_rows, direct = rows
    super_admin = bool(user.get("is_owner"))
    legacy = user.get("rbac_version") != 2
    if legacy and designation and designation.get("name", "").strip().lower() == "super admin":
        super_admin = True
    if len(roles) > 100:
        raise HTTPException(409, "Role assignment exceeds supported bound")
    super_admin = super_admin or any(r.get("protected") and r.get("key") == "super_admin" for r in roles)
    keys = {p for row in grant_rows for p in row.get("permission_keys", [])}
    keys.update(direct.get("permission_keys", []))
    old_codes = (designation or {}).get("permissions", []) if legacy else []
    if legacy:
        keys.update(legacy_keys(old_codes, bool((designation or {}).get("is_admin"))))
    keys.intersection_update(CATALOG)
    drive_ticked = super_admin or "operations.drive.view" in keys   # ticked in Role Access, not the everyone-may-see base right
    if super_admin: keys = set(CATALOG)
    else:
        from .sections import implied_keys
        keys.update(implied_keys(keys))
    return {"permission_keys": sorted(keys), "permissions": sorted(set(old_codes if legacy else aliases_for(keys))),
        "is_super_admin": super_admin, "is_admin": super_admin or (legacy and bool((designation or {}).get("is_admin"))), "rbac_version": user.get("rbac_version", 1),
        "access_revision": user.get("access_revision", 0), "roles": [{"id": r["id"], "name": r["name"], "protected": r.get("protected", False)} for r in roles],
        "role_ids": [r["id"] for r in roles], "direct_permission_keys": direct.get("permission_keys", []),
        "legacy_access": legacy, "legacy_designation": (designation or {}).get("name"), "drive_view_ticked": drive_ticked,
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