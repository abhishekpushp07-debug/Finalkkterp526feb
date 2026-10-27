"""Iteration162 extended verification: idempotency replay, cutoff logic, endpoint parity checks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phase162_source_manifest.json")
UI_KEYS_PATH = Path("/app/test_reports/phase162_ui_request_keys.json")


def _req(session, method: str, path: str, expected=200, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:1000]}"
    return resp


def _money(v):
    return round(float(v or 0), 2)


@pytest.fixture(scope="module")
def owner_xx_session():
    # Module: primary owner for bounded PHAUD162 checks.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_gc_session():
    # Module: second tenant read-only bank-id isolation probe.
    return login_session("GC0001", "9000000001")


@pytest.fixture(scope="module")
def manifest():
    # Module: persisted source IDs for iteration162 story.
    assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ui_keys():
    # Module: captured UI Idempotency-Key values for replay verification.
    assert UI_KEYS_PATH.exists(), f"Missing UI keys capture: {UI_KEYS_PATH}"
    rows = json.loads(UI_KEYS_PATH.read_text(encoding="utf-8"))
    assert rows and len(rows) >= 2
    return rows


def test_01_ui_request_key_replay_no_duplicate(owner_xx_session, manifest, ui_keys):
    # Module: same successful key+payload replay must not create extra receipt rows.
    deal_id = manifest["ids"]["deal_id"]
    before = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    before_count = len(before.get("receipts", []))

    first = ui_keys[0]
    headers = {"Idempotency-Key": first["idempotency_key"], "Content-Type": "application/json"}
    payload = json.loads(first["post_data"])
    replay = _req(owner_xx_session, "POST", "/api/p2/receipts", (200, 201), headers=headers, json=payload).json()
    assert replay.get("receipt", {}).get("id"), "Replay should return canonical receipt payload"

    after = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    after_count = len(after.get("receipts", []))
    assert after_count == before_count == 2


def test_02_ui_request_key_conflict_payload_changed(owner_xx_session, manifest, ui_keys):
    # Module: same key with changed payload must be rejected and keep receipt count stable.
    deal_id = manifest["ids"]["deal_id"]
    first = ui_keys[0]
    payload = json.loads(first["post_data"])
    payload["reference_no"] = "PHAUD162-CASH-CHANGED"
    headers = {"Idempotency-Key": first["idempotency_key"], "Content-Type": "application/json"}

    _req(owner_xx_session, "POST", "/api/p2/receipts", 409, headers=headers, json=payload)

    after = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    assert len(after.get("receipts", [])) == 2
    assert _money(after["deal"].get("received_total")) == 5000.0


def test_03_cutoff_dashboard_january_open_position(owner_xx_session, manifest):
    # Module: January cutoff should show open pending position despite later February closure.
    party_id = manifest["ids"]["supplier_id"]
    data = _req(owner_xx_session, "GET", "/api/p2/dashboard", 200, params={
        "party_id": party_id,
        "date_from": "2026-01-01",
        "date_to": "2026-01-31",
    }).json()
    deals = data.get("deals", [])
    target = next((d for d in deals if d.get("id") == manifest["ids"]["deal_id"]), None)
    assert target, "Expected PHAUD162 deal in January dashboard cohort"
    assert target.get("status") == "OPEN"
    assert _money(target.get("pending")) == 3000.0


def test_04_party_statement_jan_feb_bridge(owner_xx_session, manifest):
    # Module: party-scoped Jan/Feb bridge with chronological event carry-forward.
    pid = manifest["ids"]["supplier_id"]

    jan = _req(owner_xx_session, "GET", "/api/p2-reports/party-statement", 200, params={
        "party_id": pid,
        "date_from": "2026-01-01",
        "date_to": "2026-01-31",
    }).json()
    feb = _req(owner_xx_session, "GET", "/api/p2-reports/party-statement", 200, params={
        "party_id": pid,
        "date_from": "2026-02-01",
        "date_to": "2026-02-28",
    }).json()

    assert _money(jan["tiles"].get("closing_signed_position")) == 3000.0
    assert _money(feb["tiles"].get("opening_pending")) == 3000.0
    assert _money(feb["tiles"].get("received")) == 3000.0
    assert _money(feb["tiles"].get("closing_signed_position")) == 0.0


def test_05_negative_wrong_company_and_inactive_source(owner_xx_session, owner_gc_session, manifest):
    # Module: wrong-company bank + inactive bank source rejection checks without side effects.
    deal_id = manifest["ids"]["deal_id"]
    before = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    before_count = len(before.get("receipts", []))

    gc_banks = _req(owner_gc_session, "GET", "/api/bank-accounts", 200, params={"page": 1, "limit": 20}).json().get("accounts", [])
    if gc_banks:
        _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
            "p2_deal_id": deal_id,
            "receipt_date": "2026-02-03",
            "amount_received": 100,
            "mode": "upi",
            "bank_account_id": gc_banks[0]["id"],
        })

    own_banks = _req(owner_xx_session, "GET", "/api/bank-accounts", 200, params={"page": 1, "limit": 200}).json().get("accounts", [])
    inactive = next((b for b in own_banks if b.get("status") != "active" or b.get("active") is False), None)
    if inactive:
        _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
            "p2_deal_id": deal_id,
            "receipt_date": "2026-02-03",
            "amount_received": 100,
            "mode": "bank",
            "bank_account_id": inactive["id"],
        })
    else:
        pytest.skip("No inactive bank present for negative source check in this tenant")

    after = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    assert len(after.get("receipts", [])) == before_count


def test_06_bank_reconciliation_endpoint_contract(owner_xx_session, manifest):
    # Module: actual registered comprehensive/source routes; no fabricated aliases.
    bank_b_id = manifest["ids"]["bank_b_id"]

    comprehensive = _req(owner_xx_session, "GET", "/api/reports/financial/bank-reconciliation", 200, params={
        "from_date": "2026-01-01", "to_date": "2026-02-28"
    }).json()
    source = _req(owner_xx_session, "GET", "/api/source-reports/bank-book", 200, params={
        "bank_account_id": bank_b_id, "from_date": "2026-01-01", "to_date": "2026-02-28"
    }).json()

    comp_row = next((r for r in comprehensive.get("sections", {}).get("by_bank", []) if r.get("bank_id") == bank_b_id), None)
    assert comp_row, "BankB row missing in comprehensive bank reconciliation"
    source_row = (source.get("banks") or [None])[0]
    assert source_row, "BankB row missing in source bank book"
    assert _money(comp_row.get("opening")) == _money(source_row.get("opening_balance"))
    assert _money(comp_row.get("credits")) == _money(source_row.get("total_credit"))
    assert _money(comp_row.get("debits")) == _money(source_row.get("total_debit"))
    assert _money(comp_row.get("balance")) == _money(source_row.get("closing_balance"))


def test_07_current_status_source_contract(owner_xx_session, manifest):
    # Module: completed alias must return a source-backed result, never a disabled scaffold.
    data = _req(owner_xx_session, "GET", "/api/dashboard/company-report/current_status_v1", 200, params={
        "site_id": manifest["ids"]["office_site_id"],
        "from_date": "2026-01-01",
        "to_date": "2026-02-28",
    }).json()
    assert data.get("version") == "current_status_v1"
    assert "error" not in data
    assert data["company_totals"]["calculation_basis"] == "earned_source_cost_v162"
    assert data["filters"]["from_date"] == "2026-01-01"
    assert data["filters"]["to_date"] == "2026-02-28"
    totals = data["company_totals"]
    assert _money(totals["cash_salary_status_value"]) == _money(totals["status_value"] + totals["salary_basis_difference"])
