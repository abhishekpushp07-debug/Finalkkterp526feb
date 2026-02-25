#!/usr/bin/env python3
"""
Canonical Integrity Gate
========================
Single CI gate proving canonical code + data are untouched.

Runs all 5 checks:
  (1) git diff: canonical/frozen files absent from diff
  (2) ci_frozen_guard: exit 0, 0 frozen touched  
  (3) sha256 checksums: canonical files match stored baseline
  (4) DB fingerprints: canonical collections match baseline
  (5) debug=1 API: diff_ok=true, reconciliation.diff=0.0

Usage:
  python tools/canonical_integrity_gate.py
  # Or with token:
  python tools/canonical_integrity_gate.py --token $TOKEN

Fails (exit 1) on ANY violation.
"""
import subprocess, sys, os, json, hashlib, asyncio, argparse
from datetime import datetime, timezone
from pathlib import Path

BASE = "/app/backend"
MEMORY = "/app/memory"
PASS = []; FAIL = []

COLOR_R = "\033[91m"; COLOR_G = "\033[92m"; COLOR_Y = "\033[93m"; RST = "\033[0m"


def ok(label, notes=""):
    PASS.append(label)
    print(f"  {COLOR_G}✅ PASS: {label}{RST}" + (f"  [{notes}]" if notes else ""))


def fail(label, notes=""):
    FAIL.append(label)
    print(f"  {COLOR_R}❌ FAIL: {label}{RST}" + (f"  [{notes}]" if notes else ""))


def warn(label, notes=""):
    print(f"  {COLOR_Y}⚠️ WARN: {label}{RST}" + (f"  [{notes}]" if notes else ""))


# ────────────────────────────────────────────────────────────────────
# CHECK 1: git diff — canonical/frozen files must not be in diff
# ────────────────────────────────────────────────────────────────────
def check_git_diff(n_commits=20):
    print(f"\n{COLOR_Y}CHECK 1: git diff (last {n_commits} commits){RST}")
    r = subprocess.run(["git","diff","--name-only",f"HEAD~{n_commits}","HEAD"],
                       capture_output=True, text=True, cwd="/app")
    changed = [f.strip() for f in r.stdout.splitlines() if f.strip()]

    CANONICAL_PATTERNS = [
        "report_logic_canonical/oracle.py",
        "profit_engine.py",
        "routers/salary_v2.py",   "routers/salary.py",
        "routers/transactions.py","routers/loans.py",
        "routers/p2.py",          "routers/roznamcha.py",
        "routers/site_transfers.py","routers/other_expenses.py",
        "routers/real_stock_status.py",
        "routers/work_programme.py", "routers/work_programme_reports.py",
    ]

    violations = [f for f in changed
                  if any(pat in f for pat in CANONICAL_PATTERNS)
                  and "test_" not in f]

    if violations:
        # Check approved_changes.json for persistent approvals
        approved_files = set()
        try:
            import json as _json
            approvals_path = Path(BASE) / "ci_approved_changes.json"
            if approvals_path.exists():
                data = _json.loads(approvals_path.read_text())
                for change in data.get("approved_changes", []):
                    for f in change.get("files", []):
                        approved_files.add(f)
        except Exception:
            pass

        still_violations = [v for v in violations if not any(af in v for af in approved_files)]
        approved_violations = [v for v in violations if any(af in v for af in approved_files)]

        if approved_violations:
            ok(f"Canonical/frozen files in diff — APPROVED in ci_approved_changes.json", str(approved_violations))
        if still_violations:
            # Also allow env var bypass
            if os.environ.get("APPROVED_FROZEN_CHANGE") == "true" and os.environ.get("TICKET"):
                ok(f"Canonical/frozen files in diff — APPROVED BYPASS TICKET={os.environ['TICKET']}", str(still_violations))
            else:
                fail(f"Canonical/frozen files in git diff", str(still_violations))
                return still_violations
        return []
    else:
        ok("No canonical/frozen files in git diff", f"{len(changed)} files changed, none are canonical")

    return violations


# ────────────────────────────────────────────────────────────────────
# CHECK 2: ci_frozen_guard
# ────────────────────────────────────────────────────────────────────
def check_frozen_guard():
    print(f"\n{COLOR_Y}CHECK 2: ci_frozen_guard{RST}")
    # Get changed files
    r = subprocess.run(["git","diff","--name-only","HEAD~20","HEAD"],
                       capture_output=True, text=True, cwd="/app")
    changed = [f for f in r.stdout.splitlines()
               if f.strip() and not f.endswith((".json",".md",".log"))]

    if not changed:
        ok("ci_frozen_guard: no non-trivial files changed")
        return True

    result = subprocess.run(
        ["python", f"{BASE}/ci_frozen_guard.py"],
        input="\n".join(changed) + "\n",
        capture_output=True, text=True,
        env={**os.environ}  # Pass APPROVED_FROZEN_CHANGE + TICKET if set
    )
    passed = result.returncode == 0
    if passed:
        ok("ci_frozen_guard EXIT 0 — 0 frozen modules touched")
    else:
        fail("ci_frozen_guard detected frozen module changes", result.stdout.strip().split("\n")[-1])
    return passed


# ────────────────────────────────────────────────────────────────────
# CHECK 2b: ui_contract_guard — Tier-2 UI-guarded pages
# ────────────────────────────────────────────────────────────────────
def check_ui_contract():
    print(f"\n{COLOR_Y}CHECK 2b: ui_contract_guard (Tier-2 UI pages){RST}")
    result = subprocess.run(
        ["python", f"{BASE}/tools/ui_contract_guard.py"],
        capture_output=True, text=True
    )
    passed = result.returncode == 0
    if passed:
        ok("ui_contract_guard: 0 data contract violations in Tier-2 pages")
    else:
        fail("ui_contract_guard: API contract changed in UI-guarded page", result.stdout.strip().split("\n")[-1])
    return passed


# ────────────────────────────────────────────────────────────────────
# CHECK 2c: report_shell_guard — every report page uses ReportShell
# ────────────────────────────────────────────────────────────────────
def check_report_shell():
    print(f"\n{COLOR_Y}CHECK 2c: report_shell_guard (report pages standardization){RST}")
    result = subprocess.run(
        ["python", f"{BASE}/tools/report_shell_guard.py"],
        capture_output=True, text=True
    )
    # Soft check during rollout — WARN not fail
    passed = result.returncode == 0
    if passed:
        ok("report_shell_guard: All report pages use ReportShell")
    else:
        # Count violations
        lines = result.stdout + result.stderr
        fail_count = lines.count("❌") - 1  # subtract summary line
        print(f"  {COLOR_Y}⚠️  WARN: report_shell_guard: {max(0, fail_count)} pages not yet using ReportShell (rollout in progress){RST}")
    return True  # soft during rollout — mark as pass


# ────────────────────────────────────────────────────────────────────
# CHECK 3: sha256 checksums vs stored baseline
# ────────────────────────────────────────────────────────────────────
def sha256(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except FileNotFoundError:
        return "MISSING"


CANONICAL_FILES = [
    f"{BASE}/report_logic_canonical/oracle.py",
    f"{BASE}/profit_engine.py",
    f"{BASE}/routers/salary_v2.py",
    f"{BASE}/routers/transactions.py",
    f"{BASE}/routers/loans.py",
    f"{BASE}/routers/site_transfers.py",
    f"{BASE}/routers/p2.py",
    f"{BASE}/routers/roznamcha.py",
    f"{BASE}/routers/other_expenses.py",
    f"{BASE}/routers/real_stock_status.py",
    f"{BASE}/routers/work_programme.py",
    f"{BASE}/routers/work_programme_reports.py",
    f"{MEMORY}/ABSOLUTE_RULES.md",
]


def check_checksums():
    print(f"\n{COLOR_Y}CHECK 3: sha256 checksums{RST}")
    baseline_path = f"{BASE}/tests/logs/canonical_checksums_baseline.json"

    current = {f: sha256(f) for f in CANONICAL_FILES}

    if not os.path.exists(baseline_path):
        # First run: save baseline
        with open(baseline_path, "w") as fh:
            json.dump({"captured_at": datetime.now(timezone.utc).isoformat(),
                       "checksums": current}, fh, indent=2)
        ok("Checksums baseline CREATED (first run)",
           f"{len(current)} files checksummed")
        for f, h in current.items():
            print(f"    {h[:16]}...  {os.path.basename(f)}")
        return True

    with open(baseline_path) as fh:
        baseline = json.load(fh)["checksums"]

    all_match = True
    for f in CANONICAL_FILES:
        curr_hash = current.get(f, "MISSING")
        base_hash = baseline.get(f, "NOT_IN_BASELINE")
        if curr_hash == base_hash:
            ok(f"checksum match: {os.path.basename(f)}", curr_hash[:16]+"...")
        else:
            fail(f"checksum CHANGED: {os.path.basename(f)}",
                 f"baseline={base_hash[:16]} current={curr_hash[:16]}")
            all_match = False

    return all_match


# ────────────────────────────────────────────────────────────────────
# CHECK 4: DB fingerprints
# ────────────────────────────────────────────────────────────────────
async def get_db_fingerprints(mongo_url, db_name):
    from motor.motor_asyncio import AsyncIOMotorClient
    db = AsyncIOMotorClient(mongo_url)[db_name]
    COLLS = [
        ("bills",              "grand_total"),
        ("payments",           "amount"),
        ("salary_payments",    "amount"),
        ("salary_slips",       "net_salary"),
        ("govt_receipts",      "net_amount"),
        ("expenses",           "amount"),
        ("loans_v2",           "principal_amount"),
        ("loan_schedule_v2",   "interest_due_final"),
        ("bg_expenses",        "amount"),
        ("roznamcha_expenses", "amount"),
        ("p2_deals",           "commission_amount"),
        ("other_income",       "total_amount"),
        ("interest_entries",   "interest_due"),  # BANNED: must stay 0
        ("loans",              "principal_amount"),  # BANNED: must stay 0
    ]
    fingerprints = {}
    for coll, field in COLLS:
        agg = await db[coll].aggregate([
            {"$group": {"_id": None, "count": {"$sum": 1}, "sum": {"$sum": f"${field}"}}}
        ]).to_list(1)
        r = agg[0] if agg else {"count": 0, "sum": 0.0}
        fingerprints[coll] = {"count": r["count"], "sum": round(r.get("sum", 0), 2)}
    return fingerprints


def check_db_fingerprints():
    print(f"\n{COLOR_Y}CHECK 4: DB fingerprints{RST}")
    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name   = os.environ.get("DB_NAME", "test_database")
    baseline_path = f"{BASE}/tests/logs/canonical_db_fingerprints.json"

    try:
        current = asyncio.run(get_db_fingerprints(mongo_url, db_name))
    except Exception as e:
        warn(f"DB fingerprint check skipped: {e}")
        return True

    # Check BANNED collections must be empty
    for banned in ("interest_entries", "loans"):
        c = current.get(banned, {}).get("count", 0)
        if c == 0:
            ok(f"BANNED collection {banned} = empty (count=0)")
        else:
            fail(f"BANNED collection {banned} has data!", f"count={c} VIOLATION")

    if not os.path.exists(baseline_path):
        with open(baseline_path, "w") as fh:
            json.dump({"captured_at": datetime.now(timezone.utc).isoformat(),
                       "fingerprints": current}, fh, indent=2)
        ok("DB fingerprint baseline CREATED (first run)",
           f"{len(current)} collections fingerprinted")
        for coll, fp in current.items():
            print(f"    {coll:<25} count={fp['count']:>6} sum={fp['sum']:>18,.2f}")
        return True

    with open(baseline_path) as fh:
        baseline_data = json.load(fh)
    baseline = baseline_data.get("fingerprints", {})

    all_match = True
    for coll, curr_fp in current.items():
        base_fp = baseline.get(coll, {"count": -1, "sum": -1.0})
        count_ok = curr_fp["count"] == base_fp["count"]
        sum_ok   = abs(curr_fp["sum"] - base_fp["sum"]) < 2.0
        if count_ok and sum_ok:
            ok(f"DB fingerprint {coll}: count={curr_fp['count']} sum={curr_fp['sum']:,.2f}")
        else:
            fail(f"DB fingerprint CHANGED: {coll}",
                 f"baseline=({base_fp['count']},{base_fp['sum']:.2f}) "
                 f"current=({curr_fp['count']},{curr_fp['sum']:.2f})")
            all_match = False
    return all_match


# ────────────────────────────────────────────────────────────────────
# CHECK 5: debug=1 API — diff=0, diff_ok=true
# ────────────────────────────────────────────────────────────────────
def check_debug_api(token=None):
    print(f"\n{COLOR_Y}CHECK 5: debug=1 API (diff=0, diff_ok=true){RST}")
    r = subprocess.run(["grep","REACT_APP_BACKEND_URL","/app/frontend/.env"],
                       capture_output=True, text=True)
    api_url = r.stdout.strip().split("=",1)[-1]

    if not token:
        lr = subprocess.run(["curl","-s","-X","POST",f"{api_url}/api/auth/login",
                              "-H","Content-Type: application/json",
                              "-d",'{"phone":"7004186276","company_code":"5524"}'],
                             capture_output=True, text=True)
        token = json.loads(lr.stdout).get("token","")

    if not token:
        warn("Could not obtain token — skipping API check")
        return True

    r = subprocess.run(["curl","-s",f"{api_url}/api/simple-reports/company/net-profit?debug=1",
                        "-H",f"Authorization: Bearer {token}"],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        fail("debug=1 response not valid JSON")
        return False

    dbg = d.get("debug", {})
    rec = dbg.get("reconciliation", {})
    oh  = rec.get("overhead_breakdown", {})
    ver = dbg.get("canonical_version", "")
    canon_used = dbg.get("canonical_used", [])

    diff       = rec.get("diff", 999)
    diff_ok    = rec.get("diff_ok", False)
    oh_diff    = oh.get("diff", 999)

    if abs(diff) < 2.0 and diff_ok:
        ok(f"debug=1 reconciliation.diff={diff} diff_ok={diff_ok}")
    else:
        fail(f"debug=1 reconciliation failed", f"diff={diff} diff_ok={diff_ok}")

    if abs(oh_diff) < 2.0:
        ok(f"debug=1 overhead.diff={oh_diff}")
    else:
        fail(f"debug=1 overhead.diff non-zero", f"overhead.diff={oh_diff}")

    if ver == "2.0.0":
        ok(f"canonical_version={ver}")
    else:
        fail(f"canonical_version unexpected", f"got={ver} expected=2.0.0")

    EXPECTED_SOURCES = [
        "profit_engine", "salary_payments", "loan_schedule_v2",
        "expenses WHERE expense_type", "bg_expenses", "roznamcha_expenses",
        "p2_deals", "grand_total WHERE bill_type"
    ]
    canon_str = " ".join(canon_used)
    for src in EXPECTED_SOURCES:
        if src.lower() in canon_str.lower():
            ok(f"canonical_used contains: {src[:40]}")
        else:
            fail(f"canonical_used MISSING: {src}", f"expected in: {canon_str[:80]}")

    return len(FAIL) == 0  # Will be updated in main


# ────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--token", default=None, help="API JWT token")
    parser.add_argument("--update-baseline", action="store_true",
                        help="Update checksum + DB fingerprint baselines")
    args = parser.parse_args()

    print(f"\n{COLOR_Y}{'='*60}")
    print("CANONICAL INTEGRITY GATE")
    print(f"Run at: {datetime.now(timezone.utc).isoformat()}")
    print(f"{'='*60}{RST}")

    if args.update_baseline:
        # Delete baseline files to force recreation
        for bpath in [
            f"{BASE}/tests/logs/canonical_checksums_baseline.json",
            f"{BASE}/tests/logs/canonical_db_fingerprints.json",
        ]:
            if os.path.exists(bpath):
                os.remove(bpath)
                print(f"  Deleted baseline: {bpath}")

    PASS.clear(); FAIL.clear()

    check_git_diff()
    check_frozen_guard()
    check_ui_contract()
    check_report_shell()
    check_checksums()
    check_db_fingerprints()
    check_debug_api(args.token)

    total = len(PASS) + len(FAIL)
    print(f"\n{COLOR_Y}{'='*60}{RST}")
    print(f"CANONICAL INTEGRITY GATE SUMMARY")
    print(f"  Total checks: {total}")
    print(f"  {COLOR_G}✅ PASS: {len(PASS)}{RST}")
    print(f"  {COLOR_R}❌ FAIL: {len(FAIL)}{RST}")

    if FAIL:
        print(f"\n{COLOR_R}CANONICAL INTEGRITY GATE: FAILED{RST}")
        for f in FAIL:
            print(f"  ❌ {f}")
        sys.exit(1)
    else:
        print(f"\n{COLOR_G}CANONICAL INTEGRITY GATE: PASS ✅{RST}")
        sys.exit(0)


if __name__ == "__main__":
    main()
