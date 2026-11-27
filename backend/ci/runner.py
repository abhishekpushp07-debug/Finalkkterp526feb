"""
Nightly Regression Test Runner
Runs all 3 pytest suites, captures results, stores in MongoDB.
"""
import subprocess
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone

SUITES = [
    {"name": "Schema & Coverage", "file": "tests/test_ultimate_erp_schema.py"},
    {"name": "Mutations (CRUD)", "file": "tests/test_ultimate_erp_mutations.py"},
    {"name": "Ultimate 300 (GET + Oracle)", "file": "tests/ultimate_erp_300.py"},
]

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = "/root/.venv/bin/python3"


def _parse_summary(output: str):
    """Parse pytest summary line like '799 passed, 2 failed in 128.24s'"""
    m = re.search(r"(\d+)\s+passed", output)
    passed = int(m.group(1)) if m else 0
    m = re.search(r"(\d+)\s+failed", output)
    failed = int(m.group(1)) if m else 0
    m = re.search(r"(\d+)\s+skipped", output)
    skipped = int(m.group(1)) if m else 0
    m = re.search(r"in\s+([\d.]+)s", output)
    duration = float(m.group(1)) if m else 0
    m = re.search(r"(\d+)\s+errors?\b", output)
    errors = int(m.group(1)) if m else 0
    return passed, failed, skipped, duration, errors


def verdict(returncode, passed, failed, errors):
    """Audit A51: green only when the suite really ran tests, none failed or errored, and pytest itself said OK."""
    if failed or errors:
        return "fail", f"{failed} failed, {errors} errors"
    if passed == 0:
        return "no_tests", f"no test ran (pytest exit code {returncode})"
    if returncode != 0:
        return "fail", f"pytest exit code {returncode}"
    return "pass", f"{passed} passed"


def _extract_failures(output: str):
    """Extract individual failure details from pytest output."""
    failures = []
    lines = output.split("\n")
    for i, line in enumerate(lines):
        if "FAILED" in line and "::" in line:
            test_name = line.split("FAILED")[-1].strip().lstrip(" ").rstrip(" -")
            if not test_name:
                parts = line.split("::")
                test_name = parts[-1].split(" ")[0] if parts else line
            # Try to grab the error line right before
            error_line = ""
            for j in range(max(0, i - 3), i):
                if "AssertionError" in lines[j] or "assert" in lines[j] or "Error" in lines[j]:
                    error_line = lines[j].strip()
                    break
            failures.append({"test": test_name, "error": error_line})
    return failures


def run_regression(triggered_by: str = "scheduler"):
    """Run all test suites and return a structured report dict."""
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)
    suite_results = []
    total_passed = 0
    total_failed = 0
    total_skipped = 0
    total_duration = 0.0
    all_failures = []

    for suite in SUITES:
        if not os.path.isfile(os.path.join(BACKEND_DIR, suite["file"])):
            suite_results.append({"name": suite["name"], "file": suite["file"], "passed": 0, "failed": 0, "skipped": 0, "duration_s": 0,
                                  "status": "missing", "reason": "required test file not found", "failures": []})
            total_failed += 1
            all_failures.append({"test": "SUITE_MISSING", "error": f"{suite['file']} not found", "suite": suite["name"]})
            continue
        try:
            result = subprocess.run(
                [PYTHON, "-m", "pytest", suite["file"], "-v", "--tb=short", "-q"],
                capture_output=True, text=True, timeout=600,
                cwd=BACKEND_DIR,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            )
            output = (result.stdout or "") + "\n" + (result.stderr or "")
            passed, failed, skipped, duration, errors = _parse_summary(output)
            status, reason = verdict(result.returncode, passed, failed, errors)

            # If pytest found 0 tests, log full output for debugging
            if passed == 0 and failed == 0 and skipped == 0:
                import logging
                logging.warning(f"CI Runner: 0 tests in {suite['name']}. RC={result.returncode}. stdout[-500]={result.stdout[-500:] if result.stdout else 'EMPTY'}. stderr[-500]={result.stderr[-500:] if result.stderr else 'EMPTY'}")

            failures = _extract_failures(output)
            suite_results.append({
                "name": suite["name"],
                "file": suite["file"],
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "duration_s": round(duration, 2),
                "errors": errors,
                "returncode": result.returncode,
                "status": status,
                "reason": reason,
                "failures": failures
            })
            total_passed += passed
            total_failed += failed + errors + int(status != "pass" and not (failed or errors))   # a suite that never ran counts as failed
            total_skipped += skipped
            total_duration += duration
            all_failures.extend([{**f, "suite": suite["name"]} for f in failures])
        except subprocess.TimeoutExpired:
            suite_results.append({
                "name": suite["name"],
                "file": suite["file"],
                "passed": 0, "failed": 0, "skipped": 0,
                "duration_s": 600,
                "status": "timeout",
                "failures": [{"test": "SUITE_TIMEOUT", "error": "Test suite exceeded 10 minute timeout"}]
            })
            total_failed += 1
            all_failures.append({"test": "SUITE_TIMEOUT", "error": f"{suite['name']} timed out", "suite": suite["name"]})
        except Exception as e:
            suite_results.append({
                "name": suite["name"],
                "file": suite["file"],
                "passed": 0, "failed": 0, "skipped": 0,
                "duration_s": 0,
                "status": "error",
                "failures": [{"test": "SUITE_ERROR", "error": str(e)}]
            })
            total_failed += 1
            all_failures.append({"test": "SUITE_ERROR", "error": str(e), "suite": suite["name"]})

    finished_at = datetime.now(timezone.utc)
    overall_status = "pass" if suite_results and all(r["status"] == "pass" for r in suite_results) else "fail"

    report = {
        "id": run_id,
        "triggered_by": triggered_by,
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "wall_time_s": round((finished_at - started_at).total_seconds(), 2),
        "status": overall_status,
        "total_passed": total_passed,
        "total_failed": total_failed,
        "total_skipped": total_skipped,
        "total_tests": total_passed + total_failed + total_skipped,
        "pass_rate": round(total_passed / max(total_passed + total_failed, 1) * 100, 2),
        "total_duration_s": round(total_duration, 2),
        "suites": suite_results,
        "failures": all_failures,
    }
    return report
