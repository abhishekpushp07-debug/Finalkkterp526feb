"""Monthly lender statements API. Statements are made automatically on the 1st for last month (saved as PDF + Excel on this
server and off-server); any month can be viewed live, downloaded, or re-made after back-dated entries."""
import asyncio
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

import backup_store as store
import statement_files as files
from deps import get_current_user, raw_db
from lender_statements import IST, generated_stamp, month_bounds, month_label, month_statements, previous_month
from transaction_queries import site_scope

router = APIRouter(prefix="/api/lender-statements", tags=["Lender Statements"])
LOCAL = Path("/app/backups/statements")
TYPES = {"pdf": "application/pdf", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def full_scope(user):
    return not site_scope(user)


def file_name(data, loan, ext):
    code = data["company"].get("code") or "Company"
    who = f"{loan['lender']}_{loan['loan_no']}" if loan else "All_loans"
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in who)
    return f"Lender_Statement_{code}_{data['month']}_{safe}.{ext}"


async def saved(cid, month):
    return await raw_db.lender_statements.find_one({"_id": f"{cid}:{month}"})


async def keep(cid, month, version, key, blob, ext):
    path = LOCAL / cid / month / f"v{version}" / f"{key}.{ext}"
    await asyncio.to_thread(store.write_local, path, blob)
    entry = {"local": str(path), "sha256": store.sha256(blob), "size": len(blob), "remote": None}
    try:
        entry["remote"] = await store.put_file(f"{store.APP_PREFIX}/statements/{cid}/{month}/v{version}/{key}.{ext}", blob, TYPES[ext])
    except store.BackupStoreError as error:
        entry["remote_error"] = str(error)
    return entry


async def save_month(cid, month, mode, actor=None):
    data = await month_statements(cid, month)
    prior = await saved(cid, month)
    version = (prior or {}).get("version", 0) + 1
    meta = {"generated_at": generated_stamp(), "mode": mode}
    stored = {}
    if data["loans"]:
        stored["all"] = {"pdf": await keep(cid, month, version, "all", files.pdf(data, None, meta), "pdf"),
                         "xlsx": await keep(cid, month, version, "all", files.xlsx(data, None, meta), "xlsx")}
        for loan in data["loans"]:
            stored[loan["loan_id"]] = {"pdf": await keep(cid, month, version, loan["loan_id"], files.pdf(data, loan["loan_id"], meta), "pdf"),
                                       "xlsx": await keep(cid, month, version, loan["loan_id"], files.xlsx(data, loan["loan_id"], meta), "xlsx")}
    history = ((prior or {}).get("history") or []) + ([{k: prior[k] for k in ("version", "generated_at", "mode", "hash")}] if prior else [])
    record = {"_id": f"{cid}:{month}", "company_id": cid, "month": month, "label": data["label"], "version": version, **meta,
              "by": (actor or {}).get("name") or "Automatic", "hash": data["hash"], "totals": data["totals"],
              "loans": [{"loan_id": l["loan_id"], "loan_no": l["loan_no"], "lender": l["lender"]} for l in data["loans"]],
              "files": stored, "history": history[-12:]}
    await raw_db.lender_statements.replace_one({"_id": record["_id"]}, record, upsert=True)
    return record, data


def info(record, current_hash=None):
    if not record:
        return None
    return {k: record.get(k) for k in ("month", "version", "generated_at", "mode", "by", "hash")} | {
        "changed_since": bool(current_hash and current_hash != record.get("hash")), "files_ready": bool(record.get("files")),
        "off_server": all(v.get("remote") for f in (record.get("files") or {}).values() for v in f.values()) if record.get("files") else False}


async def read_saved(entry):
    blob = await asyncio.to_thread(store.read_local, entry.get("local"))
    if blob and store.sha256(blob) == entry["sha256"]:
        return blob
    if entry.get("remote"):
        blob = await store.get_file(entry["remote"])
        if store.sha256(blob) == entry["sha256"]:
            return blob
    raise HTTPException(409, "Saved statement file could not be read; download the current figures instead")


@router.get("/months")
async def months(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    first = await raw_db.loans_v2.find_one({"company_id": cid, **site_scope(user)}, {"_id": 0, "start_date": 1}, sort=[("start_date", 1)])
    today = datetime.now(IST).date()
    records = {r["month"]: r for r in await raw_db.lender_statements.find({"company_id": cid}, {"history": 0}).to_list(500)}
    out = []
    if first:
        cursor = date.fromisoformat(first["start_date"]).replace(day=1)
        while cursor <= today:
            m = cursor.strftime("%Y-%m")
            r = records.get(m)
            out.append({"month": m, "label": month_label(m), "in_progress": cursor.year == today.year and cursor.month == today.month,
                        "saved": bool(r and r.get("files")), "generated_at": (r or {}).get("generated_at"), "mode": (r or {}).get("mode"),
                        "closing_owed": ((r or {}).get("totals") or {}).get("closing_owed")})
            cursor = date(cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1)
    return {"months": list(reversed(out)), "auto_month": previous_month(), "schedule": "Made automatically on the 1st of every month at 2:30 AM IST",
            "full_company": full_scope(user)}


@router.get("/{month}")
async def month_view(month: str, user: dict = Depends(get_current_user)):
    month_bounds(month)
    data = await month_statements(user["company_id"], month, site_scope(user))
    record = await saved(user["company_id"], month) if full_scope(user) else None
    return {**data, "saved": info(record, data["hash"]), "can_regenerate": full_scope(user) and not data["in_progress"]}


async def deliver(month, user, loan_id, ext, as_made):
    month_bounds(month)
    cid = user["company_id"]
    data = await month_statements(cid, month, site_scope(user))
    loan = next((l for l in data["loans"] if l["loan_id"] == loan_id), None) if loan_id else None
    if loan_id and not loan:
        raise HTTPException(404, "This loan has no statement for that month")
    if not loan_id and not data["loans"]:
        raise HTTPException(404, "No loans were running in that month")
    record = await saved(cid, month) if full_scope(user) else None
    entry = ((record or {}).get("files") or {}).get(loan_id or "all", {}).get(ext)
    if entry and (as_made or record["hash"] == data["hash"]):
        blob = await read_saved(entry)
    else:
        if as_made:
            raise HTTPException(404, "No saved statement for that month yet")
        meta = {"generated_at": generated_stamp(), "mode": "live"}
        blob = (files.pdf if ext == "pdf" else files.xlsx)(data, loan_id, meta)
    return Response(blob, media_type=TYPES[ext], headers={"Content-Disposition": f'attachment; filename="{file_name(data, loan, ext)}"'})


@router.get("/{month}/pdf")
async def month_pdf(month: str, loan_id: str | None = None, as_made: bool = Query(False), user: dict = Depends(get_current_user)):
    return await deliver(month, user, loan_id, "pdf", as_made)


@router.get("/{month}/excel")
async def month_excel(month: str, loan_id: str | None = None, as_made: bool = Query(False), user: dict = Depends(get_current_user)):
    return await deliver(month, user, loan_id, "xlsx", as_made)


@router.post("/{month}/regenerate")
async def regenerate(month: str, user: dict = Depends(get_current_user)):
    start, end = month_bounds(month)
    if not full_scope(user):
        raise HTTPException(403, "Only users who can see every site can re-make company statements")
    if end >= datetime.now(IST).date():
        raise HTTPException(409, "This month is still running; statements are made after it ends")
    record, data = await save_month(user["company_id"], month, "manual", user)
    return {"saved": info(record, data["hash"]), "totals": data["totals"]}


async def run_monthly(run_id):
    """Cron work: last month's statements for every company with loans, once (re-delivery safe; a missed 1st is caught next night)."""
    if await raw_db.statement_runs.find_one({"_id": run_id}):
        return
    month = previous_month()
    run = {"_id": run_id, "month": month, "started_at": generated_stamp(), "results": []}
    await raw_db.statement_runs.insert_one(run)
    async for company in raw_db.companies.find({}, {"_id": 0, "id": 1}):
        cid = company["id"]
        try:
            if await saved(cid, month):
                result = {"company_id": cid, "status": "already_done"}
            elif not await raw_db.loans_v2.find_one({"company_id": cid, "start_date": {"$lte": month_bounds(month)[1].isoformat()}}, {"_id": 1}):
                result = {"company_id": cid, "status": "no_loans"}
            else:
                record, _ = await save_month(cid, month, "auto")
                result = {"company_id": cid, "status": "made", "loans": len(record["loans"])}
        except Exception as error:  # one company's failure must not stop the others
            result = {"company_id": cid, "status": "failed", "error": str(getattr(error, "detail", error))}
        run["results"].append(result)
    await raw_db.statement_runs.update_one({"_id": run_id}, {"$set": {"results": run["results"], "finished_at": generated_stamp()}})
