import hashlib
import json

import pytest

from erp_release_gate import phase_status, read_evidence


def test_phase_states_require_checks_and_evidence():
    passing = {"status": "PASS"}
    failing = {"status": "FAIL"}
    blocked = {"status": "BLOCKED"}

    assert phase_status([passing], None) == "BLOCKED"
    assert phase_status([passing], passing) == "PASS"
    assert phase_status([passing], failing) == "FAIL"
    assert phase_status([blocked], passing) == "BLOCKED"
    assert phase_status([blocked, failing], passing) == "FAIL"


def test_manifest_accepts_only_exact_committed_evidence(tmp_path):
    artifact = tmp_path / "proof.txt"
    artifact.write_text("Synthetic staging report", encoding="utf-8")
    record = {
        "status": "PASS",
        "reviewer": "Staging release owner",
        "artifact": artifact.name,
        "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"commit": "candidate", "phases": {"01": record}}), encoding="utf-8")

    assert read_evidence(manifest, "candidate", dirty=False) == {"01": record}
    with pytest.raises(ValueError, match="full commit SHA"):
        read_evidence(manifest, "different", dirty=False)
    with pytest.raises(ValueError, match="Commit the candidate"):
        read_evidence(manifest, "candidate", dirty=True)

    artifact.write_text("Different staging report", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        read_evidence(manifest, "candidate", dirty=False)
