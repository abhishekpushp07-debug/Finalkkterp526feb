#!/usr/bin/env python3
"""Run repository release checks and require commit-bound staging evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_SUFFIXES = {".bson", ".csv", ".gz", ".jpeg", ".jpg", ".json", ".pdf", ".png", ".txt", ".xlsx", ".zip"}
ARTIFACT_DIRECTORIES = ("backups", "backend/exports", "backend/uploads")


@dataclass(frozen=True)
class Phase:
    name: str
    evidence: str


PHASES = {
    "01": Phase("Source and repeatable build", "Clean candidate commit, successful frozen install, and artifact digests from CI."),
    "02": Phase("Privacy, credentials and dependencies", "Repository data disposition, current dependency and secret review, and approved remediation or exceptions."),
    "03": Phase("Authentication and tenant isolation", "Staging role, site, company and session isolation matrix with two synthetic tenants."),
    "04": Phase("API contracts and configuration", "Staging probe, API compatibility and runtime-origin tests for the built frontend and API."),
    "05": Phase("Finance and reconciliation", "Signed source-to-ledger reconciliation and replay, reversal and closed-period scenarios."),
    "06": Phase("Inventory and procurement", "Staging unit, count, transfer, consumption and receipt-to-bill reconciliation."),
    "07": Phase("Payroll and work programme", "Payroll recovery and planner fault-injection and replay validation with synthetic staff."),
    "08": Phase("Reports, exports and user journeys", "Scoped UI/API/export parity and accessibility evidence for daily operator journeys."),
    "09": Phase("Capacity and performance", "Representative load, database plans, latency percentiles and overload recovery on staging."),
    "10": Phase("Database migrations and recovery", "Restored synthetic dataset and index rehearsal with verified totals, RPO and RTO."),
    "11": Phase("Deployment and observability", "Canary, alert delivery, rollback and in-flight command recovery drill."),
    "12": Phase("Release approval", "Release decision by an accountable owner with artifact IDs, rollback owner and the first 11 phases reviewed."),
}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).rstrip("\n")


def run_check(name: str, args: list[str], workdir: Path, output: Path, env: dict[str, str]) -> dict:
    log = output / f"{name}.log"
    with log.open("w", encoding="utf-8") as stream:
        try:
            result = subprocess.run(args, cwd=workdir, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=600)
        except subprocess.TimeoutExpired:
            stream.write("\nCheck exceeded 10 minutes.\n")
            return {"name": name, "status": "FAIL", "log": log.name}
        except FileNotFoundError:
            stream.write(f"Missing executable: {args[0]}\n")
            return {"name": name, "status": "BLOCKED", "log": log.name}
    return {"name": name, "status": "PASS" if result.returncode == 0 else "FAIL", "log": log.name}


def unit_check(name: str, test_file: str, output: Path, env: dict[str, str]) -> dict:
    return run_check(
        name, [sys.executable, "-m", "pytest", "-q", "--noconftest", "-p", "pytest_asyncio.plugin",
               "--asyncio-mode=auto", test_file], ROOT, output, env,
    )


def local_checks(output: Path, skip_frontend: bool, base: str | None) -> dict[str, list[dict]]:
    checks: dict[str, list[dict]] = {phase_id: [] for phase_id in PHASES}
    backend_env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT") if key in os.environ}
    backend_env.update({
        "PYTHONPATH": os.pathsep.join((str(ROOT / "backend"), str(ROOT / "backend/tests"))),
        "PYTHON_DOTENV_DISABLED": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "MONGO_URL": "mongodb://127.0.0.1:1",
        "DB_NAME": "erp_release_gate_offline",
        "JWT_SECRET_KEY": "disposable-local-test-key",
    })
    checks["01"].append(run_check("working-diff-check", ["git", "diff", "--check", "HEAD"], ROOT, output, backend_env))
    candidate_diff = ["git", "diff", "--check", f"{base}...HEAD"] if base else ["git", "show", "--format=", "--check", "HEAD"]
    checks["01"].append(run_check("candidate-diff-check", candidate_diff, ROOT, output, backend_env))
    checks["01"].append(run_check(
        "python-syntax", [sys.executable, "-m", "compileall", "-q", "backend"], ROOT, output, backend_env
    ))
    checks["01"].append(unit_check("gate-logic", "scripts/test_erp_release_gate.py", output, backend_env))
    files = git("ls-files", "-z", "--", *ARTIFACT_DIRECTORIES).split("\0")
    artifact_count = sum(Path(path).suffix.lower() in ARTIFACT_SUFFIXES for path in files)
    checks["02"].append({
        "name": "tracked-runtime-artifacts",
        "status": "FAIL" if artifact_count else "PASS",
        "matched_file_count": artifact_count,
    })
    checks["04"].append(run_check(
        "api-import", [sys.executable, "-c", "import server; assert len(server.app.routes) > 0"],
        ROOT, output, backend_env,
    ))
    checks["04"].append(run_check(
        "readiness-lifecycle", [sys.executable, "-m", "pytest", "-q", "--noconftest", "-p", "pytest_asyncio.plugin",
                                "--asyncio-mode=auto",
                                "backend/tests/test_iteration101_deployment_readiness.py::TestStartupReadinessUnit",
                                "backend/tests/test_iteration101_deployment_readiness.py::TestServerLifecycleReadiness"],
        ROOT, output, backend_env,
    ))
    checks["05"].append(unit_check(
        "bank-write-fence", "backend/tests/test_bank_write_fence_middleware_unit.py", output, backend_env
    ))
    checks["06"].append(unit_check(
        "material-accounting", "backend/tests/test_material_accounting_regressions.py", output, backend_env
    ))
    checks["07"].append(unit_check(
        "planner-validation", "backend/tests/test_work_programme_plan_validation.py", output, backend_env
    ))
    checks["10"].append(unit_check("backup-upload-limit", "tests/test_backup_upload_limit.py", output, backend_env))

    if skip_frontend:
        checks["08"].append({"name": "frontend-production-build", "status": "BLOCKED"})
        checks["09"].append({"name": "frontend-size-budget", "status": "BLOCKED"})
        return checks

    frontend = ROOT / "frontend"
    frontend_env = backend_env | {
        "BUILD_PATH": str(output / "frontend-build"),
        "REACT_APP_BACKEND_URL": "https://erp-release-gate.invalid",
        "BUDGET_MODE": "fail",
        "BUILD_DIR": str(output / "frontend-build"),
    }
    build = run_check("frontend-production-build", ["npm", "run", "build:prod"], frontend, output, frontend_env)
    checks["08"].append(build)
    if build["status"] == "PASS":
        checks["09"].append(run_check(
            "frontend-size-budget", ["npm", "run", "ci:budgets"], frontend, output, frontend_env
        ))
    else:
        checks["09"].append({"name": "frontend-size-budget", "status": "BLOCKED"})
    return checks


def read_evidence(path: Path | None, candidate: str, dirty: bool) -> dict:
    if path is None:
        return {}
    if dirty:
        raise ValueError("Commit the candidate before supplying release evidence.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("commit") != candidate:
        raise ValueError("The evidence manifest must name the current full commit SHA.")
    records = manifest.get("phases")
    if not isinstance(records, dict) or records.keys() - PHASES.keys():
        raise ValueError("The manifest phases must use IDs 01 to 12.")
    for phase_id, record in records.items():
        if not isinstance(record, dict) or record.get("status") not in {"PASS", "FAIL"}:
            raise ValueError(f"Phase {phase_id} needs PASS or FAIL evidence.")
        reviewer = record.get("reviewer")
        relative_path = record.get("artifact")
        if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(relative_path, str) or not relative_path:
            raise ValueError(f"Phase {phase_id} needs a reviewer and relative artifact path.")
        artifact = (path.parent / relative_path).resolve()
        if Path(relative_path).is_absolute() or not artifact.is_relative_to(path.parent.resolve()) or not artifact.is_file():
            raise ValueError(f"Phase {phase_id} artifact must be a file inside the evidence directory.")
        with artifact.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != record.get("sha256"):
            raise ValueError(f"Phase {phase_id} artifact checksum did not match.")
    return records


def phase_status(checks: list[dict], evidence: dict | None) -> str:
    statuses = {check["status"] for check in checks}
    if "FAIL" in statuses or (evidence and evidence["status"] == "FAIL"):
        return "FAIL"
    if "BLOCKED" in statuses or evidence is None:
        return "BLOCKED"
    return "PASS"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New directory for JSON, logs and the build.")
    parser.add_argument("--evidence", type=Path, help="JSON manifest of reviewed evidence from isolated staging.")
    parser.add_argument("--base", help="Compare all candidate commits to this Git base ref.")
    parser.add_argument("--skip-frontend", action="store_true", help="Skip frontend checks and mark them blocked.")
    args = parser.parse_args()
    candidate = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain=v1"))
    try:
        evidence = read_evidence(args.evidence, candidate, dirty)
        base = git("rev-parse", "--verify", "--end-of-options", f"{args.base}^{{commit}}") if args.base else None
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    checks = local_checks(output, args.skip_frontend, base)
    phases = {}
    for phase_id, phase in PHASES.items():
        status = phase_status(checks[phase_id], evidence.get(phase_id))
        if phase_id == "12" and status == "PASS" and any(result["status"] != "PASS" for result in phases.values()):
            status = "BLOCKED"
        phases[phase_id] = {
            "name": phase.name,
            "status": status,
            "acceptance_evidence": phase.evidence,
            "checks": checks[phase_id],
            "review_record": evidence.get(phase_id),
        }
        print(f"{phase_id}  {status:7}  {phase.name}")
    decision = "GO" if all(phase["status"] == "PASS" for phase in phases.values()) else "HOLD"
    report = {"commit": candidate, "dirty": dirty, "generated_at": datetime.now(timezone.utc).isoformat(),
              "decision": decision, "phases": phases}
    (output / "release-gate.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{decision}  {output / 'release-gate.json'}")
    return 0 if decision == "GO" else 1


if __name__ == "__main__":
    sys.exit(main())
