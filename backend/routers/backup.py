"""Backups & Restore (owner = Super Admin of the company). Daily automatic copies, manual copies, recovery checks,
module-wise comparison, one-button restore with an automatic safety copy (undo), and readable Excel of all entries."""
from collections import OrderedDict
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

import backup_service as svc
import data_workbook
from backup_store import key_fingerprint
from deps import create_audit_log, get_current_user, raw_db, require_ceo

router = APIRouter(prefix="/api/admin/backups", tags=["Backup & Restore"])
ceo_router = APIRouter(prefix="/api/ceo/backups", tags=["CEO Backups"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
RETENTION = "Every backup is kept for the last 30 days, then removed automatically"


class RestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm_text: Literal["RESTORE"]


def require_owner(user, what="do this"):
    if not user.get("is_owner"):
        raise HTTPException(403, f"Only the company owner (Super Admin) can {what}")


def require_admin(user):
    if not any(user.get(k) for k in ("is_owner", "is_admin", "is_super_admin")):
        raise HTTPException(403, "Only company administrators can view backups")


def command_id():
    from business_commands.context import request_context
    return (request_context.get() or {}).get("command_id")


def segment(day, today):
    d = datetime.fromisoformat(day).date()
    age = (today - d).days
    if age == 0:
        return "Today"
    if age == 1:
        return "Yesterday"
    if age < 7:
        return "This week"
    return d.strftime("%B %Y")


async def records(cid, limit=400):
    return await raw_db.backup_records.find({"company_id": cid, "expired": False}).sort("created_at", -1).limit(limit).to_list(limit)


def xlsx(data, name):
    return Response(data, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("")
async def backup_health(user: dict = Depends(get_current_user)):
    require_admin(user)
    cid = user["company_id"]
    rows = await records(cid, 60)
    latest = rows[0] if rows else None
    daily = next((r for r in rows if r["kind"] == "daily"), None)
    checked = next((r for r in rows if r.get("last_check")), None)
    late = not daily or datetime.fromisoformat(daily["created_at"]) < svc.now_utc() - timedelta(hours=26)
    ready = bool(key_fingerprint())
    ok = bool(latest and latest["status"] == "ready")
    status = ("setup_required" if not ready else "no_backup" if not latest else "protected" if ok and not late
              else "first_run" if ok and not daily else "attention")
    message = {"setup_required": "Backup encryption key is missing on this server; backups are paused.",
               "protected": "Your data is copied every night and kept safely on the server and off-server.",
               "no_backup": "No backup yet. Take your first backup now; automatic nightly copies run every night at 2:00 AM IST.",
               "first_run": "The first automatic nightly backup runs at 2:00 AM IST. Until then your latest backup below is your recovery point.",
               "attention": "The latest backup needs attention — see the list below or take a backup now."}[status]
    return {"status": status, "message": message, "automated_daily_backup": ready, "schedule": "Every night at 2:00 AM IST",
            "next_run_at": svc.next_daily_run(), "last_backup": svc.public(latest), "last_daily_backup": svc.public(daily), "daily_late": late,
            "server_copy_ok": bool(latest and latest.get("local_ok")), "off_server_verified": bool(latest and latest.get("remote_verified")),
            "last_check": (checked or {}).get("last_check"), "last_check_backup_id": (checked or {}).get("id"),
            "can_manage": bool(user.get("is_owner")), "retention": RETENTION,
            "totals": {"backups": len(rows), "size_bytes": sum(r.get("size_bytes", 0) for r in rows)}}


@router.get("/list")
async def backup_list(user: dict = Depends(get_current_user)):
    require_admin(user)
    today = datetime.fromisoformat(svc.ist_day()).date()
    groups = OrderedDict()
    for r in await records(user["company_id"]):
        groups.setdefault(segment(r["day"], today), []).append(svc.public(r))
    return {"segments": [{"label": k, "backups": v} for k, v in groups.items()]}


@router.get("/live/excel")
async def live_excel(user: dict = Depends(get_current_user)):
    require_owner(user, "download all company data")
    cid = user["company_id"]
    docs = await svc.read_company(cid)
    company = (docs.get("companies") or [{}])[0]
    data = data_workbook.build(docs, company, f"Live data as of {datetime.now(svc.IST).strftime('%d %b %Y, %I:%M %p IST')}")
    await create_audit_log(cid, "company", cid, "company_data_exported", user["id"], user.get("name", ""), after_data={"source": "live"})
    return xlsx(data, f"SitePe_{company.get('code', 'company')}_all_entries_{svc.ist_day()}.xlsx")


@router.get("/{backup_id}")
async def backup_detail(backup_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    cid = user["company_id"]
    record = await svc.get_record(cid, backup_id)
    return {"backup": svc.public(record), "comparison": svc.comparison(record["counts"], await svc.current_counts(cid)),
            "kept_on_restore": ["Logins & passwords", "Roles & permissions", "Designations", "History (audit log)", "Company profile"]}


@router.post("/run")
async def run_backup_now(user: dict = Depends(get_current_user)):
    require_owner(user, "take a backup")
    record = await svc.create_backup(user["company_id"], "manual", user, own_command=command_id())
    await svc.apply_retention(user["company_id"])
    if record["status"] == "failed":
        raise HTTPException(503, "Backup could not be saved: " + "; ".join(record["errors"]))
    return {"backup": svc.public(record)}


@router.post("/{backup_id}/verify")
async def verify_backup(backup_id: str, user: dict = Depends(get_current_user)):
    require_owner(user, "check backups")
    record = await svc.get_record(user["company_id"], backup_id)
    return {"check": await svc.verify(record)}


@router.post("/{backup_id}/restore")
async def restore_backup(backup_id: str, req: RestoreRequest, user: dict = Depends(get_current_user)):
    require_owner(user, "restore company data")
    cid = user["company_id"]
    target = await svc.get_record(cid, backup_id)
    kind = "pre_undo" if target.get("undo_for") else "pre_restore"
    result = await svc.restore(cid, backup_id, user, command_id(), kind=kind)
    await create_audit_log(cid, "company", cid, "company_data_restored", user["id"], user.get("name", ""),
                           after_data={k: result["event"][k] for k in ("backup_id", "safety_backup_id", "records", "check_passed", "opened_from")})
    result.pop("event")
    return result


@router.get("/{backup_id}/excel")
async def backup_excel(backup_id: str, user: dict = Depends(get_current_user)):
    require_owner(user, "download backups")
    cid = user["company_id"]
    record = await svc.get_record(cid, backup_id)
    manifest, docs, _ = await svc.load(record)
    company = (docs.get("companies") or [{}])[0]
    when = datetime.fromisoformat(record["created_at"]).astimezone(svc.IST)
    data = data_workbook.build(docs, company, f"Backup of {when.strftime('%d %b %Y, %I:%M %p IST')} ({svc.KIND_LABELS.get(record['kind'])})")
    return xlsx(data, f"SitePe_{company.get('code', 'company')}_backup_{when.strftime('%Y-%m-%d_%H%M')}.xlsx")


@router.get("/{backup_id}/file")
async def backup_file(backup_id: str, user: dict = Depends(get_current_user)):
    """Full data file: every record of the backup, restorable later through the upload button."""
    require_owner(user, "download backups")
    cid = user["company_id"]
    record = await svc.get_record(cid, backup_id)
    plain, _ = await svc.open_plain(record)
    when = datetime.fromisoformat(record["created_at"]).astimezone(svc.IST)
    code = (await raw_db.companies.find_one({"id": cid}, {"_id": 0, "code": 1}) or {}).get("code", "company")
    await create_audit_log(cid, "company", cid, "company_backup_file_downloaded", user["id"], user.get("name", ""), after_data={"backup_id": backup_id})
    return Response(plain, media_type="application/gzip",
                    headers={"Content-Disposition": f'attachment; filename="SitePe_{code}_full_backup_{when.strftime("%Y-%m-%d_%H%M")}.json.gz"'})


@router.post("/import")
async def import_backup_file(request: Request, user: dict = Depends(get_current_user)):
    require_owner(user, "upload a backup file")
    try:
        content_length = int(request.headers.get("content-length", "0"))
    except ValueError:
        raise HTTPException(400, "Invalid Content-Length") from None
    if content_length < 0:
        raise HTTPException(400, "Invalid Content-Length")
    if content_length > svc.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "This file is too large to be a SitePe backup")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > svc.MAX_UPLOAD_BYTES:
            raise HTTPException(413, "This file is too large to be a SitePe backup")
        data.extend(chunk)
    record = await svc.import_file(user["company_id"], data, user)
    await svc.apply_retention(user["company_id"])
    if record["status"] == "failed":
        raise HTTPException(503, "Backup file could not be saved: " + "; ".join(record["errors"]))
    await create_audit_log(user["company_id"], "company", user["company_id"], "company_backup_file_uploaded", user["id"], user.get("name", ""),
                           after_data={"backup_id": record["id"], "records": record["total_records"]})
    return {"backup": svc.public(record)}


@ceo_router.get("")
async def ceo_backup_overview(_: dict = Depends(require_ceo)):
    """Platform view: is every company protected? No company data is returned."""
    out = []
    async for company in raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1, "name": 1}):
        latest = await raw_db.backup_records.find_one({"company_id": company["id"], "expired": False}, sort=[("created_at", -1)])
        count = await raw_db.backup_records.count_documents({"company_id": company["id"], "expired": False})
        out.append({**company, "backups": count, "last_backup_at": (latest or {}).get("created_at"), "last_status": (latest or {}).get("status"),
                    "off_server_verified": bool((latest or {}).get("remote_verified")), "size_bytes": (latest or {}).get("size_bytes", 0)})
    last_run = await raw_db.backup_runs.find_one({}, sort=[("started_at", -1)])
    return {"companies": out, "next_run_at": svc.next_daily_run(),
            "last_run": {k: (last_run or {}).get(k) for k in ("started_at", "finished_at", "day")} if last_run else None}
