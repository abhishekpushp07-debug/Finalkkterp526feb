"""Full175 campaign artifact integrity checks for resumable journey runner."""

from __future__ import annotations

import json
from pathlib import Path


MANIFEST = Path("/app/test_reports/full175/manifest.json")
CAMPAIGN = Path("/app/test_reports/full175/campaign.json")


def _walk(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield (k, v)
            yield from _walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v)


def test_full175_artifacts_exist_and_have_175_rows():
    # Module: Campaign generation contract checks
    assert MANIFEST.exists(), "manifest.json missing"
    assert CAMPAIGN.exists(), "campaign.json missing"

    campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
    rows = campaign.get("rows", [])
    assert len(rows) == 175


def test_full175_rows_have_required_fields_and_valid_statuses():
    # Module: Row schema checks for handoff compatibility
    campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
    rows = campaign["rows"]
    allowed = {"PASSED", "BLOCKED", "FAILED", "NOT_RUN"}
    required = {
        "id", "route", "journey_source_ids", "expected", "observed", "exact_assertions",
        "lifecycle_stages", "date_boundaries", "scope_checks", "export_checks", "ui_checks",
        "response_timings", "status", "blockers",
    }
    for row in rows:
        assert required.issubset(set(row.keys()))
        assert row["status"] in allowed


def test_full175_no_plain_tokens_persisted_in_artifacts():
    # Module: Security check - bearer tokens must not be stored
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
    for k, v in list(_walk(manifest)) + list(_walk(campaign)):
        if k.lower() in {"token", "access_token", "refresh_token"}:
            assert v == "REDACTED"
