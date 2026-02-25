"""
Report Shadow Runner
Called by report endpoints when REPORTS_AGG_MODE = 'shadow'

Usage (in any report endpoint):
    from report_shadow import shadow_run
    
    # At the start of your endpoint:
    result = your_current_python_computation(...)
    
    # Shadow: run new pipeline async, compare, log diff — never blocks
    asyncio.create_task(shadow_run("RPT-W01", result, new_pipeline_func, params))
    
    return result  # always return old result in shadow mode

Rule: Shadow NEVER changes the return value. It only logs.
"""
import asyncio
import json
import hashlib
import logging
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable, Coroutine

IST = timezone(timedelta(hours=5, minutes=30))
SHADOW_LOG_DIR = Path("/app/ci/report_migration/shadow_logs")
SHADOW_LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("erp.report_shadow")

# Shadow metrics store (in-memory, per deployment)
_shadow_metrics: dict = {}


def _normalize(obj: Any) -> Any:
    if isinstance(obj, float):
        return round(obj, 2)
    if isinstance(obj, dict):
        return {k: _normalize(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        items = [_normalize(i) for i in obj]
        if items and isinstance(items[0], dict):
            items = sorted(items, key=lambda x: json.dumps(x, sort_keys=True))
        return items
    return obj


async def shadow_run(
    rpt_id: str,
    old_result: Any,
    new_pipeline: Callable[..., Coroutine],
    *args,
    **kwargs,
) -> None:
    """
    Fire-and-forget: run new_pipeline, compare with old_result, log diff.
    Never raises. Never modifies old_result.
    """
    try:
        t0 = time.time()
        new_result = await new_pipeline(*args, **kwargs)
        dur_new = round((time.time() - t0) * 1000)

        # Normalize + compare
        old_norm = _normalize(old_result)
        new_norm = _normalize(new_result)

        old_sha = hashlib.sha256(json.dumps(old_norm, sort_keys=True).encode()).hexdigest()
        new_sha = hashlib.sha256(json.dumps(new_norm, sort_keys=True).encode()).hexdigest()
        match   = (old_sha == new_sha)

        # Update metrics
        m = _shadow_metrics.setdefault(rpt_id, {"runs": 0, "matches": 0, "mismatches": 0})
        m["runs"]      += 1
        m["matches"]   += int(match)
        m["mismatches"] += int(not match)
        m["last_run"]   = datetime.now(IST).isoformat()

        if not match:
            # Log mismatch for investigation
            log_entry = {
                "rpt_id":   rpt_id,
                "ts":       datetime.now(IST).isoformat(),
                "match":    match,
                "old_sha":  old_sha[:16],
                "new_sha":  new_sha[:16],
                "dur_new_ms": dur_new,
            }
            log_path = SHADOW_LOG_DIR / f"{rpt_id}_shadow_{datetime.now(IST).strftime('%Y%m%d_%H%M')}.json"
            log_path.write_text(json.dumps(log_entry, indent=2))
            logger.warning(f"SHADOW MISMATCH {rpt_id}: old={old_sha[:8]} new={new_sha[:8]}")
        else:
            logger.debug(f"SHADOW MATCH {rpt_id} new_pipeline {dur_new}ms")

    except Exception as e:
        logger.warning(f"Shadow run error for {rpt_id}: {e}")


def get_shadow_metrics() -> dict:
    """Return per-endpoint shadow metrics (for /api/admin/summary-health)."""
    return {
        k: {**v, "match_rate": f"{round(v['matches']/max(1,v['runs'])*100)}%"}
        for k, v in _shadow_metrics.items()
    }


def is_ready_for_on(rpt_id: str, min_runs: int = 100, required_match_rate: float = 1.0) -> bool:
    """
    Check if shadow has enough runs and 100% match rate to switch to ON.
    Used for gradual rollout gating.
    """
    m = _shadow_metrics.get(rpt_id, {})
    runs    = m.get("runs", 0)
    matches = m.get("matches", 0)
    return runs >= min_runs and (matches / max(1, runs)) >= required_match_rate
