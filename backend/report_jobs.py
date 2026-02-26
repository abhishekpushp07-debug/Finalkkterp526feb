"""
STEP 9K — Async Report Job Foundation (DB-backed Worker)
Feature flag: report_job_v1 (default DISABLED)

Collection: report_jobs_v1
Schema: job_id, type, params_hash, status, progress, created_at,
        started_at, done_at, result_path, error, company_id

Dedup: Same params_hash within TTL returns existing job.
Worker: Rate-limited, low-priority, ERP never slows.
"""
import hashlib
import json
import logging
import time
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional

from deps import db

logger = logging.getLogger("report_jobs")

JOBS_COLLECTION = "report_jobs_v1"
DEDUP_TTL_SECONDS = 300  # 5 min dedup window
MAX_CONCURRENT_JOBS = 2  # Max parallel jobs to prevent load spikes
JOB_TIMEOUT_SECONDS = 120  # 2 min max per job


def _params_hash(job_type: str, params: dict) -> str:
    """Deterministic hash for dedup."""
    raw = json.dumps({"type": job_type, **params}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


async def create_job(company_id: str, job_type: str, params: dict,
                     created_by: str = "") -> dict:
    """Create a new report job. Returns existing if dedup match found."""
    from feature_flags import flag_enabled
    if not flag_enabled("report_job_v1"):
        return {"skipped": True, "reason": "report_job_v1 flag is DISABLED"}

    ph = _params_hash(job_type, params)
    coll = db[JOBS_COLLECTION]

    # Dedup: check for existing job with same params within TTL
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=DEDUP_TTL_SECONDS)).isoformat()
    existing = await coll.find_one(
        {"params_hash": ph, "company_id": company_id, "created_at": {"$gte": cutoff},
         "status": {"$in": ["pending", "running", "done"]}},
        {"_id": 0}
    )
    if existing:
        logger.info(f"JOB_DEDUP|{ph}|existing={existing['job_id']}|status={existing['status']}")
        return {"dedup": True, "job": existing}

    import uuid
    job_id = str(uuid.uuid4())[:12]
    job = {
        "job_id": job_id,
        "type": job_type,
        "params": params,
        "params_hash": ph,
        "company_id": company_id,
        "status": "pending",
        "progress": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": created_by,
        "started_at": None,
        "done_at": None,
        "result_path": None,
        "error": None,
    }
    await coll.insert_one(job)
    job.pop("_id", None)
    logger.info(f"JOB_CREATE|{job_id}|type={job_type}|hash={ph}|company={company_id[:8]}")
    return {"dedup": False, "job": job}


async def get_job(job_id: str) -> Optional[dict]:
    """Get job status."""
    return await db[JOBS_COLLECTION].find_one({"job_id": job_id}, {"_id": 0})


async def update_job(job_id: str, updates: dict):
    """Update job fields."""
    await db[JOBS_COLLECTION].update_one({"job_id": job_id}, {"$set": updates})


async def run_job(job_id: str, executor_fn):
    """Execute a job with timeout and error handling."""
    job = await get_job(job_id)
    if not job or job["status"] != "pending":
        return

    await update_job(job_id, {"status": "running",
                              "started_at": datetime.now(timezone.utc).isoformat()})
    try:
        result_path = await asyncio.wait_for(
            executor_fn(job),
            timeout=JOB_TIMEOUT_SECONDS
        )
        await update_job(job_id, {
            "status": "done",
            "progress": 100,
            "done_at": datetime.now(timezone.utc).isoformat(),
            "result_path": result_path,
        })
        logger.info(f"JOB_DONE|{job_id}|result={result_path}")
    except asyncio.TimeoutError:
        await update_job(job_id, {
            "status": "failed",
            "error": f"Timeout after {JOB_TIMEOUT_SECONDS}s",
            "done_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.error(f"JOB_TIMEOUT|{job_id}")
    except Exception as e:
        await update_job(job_id, {
            "status": "failed",
            "error": str(e)[:500],
            "done_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.error(f"JOB_FAIL|{job_id}|{e}")


# ── Sample executor for testing ──────────────────────────────────────────

async def _sample_heavy_executor(job: dict) -> str:
    """Sample heavy job: runs snapshot aggregation and saves result."""
    from snapshot_engine import build_snapshot
    company_id = job["company_id"]
    params = job.get("params", {})
    date = params.get("date", "2026-01-15")

    result = await build_snapshot("daily_financials", company_id, date)

    # Save result to file
    result_path = f"/app/backend/exports/job_{job['job_id']}.json"
    import json as _json
    with open(result_path, "w") as f:
        _json.dump(result, f, default=str, indent=2)
    return result_path


async def list_jobs(company_id: str, limit: int = 20) -> list:
    """List recent jobs for a company."""
    return await db[JOBS_COLLECTION].find(
        {"company_id": company_id},
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
