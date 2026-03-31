"""
Factory Reset — Nuclear cleanup endpoint.
Deletes ALL business data while preserving app structure, indexes, and specified users.
"""
import os
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from deps import db, get_current_user

router = APIRouter(prefix="/api", tags=["Admin"])
logger = logging.getLogger("erp.admin")

# Collections that need selective cleanup (keep specific company's data)
SYSTEM_COLLECTIONS = {"companies", "users", "designations", "permissions"}

# Collections to skip entirely (system internals)
SKIP_COLLECTIONS = {"system.profile", "system.sessions"}

CONFIRMATION_TOKEN = "FACTORY-RESET-CONFIRM-DELETE-ALL"


class FactoryResetRequest(BaseModel):
    confirm: str
    preserve_company_code: str = "KK5524"
    preserve_phones: list = ["7004186276", "9000000001"]


@router.post("/admin/factory-reset")
async def factory_reset(req: FactoryResetRequest, user: dict = Depends(get_current_user)):
    """
    Nuclear option: Delete ALL business data.
    Preserves: specified company, its users, designations, permissions, and ALL indexes.
    """
    # Safety checks
    if not user.get("is_admin") and not user.get("is_owner"):
        raise HTTPException(403, "Only admin/owner can perform factory reset")
    if req.confirm != CONFIRMATION_TOKEN:
        raise HTTPException(400, f"Invalid confirmation. Send confirm='{CONFIRMATION_TOKEN}'")

    started = datetime.now(timezone.utc)
    results = {"preserved": {}, "deleted": {}, "errors": []}

    # Step 1: Find the company to preserve
    company = await db.companies.find_one({"code": req.preserve_company_code}, {"_id": 0})
    if not company:
        raise HTTPException(404, f"Company {req.preserve_company_code} not found")
    company_id = company["id"]

    # Step 2: Clean SYSTEM collections (selective)
    # 2a: Delete all companies except the preserved one
    r = await db.companies.delete_many({"id": {"$ne": company_id}})
    results["deleted"]["companies"] = r.deleted_count
    results["preserved"]["companies"] = 1

    # 2b: Delete all users except preserved phones in this company
    r = await db.users.delete_many({
        "$or": [
            {"company_id": {"$ne": company_id}},
            {"company_id": company_id, "phone": {"$nin": req.preserve_phones}}
        ]
    })
    results["deleted"]["users"] = r.deleted_count
    kept = await db.users.count_documents({})
    results["preserved"]["users"] = kept

    # 2c: Delete designations from other companies
    r = await db.designations.delete_many({"company_id": {"$ne": company_id}})
    results["deleted"]["designations"] = r.deleted_count
    kept = await db.designations.count_documents({})
    results["preserved"]["designations"] = kept

    # 2d: Delete permissions from other companies' users
    remaining_user_ids = [u["id"] async for u in db.users.find({}, {"_id": 0, "id": 1})]
    if remaining_user_ids:
        r = await db.permissions.delete_many({"user_id": {"$nin": remaining_user_ids}})
    else:
        r = await db.permissions.delete_many({})
    results["deleted"]["permissions"] = r.deleted_count

    # Step 3: Purge ALL business collections (delete_many preserves indexes)
    all_collections = await db.list_collection_names()
    for coll_name in sorted(all_collections):
        if coll_name in SYSTEM_COLLECTIONS or coll_name in SKIP_COLLECTIONS:
            continue
        try:
            coll = db[coll_name]
            count_before = await coll.count_documents({})
            if count_before > 0:
                r = await coll.delete_many({})
                results["deleted"][coll_name] = r.deleted_count
            else:
                results["deleted"][coll_name] = 0
        except Exception as e:
            results["errors"].append({"collection": coll_name, "error": str(e)})

    # Step 4: Verify indexes are intact
    index_check = {}
    for coll_name in all_collections:
        if coll_name in SKIP_COLLECTIONS:
            continue
        try:
            indexes = await db[coll_name].index_information()
            index_check[coll_name] = len(indexes)
        except Exception:
            pass
    results["indexes_intact"] = index_check

    finished = datetime.now(timezone.utc)
    total_deleted = sum(v for v in results["deleted"].values() if isinstance(v, int))

    summary = {
        "status": "success" if not results["errors"] else "partial",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_s": round((finished - started).total_seconds(), 2),
        "total_deleted": total_deleted,
        "preserved_company": {"code": req.preserve_company_code, "id": company_id, "name": company.get("name")},
        "preserved_users": req.preserve_phones,
        "collections_cleaned": len([k for k, v in results["deleted"].items() if v > 0]),
        "indexes_intact_count": sum(results["indexes_intact"].values()),
        "details": results,
    }

    logger.warning(f"FACTORY_RESET|by={user.get('phone')}|deleted={total_deleted}|company={req.preserve_company_code}")
    return summary


@router.get("/admin/factory-reset/preview")
async def factory_reset_preview(user: dict = Depends(get_current_user)):
    """Preview what would be deleted without actually deleting."""
    if not user.get("is_admin") and not user.get("is_owner"):
        raise HTTPException(403, "Only admin/owner can preview factory reset")

    all_collections = await db.list_collection_names()
    preview = {"collections": {}, "total_docs": 0}

    for coll_name in sorted(all_collections):
        if coll_name in SKIP_COLLECTIONS:
            continue
        count = await db[coll_name].count_documents({})
        action = "selective_clean" if coll_name in SYSTEM_COLLECTIONS else "full_purge"
        preview["collections"][coll_name] = {"count": count, "action": action}
        if action == "full_purge":
            preview["total_docs"] += count

    return preview
