#!/usr/bin/env python3
"""
Report Migration Parity Runner — Phase R2
Compares OLD (current Python to_list) vs NEW (MongoDB aggregation pipeline) outputs.

Usage:
  python ci/report_migration/parity_runner.py                    # run all
  python ci/report_migration/parity_runner.py --rpt RPT-W01      # single endpoint
  python ci/report_migration/parity_runner.py --mode shadow       # shadow only (no fail)

Output:
  ci/report_migration/parity_results/{rpt_id}_parity.json
  ci/report_migration/parity_results/summary.json

Rules (from contract):
  - rowCount must match exactly
  - totals diff <= 0.01 (floating point tolerance)
  - key presence identical
  - any mismatch = FAIL (automatic fallback to old in prod)
"""
import subprocess, json, hashlib, time, sys, argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))
BASE = Path("/app/ci/report_migration")
RESULTS_DIR = BASE / "parity_results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
SHADOW_LOG_DIR = BASE / "shadow_logs"
SHADOW_LOG_DIR.mkdir(parents=True, exist_ok=True)

API_URL = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split('\n')[0].strip()
TOKEN = open('/tmp/ci_token.txt').read().strip()


def _call(endpoint: str, params: dict = {}) -> tuple[Any, int]:
    ep = endpoint.replace('/api', '', 1) if endpoint.startswith('/api') else endpoint
    qs = "&".join(f"{k}={v}" for k, v in params.items())
    url = f"{API_URL}/api{ep}{'?'+qs if qs else ''}"
    t0 = time.time()
    r = subprocess.run(['curl', '-s', url, '-H', f'Authorization: Bearer {TOKEN}'],
                       capture_output=True, text=True, timeout=45)
    dur = round((time.time() - t0) * 1000)
    try:
        return json.loads(r.stdout), dur
    except Exception:
        return {"_parse_error": r.stdout[:200]}, dur


def _normalize(obj: Any, depth: int = 0) -> Any:
    """Normalize for comparison: round floats, sort stable arrays of dicts."""
    if isinstance(obj, float):
        return round(obj, 2)
    if isinstance(obj, dict):
        return {k: _normalize(v, depth+1) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        items = [_normalize(i, depth+1) for i in obj]
        # Sort lists of dicts by their json representation for stable comparison
        if items and isinstance(items[0], dict):
            items = sorted(items, key=lambda x: json.dumps(x, sort_keys=True))
        return items
    return obj


def _diff_report(old: Any, new: Any, path: str = "root") -> list:
    """Recursively find diffs between two normalized outputs.

    Money rules (tolerance=0):
      - Any numeric field in a path containing amount/total/balance/due/paid/qty/count
        must be EXACT match (0.00 tolerance).
    Non-money fields:
      - ratio/percent/pct/rate: tolerance 0.01 allowed.
    """
    MONEY_KEYWORDS = ("amount","total","balance","due","paid","received","cost","profit",
                      "revenue","expense","outstanding","qty","quantity","count","net","gross",
                      "gst","tax","discount","charge","bill","payment")
    RATIO_KEYWORDS = ("ratio","pct","percent","rate","efficiency","utilization")

    def _is_money_path(p: str) -> bool:
        pl = p.lower()
        return any(k in pl for k in MONEY_KEYWORDS)

    def _is_ratio_path(p: str) -> bool:
        pl = p.lower()
        return any(k in pl for k in RATIO_KEYWORDS)

    diffs = []
    if type(old) != type(new):
        diffs.append({"path": path, "old_type": type(old).__name__, "new_type": type(new).__name__})
        return diffs
    if isinstance(old, dict):
        all_keys = set(old.keys()) | set(new.keys())
        for k in sorted(all_keys):
            if k not in old:
                diffs.append({"path": f"{path}.{k}", "issue": "missing_in_old"})
            elif k not in new:
                diffs.append({"path": f"{path}.{k}", "issue": "missing_in_new"})
            else:
                diffs.extend(_diff_report(old[k], new[k], f"{path}.{k}"))
    elif isinstance(old, list):
        if len(old) != len(new):
            diffs.append({"path": path, "issue": "len_mismatch", "old": len(old), "new": len(new)})
        else:
            for i, (o, n) in enumerate(zip(old, new)):
                diffs.extend(_diff_report(o, n, f"{path}[{i}]"))
    elif isinstance(old, (int, float)) and isinstance(new, (int, float)):
        diff = abs(float(old) - float(new))
        if _is_ratio_path(path):
            # Non-money: 1% tolerance
            if diff > 0.01:
                diffs.append({"path": path, "issue": "ratio_mismatch", "old": old, "new": new, "delta": round(diff, 6)})
        else:
            # MONEY / QUANTITY: EXACT match (tolerance = 0)
            if diff != 0:
                diffs.append({"path": path, "issue": "EXACT_MISMATCH_MONEY", "old": old, "new": new, "delta": round(diff, 6)})
    else:
        if old != new:
            diffs.append({"path": path, "issue": "value_mismatch", "old": str(old)[:100], "new": str(new)[:100]})
    return diffs


def run_parity(rpt_id: str, contract: dict, mode: str = "strict") -> dict:
    """
    Run parity check for one endpoint.
    mode: strict (fail on mismatch) | shadow (log only, never fail)
    """
    endpoint = contract['endpoint']
    params   = contract.get('params', {})
    ts       = datetime.now(IST).isoformat()

    # Load baseline (OLD output = ground truth)
    baseline_path = BASE / "baselines" / f"{rpt_id}_baseline.json"
    if not baseline_path.exists():
        return {"rpt_id": rpt_id, "status": "NO_BASELINE", "ts": ts}

    baseline = json.loads(baseline_path.read_text())
    old_data = baseline["data"]
    old_sha  = baseline["sha256"]

    # Call current API (should be identical to baseline for now since no new pipeline yet)
    current_data, dur = _call(endpoint, params)
    current_sha = hashlib.sha256(json.dumps(current_data, sort_keys=True).encode()).hexdigest()

    # Normalize both for comparison
    old_norm     = _normalize(old_data)
    current_norm = _normalize(current_data)

    # Find diffs
    diffs = _diff_report(old_norm, current_norm)
    exact_match = (old_sha == current_sha)
    norm_match  = (len(diffs) == 0)

    status = "MATCH" if norm_match else "MISMATCH"

    result = {
        "rpt_id":       rpt_id,
        "endpoint":     endpoint,
        "ts":           ts,
        "mode":         mode,
        "status":       status,
        "exact_match":  exact_match,
        "norm_match":   norm_match,
        "duration_ms":  dur,
        "diffs_count":  len(diffs),
        "diffs":        diffs[:20],  # cap for readability
        "old_sha":      old_sha[:16],
        "cur_sha":      current_sha[:16],
    }

    # Shadow log always written
    if not norm_match:
        log_file = SHADOW_LOG_DIR / f"{rpt_id}_{datetime.now(IST).strftime('%Y%m%d_%H%M%S')}.json"
        log_file.write_text(json.dumps(result, indent=2))

    # Write parity result
    (RESULTS_DIR / f"{rpt_id}_parity.json").write_text(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rpt', default=None, help='Run single RPT-Wxx')
    parser.add_argument('--mode', default='strict', choices=['strict','shadow'])
    args = parser.parse_args()

    contracts = json.loads((BASE / "report_contracts.json").read_text())
    if args.rpt:
        contracts = {k: v for k, v in contracts.items() if k == args.rpt}

    print(f"\n{'='*65}")
    print(f"  Report Parity Runner (Phase R2)  mode={args.mode}")
    print(f"{'='*65}\n")
    print(f"{'ID':<12} {'Status':<10} {'Match':<8} {'Diffs':>6} {'ms':>6}")
    print("-"*55)

    all_results = []
    passes = fails = 0

    for rpt_id, contract in contracts.items():
        result = run_parity(rpt_id, contract, args.mode)
        match  = "✅ MATCH" if result.get("norm_match") else "❌ MISMATCH"
        diffs  = result.get("diffs_count", "?")
        dur    = result.get("duration_ms", "?")
        print(f"{rpt_id:<12} {result.get('status','?'):<10} {match:<8} {str(diffs):>6} {str(dur):>6}ms")

        all_results.append(result)
        if result.get("norm_match"):
            passes += 1
        else:
            fails += 1

    # Summary
    summary = {
        "ts": datetime.now(IST).isoformat(),
        "mode": args.mode,
        "total": len(all_results),
        "passes": passes,
        "fails": fails,
        "pass_rate": f"{round(passes/max(1,len(all_results))*100)}%",
        "ready_for_pipeline": (fails == 0),
        "results": all_results,
    }
    (RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2))

    print(f"\n  {'='*55}")
    print(f"  PARITY: {passes}/{len(all_results)} MATCH  fails={fails}")
    print(f"  {'✅ BASELINE STABLE — safe to write pipeline' if fails==0 else '❌ MISMATCH — investigate before pipeline'}")
    print(f"  {'='*55}\n")

    sys.exit(0 if fails == 0 else 1)


if __name__ == "__main__":
    main()
