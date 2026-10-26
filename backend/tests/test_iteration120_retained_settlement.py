"""Iteration120: retained contractor bill setup, prechecks, negatives, and post-UI closure assertions."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException

from auth_session_helper import login_session
from bill_settlement_events import SettlementEvent, record_release
from deps import raw_db


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phaud120_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:800]}"
    return res


def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def _save_manifest(payload: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(MANIFEST)


def _bank_rows(owner: requests.Session) -> list[dict]:
    payload = _req(owner, "GET", "/api/bank-accounts", 200).json()
    return payload.get("accounts") or payload.get("bank_accounts") or []


@pytest.fixture(scope="module")
def ctx():
    """Module: one-time setup manifest and persistent IDs for retained-bill story."""
    owner = login_session("XX0000", "1")

    if MANIFEST.exists() and not WRITE_SETUP:
        data = _load_manifest()
        data["owner"] = owner
        return data

    if MANIFEST.exists() and WRITE_SETUP:
        pytest.skip("phaud120 manifest already exists; rerun with WRITE_SETUP=0")

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to initialize /app/test_reports/phaud120_manifest.json")

    sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
    active_sites = [s for s in sites if (s.get("status") or "active") == "active"]
    assert active_sites, "No active site available in XX0000"
    site = active_sites[0]

    parties = _req(owner, "GET", "/api/parties", 200).json().get("parties", [])
    party = next((p for p in parties if p.get("name") == "PHAUD120 Contractor" and p.get("party_type") == "labour_contractor"), None)
    if not party:
        party = _req(owner, "POST", "/api/parties", (200, 201), json={
            "party_type": "labour_contractor",
            "name": "PHAUD120 Contractor",
            "code": "PH120LC",
            "phone": "9000001201",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        }).json()["party"]

    banks = _bank_rows(owner)
    bank = next((b for b in banks if b.get("bank_name") == "PHAUD120 Bank"), None)
    if not bank:
        bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json={
            "bank_name": "PHAUD120 Bank",
            "account_name": "PHAUD120 Ops",
            "account_no": "1200000001",
            "ifsc_code": "SBIN0001200",
            "branch": "HQ",
            "opening_balance": 10000,
            "opening_balance_date": "2028-01-01",
        }).json()["account"]

    advance = _req(owner, "POST", "/api/payments", (200, 201), json={
        "payment_date": "2028-01-05",
        "payment_type": "labour_payment",
        "site_id": site["id"],
        "party_id": party["id"],
        "party_type": "labour_contractor",
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": 200,
        "reference_no": "PHAUD120-ADV-200",
        "bill_references": [],
        "remarks": "PHAUD120 Jan advance",
    }).json()["payment"]

    bill = _req(owner, "POST", "/api/bills", (200, 201), json={
        "bill_date": "2028-01-10",
        "bill_type": "labour_bill",
        "site_id": site["id"],
        "party_id": party["id"],
        "party_type": "labour_contractor",
        "line_items": [{
            "item_name": "PHAUD120 Service Work",
            "description": "service invoice no stock",
            "unit": "job",
            "quantity": 1,
            "rate": 1000,
            "amount": 1000,
            "tax_percent": 0,
            "tax_amount": 0,
            "total_amount": 1000,
            "track_inventory": False,
        }],
        "subtotal": 1000,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "tax_amount": 0,
        "total_amount": 1000,
        "grand_total": 1000,
        "due_date": "2028-01-31",
        "retention_amount": 100,
        "withholding_amount": 20,
        "remarks": "PHAUD120 retained bill",
    }).json()["bill"]

    _req(owner, "PUT", f"/api/supplier-settlements/payments/{advance['id']}/allocations", 200, json={
        "allocations": [{"bill_id": bill["id"], "amount": 200, "allocation_date": "2028-01-10"}],
        "reason": "allocate old Jan advance",
    })

    pay300 = _req(owner, "POST", "/api/payments", (200, 201), json={
        "payment_date": "2028-02-05",
        "payment_type": "labour_payment",
        "site_id": site["id"],
        "party_id": party["id"],
        "party_type": "labour_contractor",
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": 300,
        "reference_no": "PHAUD120-PAY-300",
        "bill_references": [bill["id"]],
        "remarks": "PHAUD120 Feb payment 300",
    }).json()["payment"]

    pay380 = _req(owner, "POST", "/api/payments", (200, 201), json={
        "payment_date": "2028-02-12",
        "payment_type": "labour_payment",
        "site_id": site["id"],
        "party_id": party["id"],
        "party_type": "labour_contractor",
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": 380,
        "reference_no": "PHAUD120-PAY-380",
        "bill_references": [bill["id"]],
        "remarks": "PHAUD120 Feb payment 380",
    }).json()["payment"]

    manifest = {
        "story": "PHAUD120-retained-contractor",
        "company_code": "XX0000",
        "write_setup_initialized": True,
        "frozen_expected_before_writes": {
            "bank_opening": 10000.0,
            "jan_advance": 200.0,
            "jan_bill": {"gross": 1000.0, "retention": 100.0, "withholding": 20.0},
            "feb_payments": [300.0, 380.0],
            "expected_after_feb": {
                "bank": 9120.0,
                "party_due": 100.0,
                "current_payable": 0.0,
                "retained": 100.0,
                "tax_due": 20.0,
                "cost": 1000.0,
                "stock": 0.0,
            },
            "planned_ui_steps": [
                "desktop release 40 + pay 40 (Mar)",
                "mobile release 60 + pay 60 (Apr)",
                "remit withholding 20",
            ],
        },
        "ids": {
            "site_id": site["id"],
            "party_id": party["id"],
            "bank_id": bank["id"],
            "bill_id": bill["id"],
            "advance_payment_id": advance["id"],
            "pay300_id": pay300["id"],
            "pay380_id": pay380["id"],
        },
        "source_ids": {
            "release40_event_id": None,
            "release60_event_id": None,
            "pay40_id": None,
            "pay60_id": None,
            "remittance20_id": None,
        },
    }
    _save_manifest(manifest)
    manifest["owner"] = owner
    return manifest


def test_01_manifest_initialized(ctx):
    # Module: setup manifest persistence and frozen values
    m = _load_manifest()
    assert m["story"] == "PHAUD120-retained-contractor"
    assert m["ids"]["bill_id"]
    assert m["frozen_expected_before_writes"]["expected_after_feb"]["bank"] == 9120.0


@pytest.mark.asyncio(loop_scope="session")
async def test_02_unchecked_release_is_blocked():
    # Module: release contract requires checked bill (isolated domain-function verification)
    cid = f"T120-UNCHECKED-{uuid.uuid4().hex[:10]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    party_id = f"party-{uuid.uuid4().hex[:8]}"
    bill_id = f"bill-{uuid.uuid4().hex[:8]}"
    user = {
        "id": f"u-{uuid.uuid4().hex[:8]}",
        "company_id": cid,
        "name": "iter120-readonly",
        "is_owner": True,
        "is_admin": True,
        "assigned_site_ids": [],
    }
    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iso Site", "status": "active"})
    await raw_db.parties.insert_one({
        "id": party_id,
        "company_id": cid,
        "name": "Iso Supplier",
        "party_type": "supplier",
        "opening_balance": 0,
        "opening_balance_type": "cr",
    })
    await raw_db.bills.insert_one({
        "id": bill_id,
        "company_id": cid,
        "bill_no": "ISO-BILL-120",
        "bill_date": "2028-03-01",
        "site_id": site_id,
        "party_id": party_id,
        "party_type": "supplier",
        "bill_type": "supplier_bill",
        "grand_total": 100.0,
        "total_amount": 100.0,
        "retention_amount": 20.0,
        "withholding_amount": 0.0,
        "settlement_contract_version": 2,
        "checked_status": "unchecked",
        "status": "approved",
    })
    try:
        request = SettlementEvent(effective_date="2028-03-05", amount=10.0, reason="unchecked release probe")
        with pytest.raises(HTTPException) as err:
            await record_release(user, bill_id, request)
        assert err.value.status_code == 409
        assert "Check the invoice" in str(err.value.detail)
    finally:
        for coll in [
            "bill_retention_events",
            "bill_withholding_remittances",
            "payments",
            "audit_logs",
            "business_commands",
            "business_journal",
            "business_read_versions",
            "counters",
            "bills",
            "parties",
            "sites",
        ]:
            await raw_db[coll].delete_many({"company_id": cid})
        await raw_db.business_locks.delete_many({"_id": cid})


def test_03_check_bill_and_validate_feb_state(ctx):
    # Module: readonly Feb expected arithmetic and as-of values (no checking timer mutation)
    owner = ctx["owner"]
    bill_id = ctx["ids"]["bill_id"]
    party_id = ctx["ids"]["party_id"]
    bank_id = ctx["ids"]["bank_id"]

    feb_asof = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200, params={"as_of": "2028-02-29"}).json()["position"]
    assert round(float(feb_asof["outstanding_amount"]), 2) == 100.0
    assert round(float(feb_asof["payable_now"]), 2) == 0.0
    assert round(float(feb_asof["retention_held"]), 2) == 100.0
    assert round(float(feb_asof["withholding_due"]), 2) == 20.0

    jan_asof = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200, params={"as_of": "2028-01-31"}).json()["position"]
    assert round(float(jan_asof["outstanding_amount"]), 2) == 780.0
    assert round(float(jan_asof["payable_now"]), 2) == 680.0

    jan_ledger = _req(owner, "GET", f"/api/ledgers/{party_id}", 200, params={"from_date": "2028-01-01", "to_date": "2028-01-31"}).json()
    assert round(float(jan_ledger["summary"]["closing_balance"]), 2) == 780.0

    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2028-01-01",
        "to_date": "2028-02-29",
    }).json()["banks"][0]
    assert round(float(bank["closing_balance"]), 2) == 9120.0


def test_04_negative_validation_contracts(ctx):
    # Module: invalid retained invoice and payable over-allocation guards
    owner = ctx["owner"]
    site_id = ctx["ids"]["site_id"]
    party_id = ctx["ids"]["party_id"]
    bank_id = ctx["ids"]["bank_id"]
    bill_id = ctx["ids"]["bill_id"]

    _req(owner, "POST", "/api/bills", 400, json={
        "bill_date": "2028-01-15",
        "bill_type": "labour_bill",
        "site_id": site_id,
        "party_id": party_id,
        "party_type": "labour_contractor",
        "line_items": [{"item_name": "bad", "unit": "job", "quantity": 1, "rate": 100, "amount": 100, "tax_percent": 0, "tax_amount": 0, "total_amount": 100, "track_inventory": False}],
        "subtotal": 100,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "tax_amount": 0,
        "total_amount": 100,
        "grand_total": 100,
        "retention_amount": 70,
        "withholding_amount": 40,
        "remarks": "invalid > gross",
    })

    _req(owner, "POST", f"/api/supplier-settlements/bills/{bill_id}/retention", 422, json={
        "effective_date": "2028-03-05",
        "amount": 40.123,
        "reason": "too many decimals",
    })

    # Cleanup any prior accidental overdraw-probe writes from earlier failed runs.
    old_rows = _req(owner, "GET", "/api/payments", 200, params={
        "party_id": party_id,
        "from_date": "2028-02-01",
        "to_date": "2028-02-29",
        "limit": 200,
    }).json().get("payments", [])
    for row in old_rows:
        if row.get("reference_no") == "PHAUD120-OVERDRAW" and float(row.get("amount", 0)) > 0 and not row.get("reversal_id"):
            _req(owner, "POST", f"/api/payments/{row['id']}/reverse", (200, 201), json={
                "reversal_date": "2028-02-26",
                "reason": "cleanup prior negative probe",
            })

    response = owner.post(f"{BASE_URL}/api/payments", timeout=120, json={
        "payment_date": "2028-02-25",
        "payment_type": "labour_payment",
        "site_id": site_id,
        "party_id": party_id,
        "party_type": "labour_contractor",
        "bank_account_id": bank_id,
        "is_cash": False,
        "amount": 1,
        "bill_references": [bill_id],
        "reference_no": "PHAUD120-OVERDRAW",
        "remarks": "must fail while payable_now=0",
    })
    if response.status_code == 200:
        created = response.json().get("payment", {})
        if created.get("id"):
            _req(owner, "POST", f"/api/payments/{created['id']}/reverse", (200, 201), json={
                "reversal_date": "2028-02-26",
                "reason": "negative contract probe cleanup",
            })
        pytest.fail("BUG: payment create accepted while linked bill payable_now=0; API silently dropped bill_references")
    assert response.status_code == 409, f"Expected 409 overdraw guard, got {response.status_code}: {response.text[:500]}"


def test_05_party_position_and_outstanding_consistency(ctx):
    # Module: party position/outstanding as-of vs current consistency after closed UI story
    owner = ctx["owner"]
    party_id = ctx["ids"]["party_id"]
    bill_id = ctx["ids"]["bill_id"]

    party_pos_current = _req(owner, "GET", f"/api/supplier-settlements/{party_id}", 200, params={"limit": 25}).json()
    party_pos_feb = _req(owner, "GET", f"/api/supplier-settlements/{party_id}", 200, params={"limit": 25, "as_of": "2028-02-29"}).json()
    assert round(float(party_pos_feb["summary"]["net_due"]), 2) == 100.0
    assert round(float(party_pos_current["summary"]["net_due"]), 2) == 0.0

    bill_current = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200).json()["position"]
    assert round(float(bill_current["outstanding_amount"]), 2) == 0.0

    outstanding = _req(owner, "GET", "/api/outstanding/payables", 200).json().get("data", [])
    row = next((r for r in outstanding if r.get("party_id") == party_id), None)
    assert row is None or round(float(row.get("pending", 0)), 2) == 0.0


@pytest.mark.asyncio(loop_scope="session")
async def test_06_required_indexes_present():
    # Module: narrow scale evidence via settlement index presence
    release_idx = await raw_db.bill_retention_events.index_information()
    remit_idx = await raw_db.bill_withholding_remittances.index_information()

    release_index_keys = [tuple(part for part, _ in idx.get("key", [])) for idx in release_idx.values()]
    remit_index_keys = [tuple(part for part, _ in idx.get("key", [])) for idx in remit_idx.values()]

    assert any(keys[:2] == ("company_id", "bill_id") for keys in release_index_keys)
    assert any(keys[:3] == ("company_id", "bank_account_id", "reference") for keys in remit_index_keys)


def test_90_post_ui_final_closure_if_events_exist(ctx):
    # Module: post-UI closure (release40/pay40 + release60/pay60 + remittance20)
    owner = ctx["owner"]
    bill_id = ctx["ids"]["bill_id"]
    party_id = ctx["ids"]["party_id"]
    bank_id = ctx["ids"]["bank_id"]

    pos = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200).json()
    releases = [r for r in pos.get("retention_events", []) if round(float(r.get("amount", 0)), 2) > 0]
    remits = [r for r in pos.get("remittances", []) if round(float(r.get("amount", 0)), 2) > 0]

    m = _load_manifest()
    closure_claimed = bool((m.get("state_after_ui_closure") or {}).get("bill_position", {}).get("closed"))
    if closure_claimed and (len(releases) < 2 or not any(round(float(r.get("amount", 0)), 2) == 20.0 for r in remits)):
        pytest.fail("Manifest claims UI closure complete but required release/remittance source evidence is missing")
    if not closure_claimed and (len(releases) < 2 or not any(round(float(r.get("amount", 0)), 2) == 20.0 for r in remits)):
        pytest.skip("UI retained-flow actions not completed yet; run after desktop/mobile release+pay and remittance")

    latest = pos["position"]
    assert round(float(latest["outstanding_amount"]), 2) == 0.0
    assert round(float(latest["retention_held"]), 2) == 0.0
    assert round(float(latest["withholding_due"]), 2) == 0.0
    assert bool(latest.get("closed")) is True

    feb_asof = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200, params={"as_of": "2028-02-29"}).json()["position"]
    assert round(float(feb_asof["outstanding_amount"]), 2) == 100.0
    assert round(float(feb_asof["retention_held"]), 2) == 100.0
    assert round(float(feb_asof["withholding_due"]), 2) == 20.0

    bank_final = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2028-01-01",
        "to_date": "2028-04-30",
    }).json()["banks"][0]
    assert round(float(bank_final["closing_balance"]), 2) == 9000.0

    party = _req(owner, "GET", f"/api/supplier-settlements/{party_id}", 200, params={"limit": 25}).json()
    assert round(float(party["summary"]["net_due"]), 2) == 0.0


def test_91_capture_source_ids_and_state(ctx):
    # Module: readonly validation of persisted source IDs and closure state (no manifest writes)
    owner = ctx["owner"]
    m = _load_manifest()
    bill_id = m["ids"]["bill_id"]
    party_id = m["ids"]["party_id"]
    bank_id = m["ids"]["bank_id"]

    pos = _req(owner, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", 200).json()
    releases = [e for e in pos.get("retention_events", []) if round(float(e.get("amount", 0)), 2) > 0]
    remits = [e for e in pos.get("remittances", []) if round(float(e.get("amount", 0)), 2) > 0]

    pay_rows = _req(owner, "GET", "/api/payments", 200, params={
        "party_id": party_id,
        "from_date": "2028-03-01",
        "to_date": "2028-04-30",
        "limit": 200,
    }).json().get("payments", [])

    pay40 = next((p for p in pay_rows if p.get("reference_no") == "PHAUD120-PAY40-UI" and float(p.get("amount", 0)) == 40), None)
    pay60 = next((p for p in pay_rows if p.get("reference_no") == "PHAUD120-PAY60-UI" and float(p.get("amount", 0)) == 60), None)
    rel40 = next((e for e in releases if round(float(e.get("amount", 0)), 2) == 40.0), None)
    rel60 = next((e for e in releases if round(float(e.get("amount", 0)), 2) == 60.0), None)
    rem20 = next((e for e in remits if round(float(e.get("amount", 0)), 2) == 20.0), None)

    assert rel40 and rel60 and rem20 and pay40 and pay60

    party = _req(owner, "GET", f"/api/supplier-settlements/{party_id}", 200, params={"limit": 25}).json()
    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2028-01-01",
        "to_date": "2028-04-30",
    }).json()["banks"][0]

    src = m.get("source_ids", {})
    assert src.get("release40_event_id") == rel40["id"]
    assert src.get("release60_event_id") == rel60["id"]
    assert src.get("pay40_id") == pay40["id"]
    assert src.get("pay60_id") == pay60["id"]
    assert src.get("remittance20_id") == rem20["id"]

    stored = m.get("state_after_ui_closure", {})
    assert round(float(stored.get("party_net_due", 0)), 2) == round(float(party["summary"]["net_due"]), 2)
    assert round(float(stored.get("bank_closing_2028_04_30", 0)), 2) == round(float(bank["closing_balance"]), 2)
    assert bool((stored.get("bill_position") or {}).get("closed")) is True