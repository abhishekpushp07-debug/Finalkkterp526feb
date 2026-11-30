"""Owner-only reset of one company's entries and masters (user request 2026-11-15). A safety backup is taken first (Backups & Restore).

Kept: the company, logins, roles/permissions/designations, settings, type masters (party/payment/bill types),
templates, the OFFICE site with its project, and support/platform records. Everything else stored under the
company's id — in any collection, including ones added later — is deleted. Runs inside the business command
lock so no save can interleave; deletes use the raw database because the owner chose no recovery copy.
"""
import asyncio
import hmac
import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from deps import raw_db, get_current_user, create_audit_log

router = APIRouter(prefix="/api/admin/company-reset", tags=["Company Reset"])

KEEP = {
    "companies", "users", "user_pins", "company_emergency", "owner_app_links", "security_code_guard",
    "roles", "role_has_permissions", "user_has_roles", "user_has_direct_permissions",
    "permissions", "designations", "user_settings", "profit_settings", "party_types", "payment_types", "bill_types",
    "salary_templates", "wp_templates", "business_locks", "business_read_versions", "report_versions",
    "ceo_support_tickets", "ceo_broadcasts", "ceo_audit_logs", "backup_logs", "backup_records", "ci_runs", "company_reset_attempts",
}
CONFIRM_WORD = "DELETE"
MAX_PIN_FAILURES, PIN_LOCK_MINUTES = 5, 30
INTERNAL = {"business_commands", "daily_summary"}  # save journal and dashboard cache: deleted, not listed


class ResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_code: str
    confirm_text: str
    pin: str


def require_owner(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the company owner can reset company data")


async def check_pin(cid, pin):
    expected = os.environ.get("COMPANY_RESET_PIN")
    if not expected:
        raise HTTPException(503, "Reset is locked: the reset PIN is not set up")
    now = datetime.now(timezone.utc)
    state = await raw_db.company_reset_attempts.find_one({"_id": cid}) or {}
    if state.get("locked_until") and state["locked_until"] > now.isoformat():
        raise HTTPException(429, "Too many wrong PINs; reset is locked for a while")
    if hmac.compare_digest(pin.strip().encode(), expected.strip().encode()):
        await raw_db.company_reset_attempts.delete_one({"_id": cid})
        return
    failures = state.get("failures", 0) + 1
    locked = (now + timedelta(minutes=PIN_LOCK_MINUTES)).isoformat() if failures >= MAX_PIN_FAILURES else None
    await raw_db.company_reset_attempts.update_one({"_id": cid}, {"$set": {"failures": 0 if locked else failures, "locked_until": locked,
                                                                             "last_failed_at": now.isoformat()}}, upsert=True)
    if locked:
        raise HTTPException(429, f"Too many wrong PINs; reset is locked for {PIN_LOCK_MINUTES} minutes")
    raise HTTPException(403, f"Wrong PIN; {MAX_PIN_FAILURES - failures} tries left")


async def plan(cid):
    offices = await raw_db.sites.find({"company_id": cid, "is_office": True}, {"_id": 0, "id": 1, "project_id": 1}).to_list(None)
    keep_sites = [s["id"] for s in offices]
    keep_projects = [s["project_id"] for s in offices if s.get("project_id")]
    queries = {}
    for name in sorted(await raw_db.list_collection_names()):
        if name in KEEP or name.startswith("system."):
            continue
        query = {"company_id": cid}
        if name == "sites":
            query["id"] = {"$nin": keep_sites}
        elif name == "projects":
            query["id"] = {"$nin": keep_projects}
        elif name == "wp_stage":
            query["$nor"] = [{"site_id": {"$in": keep_sites}, "is_system": True}]  # the OFFICE site's own default stage
        elif name == "audit_logs":
            query["action"] = {"$ne": "company_data_reset"}  # keep the trail of resets themselves
        queries[name] = query
    return queries, keep_sites


async def each(queries, run):
    gate = asyncio.Semaphore(12)

    async def one(name, query):
        async with gate:
            return name, await run(raw_db[name], query)
    return {name: n for name, n in await asyncio.gather(*(one(k, q) for k, q in queries.items())) if n}


async def counts(queries):
    return await each({k: q for k, q in queries.items() if k not in INTERNAL}, lambda c, q: c.count_documents(q))


@router.get("/preview")
async def reset_preview(user: dict = Depends(get_current_user)):
    require_owner(user)
    company = await raw_db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1, "code": 1})
    queries, _ = await plan(user["company_id"])
    found = await counts(queries)
    return {"company": company, "to_delete": found, "total": sum(found.values()), "confirm_word": CONFIRM_WORD,
            "pin_ready": bool(os.environ.get("COMPANY_RESET_PIN")),
            "kept": ["company", "logins and roles", "settings", "party/payment/bill types", "templates", "OFFICE site"]}


@router.post("")
async def reset_company(req: ResetRequest, user: dict = Depends(get_current_user)):
    require_owner(user)
    cid = user["company_id"]
    company = await raw_db.companies.find_one({"id": cid}, {"_id": 0, "name": 1, "code": 1})
    if not company or req.company_code.strip().upper() != company["code"].upper():
        raise HTTPException(400, "Company code does not match")
    if req.confirm_text.strip() != CONFIRM_WORD:
        raise HTTPException(400, f"Type {CONFIRM_WORD} to confirm")
    await check_pin(cid, req.pin)
    from business_commands.context import request_context
    command_id = (request_context.get() or {}).get("command_id")
    from backup_service import create_backup
    try:  # safety copy first (restorable from Backups & Restore); the owner's reset still runs if it cannot be saved
        safety = await create_backup(cid, "pre_reset", user, own_command=command_id, note="Taken automatically before Reset Company Data")
        safety_note = {"safety_backup_id": safety["id"], "safety_backup_status": safety["status"]}
    except Exception as error:
        safety_note = {"safety_backup_id": None, "safety_backup_status": f"failed: {getattr(error, 'detail', error)}"}
    queries, keep_sites = await plan(cid)
    if command_id and "business_commands" in queries:
        queries["business_commands"]["_id"] = {"$ne": command_id}

    async def wipe(collection, query):
        return (await collection.delete_many(query)).deleted_count
    deleted = await each(queries, wipe)
    async for member in raw_db.users.find({"company_id": cid, "is_owner": {"$ne": True}}, {"_id": 0, "id": 1, "assigned_site_ids": 1}):
        sites = [s for s in member.get("assigned_site_ids") or [] if s in keep_sites]
        if sites != (member.get("assigned_site_ids") or []):
            await raw_db.users.update_one({"id": member["id"]}, {"$set": {"assigned_site_ids": sites}, "$inc": {"access_revision": 1}})
    from routers.work_programme import ensure_unstaged
    for site_id in keep_sites:
        await ensure_unstaged(cid, site_id, user["id"])
    await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}}, upsert=True)
    await raw_db.report_versions.update_one({"_id": "bank-book"}, {"$inc": {"revision": 1}}, upsert=True)
    total = sum(deleted.values())
    await create_audit_log(cid, "company", cid, "company_data_reset", user["id"], user.get("name", ""),
                           after_data={"deleted_total": total, "deleted": deleted})
    return {"status": "reset", "company": company, "deleted": deleted, "deleted_total": total, **safety_note,
            "finished_at": datetime.now(timezone.utc).isoformat()}
