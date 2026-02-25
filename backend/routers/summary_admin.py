"""
Summary Health & Reconciliation (Lock C + D)
/api/admin/summary-health  — compare materialized vs live for a date
/api/admin/summary-rebuild — trigger rebuild (Lock D)
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta
from deps import db, get_current_user
from materialization import rebuild_range, get_summary_range, _compute_live_stats_stub

router = APIRouter(prefix="/api/admin", tags=["Admin Summary"])


async def _live_for_day(cid: str, date: str):
    from routers.dashboard import _compute_live_stats
    return await _compute_live_stats(cid, date, date, [])


@router.get("/summary-health")
async def summary_health(
    date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Lock C: compare materialized vs live for a specific date."""
    if not (user.get("is_admin") or user.get("is_owner")):
        from fastapi import HTTPException
        raise HTTPException(403, "Admin only")

    cid = user["company_id"]
    check_date = date or datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d")

    # Get materialized
    mat_doc = await db.daily_summary.find_one(
        {"company_id": cid, "date": check_date, "site_id": None}, {"_id": 0}
    )

    # Get live
    live = await _live_for_day(cid, check_date)

    if not mat_doc:
        return {"status": "NO_SUMMARY", "date": check_date,
                "message": "No daily_summary for this date. Run backfill.",
                "live": live}

    mat_kpis = mat_doc.get("kpis", {})
    mismatches = []
    for module in ["bills","challans","payments","expenses"]:
        mat_count  = mat_kpis.get(module,{}).get("count",0)
        live_count = live.get(module,{}).get("total",0)
        mat_total  = mat_kpis.get(module,{}).get("total",0)
        live_total = live.get(module,{}).get("total_amount",0)
        if abs(mat_count - live_count) > 0 or abs(mat_total - live_total) > 1:
            mismatches.append({
                "module": module,
                "mat_count": mat_count,  "live_count": live_count,
                "mat_total": mat_total,  "live_total": live_total,
            })

    return {
        "status": "MATCH" if not mismatches else "MISMATCH",
        "date": check_date,
        "mismatches": mismatches,
        "mat_updated_at": mat_doc.get("updated_at"),
        "mat_source": mat_doc.get("source"),
    }


@router.post("/summary-rebuild")
async def trigger_rebuild(
    days: int = 7,
    user: dict = Depends(get_current_user)
):
    """Lock D: manual rebuild trigger. Auto-called by nightly cron."""
    if not (user.get("is_admin") or user.get("is_owner")):
        from fastapi import HTTPException
        raise HTTPException(403, "Admin only")

    cid = user["company_id"]
    today = datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime("%Y-%m-%d")
    from_dt = (datetime.now(timezone(timedelta(hours=5,minutes=30))) - timedelta(days=days)).strftime("%Y-%m-%d")

    rebuilt = await rebuild_range(cid, from_dt, today)
    return {"status": "done", "rebuilt_days": rebuilt, "from": from_dt, "to": today}
