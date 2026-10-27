"""Iteration165 readonly checks for remaining supplier/receipt/loan/fd-bg report families."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
PHAUD120 = Path("/app/test_reports/phaud120_manifest.json")
PHAUD155 = Path("/app/test_reports/phaud155_manifest.json")


def _money(value) -> float:
    return round(float(value or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    response = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert response.status_code in allowed, (
        f"{method} {path} -> {response.status_code}, expected={allowed}, body={response.text[:900]}"
    )
    return response


@pytest.fixture(scope="module")
def owner_xx():
    # Module: primary owner for XX0000 financial report verification.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_jo():
    # Module: foreign tenant owner for cross-tenant isolation checks.
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def no_grant_xx():
    # Module: RBAC126 no-grants actor for strict deny assertions.
    return login_session("XX0000", "9000000126")


@pytest.fixture(scope="module")
def manifests():
    assert PHAUD120.exists(), f"Missing {PHAUD120}"
    assert PHAUD155.exists(), f"Missing {PHAUD155}"
    return {
        "phaud120": json.loads(PHAUD120.read_text(encoding="utf-8")),
        "phaud155": json.loads(PHAUD155.read_text(encoding="utf-8")),
    }


def test_01_q02_supplier_transactions_feb_bridge(owner_xx, manifests):
    # Module: Q02 chronology and opening/closing bridge checks for preserved PHAUD120 row.
    ids = manifests["phaud120"]["ids"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/suppliers/transactions",
        200,
        params={
            "date_from": "2028-02-01",
            "date_to": "2028-02-29",
            "site_ids": ids["site_id"],
            "supplier_ids": ids["party_id"],
        },
    ).json()

    summary = payload["sections"]["summary"]
    assert _money(summary.get("opening_supplier_liability")) == 780.0
    assert _money(summary.get("closing_supplier_liability")) == 100.0
    assert _money(summary.get("closing_held_retention")) == 100.0
    assert _money(summary.get("closing_tax_due")) == 20.0
    assert _money(summary.get("period_cash_out")) == 680.0

    tx = payload["sections"]["transactions"]
    assert tx == sorted(tx, key=lambda r: (r["date"], r["event_id"]))
    allocation_rows = [r for r in tx if r.get("type") == "payment_allocation"]
    assert allocation_rows, "Expected allocation events in Q02 ledger"
    assert all(_money(r.get("cash_out")) == 0.0 for r in allocation_rows)


def test_02_q15_lender_interest_and_loan_id_presence(owner_xx, manifests):
    # Module: Q15 lender-interest should return source-position loans without 500.
    loan_id = manifests["phaud155"]["ids"]["loan_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/people/lender-interest",
        200,
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
    ).json()
    positions = payload["sections"]["positions"]
    row = next((r for r in positions if r.get("source_id") == loan_id), None)
    assert row is not None, "Expected PHAUD155 loan in Q15"
    assert row.get("history_status") in ("verified_source",)


def test_03_v38_party_ledger_returns_source_sections(owner_xx, manifests):
    # Module: V38 party ledger endpoint should return source sections (tuple-unpack regression guard).
    party_id = manifests["phaud120"]["ids"]["party_id"]
    payload = _req(
        owner_xx,
        "GET",
        f"/api/reports/parties/ledger/{party_id}",
        200,
        params={"from_date": "2028-02-01", "to_date": "2028-02-29"},
    ).json()
    assert payload.get("report_name") == "Party Source Ledgers"
    assert "invoice_ledger" in payload["sections"]
    assert payload["sections"]["summary"]["relationship_count"] >= 1


def test_04_v41_f04_f09_f11_f12_and_legacy_routes(owner_xx):
    # Module: remaining financial families and legacy compatibility routes.
    paths = [
        "/api/reports/parties/outstanding-summary",
        "/api/reports/financial/receipts-analysis",
        "/api/reports/financial/tax-summary",
        "/api/reports/financial/outstanding-payables",
        "/api/reports/financial/outstanding-receivables",
        "/api/reports/dues-summary",
        "/api/reports/party-outstanding",
    ]
    for path in paths:
        payload = _req(owner_xx, "GET", path, 200, params={"from_date": "2026-01-01", "to_date": "2028-12-31"}).json()
        if path.endswith("/dues-summary"):
            assert payload.get("basis") == "supplier-settlement-v164"
            canonical = _req(owner_xx, "GET", "/api/simple-reports/suppliers/due-summary", 200,
                params={"date_from": "2026-01-01", "date_to": "2028-12-31"}).json()
            assert payload["tiles"] == canonical["tiles"]
            assert payload["table"] == canonical["table"]
            continue
        assert payload.get("sections") is not None or payload.get("data") is not None


def test_05_d03_receipts_and_missing_history_fields(owner_xx):
    # Module: D03 detailed receipts response contract and summary visibility.
    payload = _req(
        owner_xx,
        "GET",
        "/api/detailed-reports/receipts",
        200,
        params={"date_from": "2026-01-01", "date_to": "2028-12-31", "page": 1, "limit": 25},
    ).json()
    assert isinstance(payload.get("cards"), list)
    assert "summary" in payload
    assert "missing_history_count" in payload["summary"]


def test_06_d10_loans_all_txn_types(owner_xx, manifests):
    # Module: D10 loans endpoint supports all4 txn_type variants.
    loan_id = manifests["phaud155"]["ids"]["loan_id"]
    for txn_type in ("loans", "disbursements", "payments", "schedule"):
        payload = _req(
            owner_xx,
            "GET",
            "/api/detailed-reports/loans",
            200,
            params={
                "txn_type": txn_type,
                "date_from": "2026-01-01",
                "date_to": "2026-12-31",
                "loan_ids": loan_id,
                "page": 1,
                "limit": 25,
            },
        ).json()
        assert "cards" in payload and "total" in payload


def test_07_d11_fd_bg_instrument_types(owner_xx):
    # Module: D11 fd-bg detailed endpoint supports all/fd/bg views.
    for instrument_type in ("all", "fd", "bg"):
        payload = _req(
            owner_xx,
            "GET",
            "/api/detailed-reports/fd-bg",
            200,
            params={"instrument_type": instrument_type, "date_from": "2026-01-01", "date_to": "2026-12-31"},
        ).json()
        assert "cards" in payload and "summary" in payload


def test_08_fd_bg_reports_all_six_endpoints(owner_xx, manifests):
    # Module: all six /api/fd-bg-reports routes should return source-contract payloads.
    ids = manifests["phaud155"]["ids"]
    endpoints = [
        "/api/fd-bg-reports/fd-summary",
        "/api/fd-bg-reports/fd-maturity",
        "/api/fd-bg-reports/fd-ledger",
        "/api/fd-bg-reports/bg-summary",
        "/api/fd-bg-reports/bg-charges",
        "/api/fd-bg-reports/fd-bg-linked",
    ]
    for path in endpoints:
        payload = _req(owner_xx, "GET", path, 200, params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": ids["site_id"]}).json()
        assert payload.get("report_contract") == "source-positions-v165"
        assert "missing_history" in payload.get("sections", {})


def test_09_fd_bg_bounds_validation(owner_xx):
    # Module: bounds validation must reject min>max (explicit input error).
    _req(
        owner_xx,
        "GET",
        "/api/fd-bg-reports/fd-summary",
        expected=400,
        params={"amount_min": 1000, "amount_max": 10},
    )


def test_10_foreign_tenant_scope_for_xx_party(owner_jo, manifests):
    # Module: foreign JO owner cannot read XX party V38 and sees empty/none on scoped list query.
    party_id = manifests["phaud120"]["ids"]["party_id"]
    _req(owner_jo, "GET", f"/api/reports/parties/ledger/{party_id}", expected=404, params={"from_date": "2028-02-01", "to_date": "2028-02-29"})

    q02 = _req(
        owner_jo,
        "GET",
        "/api/simple-reports/suppliers/transactions",
        200,
        params={"date_from": "2028-02-01", "date_to": "2028-02-29", "supplier_ids": party_id},
    ).json()
    assert q02["sections"]["transactions"] == []


def test_11_rbac126_zero_grant_must_forbid(no_grant_xx, manifests):
    # Module: no-grant actor must receive 403 on report families.
    party_id = manifests["phaud120"]["ids"]["party_id"]
    checks = [
        ("/api/simple-reports/suppliers/transactions", {"date_from": "2028-02-01", "date_to": "2028-02-29"}),
        (f"/api/reports/parties/ledger/{party_id}", {"from_date": "2028-02-01", "to_date": "2028-02-29"}),
        ("/api/reports/financial/tax-summary", {"from_date": "2026-01-01", "to_date": "2028-12-31"}),
    ]
    for path, params in checks:
        _req(no_grant_xx, "GET", path, expected=403, params=params)


def test_12_scope_intersection_foreign_loan_id_ignored(owner_jo, manifests):
    # Module: explicit foreign loan_id cannot override tenant scope in detailed loan reads.
    xx_loan_id = manifests["phaud155"]["ids"]["loan_id"]
    payload = _req(
        owner_jo,
        "GET",
        "/api/detailed-reports/loans",
        200,
        params={"txn_type": "loans", "loan_ids": xx_loan_id, "date_from": "2026-01-01", "date_to": "2026-12-31"},
    ).json()
    assert payload.get("total", 0) == 0
