"""Iteration143 static regression: explicit-access policy inventory/decision/mutation guards."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path("/app")
FRONTEND = ROOT / "frontend"
INV_SCRIPT = FRONTEND / "scripts" / "inventory-control-policies.cjs"
REVIEW_SCRIPT = FRONTEND / "scripts" / "review-control-policies.cjs"
MUTATION_SCRIPT = FRONTEND / "scripts" / "check-mutation-policy.cjs"


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(FRONTEND), capture_output=True, text=True, check=False)


def test_iteration143_control_policy_inventory_review_and_mutation_guard(tmp_path: Path):
    # Module: inventory scan must include onChange/onValueChange/onCheckedChange/onBlur/onKeyDown handlers.
    inv_out = tmp_path / "control_candidates_143.json"
    manifest_out = tmp_path / "control_manifest_143.json"
    mutation_out = tmp_path / "mutation_findings_143.jsonl"

    inv = _run(["node", str(INV_SCRIPT), str(inv_out)])
    assert inv.returncode == 0, inv.stderr or inv.stdout
    assert "Review candidates: 1708" in inv.stdout, inv.stdout

    rev = _run(["node", str(REVIEW_SCRIPT), str(inv_out), str(manifest_out)])
    assert rev.returncode == 0, rev.stderr or rev.stdout
    assert "DECISIONS 1660 PENDING 0" in rev.stdout, rev.stdout

    manifest = json.loads(manifest_out.read_text(encoding="utf-8"))
    unreviewed = [k for k, v in manifest.items() if v.get("action") == "UNREVIEWED"]
    assert not unreviewed, f"Unreviewed handlers found: {unreviewed[:10]}"

    mut = _run(["node", str(MUTATION_SCRIPT)])
    assert mut.returncode == 0, mut.stderr or mut.stdout
    mutation_out.write_text(mut.stdout, encoding="utf-8")

    lines = [ln for ln in mut.stdout.splitlines() if ln.strip()]
    assert len(lines) <= 1, f"Unexpected mutation findings: {lines[:5]}"
    if lines:
        row = json.loads(lines[0])
        assert row.get("file") == "components/ResponsiveTable.js", row
        assert "next.delete(id)" in json.dumps(row), row
