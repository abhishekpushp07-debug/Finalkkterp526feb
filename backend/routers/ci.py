"""
CI Pipeline API — Nightly Regression Dashboard
Endpoints for viewing test results, history, triggering runs, and health badges.
"""
import asyncio
import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, BackgroundTasks, Query
from motor.motor_asyncio import AsyncIOMotorClient

from deps import get_current_user

router = APIRouter(prefix="/api", tags=["CI Pipeline"])

MONGO_URL = os.environ.get("MONGO_URL")
DB_NAME = os.environ.get("DB_NAME", "test_database")

_running_lock = asyncio.Lock()
_is_running = False


def _get_db():
    client = AsyncIOMotorClient(MONGO_URL)
    return client[DB_NAME]


async def _run_in_background(triggered_by: str):
    """Run regression tests in a background thread (CPU-bound subprocess)."""
    global _is_running
    async with _running_lock:
        _is_running = True
    try:
        loop = asyncio.get_event_loop()
        from ci.runner import run_regression
        report = await loop.run_in_executor(None, run_regression, triggered_by)
        db = _get_db()
        # Don't use _id field to avoid ObjectId issues
        await db.ci_runs.insert_one(report)
        import logging
        logging.info(f"CI Run complete: {report['status']} | {report['total_tests']} tests | {report['pass_rate']}%")
    except Exception as e:
        import logging
        logging.error(f"CI background run failed: {e}", exc_info=True)
    finally:
        async with _running_lock:
            _is_running = False


@router.get("/ci/status")
async def ci_status(user: dict = Depends(get_current_user)):
    """Get latest CI run status."""
    db = _get_db()
    latest = await db.ci_runs.find_one(
        {}, {"_id": 0},
        sort=[("finished_at", -1)]
    )
    if not latest:
        return {"status": "no_runs", "message": "No CI runs yet. Trigger one manually or wait for nightly schedule."}
    return latest


@router.get("/ci/history")
async def ci_history(
    limit: int = Query(30, ge=1, le=100),
    user: dict = Depends(get_current_user)
):
    """Get historical CI run results for trend analysis."""
    db = _get_db()
    cursor = db.ci_runs.find(
        {}, {"_id": 0, "id": 1, "status": 1, "triggered_by": 1,
             "started_at": 1, "finished_at": 1, "wall_time_s": 1,
             "total_passed": 1, "total_failed": 1, "total_skipped": 1,
             "total_tests": 1, "pass_rate": 1, "total_duration_s": 1}
    ).sort("finished_at", -1).limit(limit)
    runs = await cursor.to_list(limit)
    return {"runs": runs, "total": len(runs)}


@router.get("/ci/run/{run_id}")
async def ci_run_detail(run_id: str, user: dict = Depends(get_current_user)):
    """Get full details of a specific CI run."""
    db = _get_db()
    run = await db.ci_runs.find_one({"id": run_id}, {"_id": 0})
    if not run:
        return {"error": "Run not found"}
    return run


@router.post("/ci/trigger")
async def ci_trigger(background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    """Manually trigger a regression run."""
    global _is_running
    if _is_running:
        return {"status": "already_running", "message": "A regression run is already in progress."}
    triggered_by = f"manual:{user.get('name', user.get('user_id', 'unknown'))}"
    background_tasks.add_task(_run_in_background, triggered_by)
    return {"status": "triggered", "message": "Regression run started in background. Check /api/ci/status for results.", "triggered_by": triggered_by}


@router.get("/ci/running")
async def ci_is_running(user: dict = Depends(get_current_user)):
    """Check if a CI run is currently in progress."""
    return {"running": _is_running}


@router.get("/ci/badge")
async def ci_badge():
    """Public SVG badge showing latest CI status (no auth required)."""
    db = _get_db()
    latest = await db.ci_runs.find_one({}, {"_id": 0, "status": 1, "pass_rate": 1, "total_tests": 1}, sort=[("finished_at", -1)])

    if not latest:
        color, label, value = "#9e9e9e", "CI", "no runs"
    elif latest["status"] == "pass":
        color, label, value = "#4caf50", "CI", f"{latest['total_tests']} passing"
    else:
        color, label, value = "#f44336", "CI", f"{latest['pass_rate']}% pass"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="160" height="20">
  <rect width="40" height="20" fill="#555" rx="3"/>
  <rect x="40" width="120" height="20" fill="{color}" rx="3"/>
  <rect width="160" height="20" fill="url(#g)" rx="3"/>
  <text x="20" y="14" fill="#fff" text-anchor="middle" font-family="monospace" font-size="11">{label}</text>
  <text x="100" y="14" fill="#fff" text-anchor="middle" font-family="monospace" font-size="11">{value}</text>
</svg>"""
    from fastapi.responses import Response
    return Response(content=svg, media_type="image/svg+xml", headers={"Cache-Control": "no-cache"})
