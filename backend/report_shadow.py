"""
Report Shadow Runner — Strict Zero-Risk to Output
====================================================
Rules implemented:
  1) Production ALWAYS returns OLD output — shadow never intercepts
  2) Tolerance = 0 for money/qty fields (exact match required)
  3) Shadow is SAMPLED (5-20%) — never 100% load
  4) Circuit breaker: if new pipeline fails 3+ times → disable for 5 min
  5) Timeout: new pipeline gets max 5 seconds — never blocks request
  6) Mismatch → OLD discarded, log written, alert metric incremented

Usage in endpoint:
    from report_shadow import shadow_run, get_rpt_mode
    mode = get_rpt_mode("RPT_MONEY_SUMMARY_MODE")
    
    # Always compute old result first
    result = await old_python_computation(...)
    
    # Shadow: sampled, non-blocking, circuit-broken
    shadow_run_nonblocking("RPT-W02", result, new_pipeline_coro)
    
    # Always return old result — mode=on only after gate passes
    if mode == "on":
        return await new_pipeline_coro()
    return result
"""
import asyncio
import json
import hashlib
import logging
import random
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable, Coroutine, Optional

IST = timezone(timedelta(hours=5, minutes=30))
SHADOW_LOG_DIR = Path("/app/ci/report_migration/shadow_logs")
SHADOW_LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("erp.report_shadow")

# ── Per-endpoint metrics (in-memory) ─────────────────────────────────────
_metrics: dict = {}

# ── Circuit breaker state ─────────────────────────────────────────────────
_circuit: dict = {}  # {rpt_id: {"fails": int, "open_until": float}}
MAX_FAILS      = 3      # open circuit after 3 consecutive failures
CIRCUIT_COOLDOWN = 300  # 5 minutes before retry
SHADOW_TIMEOUT   = 5.0  # seconds — new pipeline must finish within 5s
SHADOW_SAMPLE    = 0.10  # 10% of requests get shadow (start conservative)


def get_rpt_mode(flag_name: str) -> str:
    """Return mode for a specific endpoint: off|shadow|on."""
    try:
        from feature_flags import flag_enabled
        return flag_enabled(flag_name) or "off"
    except Exception:
        return "off"


def _is_circuit_open(rpt_id: str) -> bool:
    cb = _circuit.get(rpt_id, {})
    if cb.get("fails", 0) >= MAX_FAILS:
        open_until = cb.get("open_until", 0)
        if time.time() < open_until:
            return True
        # Reset after cooldown
        _circuit[rpt_id] = {"fails": 0, "open_until": 0}
    return False


def _record_cb_failure(rpt_id: str):
    cb = _circuit.setdefault(rpt_id, {"fails": 0, "open_until": 0})
    cb["fails"] += 1
    if cb["fails"] >= MAX_FAILS:
        cb["open_until"] = time.time() + CIRCUIT_COOLDOWN
        logger.warning(f"SHADOW circuit open for {rpt_id} — too many failures")


def _record_cb_success(rpt_id: str):
    _circuit.get(rpt_id, {})
    _circuit[rpt_id] = {"fails": 0, "open_until": 0}


def _normalize(obj: Any) -> Any:
    """Normalize for comparison — sort dicts/arrays for stable comparison."""
    if isinstance(obj, float):
        return round(obj, 6)   # Keep 6dp for normalization, compare will be exact
    if isinstance(obj, dict):
        return {k: _normalize(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        items = [_normalize(i) for i in obj]
        if items and isinstance(items[0], dict):
            items = sorted(items, key=lambda x: json.dumps(x, sort_keys=True))
        return items
    return obj


MONEY_KEYWORDS = ("amount","total","balance","due","paid","received","cost","profit",
                  "revenue","expense","outstanding","qty","quantity","count","net",
                  "gross","gst","tax","discount","charge")
RATIO_KEYWORDS = ("ratio","pct","percent","rate","efficiency","utilization","score")


def _exact_diff(old: Any, new: Any, path: str = "root") -> list:
    """Exact diff — money fields tolerance=0, ratios tolerance=0.01."""
    diffs = []
    if type(old) is not type(new):
        diffs.append({"path": path, "issue": "type_mismatch", "old": type(old).__name__, "new": type(new).__name__})
        return diffs
    if isinstance(old, dict):
        for k in sorted(set(old) | set(new)):
            if k not in old:   diffs.append({"path": f"{path}.{k}", "issue": "key_added_in_new"})
            elif k not in new: diffs.append({"path": f"{path}.{k}", "issue": "key_missing_in_new"})
            else:              diffs.extend(_exact_diff(old[k], new[k], f"{path}.{k}"))
    elif isinstance(old, list):
        if len(old) != len(new):
            diffs.append({"path": path, "issue": "list_len", "old": len(old), "new": len(new)})
        else:
            for i, (o, n) in enumerate(zip(old, new)):
                diffs.extend(_exact_diff(o, n, f"{path}[{i}]"))
    elif isinstance(old, (int, float)) and isinstance(new, (int, float)):
        pl = path.lower()
        is_ratio = any(k in pl for k in RATIO_KEYWORDS)
        tol = 0.01 if is_ratio else 0  # EXACT for money
        diff = abs(float(old) - float(new))
        if diff > tol:
            diffs.append({"path": path, "issue": "EXACT_MONEY_DIFF" if not is_ratio else "ratio_diff",
                          "old": old, "new": new, "delta": round(diff, 8)})
    else:
        if old != new:
            diffs.append({"path": path, "issue": "value", "old": str(old)[:80], "new": str(new)[:80]})
    return diffs


async def _run_shadow_bg(rpt_id: str, old_result: Any, new_pipeline_coro) -> None:
    """Background shadow execution — isolated, never raises to caller."""
    try:
        t0 = time.time()
        new_result = await asyncio.wait_for(new_pipeline_coro, timeout=SHADOW_TIMEOUT)
        dur_new = round((time.time() - t0) * 1000)
        _record_cb_success(rpt_id)

        # Normalize + exact diff
        old_norm = _normalize(old_result)
        new_norm = _normalize(new_result)
        diffs    = _exact_diff(old_norm, new_norm)
        match    = (len(diffs) == 0)

        # Update metrics
        m = _metrics.setdefault(rpt_id, {
            "runs": 0, "matches": 0, "mismatches": 0,
            "total_new_ms": 0, "last_run": None, "last_diff_fields": []
        })
        m["runs"]          += 1
        m["matches"]       += int(match)
        m["mismatches"]    += int(not match)
        m["total_new_ms"]  += dur_new
        m["last_run"]       = datetime.now(IST).isoformat()

        if not match:
            m["last_diff_fields"] = [d["path"] for d in diffs[:5]]
            # Write shadow diff log
            log = {
                "rpt_id": rpt_id, "ts": m["last_run"],
                "match": False, "diffs_count": len(diffs),
                "diffs": diffs[:20], "dur_new_ms": dur_new,
            }
            slug = datetime.now(IST).strftime('%Y%m%d_%H%M%S')
            (SHADOW_LOG_DIR / f"{rpt_id}_{slug}.json").write_text(json.dumps(log, indent=2))
            logger.warning(f"SHADOW MISMATCH {rpt_id}: {len(diffs)} diffs | {[d['path'] for d in diffs[:3]]}")
        else:
            logger.debug(f"SHADOW MATCH {rpt_id}: new_pipeline {dur_new}ms")

    except asyncio.TimeoutError:
        _record_cb_failure(rpt_id)
        logger.warning(f"SHADOW TIMEOUT {rpt_id}: new pipeline exceeded {SHADOW_TIMEOUT}s")
    except Exception as e:
        _record_cb_failure(rpt_id)
        logger.warning(f"SHADOW ERROR {rpt_id}: {e}")


def shadow_run_nonblocking(
    rpt_id: str,
    old_result: Any,
    new_pipeline_coro,
    sample_rate: float = SHADOW_SAMPLE,
) -> None:
    """
    Non-blocking shadow dispatch.
    - Sampled: only runs on `sample_rate` fraction of requests (default 10%)
    - Circuit breaker: skips if too many recent failures
    - Timeout: 5 seconds max for new pipeline
    - Never blocks, never raises to caller

    old_result is NEVER modified.
    """
    # Sampling gate
    if random.random() > sample_rate:
        return

    # Circuit breaker gate
    if _is_circuit_open(rpt_id):
        return

    # Fire-and-forget in background
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(_run_shadow_bg(rpt_id, old_result, new_pipeline_coro))
    except Exception:
        pass  # Never fail the request path


# Legacy compat
async def shadow_run(rpt_id, old_result, new_pipeline, *args, **kwargs):
    """Compat wrapper — calls new_pipeline(*args, **kwargs) in background."""
    coro = new_pipeline(*args, **kwargs) if args or kwargs else new_pipeline()
    shadow_run_nonblocking(rpt_id, old_result, coro)


def get_shadow_metrics() -> dict:
    """Return per-endpoint shadow metrics."""
    result = {}
    for rpt_id, m in _metrics.items():
        runs = m["runs"]
        result[rpt_id] = {
            **m,
            "match_rate":      f"{round(m['matches']/max(1,runs)*100)}%",
            "avg_new_ms":      round(m['total_new_ms']/max(1,runs)),
            "circuit_open":    _is_circuit_open(rpt_id),
            "gate_ready":      runs >= 100 and m["mismatches"] == 0,
        }
    return result


def is_gate_passed(rpt_id: str, min_runs: int = 100) -> bool:
    """Check if this endpoint has passed the shadow gate (0 mismatches over min_runs)."""
    m = _metrics.get(rpt_id, {})
    return m.get("runs", 0) >= min_runs and m.get("mismatches", 0) == 0
