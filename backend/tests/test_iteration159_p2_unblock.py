"""Iteration159 targeted P2 unblock verification: setup manifest + closed-journey financial checks."""

from __future__ import annotations

import json
import os
import uuid
from datetime import date
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]

WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
MANIFEST_PATH = Path("/app/test_reports/phaud159_manifest.json")


def _db():
    return MongoClient(MONGO_URL)[DB_NAME]


def _money(v):
    return round(float(v or 0), 2)


def _save_manifest(data: dict):
    MANIFEST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _load_manifest() -> dict:
    assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _req(session, method: str, path: str, expected=200, *, idem_key: str | None = None, **kwargs):
    headers = kwargs.pop("headers", {}) or {}
    if idem_key:
        headers["Idempotency-Key"] = idem_key
    resp = session.request(method, f"{BASE_URL}{path}", headers=headers, timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:900]}"
    return resp


def _list_all_suppliers(owner_session) -> list[dict]:
    rows: list[dict] = []
    cursor = None
    for _ in range(30):
        params = {"party_type": "supplier", "limit": 50}
        if cursor:
            params["cursor"] = cursor
        data = _req(owner_session, "GET", "/api/parties", 200, params=params).json()
        page_rows = data.get("data", [])
        rows.extend(page_rows)
        cursor = (data.get("page") or {}).get("next_cursor")
        if not cursor:
            break
    return rows


def _list_all_banks(owner_session) -> list[dict]:
    rows: list[dict] = []
    page = 1
    for _ in range(30):
        data = _req(owner_session, "GET", "/api/bank-accounts", 200, params={"page": page, "limit": 100}).json()
        page_rows = data.get("accounts", [])
        rows.extend(page_rows)
        total = int(data.get("total", len(rows)))
        if page * 100 >= total or not page_rows:
            break
        page += 1
    return rows


@pytest.fixture(scope="module")
def owner_session():
    # Module: paced owner session for real XX0000 setup + verification.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def manifest(owner_session):
    # Module: one-time setup manifest for PHAUD159 dedicated supplier/bank; readonly on reruns.
    if MANIFEST_PATH.exists() and WRITE_SETUP:
        pytest.fail("Manifest already exists; setup is frozen. Re-run with WRITE_SETUP=0.")

    if MANIFEST_PATH.exists() and not WRITE_SETUP:
        return _load_manifest()

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to initialize /app/test_reports/phaud159_manifest.json")

    me = _req(owner_session, "GET", "/api/auth/me", 200).json()
    company_id = me.get("company_id") or (me.get("company") or {}).get("id")
    assert company_id, f"Unexpected /api/auth/me payload: {me}"

    trial_tag = f"PHAUD159-{uuid.uuid4().hex[:8]}"
    manifest_obj = {
        "story": "PHAUD159",
        "company_code": "XX0000",
        "company_id": company_id,
        "write_setup_initialized": False,
        "trial_tag": trial_tag,
        "write_setup": 1,
        "frozen_expected_numbers": {
            "gross": 20000.0,
            "commission_flat": 15000.0,
            "net_receivable": 5000.0,
            "bank_opening": 1000.0,
            "bank_after_partial": 3000.0,
            "bank_after_final": 6000.0,
            "receipt_amounts": [2000.0, 3000.0],
        },
        "operation_keys": {
            "create_supplier": f"{trial_tag}-supplier",
            "create_bank": f"{trial_tag}-bank",
            "ui_main_notes": f"{trial_tag}-MAIN",
        },
        "ids": {},
        "observed": {"request_idempotency_keys": [], "receipt_ids": []},
    }

    suppliers = [s for s in _list_all_suppliers(owner_session) if (s.get("name") or "").strip() == "PHAUD159"]
    if len(suppliers) > 1:
        pytest.fail(f"Duplicate supplier PHAUD159 detected: {len(suppliers)}")
    if suppliers:
        supplier = suppliers[0]
    else:
        supplier = _req(
            owner_session,
            "POST",
            "/api/parties",
            200,
            idem_key=manifest_obj["operation_keys"]["create_supplier"],
            json={
                "party_type": "supplier",
                "name": "PHAUD159",
                "phone": "",
                "email": "",
                "address": "Iteration159 dedicated supplier",
                "opening_balance": 0,
                "opening_balance_type": "dr",
            },
        ).json()["party"]

    banks = [b for b in _list_all_banks(owner_session) if (b.get("bank_name") or "").strip() == "PHAUD159"]
    if len(banks) > 1:
        pytest.fail(f"Duplicate bank PHAUD159 detected: {len(banks)}")
    if banks:
        bank = banks[0]
    else:
        bank = _req(
            owner_session,
            "POST",
            "/api/bank-accounts",
            200,
            idem_key=manifest_obj["operation_keys"]["create_bank"],
            json={
                "bank_name": "PHAUD159",
                "account_name": "PHAUD159",
                "account_no": f"159{uuid.uuid4().int % 10**8:08d}",
                "ifsc_code": "HDFC0001234",
                "branch": "PHAUD159",
                "opening_balance": 1000,
                "opening_balance_date": date.today().isoformat(),
            },
        ).json()["account"]

    manifest_obj["ids"].update({"supplier_id": supplier["id"], "bank_id": bank["id"]})
    manifest_obj["write_setup_initialized"] = True
    _save_manifest(manifest_obj)
    return manifest_obj


def test_01_manifest_contract(manifest):
    # Module: manifest safety contract and frozen expected numbers.
    assert manifest["story"] == "PHAUD159"
    assert manifest["write_setup_initialized"] is True
    assert manifest["ids"].get("supplier_id")
    assert manifest["ids"].get("bank_id")
    assert manifest["frozen_expected_numbers"]["net_receivable"] == 5000.0


@pytest.mark.skipif(WRITE_SETUP, reason="Verification checks are for WRITE_SETUP=0 reruns")
def test_02_verify_main_ui_journey_state_closed(owner_session, manifest):
    # Module: main real-UI journey must persist closed state with exact amounts.
    note_key = manifest["operation_keys"]["ui_main_notes"]
    deals = _req(owner_session, "GET", "/api/p2/deals", 200, params={"limit": 200}).json().get("deals", [])
    target = [d for d in deals if (d.get("notes") or "").strip() == note_key]
    assert target, f"No P2 deal found with notes tag: {note_key}"

    deal = sorted(target, key=lambda d: d.get("created_at", ""))[-1]
    manifest["ids"]["deal_id"] = deal["id"]
    _save_manifest(manifest)

    assert _money(deal.get("bill_amount")) == 20000.0
    assert _money(deal.get("commission_amount")) == 15000.0
    assert _money(deal.get("net_receivable_amount")) == 5000.0
    assert _money(deal.get("received_total")) == 5000.0
    assert _money(deal.get("pending_amount")) == 0.0
    assert deal.get("status") == "CLOSED"


@pytest.mark.skipif(WRITE_SETUP, reason="Verification checks are for WRITE_SETUP=0 reruns")
def test_03_verify_receipts_two_rows_sum_5000(owner_session, manifest):
    # Module: receipt posting contract exactly two rows totaling 5000 for the tagged deal.
    deal_id = manifest.get("ids", {}).get("deal_id")
    assert deal_id, "deal_id missing in manifest; run test_02 first"

    deal_data = _req(owner_session, "GET", f"/api/p2/deals/{deal_id}", 200).json()
    receipts = deal_data.get("receipts", [])
    assert len(receipts) == 2, f"Expected 2 receipts, got {len(receipts)}"
    amounts = sorted(_money(r.get("amount_received")) for r in receipts)
    assert amounts == [2000.0, 3000.0], f"Unexpected receipt amounts: {amounts}"

    manifest["observed"]["receipt_ids"] = [r.get("id") for r in receipts if r.get("id")]
    _save_manifest(manifest)


@pytest.mark.skipif(WRITE_SETUP, reason="Verification checks are for WRITE_SETUP=0 reruns")
def test_04_verify_bank_book_1000_to_6000(owner_session, manifest):
    # Module: dedicated PHAUD159 bank should move opening1000 -> closing6000 with 5000 credits.
    bank_id = manifest["ids"]["bank_id"]
    today = date.today().isoformat()
    bank_book = _req(
        owner_session,
        "GET",
        "/api/source-reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": "2026-01-01", "to_date": today},
    ).json()
    rows = bank_book.get("banks", [])
    assert rows, "No bank-book rows returned"
    row = rows[0]

    assert _money(row.get("opening_balance")) == 1000.0
    assert _money(row.get("total_credit")) == 5000.0
    assert _money(row.get("total_debit")) == 0.0
    assert _money(row.get("closing_balance")) == 6000.0


@pytest.mark.skipif(WRITE_SETUP, reason="Verification checks are for WRITE_SETUP=0 reruns")
def test_05_verify_single_commission_expense_and_no_gst_invoice(manifest):
    # Module: DB-level source checks for one commission posting and no auto tax invoice objects.
    deal_id = manifest.get("ids", {}).get("deal_id")
    assert deal_id, "deal_id missing in manifest"

    database = _db()
    company_id = manifest["company_id"]
    expense_rows = list(database.p2_expenses.find({"company_id": company_id, "p2_deal_id": deal_id}, {"_id": 0}))
    assert len(expense_rows) == 1, f"Expected one p2_expenses row, got {len(expense_rows)}"
    assert _money(expense_rows[0].get("amount")) == 15000.0

    invoice_rows = list(database.tax_invoices.find({"company_id": company_id, "source_module": "p2", "source_id": deal_id}, {"_id": 0})) if "tax_invoices" in database.list_collection_names() else []
    assert not invoice_rows, "Unexpected auto tax invoice rows for P2 deal"
