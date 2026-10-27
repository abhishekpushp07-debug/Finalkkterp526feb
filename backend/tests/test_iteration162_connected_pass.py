"""Iteration162 first connected pass: bounded P2 cash+UPI custody and report checks."""

from __future__ import annotations

import json
import os
import uuid
from datetime import date
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phase162_source_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"

TAG = "PHAUD162"
SUPPLIER_NAME = "PHAUD162_SUPPLIER"
BANK_A_NAME = "PHAUD162_BankA"
BANK_B_NAME = "PHAUD162_BankB"
WALLET_NAME = "PHAUD162_CashWallet"


def _money(v):
    return round(float(v or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:900]}"
    return resp


def _load_manifest() -> dict:
    assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _save_manifest(data: dict):
    MANIFEST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _first_or_none(rows, *, name_key, exact_name):
    matched = [r for r in rows if (r.get(name_key) or "").strip() == exact_name]
    if len(matched) > 1:
        pytest.fail(f"Duplicate records for {exact_name}: {len(matched)}")
    return matched[0] if matched else None


@pytest.fixture(scope="module")
def owner_xx_session():
    # Module: existing approved owner for XX0000 preview tenant.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_gc_session():
    # Module: existing approved owner for GC0001 isolation probes.
    return login_session("GC0001", "9000000001")


@pytest.fixture(scope="module")
def manifest(owner_xx_session):
    # Module: one-time setup for PHAUD162 isolated source records.
    if MANIFEST_PATH.exists():
        return _load_manifest()

    if not WRITE_SETUP:
        pytest.skip("Setup manifest missing. Run once with WRITE_SETUP=1 to initialize PHAUD162 setup.")

    me = _req(owner_xx_session, "GET", "/api/auth/me", 200).json()
    company_id = (me.get("company") or {}).get("id") or me.get("company_id")
    assert company_id, f"Unexpected /api/auth/me payload: {me}"

    sites = _req(owner_xx_session, "GET", "/api/sites", 200, params={"limit": 500}).json().get("sites", [])
    office = next((s for s in sites if s.get("is_office") is True), None)
    if not office:
        pytest.fail("XX0000 has no retained Office site; cannot run PHAUD162 per contract")

    parties = _req(owner_xx_session, "GET", "/api/parties", 200, params={"party_type": "supplier", "limit": 200}).json().get("data", [])
    supplier = _first_or_none(parties, name_key="name", exact_name=SUPPLIER_NAME)
    if not supplier:
        supplier = _req(
            owner_xx_session,
            "POST",
            "/api/parties",
            200,
            json={
                "party_type": "supplier",
                "name": SUPPLIER_NAME,
                "opening_balance": 0,
                "opening_balance_type": "cr",
                "address": "PHAUD162 isolated supplier",
            },
        ).json()["party"]

    banks = _req(owner_xx_session, "GET", "/api/bank-accounts", 200, params={"page": 1, "limit": 200}).json().get("accounts", [])
    bank_a = _first_or_none(banks, name_key="bank_name", exact_name=BANK_A_NAME)
    bank_b = _first_or_none(banks, name_key="bank_name", exact_name=BANK_B_NAME)

    if not bank_a:
        bank_a = _req(
            owner_xx_session,
            "POST",
            "/api/bank-accounts",
            200,
            json={
                "bank_name": BANK_A_NAME,
                "account_name": BANK_A_NAME,
                "account_no": f"{(100000000 + (uuid.uuid4().int % 900000000))}",
                "ifsc_code": "HDFC0001234",
                "branch": "PHAUD162",
                "opening_balance": 1000,
                "opening_balance_date": "2026-01-01",
            },
        ).json()["account"]

    if not bank_b:
        bank_b = _req(
            owner_xx_session,
            "POST",
            "/api/bank-accounts",
            200,
            json={
                "bank_name": BANK_B_NAME,
                "account_name": BANK_B_NAME,
                "account_no": f"{(100000000 + (uuid.uuid4().int % 900000000))}",
                "ifsc_code": "HDFC0001234",
                "branch": "PHAUD162",
                "opening_balance": 2000,
                "opening_balance_date": "2026-01-01",
            },
        ).json()["account"]

    wallets = _req(owner_xx_session, "GET", "/api/roznamcha/wallets", 200, params={"include_inactive": True}).json().get("wallets", [])
    wallet = _first_or_none(wallets, name_key="name", exact_name=WALLET_NAME)
    if not wallet:
        wallet = _req(
            owner_xx_session,
            "POST",
            "/api/roznamcha/wallets",
            200,
            json={
                "wallet_type": "OFFICE",
                "owner_id": "office",
                "name": WALLET_NAME,
                "opening_balance": 100,
                "opening_date": "2026-01-01",
            },
        ).json()["wallet"]

    deals = _req(owner_xx_session, "GET", "/api/p2/deals", 200, params={"limit": 200}).json().get("deals", [])
    note_tag = f"{TAG}-MAIN"
    existing = [d for d in deals if (d.get("notes") or "").strip() == note_tag]
    if len(existing) > 1:
        pytest.fail(f"Multiple {TAG} deals found; expected one isolated journey")
    if existing:
        deal = existing[0]
    else:
        deal = _req(
            owner_xx_session,
            "POST",
            "/api/p2/deals",
            200,
            json={
                "deal_date": "2026-01-31",
                "counterparty_party_id": supplier["id"],
                "bill_amount": 20000,
                "commission_type": "FLAT",
                "commission_rate_or_amount": 15000,
                "notes": note_tag,
            },
        ).json()["deal"]

    payload = {
        "story": TAG,
        "company_code": "XX0000",
        "company_id": company_id,
        "created_by": "backend_setup",
        "ids": {
            "office_site_id": office["id"],
            "supplier_id": supplier["id"],
            "bank_a_id": bank_a["id"],
            "bank_b_id": bank_b["id"],
            "cash_wallet_id": wallet["id"],
            "deal_id": deal["id"],
        },
        "expected": {
            "gross": 20000.0,
            "commission": 15000.0,
            "net": 5000.0,
            "cash_receipt": 2000.0,
            "upi_receipt": 3000.0,
            "bank_a_opening": 1000.0,
            "bank_b_opening": 2000.0,
            "wallet_opening": 100.0,
        },
        "notes": note_tag,
    }
    _save_manifest(payload)
    return payload


def test_01_manifest_and_setup_contract(manifest, owner_xx_session):
    # Module: ensure single isolated setup entities and deal seed state.
    assert manifest["story"] == TAG
    deal_id = manifest["ids"]["deal_id"]
    deal = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()["deal"]
    assert _money(deal["bill_amount"]) == 20000.0
    assert _money(deal["commission_amount"]) == 15000.0
    assert _money(deal["net_receivable_amount"]) == 5000.0


@pytest.mark.skipif(WRITE_SETUP, reason="UI collections are completed after setup run")
def test_02_collections_closed_and_custody_linked(manifest, owner_xx_session):
    # Module: final source state after UI cash+UPI collections.
    deal_id = manifest["ids"]["deal_id"]
    wallet_id = manifest["ids"]["cash_wallet_id"]
    bank_b_id = manifest["ids"]["bank_b_id"]

    payload = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    deal, receipts = payload["deal"], payload.get("receipts", [])

    assert _money(deal["received_total"]) == 5000.0
    assert _money(deal["pending_amount"]) == 0.0
    assert deal["status"] == "CLOSED"
    assert len(receipts) == 2, f"Expected exactly 2 receipts for {TAG}, got {len(receipts)}"

    cash = [r for r in receipts if r.get("mode") == "cash"]
    upi = [r for r in receipts if r.get("mode") == "upi"]
    assert len(cash) == 1
    assert len(upi) == 1
    assert _money(cash[0]["amount_received"]) == 2000.0
    assert _money(upi[0]["amount_received"]) == 3000.0
    assert upi[0].get("bank_account_id") == bank_b_id
    assert cash[0].get("cash_wallet_id") == wallet_id
    assert cash[0].get("source_wallet_entry_id"), "Cash receipt must persist source wallet entry link"


@pytest.mark.skipif(WRITE_SETUP, reason="UI collections are completed after setup run")
def test_03_balance_equations_bank_and_wallet(manifest, owner_xx_session):
    # Module: exact opening/credit/debit/closing reconciliation for isolated accounts.
    bank_a_id = manifest["ids"]["bank_a_id"]
    bank_b_id = manifest["ids"]["bank_b_id"]
    wallet_id = manifest["ids"]["cash_wallet_id"]

    today = date.today().isoformat()
    bank_a = _req(owner_xx_session, "GET", "/api/source-reports/bank-book", 200, params={"bank_account_id": bank_a_id, "from_date": "2026-01-01", "to_date": today}).json()["banks"][0]
    bank_b = _req(owner_xx_session, "GET", "/api/source-reports/bank-book", 200, params={"bank_account_id": bank_b_id, "from_date": "2026-01-01", "to_date": today}).json()["banks"][0]

    assert _money(bank_a["opening_balance"]) == 1000.0
    assert _money(bank_a["total_credit"]) == 0.0
    assert _money(bank_a["total_debit"]) == 0.0
    assert _money(bank_a["closing_balance"]) == 1000.0

    assert _money(bank_b["opening_balance"]) == 2000.0
    assert _money(bank_b["total_credit"]) == 3000.0
    assert _money(bank_b["total_debit"]) == 0.0
    assert _money(bank_b["closing_balance"]) == 5000.0

    wallet = _req(owner_xx_session, "GET", f"/api/roznamcha/wallets/{wallet_id}", 200).json()["wallet"]
    assert _money(wallet["opening_balance"]) == 100.0
    assert _money(wallet["current_balance"]) == 2100.0


@pytest.mark.skipif(WRITE_SETUP, reason="UI collections are completed after setup run")
def test_04_negative_rejections_no_side_effects(manifest, owner_xx_session, owner_gc_session):
    # Module: overcollection/missing bank/missing wallet/mixed inputs/wrong-company bank rejections.
    deal_id = manifest["ids"]["deal_id"]
    wallet_id = manifest["ids"]["cash_wallet_id"]
    before = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    before_count = len(before.get("receipts", []))

    _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
        "p2_deal_id": deal_id, "receipt_date": "2026-02-02", "amount_received": 1,
        "mode": "bank", "bank_account_id": manifest["ids"]["bank_b_id"],
    })

    _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
        "p2_deal_id": deal_id, "receipt_date": "2026-02-02", "amount_received": 100,
        "mode": "bank",
    })

    _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
        "p2_deal_id": deal_id, "receipt_date": "2026-02-02", "amount_received": 100,
        "mode": "cash",
    })

    _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
        "p2_deal_id": deal_id, "receipt_date": "2026-02-02", "amount_received": 100,
        "mode": "cash", "cash_wallet_id": wallet_id, "bank_account_id": manifest["ids"]["bank_b_id"],
    })

    gc_banks = _req(owner_gc_session, "GET", "/api/bank-accounts", 200, params={"page": 1, "limit": 10}).json().get("accounts", [])
    if gc_banks:
        _req(owner_xx_session, "POST", "/api/p2/receipts", 400, json={
            "p2_deal_id": deal_id, "receipt_date": "2026-02-02", "amount_received": 100,
            "mode": "upi", "bank_account_id": gc_banks[0]["id"],
        })

    after = _req(owner_xx_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    assert len(after.get("receipts", [])) == before_count, "Rejected requests must not create receipts"
    assert after["deal"]["id"] == before["deal"]["id"]
    assert _money(after["deal"].get("received_total")) == _money(before["deal"].get("received_total"))


@pytest.mark.skipif(WRITE_SETUP, reason="UI collections are completed after setup run")
def test_05_reports_presence_and_key_values(manifest, owner_xx_session):
    # Module: five P2 reports + current status + bank reconciliation respond with expected key facts.
    party_id = manifest["ids"]["supplier_id"]

    deal_summary = _req(owner_xx_session, "GET", "/api/p2-reports/deal-summary", 200, params={"party_ids": party_id, "date_from": "2026-01-01", "date_to": "2026-02-28"}).json()
    assert deal_summary.get("report_name") == "P2 Deal Summary"

    pending_jan = _req(owner_xx_session, "GET", "/api/p2-reports/pending", 200, params={"party_ids": party_id, "date_from": "2026-01-01", "date_to": "2026-01-31"}).json()
    assert _money(pending_jan["tiles"].get("total_pending")) == 3000.0

    pending_feb = _req(owner_xx_session, "GET", "/api/p2-reports/pending", 200, params={"party_ids": party_id, "date_from": "2026-02-01", "date_to": "2026-02-28"}).json()
    bridge = pending_feb.get("period_bridge", {})
    assert _money(bridge.get("opening_signed_position")) == 3000.0
    assert _money(bridge.get("actual_collections")) == 3000.0
    assert _money(bridge.get("closing_signed_position")) == 0.0

    receipts = _req(owner_xx_session, "GET", "/api/p2-reports/receipts", 200, params={"party_ids": party_id, "date_from": "2026-01-01", "date_to": "2026-02-28"}).json()
    assert _money(receipts["tiles"].get("cash_received")) == 2000.0
    assert _money(receipts["tiles"].get("upi_received")) == 3000.0

    commission_jan = _req(owner_xx_session, "GET", "/api/p2-reports/commission-cost", 200, params={"party_ids": party_id, "date_from": "2026-01-01", "date_to": "2026-01-31"}).json()
    commission_feb = _req(owner_xx_session, "GET", "/api/p2-reports/commission-cost", 200, params={"party_ids": party_id, "date_from": "2026-02-01", "date_to": "2026-02-28"}).json()
    assert _money(commission_jan["tiles"].get("commission_period")) == 15000.0
    assert _money(commission_feb["tiles"].get("commission_period")) == 0.0

    statement = _req(owner_xx_session, "GET", "/api/p2-reports/party-statement", 200, params={"party_id": party_id, "date_from": "2026-01-01", "date_to": "2026-02-28"}).json()
    assert statement.get("report_name") == "P2 Party Statement"

    current = _req(owner_xx_session, "GET", "/api/dashboard/company-report/current_status_v1", 200, params={"from_date": "2026-01-01", "to_date": "2026-02-28", "site_id": manifest["ids"]["office_site_id"]}).json()
    assert "company_totals" in current
    assert "salary_basis_difference" in current["company_totals"]

    f10 = _req(owner_xx_session, "GET", "/api/reports/financial/bank-reconciliation", 200, params={"from_date": "2026-01-01", "to_date": "2026-02-28"}).json()
    assert f10.get("report_name") in ("Bank Reconciliation", "Site Bank Movements")
