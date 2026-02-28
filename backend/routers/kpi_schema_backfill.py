"""
S-KPI3: Schema backfill admin endpoint.
Populates missing due_date, retention_amount on bills and security_deposit_amount on parties.
Flag-gated: FF_KPI_SCHEMA_BACKFILL_V1 (default OFF).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import datetime, timezone
import time

from auth import require_permission
from database import db
from feature_flags import flag_enabled

router = APIRouter(prefix="/admin/kpi-schema-backfill", tags=["admin"])

BATCH_SIZE = 200
HARD_CAP = 2000


@router.post("/run")
async def run_backfill(
    mode: str = Query("dry_run", enum=["dry_run", "apply"]),
    company_id: str = Query(None, description="Scope to specific company (required for safety)"),
    user: dict = Depends(require_permission("admin")),
):
    if not flag_enabled("FF_KPI_SCHEMA_BACKFILL_V1"):
        return {"error": "FF_KPI_SCHEMA_BACKFILL_V1 is DISABLED", "status": "blocked"}

    if not company_id:
        raise HTTPException(status_code=400, detail="company_id is required (tenant-safety)")

    start = time.time()
    report = {
        "mode": mode,
        "company_id": company_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "bills": {"due_date": {"missing": 0, "updated": 0, "samples": []},
                  "retention_amount": {"missing": 0, "updated": 0, "samples": []}},
        "parties": {"security_deposit_amount": {"missing": 0, "updated": 0, "samples": []}},
        "total_updates": 0,
        "db_queries": 0,
        "errors": [],
    }

    try:
        # ── BILLS: due_date backfill ──
        bills_no_due = await db.bills.count_documents(
            {"company_id": company_id, "$or": [{"due_date": None}, {"due_date": {"$exists": False}}]}
        )
        report["bills"]["due_date"]["missing"] = bills_no_due
        report["db_queries"] += 1

        # Sample 3 bill ids
        sample_cursor = db.bills.find(
            {"company_id": company_id, "$or": [{"due_date": None}, {"due_date": {"$exists": False}}]},
            {"_id": 0, "id": 1, "bill_date": 1, "due_date": 1}
        ).limit(3)
        samples_due = []
        async for doc in sample_cursor:
            samples_due.append({"id": doc["id"][:8] + "...", "bill_date": doc.get("bill_date"), "due_date": doc.get("due_date")})
        report["bills"]["due_date"]["samples"] = samples_due
        report["db_queries"] += 1

        if mode == "apply" and bills_no_due > 0:
            updated = 0
            skip = 0
            while updated < min(bills_no_due, HARD_CAP):
                batch = []
                cursor = db.bills.find(
                    {"company_id": company_id, "$or": [{"due_date": None}, {"due_date": {"$exists": False}}]},
                    {"_id": 0, "id": 1, "bill_date": 1}
                ).limit(BATCH_SIZE)
                async for doc in cursor:
                    batch.append(doc)
                report["db_queries"] += 1

                if not batch:
                    break
                for doc in batch:
                    new_due = doc.get("bill_date")
                    await db.bills.update_one(
                        {"id": doc["id"], "company_id": company_id, "$or": [{"due_date": None}, {"due_date": {"$exists": False}}]},
                        {"$set": {"due_date": new_due}}
                    )
                    updated += 1
                    report["db_queries"] += 1
                    if updated >= HARD_CAP:
                        break
                skip += BATCH_SIZE
            report["bills"]["due_date"]["updated"] = updated
            report["total_updates"] += updated

        # ── BILLS: retention_amount backfill ──
        bills_no_ret = await db.bills.count_documents(
            {"company_id": company_id, "retention_amount": {"$exists": False}}
        )
        report["bills"]["retention_amount"]["missing"] = bills_no_ret
        report["db_queries"] += 1

        sample_ret_cursor = db.bills.find(
            {"company_id": company_id, "retention_amount": {"$exists": False}},
            {"_id": 0, "id": 1}
        ).limit(3)
        samples_ret = []
        async for doc in sample_ret_cursor:
            samples_ret.append({"id": doc["id"][:8] + "..."})
        report["bills"]["retention_amount"]["samples"] = samples_ret
        report["db_queries"] += 1

        if mode == "apply" and bills_no_ret > 0:
            result = await db.bills.update_many(
                {"company_id": company_id, "retention_amount": {"$exists": False}},
                {"$set": {"retention_amount": 0.0}}
            )
            report["bills"]["retention_amount"]["updated"] = result.modified_count
            report["total_updates"] += result.modified_count
            report["db_queries"] += 1

        # ── PARTIES: security_deposit_amount backfill ──
        parties_no_dep = await db.parties.count_documents(
            {"company_id": company_id, "security_deposit_amount": {"$exists": False}}
        )
        report["parties"]["security_deposit_amount"]["missing"] = parties_no_dep
        report["db_queries"] += 1

        sample_dep_cursor = db.parties.find(
            {"company_id": company_id, "security_deposit_amount": {"$exists": False}},
            {"_id": 0, "id": 1, "name": 1}
        ).limit(3)
        samples_dep = []
        async for doc in sample_dep_cursor:
            samples_dep.append({"id": doc["id"][:8] + "...", "name": doc.get("name", "?")})
        report["parties"]["security_deposit_amount"]["samples"] = samples_dep
        report["db_queries"] += 1

        if mode == "apply" and parties_no_dep > 0:
            updated_parties = 0
            while updated_parties < min(parties_no_dep, HARD_CAP):
                result = await db.parties.update_many(
                    {"company_id": company_id, "security_deposit_amount": {"$exists": False}},
                    {"$set": {"security_deposit_amount": 0.0}},
                )
                report["db_queries"] += 1
                if result.modified_count == 0:
                    break
                updated_parties += result.modified_count
            report["parties"]["security_deposit_amount"]["updated"] = updated_parties
            report["total_updates"] += updated_parties

    except Exception as e:
        report["errors"].append(str(e))

    report["elapsed_ms"] = round((time.time() - start) * 1000, 1)
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    return report
