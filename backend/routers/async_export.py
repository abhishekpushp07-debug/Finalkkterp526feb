"""
Async Export System — Server-side export with background jobs.
No unbounded list fetch. Authorized + audited.

Endpoints:
  POST /api/async-export/items     — Start items export job
  POST /api/async-export/parties   — Start parties export job
  POST /api/async-export/bills     — Start bills export job
  POST /api/async-export/payments  — Start payments export job
  GET  /api/async-export/status    — Check job status + download URL
  GET  /api/async-export/download  — Download exported file
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from deps import db, get_current_user
import uuid, os, time, logging, csv, io

router = APIRouter(prefix="/api/async-export", tags=["Async Export"])
logger = logging.getLogger("export")

EXPORT_DIR = "/app/backend/exports"
os.makedirs(EXPORT_DIR, exist_ok=True)


class ExportJobRequest(BaseModel):
    format: str = "csv"  # csv or excel
    filters: Optional[dict] = None


# ── Background Tasks ──────────────────────────────────────────────────

async def _run_items_export(job_id: str, company_id: str, user_id: str, user_name: str, filters: dict, fmt: str):
    """Background: export items to CSV."""
    try:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "running", "progress": 10}})

        q = {"company_id": company_id}
        if filters:
            if filters.get("category"):
                q["category"] = filters["category"]
            if filters.get("search"):
                q["name_lower"] = {"$regex": filters["search"].lower()}
            if filters.get("status"):
                q["status"] = filters["status"]

        total = await db.items.count_documents(q)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 20, "total_rows": total}})

        items = await db.items.find(q, {"_id": 0}).sort([("name_lower", 1), ("id", 1)]).to_list(50000)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 60}})

        filepath = os.path.join(EXPORT_DIR, f"{job_id}.csv")
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Code", "Unit", "Category", "HSN Code", "Status"])
            for item in items:
                writer.writerow([
                    item.get("name", ""), item.get("code", ""), item.get("unit", ""),
                    item.get("category", ""), item.get("hsn_code", ""), item.get("status", ""),
                ])

        file_size = os.path.getsize(filepath)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {
            "state": "completed", "progress": 100, "file_path": filepath,
            "file_size": file_size, "rows_exported": len(items),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }})

        await _audit_export(company_id, user_id, user_name, "items", job_id, len(items))
        logger.info(f"Export {job_id}: items complete, {len(items)} rows, {file_size} bytes")
    except Exception as e:
        logger.error(f"Export {job_id} failed: {e}")
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "failed", "error": str(e)}})


async def _run_parties_export(job_id: str, company_id: str, user_id: str, user_name: str, filters: dict, fmt: str):
    """Background: export parties to CSV."""
    try:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "running", "progress": 10}})

        q = {"company_id": company_id}
        if filters:
            if filters.get("party_type"):
                q["party_type"] = filters["party_type"]
            if filters.get("search"):
                q["name_lower"] = {"$regex": filters["search"].lower()}
            if filters.get("status"):
                q["status"] = filters["status"]

        total = await db.parties.count_documents(q)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 20, "total_rows": total}})

        parties = await db.parties.find(q, {"_id": 0}).sort([("name_lower", 1), ("id", 1)]).to_list(50000)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 60}})

        filepath = os.path.join(EXPORT_DIR, f"{job_id}.csv")
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Code", "Type", "Phone", "GSTIN", "Opening Balance", "Balance Type", "Status"])
            for p in parties:
                writer.writerow([
                    p.get("name", ""), p.get("code", ""), p.get("party_type", ""),
                    p.get("phone", ""), p.get("gstin", ""),
                    p.get("opening_balance", 0), p.get("opening_balance_type", ""),
                    p.get("status", ""),
                ])

        file_size = os.path.getsize(filepath)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {
            "state": "completed", "progress": 100, "file_path": filepath,
            "file_size": file_size, "rows_exported": len(parties),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }})
        await _audit_export(company_id, user_id, user_name, "parties", job_id, len(parties))
    except Exception as e:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "failed", "error": str(e)}})


async def _run_bills_export(job_id: str, company_id: str, user_id: str, user_name: str, filters: dict, fmt: str):
    """Background: export bills to CSV."""
    try:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "running", "progress": 10}})

        q = {"company_id": company_id}
        if filters:
            if filters.get("site_id"):
                q["site_id"] = filters["site_id"]
            if filters.get("party_id"):
                q["party_id"] = filters["party_id"]
            if filters.get("bill_type"):
                q["bill_type"] = filters["bill_type"]

        total = await db.bills.count_documents(q)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 20, "total_rows": total}})

        bills = await db.bills.find(q, {"_id": 0}).sort([("bill_date", -1), ("id", -1)]).to_list(50000)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 60}})

        # Lookup party names
        party_ids = list(set(b.get("party_id") for b in bills if b.get("party_id")))
        party_map = {}
        if party_ids:
            parties = await db.parties.find({"id": {"$in": party_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(party_ids))
            party_map = {p["id"]: p["name"] for p in parties}

        # Lookup site names
        site_ids = list(set(b.get("site_id") for b in bills if b.get("site_id")))
        site_map = {}
        if site_ids:
            sites = await db.sites.find({"id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(site_ids))
            site_map = {s["id"]: s["name"] for s in sites}

        filepath = os.path.join(EXPORT_DIR, f"{job_id}.csv")
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Bill No", "Bill Date", "Type", "Party", "Site", "Subtotal", "GST", "Grand Total", "Items Count"])
            for b in bills:
                writer.writerow([
                    b.get("bill_no", ""), b.get("bill_date", ""), b.get("bill_type", ""),
                    party_map.get(b.get("party_id"), ""), site_map.get(b.get("site_id"), ""),
                    b.get("subtotal", 0), b.get("gst_amount", 0), b.get("grand_total", 0),
                    len(b.get("line_items", [])),
                ])

        file_size = os.path.getsize(filepath)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {
            "state": "completed", "progress": 100, "file_path": filepath,
            "file_size": file_size, "rows_exported": len(bills),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }})
        await _audit_export(company_id, user_id, user_name, "bills", job_id, len(bills))
    except Exception as e:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "failed", "error": str(e)}})


async def _run_payments_export(job_id: str, company_id: str, user_id: str, user_name: str, filters: dict, fmt: str):
    """Background: export payments to CSV."""
    try:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "running", "progress": 10}})

        q = {"company_id": company_id}
        if filters:
            if filters.get("site_id"):
                q["site_id"] = filters["site_id"]
            if filters.get("party_id"):
                q["party_id"] = filters["party_id"]

        total = await db.payments.count_documents(q)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 20, "total_rows": total}})

        payments = await db.payments.find(q, {"_id": 0}).sort([("payment_date", -1), ("id", -1)]).to_list(50000)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"progress": 60}})

        party_ids = list(set(p.get("party_id") for p in payments if p.get("party_id")))
        party_map = {}
        if party_ids:
            parties = await db.parties.find({"id": {"$in": party_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(party_ids))
            party_map = {p["id"]: p["name"] for p in parties}

        site_ids = list(set(p.get("site_id") for p in payments if p.get("site_id")))
        site_map = {}
        if site_ids:
            sites = await db.sites.find({"id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(site_ids))
            site_map = {s["id"]: s["name"] for s in sites}

        filepath = os.path.join(EXPORT_DIR, f"{job_id}.csv")
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Payment No", "Date", "Party", "Site", "Amount", "Mode", "Reference", "Remarks"])
            for p in payments:
                writer.writerow([
                    p.get("payment_no", ""), p.get("payment_date", ""),
                    party_map.get(p.get("party_id"), ""), site_map.get(p.get("site_id"), ""),
                    p.get("amount", 0), "Cash" if p.get("is_cash") else "Bank",
                    p.get("reference_no", ""), p.get("remarks", ""),
                ])

        file_size = os.path.getsize(filepath)
        await db.export_jobs.update_one({"id": job_id}, {"$set": {
            "state": "completed", "progress": 100, "file_path": filepath,
            "file_size": file_size, "rows_exported": len(payments),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }})
        await _audit_export(company_id, user_id, user_name, "payments", job_id, len(payments))
    except Exception as e:
        await db.export_jobs.update_one({"id": job_id}, {"$set": {"state": "failed", "error": str(e)}})


async def _audit_export(company_id, user_id, user_name, export_type, job_id, rows):
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()), "company_id": company_id,
        "user_id": user_id, "user_name": user_name,
        "action": "export_completed", "module": "async_export",
        "details": {"export_type": export_type, "job_id": job_id, "rows": rows},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


# ── Endpoints ─────────────────────────────────────────────────────────

EXPORT_RUNNERS = {
    "items": _run_items_export,
    "parties": _run_parties_export,
    "bills": _run_bills_export,
    "payments": _run_payments_export,
    "ledger": _run_ledger_export,
}


@router.post("/{export_type}")
async def start_export(export_type: str, req: ExportJobRequest, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    """Start an async export job. Returns job_id immediately."""
    if export_type not in EXPORT_RUNNERS:
        raise HTTPException(400, f"Unknown export type: {export_type}. Valid: {list(EXPORT_RUNNERS.keys())}")

    job_id = str(uuid.uuid4())
    job = {
        "id": job_id, "company_id": user["company_id"],
        "user_id": user["id"], "user_name": user.get("name", ""),
        "export_type": export_type, "format": req.format,
        "filters": req.filters or {},
        "state": "queued", "progress": 0,
        "total_rows": 0, "rows_exported": 0,
        "file_path": None, "file_size": 0, "error": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
    }
    await db.export_jobs.insert_one({**job, "_id": None})
    await db.export_jobs.update_one({"id": job_id}, {"$unset": {"_id": ""}})

    runner = EXPORT_RUNNERS[export_type]
    background_tasks.add_task(runner, job_id, user["company_id"], user["id"], user.get("name", ""), req.filters or {}, req.format)

    return {"job_id": job_id, "state": "queued", "message": f"Export {export_type} started"}


@router.get("/status/{job_id}")
async def get_export_status(job_id: str, user: dict = Depends(get_current_user)):
    """Check export job status."""
    job = await db.export_jobs.find_one({"id": job_id, "company_id": user["company_id"]}, {"_id": 0})
    if not job:
        raise HTTPException(404, "Export job not found")

    result = {
        "job_id": job["id"], "state": job["state"], "progress": job["progress"],
        "export_type": job["export_type"], "format": job["format"],
        "total_rows": job.get("total_rows", 0), "rows_exported": job.get("rows_exported", 0),
        "file_size": job.get("file_size", 0),
        "created_at": job["created_at"], "completed_at": job.get("completed_at"),
        "error": job.get("error"),
    }
    if job["state"] == "completed":
        result["download_url"] = f"/api/async-export/download/{job_id}"
    return result


@router.get("/download/{job_id}")
async def download_export(job_id: str, user: dict = Depends(get_current_user)):
    """Download exported file."""
    job = await db.export_jobs.find_one({"id": job_id, "company_id": user["company_id"]}, {"_id": 0})
    if not job:
        raise HTTPException(404, "Export job not found")
    if job["state"] != "completed":
        raise HTTPException(400, f"Export not ready: state={job['state']}")
    if not job.get("file_path") or not os.path.exists(job["file_path"]):
        raise HTTPException(404, "Export file not found on disk")

    filename = f"{job['export_type']}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"
    return FileResponse(job["file_path"], media_type="text/csv", filename=filename)
