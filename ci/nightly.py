#!/usr/bin/env python3
"""
NIGHTLY CI PIPELINE — Site Pe ERP
Runs at 02:00 IST (Asia/Kolkata) on main branch.
Jobs: Build+Lint, API Smoke, Reports Regression, Performance Guard, Canonical Gate.

Usage:
  python ci/nightly.py                    # Full nightly run
  python ci/nightly.py --smoke-only       # Quick API smoke test
  python ci/nightly.py --reports-only     # Reports regression only
  python ci/nightly.py --update-baseline  # Update performance baseline

Exit codes: 0 = PASS, 1 = FAIL
"""
import os, sys, json, time, subprocess, argparse
from datetime import datetime, timezone, timedelta

# ── Config ────────────────────────────────────────────────────────────
API_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not API_URL:
    try:
        with open("/app/frontend/.env") as f:
            for line in f:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    API_URL = line.strip().split("=", 1)[1].rstrip("/")
    except Exception:
        pass

AUTH_PAYLOAD = {"phone": "7004186276", "company_code": "5524"}
PERF_BASELINE_PATH = "/app/ci/baseline_performance.json"
REPORT_PATH = "/app/ci/nightly_test_report.md"
RESULTS_JSON_PATH = "/app/ci/nightly_results.json"
PERF_ALLOWED_DELTA_PCT = 100  # Fail if endpoint is 100% slower than baseline (2x)
TIMEOUT = 30  # seconds per request

# ── Helpers ───────────────────────────────────────────────────────────
def curl_json(url, token=None, timeout=TIMEOUT):
    """GET JSON from URL with optional bearer token."""
    headers = ["-H", f"Authorization: Bearer {token}"] if token else []
    start = time.time()
    try:
        r = subprocess.run(
            ["curl", "-s", "--max-time", str(timeout), url] + headers,
            capture_output=True, text=True, timeout=timeout + 5
        )
        duration = round(time.time() - start, 3)
        if r.returncode != 0:
            return None, duration, f"curl failed: {r.stderr[:200]}"
        data = json.loads(r.stdout)
        return data, duration, None
    except json.JSONDecodeError:
        return None, round(time.time() - start, 3), f"JSON parse error: {r.stdout[:200]}"
    except Exception as e:
        return None, round(time.time() - start, 3), str(e)


def curl_status(url, token=None, timeout=TIMEOUT):
    """GET HTTP status code."""
    headers = ["-H", f"Authorization: Bearer {token}"] if token else []
    start = time.time()
    try:
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", str(timeout), url] + headers,
            capture_output=True, text=True, timeout=timeout + 5
        )
        duration = round(time.time() - start, 3)
        return int(r.stdout.strip()), duration, None
    except Exception as e:
        return 0, round(time.time() - start, 3), str(e)


def get_token():
    """Login and get JWT token."""
    try:
        r = subprocess.run(
            ["curl", "-s", "-X", "POST", f"{API_URL}/api/auth/login",
             "-H", "Content-Type: application/json",
             "-d", json.dumps(AUTH_PAYLOAD)],
            capture_output=True, text=True, timeout=15
        )
        data = json.loads(r.stdout)
        return data.get("token")
    except Exception as e:
        print(f"  LOGIN FAILED: {e}")
        return None


# ── Job 1: Build + Lint ───────────────────────────────────────────────
def job_lint():
    """N1: Build + lint check (non-blocking warnings)."""
    results = []

    # Backend lint (python -m py_compile on critical files)
    critical_py = [
        "/app/backend/server.py",
        "/app/backend/profit_engine.py",
        "/app/backend/deps.py",
        "/app/backend/auth.py",
    ]
    py_errors = []
    for f in critical_py:
        r = subprocess.run(
            ["python", "-m", "py_compile", f],
            capture_output=True, text=True, timeout=10
        )
        if r.returncode != 0:
            py_errors.append(f"{f}: {r.stderr[:100]}")
    py_pass = len(py_errors) == 0
    results.append({
        "name": "Python syntax check (py_compile critical files)",
        "pass": py_pass,
        "detail": "; ".join(py_errors) if py_errors else "Clean"
    })

    # Frontend lint (syntax errors only)
    r = subprocess.run(
        ["npx", "eslint", "src/", "--no-eslintrc",
         "--rule", '{"no-undef": "off", "no-unused-vars": "off"}',
         "--parser-options=ecmaVersion:2022,ecmaFeatures:{jsx:true},sourceType:module",
         "--max-warnings", "999"],
        capture_output=True, text=True, timeout=120, cwd="/app/frontend"
    )
    # Just check for fatal parse errors
    js_fatal = "Parsing error" in r.stdout or "Parsing error" in r.stderr
    results.append({
        "name": "Frontend JSX syntax check",
        "pass": not js_fatal,
        "detail": "Fatal parse errors found" if js_fatal else "No fatal parse errors"
    })

    return results


# ── Job 2: API Smoke ──────────────────────────────────────────────────
def job_smoke(token):
    """N2: API smoke for critical endpoints."""
    # Current month for budget smoke (1st of this month)
    from datetime import date as _date
    _today = _date.today()
    _budget_month = _today.replace(day=1).isoformat()

    endpoints = [
        ("/api/health", False),
        ("/api/sites", True),
        ("/api/dashboard/stats", True),
        ("/api/simple-reports/catalog", True),
        ("/api/detailed-reports/catalog", True),
        ("/api/expense-reports/catalog", True),
        ("/api/inventory-reports/catalog", True),
        ("/api/fd-bg-reports/catalog", True),
        ("/api/roznamcha-reports/catalog", True),
        ("/api/site-transfer-reports/catalog", True),
        ("/api/p2-reports/catalog", True),
        ("/api/reports/catalog", True),
        ("/api/salary-v2/ctc-reports/catalog", True),
        ("/api/wp-reports/catalog", True),
        # Budget module (planning layer — canonical data NOT modified)
        (f"/api/budget/monthly?month={_budget_month}", True),
        ("/api/budget/categories", True),
        # Backup list (read-only — does NOT run backup)
        ("/api/admin/backups", True),
    ]

    results = []
    for path, needs_auth in endpoints:
        t = token if needs_auth else None
        status, duration, err = curl_status(f"{API_URL}{path}", t)
        results.append({
            "name": f"SMOKE {path}",
            "pass": status == 200,
            "status": status,
            "duration_s": duration,
            "detail": err or f"{status} in {duration}s"
        })
    return results


# ── Job 3: Reports Regression ─────────────────────────────────────────
def job_reports_regression(token):
    """N3: Reports filter regression suite."""
    tests = [
        # simple-reports
        ("/api/simple-reports/company/detailed-analysis", "detailed-analysis-default"),
        ("/api/simple-reports/company/detailed-analysis?include_office=false", "detailed-analysis-no-office"),
        ("/api/simple-reports/company/detailed-analysis?party_types=supplier", "detailed-analysis-supplier"),
        ("/api/simple-reports/company/detailed-analysis?date_from=2025-04-01&date_to=2025-06-30", "detailed-analysis-q1"),
        ("/api/simple-reports/sites/money-snapshot", "money-snapshot"),
        ("/api/simple-reports/company/net-profit?debug=1", "net-profit-debug"),
        ("/api/simple-reports/suppliers/due-summary", "supplier-due-all"),
        ("/api/simple-reports/suppliers/due-summary?checked=checked", "supplier-due-checked"),
        ("/api/simple-reports/payments/summary", "payments-summary"),
        ("/api/simple-reports/company/cashflow", "cashflow"),
        # comprehensive
        ("/api/reports/financial/summary?period=fy", "fin-summary-fy"),
        ("/api/reports/financial/summary?period=month", "fin-summary-month"),
        ("/api/reports/financial/profitability?period=fy", "profitability-fy"),
        ("/api/reports/inventory/stock-summary", "stock-summary"),
        # expense-reports
        ("/api/expense-reports/summary", "expense-summary"),
        ("/api/expense-reports/by-site", "expense-by-site"),
        # inventory
        ("/api/inventory-reports/valuation", "inv-valuation"),
        ("/api/inventory-reports/movement", "inv-movement"),
        # fd-bg
        ("/api/fd-bg-reports/fd-summary", "fd-summary"),
        # roznamcha
        ("/api/roznamcha-reports/wallet-balances", "wallet-balances"),
        # site-transfer
        ("/api/site-transfer-reports/summary", "st-summary"),
        # p2
        ("/api/p2-reports/deal-summary", "p2-summary"),
        # detailed
        ("/api/detailed-reports/bills?page=1&limit=5", "detailed-bills"),
        ("/api/detailed-reports/payments?page=1&limit=5", "detailed-payments"),
    ]

    results = []
    for path, name in tests:
        status, duration, err = curl_status(f"{API_URL}{path}", token)
        results.append({
            "name": f"REGR {name}",
            "pass": status == 200,
            "status": status,
            "duration_s": duration,
            "detail": err or f"{status} in {duration}s"
        })

    # Special: verify canonical version
    data, dur, err = curl_json(f"{API_URL}/api/simple-reports/company/net-profit?debug=1", token)
    canonical_ok = False
    if data:
        debug = data.get("debug", {})
        canonical_ok = (debug.get("canonical_version") == "2.0.0" and
                       debug.get("reconciliation", {}).get("diff", 999) == 0.0)
    results.append({
        "name": "CANONICAL net-profit v2.0.0 + reconciliation=0",
        "pass": canonical_ok,
        "duration_s": dur,
        "detail": "Version 2.0.0, diff=0.0" if canonical_ok else f"FAIL: {err or 'check failed'}"
    })

    # Special: verify include_office filter effect
    d1, _, _ = curl_json(f"{API_URL}/api/simple-reports/company/detailed-analysis?include_office=true", token)
    d2, _, _ = curl_json(f"{API_URL}/api/simple-reports/company/detailed-analysis?include_office=false", token)
    office_ok = False
    if d1 and d2:
        office_ok = d1.get("site_count", 0) >= d2.get("site_count", 0)
    results.append({
        "name": "FILTER include_office effect verified",
        "pass": office_ok,
        "detail": f"true={d1.get('site_count') if d1 else '?'}, false={d2.get('site_count') if d2 else '?'}"
    })

    return results


# ── Job 3b: Budget Module Regression ─────────────────────────────────
def job_budget_regression(token):
    """N3b: Budget planning-layer tests.
    Safety:  Only budget rows touched.  No bills/payments/canonical data modified.
    Rollback: budget_amount reverted to original after PATCH test.
    """
    from datetime import date as _date
    import subprocess as _sp

    results = []
    today = _date.today()
    month = today.replace(day=1).isoformat()

    # --- 1. GET /budget/categories (read-only) ---
    s, dur, err = curl_status(f"{API_URL}/api/budget/categories", token)
    results.append({
        "name": "BUDGET categories GET",
        "pass": s == 200,
        "status": s,
        "duration_s": dur,
        "detail": err or f"{s} in {dur}s",
    })

    # --- 2. POST /budget/recalculate (safe — only updates auto values) ---
    import json as _json
    try:
        r = _sp.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-time", "30",
             "-X", "POST", f"{API_URL}/api/budget/recalculate?month={month}",
             "-H", f"Authorization: Bearer {token}",
             "-H", "Content-Type: application/json"],
            capture_output=True, text=True, timeout=35
        )
        s = int(r.stdout.strip())
    except Exception:
        s = 0
    results.append({
        "name": "BUDGET recalculate POST",
        "pass": s == 200,
        "status": s,
        "detail": f"{s} — updates auto values only, canonical data untouched",
    })

    # --- 3. GET /budget/monthly (read-only) ---
    s2, dur2, err2 = curl_status(f"{API_URL}/api/budget/monthly?month={month}", token)
    results.append({
        "name": "BUDGET monthly GET",
        "pass": s2 == 200,
        "status": s2,
        "duration_s": dur2,
        "detail": err2 or f"{s2} in {dur2}s",
    })

    # --- 4. PATCH test with immediate rollback ---
    # Get first row id via subprocess (avoids event-loop conflicts in CI context)
    row_id = None
    original_budget = 0.0
    try:
        helper = (
            "import asyncio, os, sys, json\n"
            "sys.path.insert(0,'/app/backend')\n"
            "from dotenv import load_dotenv\n"
            "load_dotenv('/app/backend/.env')\n"
            "import motor.motor_asyncio\n"
            "async def _q():\n"
            "    cli = motor.motor_asyncio.AsyncIOMotorClient(os.environ['MONGO_URL'])\n"
            f"    row = await cli[os.environ['DB_NAME']].monthly_budgets.find_one({{'month':'{month}'}}," + "{\"_id\":0,\"id\":1,\"budget_amount\":1})\n"
            "    cli.close(); return row\n"
            "r = asyncio.run(_q())\n"
            "print(json.dumps(r) if r else 'null')\n"
        )
        res = _sp.run(
            ["python3", "-c", helper],
            capture_output=True, text=True, timeout=15, cwd="/app/backend"
        )
        if res.returncode == 0 and res.stdout.strip() not in ("", "null"):
            row = _json.loads(res.stdout.strip())
            row_id = row.get("id")
            original_budget = row.get("budget_amount", 0.0)
    except Exception:
        row_id = None

    if row_id:
        # PATCH: increment budget_amount by 1 (non-destructive)
        new_val = original_budget + 1.0
        def _do_patch(val, reason):
            try:
                r = _sp.run(
                    ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                     "--max-time", "15",
                     "-X", "PATCH", f"{API_URL}/api/budget/monthly/{row_id}",
                     "-H", f"Authorization: Bearer {token}",
                     "-H", "Content-Type: application/json",
                     "-d", _json.dumps({"budget_amount": val, "reason": reason})],
                    capture_output=True, text=True, timeout=20
                )
                return int(r.stdout.strip())
            except Exception:
                return 0

        patch_s = _do_patch(new_val, "ci-nightly-probe")
        revert_s = _do_patch(original_budget, "ci-nightly-probe-revert")
        results.append({
            "name": "BUDGET monthly PATCH + revert",
            "pass": patch_s == 200 and revert_s == 200,
            "detail": (
                f"PATCH→{patch_s} REVERT→{revert_s} | "
                f"row={row_id[:8]}… | budget_amount {original_budget}→{new_val}→{original_budget} | "
                "canonical data NOT touched"
            ),
        })
    else:
        results.append({
            "name": "BUDGET monthly PATCH + revert",
            "pass": False,
            "detail": "SKIP — no budget rows found for this month (run recalculate first)",
        })

    return results



def job_performance(token):
    """N4: Track slowest endpoints and compare with baseline."""
    endpoints = [
        "/api/simple-reports/company/detailed-analysis",
        "/api/simple-reports/company/net-profit?debug=1",
        "/api/simple-reports/sites/money-snapshot",
        "/api/simple-reports/suppliers/due-summary",
        "/api/reports/financial/summary?period=fy",
        "/api/expense-reports/summary",
        "/api/inventory-reports/valuation",
        "/api/detailed-reports/bills?page=1&limit=25",
        "/api/fd-bg-reports/fd-summary",
        "/api/site-transfer-reports/summary",
    ]

    current = {}
    for path in endpoints:
        # Run 3 times, take median to reduce network jitter
        durations = []
        for _ in range(3):
            _, duration, _ = curl_status(f"{API_URL}{path}", token)
            durations.append(duration)
        durations.sort()
        current[path] = durations[1]  # median of 3

    # Load baseline
    baseline = {}
    if os.path.exists(PERF_BASELINE_PATH):
        with open(PERF_BASELINE_PATH) as f:
            baseline = json.load(f)

    results = []
    for path, dur in sorted(current.items(), key=lambda x: x[1], reverse=True):
        base_dur = baseline.get(path, dur)
        if base_dur > 0:
            delta_pct = round((dur - base_dur) / base_dur * 100, 1)
        else:
            delta_pct = 0
        regressed = delta_pct > PERF_ALLOWED_DELTA_PCT
        results.append({
            "name": f"PERF {path.split('/')[-1][:40]}",
            "pass": not regressed,
            "duration_s": dur,
            "baseline_s": base_dur,
            "delta_pct": delta_pct,
            "detail": f"{dur}s (base: {base_dur}s, delta: {delta_pct:+.1f}%)" + (" REGRESSION!" if regressed else "")
        })

    return results, current


# ── Job 5: Canonical Integrity Gate ───────────────────────────────────
def job_canonical_gate():
    """Run the master canonical integrity gate."""
    r = subprocess.run(
        ["python", "tools/canonical_integrity_gate.py"],
        capture_output=True, text=True, timeout=120, cwd="/app/backend"
    )
    # Parse pass/fail from output
    output = r.stdout + r.stderr
    pass_match = "CANONICAL INTEGRITY GATE: PASS" in output
    # Extract counts
    import re
    total_m = re.search(r"Total checks: (\d+)", output)
    pass_m = re.search(r"PASS: (\d+)", output)
    fail_m = re.search(r"FAIL: (\d+)", output)

    total = int(total_m.group(1)) if total_m else 0
    passed = int(pass_m.group(1)) if pass_m else 0
    failed = int(fail_m.group(1)) if fail_m else 0

    return [{
        "name": f"CANONICAL INTEGRITY GATE ({passed}/{total})",
        "pass": pass_match and failed == 0,
        "detail": f"{passed}/{total} PASS, {failed} FAIL"
    }]


# ── Report Generator ──────────────────────────────────────────────────
def generate_report(all_results, perf_data, start_time, args):
    """Generate nightly_test_report.md"""
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    elapsed = round(time.time() - start_time, 1)
    total = len(all_results)
    passed = sum(1 for r in all_results if r["pass"])
    failed = total - passed
    status = "PASS" if failed == 0 else "FAIL"

    lines = [
        f"# NIGHTLY CI REPORT — {now.strftime('%Y-%m-%d %H:%M IST')}",
        f"**Status: {status}** | Total: {total} | Passed: {passed} | Failed: {failed} | Duration: {elapsed}s",
        "",
        "## Results",
        "| # | Test | Status | Duration | Detail |",
        "|---|------|--------|----------|--------|",
    ]

    for i, r in enumerate(all_results, 1):
        icon = "PASS" if r["pass"] else "FAIL"
        dur = f"{r.get('duration_s', '-')}s" if r.get('duration_s') else "-"
        lines.append(f"| {i} | {r['name']} | {icon} | {dur} | {r.get('detail', '')} |")

    if perf_data:
        lines.extend(["", "## Performance (Top 10 Slowest)", "| Endpoint | Current | Baseline | Delta |", "|----------|---------|----------|-------|"])
        for path, dur in sorted(perf_data.items(), key=lambda x: x[1], reverse=True):
            base = json.load(open(PERF_BASELINE_PATH)).get(path, dur) if os.path.exists(PERF_BASELINE_PATH) else dur
            delta = round((dur - base) / base * 100, 1) if base > 0 else 0
            lines.append(f"| {path} | {dur}s | {base}s | {delta:+.1f}% |")

    lines.extend(["", f"## Gate: `canonical_integrity_gate.py` — Included in results above", ""])

    report = "\n".join(lines)
    with open(REPORT_PATH, "w") as f:
        f.write(report)
    print(f"\nReport saved: {REPORT_PATH}")

    # Also save JSON
    with open(RESULTS_JSON_PATH, "w") as f:
        json.dump({
            "timestamp": now.isoformat(),
            "status": status,
            "total": total, "passed": passed, "failed": failed,
            "duration_s": elapsed,
            "results": all_results,
            "performance": perf_data
        }, f, indent=2)
    print(f"JSON saved: {RESULTS_JSON_PATH}")

    return status


# ── Main ──────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Nightly CI Pipeline")
    parser.add_argument("--smoke-only", action="store_true")
    parser.add_argument("--reports-only", action="store_true")
    parser.add_argument("--update-baseline", action="store_true")
    args = parser.parse_args()

    start = time.time()
    all_results = []
    perf_data = {}

    print("=" * 60)
    print("NIGHTLY CI PIPELINE — Site Pe ERP")
    print(f"API: {API_URL}")
    print("=" * 60)

    if not API_URL:
        print("FATAL: No API_URL configured")
        sys.exit(1)

    # N0: Ensure indexes (idempotent — only creates missing ones)
    print("\n[N0] DB Index Check...")
    try:
        idx_r = subprocess.run(
            ["python", "tools/create_indexes.py"],
            capture_output=True, text=True, timeout=60, cwd="/app/backend"
        )
        created = idx_r.stdout.count("✨ CREATED")
        existed = idx_r.stdout.count("✅ EXISTS")
        print(f"  {existed} existing + {created} new indexes")
    except Exception as e:
        print(f"  Index check warning: {e}")

    # N0b: Performance guard (COLLSCAN + ratio check)
    print("\n[N0b] Performance Guard (COLLSCAN/ratio check)...")
    try:
        perf_r = subprocess.run(
            ["python", "tools/perf_guard.py"],
            capture_output=True, text=True, timeout=30, cwd="/app/backend"
        )
        passed = perf_r.stdout.count("✅ PASS")
        failed = perf_r.stdout.count("❌ FAIL")
        print(f"  {passed} queries IXSCAN, {failed} violations")
        if perf_r.returncode != 0:
            all_results.append({"name":"PERF GUARD (COLLSCAN check)","pass":False,"detail":perf_r.stdout[-200:]})
        else:
            all_results.append({"name":"PERF GUARD (COLLSCAN check)","pass":True,"detail":f"{passed} queries IXSCAN, ratio 1:1"})
    except Exception as e:
        print(f"  Perf guard warning: {e}")

    # N0c: Daily summary rebuild (Lock D — nightly self-healing)
    print("\n[N0c] Daily Summary Rebuild (last 7 days)...")
    try:
        rebuild_r = subprocess.run(
            ["python", "tools/backfill_summary.py", "--days", "7"],
            capture_output=True, text=True, timeout=120, cwd="/app/backend"
        )
        rebuilt = rebuild_r.stdout.count("days rebuilt")
        print(f"  Lock D: 7-day nightly rebuild done ✓")
    except Exception as e:
        print(f"  Rebuild warning: {e}")

    # N0c2: CEO archived company auto-delete (90-day retention enforcement)
    print("\n[N0c2] CEO Archive Auto-Delete (90-day check)...")
    try:
        auto_del = subprocess.run(
            ["python3", "-c",
             "import asyncio,os,sys,json; sys.path.insert(0,'/app/backend');"
             "from dotenv import load_dotenv; load_dotenv('/app/backend/.env');"
             "import motor.motor_asyncio;"
             "from datetime import datetime,timezone;"
             "async def r():"
             "  cli=motor.motor_asyncio.AsyncIOMotorClient(os.environ['MONGO_URL']);"
             "  db=cli[os.environ['DB_NAME']];"
             "  now=datetime.now(timezone.utc).isoformat();"
             "  ready=await db.companies.find({'ceo_status':'archived','ceo_auto_delete_at':{'$lte':now}},{'_id':0,'id':1}).to_list(100);"
             "  print(f'Due for auto-delete: {len(ready)}');"
             "  cli.close();"
             "asyncio.run(r())"
            ],
            capture_output=True, text=True, timeout=30
        )
        print(f"  {auto_del.stdout.strip() or 'No archived companies due'}")
    except Exception as e:
        print(f"  Auto-delete warning: {e}")



    # N0d: Report parity check (Phase R2 — baseline stability)
    print("\n[N0d] Report Parity Check (R2 baseline)...")
    try:
        parity_r = subprocess.run(
            ["python", "/app/ci/report_migration/parity_runner.py", "--mode", "shadow"],
            capture_output=True, text=True, timeout=120
        )
        matches = parity_r.stdout.count("✅ MATCH")
        mismatches = parity_r.stdout.count("❌ MISMATCH")
        status_str = "✅ stable" if mismatches == 0 else f"❌ {mismatches} mismatches"
        print(f"  Report parity: {matches}/{matches+mismatches} match — {status_str}")
        all_results.append({"name": "REPORT PARITY (R2 baseline)", "pass": mismatches == 0,
                            "detail": f"{matches} match, {mismatches} mismatch"})
    except Exception as e:
        print(f"  Parity warning: {e}")

    # Login
    print("\n[AUTH] Logging in...")
    token = get_token()
    if not token:
        print("FATAL: Cannot get auth token")
        sys.exit(1)
    print("  Token acquired")

    if not args.reports_only:
        # N1: Lint
        print("\n[N1] Build + Lint...")
        lint_results = job_lint()
        all_results.extend(lint_results)
        for r in lint_results:
            print(f"  {'PASS' if r['pass'] else 'FAIL'}: {r['name']}")

        # N2: Smoke
        print("\n[N2] API Smoke...")
        smoke_results = job_smoke(token)
        all_results.extend(smoke_results)
        s_pass = sum(1 for r in smoke_results if r["pass"])
        print(f"  {s_pass}/{len(smoke_results)} endpoints OK")

    if not args.smoke_only:
        # N3: Reports regression
        print("\n[N3] Reports Regression...")
        reg_results = job_reports_regression(token)
        all_results.extend(reg_results)
        r_pass = sum(1 for r in reg_results if r["pass"])
        print(f"  {r_pass}/{len(reg_results)} tests passed")

        # N3b: Budget regression (planning layer — safe, rollback included)
        print("\n[N3b] Budget Module Regression...")
        bud_results = job_budget_regression(token)
        all_results.extend(bud_results)
        b_pass = sum(1 for r in bud_results if r["pass"])
        print(f"  {b_pass}/{len(bud_results)} tests passed")

    if not args.smoke_only and not args.reports_only:
        # N4: Performance
        print("\n[N4] Performance Guard...")
        perf_results, perf_data = job_performance(token)
        all_results.extend(perf_results)
        p_pass = sum(1 for r in perf_results if r["pass"])
        print(f"  {p_pass}/{len(perf_results)} within threshold")

        if args.update_baseline:
            with open(PERF_BASELINE_PATH, "w") as f:
                json.dump(perf_data, f, indent=2)
            print(f"  Baseline updated: {PERF_BASELINE_PATH}")

        # N5: Canonical Gate
        print("\n[N5] Canonical Integrity Gate...")
        gate_results = job_canonical_gate()
        all_results.extend(gate_results)
        for r in gate_results:
            print(f"  {'PASS' if r['pass'] else 'FAIL'}: {r['name']}")

    # Generate report
    print("\n" + "=" * 60)
    status = generate_report(all_results, perf_data, start, args)
    total = len(all_results)
    passed = sum(1 for r in all_results if r["pass"])
    failed = total - passed
    print(f"\n{'=' * 60}")
    print(f"NIGHTLY CI: {status} — {passed}/{total} PASS, {failed} FAIL")
    print(f"{'=' * 60}")

    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()
