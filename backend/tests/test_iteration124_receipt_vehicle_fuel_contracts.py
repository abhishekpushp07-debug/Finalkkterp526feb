"""Iteration124: Govt receipt + vehicle fuel connected journey contracts (PHAUD124)."""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException

from auth_session_helper import login_session
from business_commands.context import request_context
from business_commands.service import command_handler
from consumption_service import consume
from deps import raw_db
from receipt_models import GovtReceiptRequest
from receipt_service import create_receipt
from routers.inventory import ConsumptionRequest


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phaud124_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"

STORY = "PHAUD124 combined journey"
PROJECT_NAME = "PHAUD124 Project"
SITE_NAME = "PHAUD124 Site"
SUPPLIER_NAME = "PHAUD124 Fuel Supplier"
ITEM_NAME = "PHAUD124 Diesel"
VEHICLE_NO = "PHAUD124VH"
BANK_NAME = "PHAUD124 Bank"


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:1000]}"
    return res


def _save_manifest(payload: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(MANIFEST)


def _load_manifest() -> dict:
    assert MANIFEST.exists(), "Missing /app/test_reports/phaud124_manifest.json"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _active_bank_rows(owner: requests.Session) -> list[dict]:
    payload = _req(owner, "GET", "/api/bank-accounts", 200).json()
    rows = payload.get("accounts") or payload.get("bank_accounts") or []
    return [r for r in rows if (r.get("status") or "active") == "active"]


def _find_or_create_project(owner: requests.Session) -> dict:
    rows = _req(owner, "GET", "/api/projects", 200, params={"limit": 300, "search": PROJECT_NAME}).json().get("projects", [])
    found = next((x for x in rows if x.get("name") == PROJECT_NAME), None)
    if found:
        return found
    return _req(owner, "POST", "/api/projects", (200, 201), json={
        "name": PROJECT_NAME,
        "code": "PH124PRJ",
        "description": STORY,
        "client_name": "PHAUD124",
        "work_order_no": "PHAUD124-WO",
        "work_order_value": 200000,
        "start_date": "2029-04-01",
        "expected_end_date": "2029-12-31",
    }).json()["project"]


def _find_or_create_site(owner: requests.Session, project_id: str) -> dict:
    rows = _req(owner, "GET", "/api/sites", 200, params={"project_id": project_id, "limit": 500}).json().get("sites", [])
    found = next((x for x in rows if x.get("name") == SITE_NAME), None)
    if found:
        return found
    return _req(owner, "POST", "/api/sites", (200, 201), json={
        "project_id": project_id,
        "name": SITE_NAME,
        "code": "PH124SITE",
        "address": "PHAUD124 dedicated site",
        "is_office": False,
    }).json()["site"]


def _find_or_create_supplier(owner: requests.Session, site_id: str) -> dict:
    rows = _req(owner, "GET", "/api/parties", 200, params={"limit": 500, "search": SUPPLIER_NAME}).json().get("parties", [])
    found = next((x for x in rows if x.get("name") == SUPPLIER_NAME), None)
    if found:
        return found
    return _req(owner, "POST", "/api/parties", (200, 201), json={
        "party_type": "supplier",
        "name": SUPPLIER_NAME,
        "code": "PH124SUP",
        "phone": "9000012401",
        "opening_balance": 0,
        "opening_balance_type": "cr",
        "assigned_site_id": site_id,
    }).json()["party"]


def _resolve_litres_unit(owner: requests.Session) -> str:
    units = _req(owner, "GET", "/api/masters/units", 200, params={"unit_type": "volume"}).json().get("units", [])
    for u in units:
        symbol = (u.get("symbol") or "").strip()
        if symbol.lower() in {"l", "ltr", "ltrs", "litre", "litres", "liter", "liters"}:
            return symbol
    created = _req(owner, "POST", "/api/masters/units", (200, 201), json={
        "name": "Litre",
        "symbol": "litre",
        "unit_type": "volume",
        "conversion_factor": 1,
        "base_unit_id": None,
    }).json().get("unit", {})
    return created.get("symbol", "litre")


def _find_or_create_item(owner: requests.Session, unit: str) -> dict:
    payload = _req(owner, "GET", "/api/items", 200, params={"search": ITEM_NAME, "limit": 50}).json().get("data", [])
    found = next((x for x in payload if x.get("name") == ITEM_NAME), None)
    if found:
        return found
    return _req(owner, "POST", "/api/items", (200, 201), json={
        "name": ITEM_NAME,
        "code": "PH124FUEL",
        "unit": unit,
        "description": "PHAUD124 dedicated fuel item",
    }).json()["item"]


def _find_or_create_vehicle(owner: requests.Session) -> dict:
    rows = _req(owner, "GET", "/api/masters/vehicles", 200, params={"search": VEHICLE_NO}).json().get("vehicles", [])
    found = next((x for x in rows if (x.get("vehicle_no") or "").upper() == VEHICLE_NO), None)
    if found:
        return found
    return _req(owner, "POST", "/api/masters/vehicles", (200, 201), json={
        "vehicle_no": VEHICLE_NO,
        "vehicle_type": "truck",
        "owner_type": "own",
        "owner_party_id": None,
        "capacity": "10KL",
    }).json()["vehicle"]


def _find_or_create_bank(owner: requests.Session) -> dict:
    rows = _active_bank_rows(owner)
    found = next((x for x in rows if x.get("bank_name") == BANK_NAME), None)
    if found:
        return found
    return _req(owner, "POST", "/api/bank-accounts", (200, 201), json={
        "bank_name": BANK_NAME,
        "account_name": "PHAUD124 Ops",
        "account_no": "1240000001",
        "ifsc_code": "SBIN0001240",
        "branch": "HQ",
        "opening_balance": 10000,
        "opening_balance_date": "2029-04-01",
    }).json()["account"]


def _bank_closing(owner: requests.Session, bank_id: str, to_date: str) -> float:
    row = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2029-04-01",
        "to_date": to_date,
    }).json()["banks"][0]
    return round(float(row["closing_balance"]), 2)


def _stock(owner: requests.Session, site_id: str, item_id: str) -> tuple[float, float]:
    rows = _req(owner, "GET", "/api/inventory/stock", 200, params={"site_id": site_id, "item_id": item_id}).json().get("stocks", [])
    qty = round(sum(float(r.get("quantity", 0) or 0) for r in rows), 4)
    val = round(sum(float(r.get("value", 0) or 0) for r in rows), 2)
    return qty, val


def _receipt_position(owner: requests.Session, receipt_id: str, as_of: str) -> dict:
    return _req(owner, "GET", f"/api/govt-receipts/{receipt_id}/position", 200, params={"as_of": as_of}).json()


@pytest.fixture(scope="module")
def ctx():
    """Module: one-time persistent PHAUD124 setup when WRITE_SETUP=1; otherwise readonly."""
    owner = login_session("XX0000", "1")

    if MANIFEST.exists() and not WRITE_SETUP:
        m = _load_manifest()
        m["owner"] = owner
        return m

    if MANIFEST.exists() and WRITE_SETUP:
        pytest.skip("phaud124 manifest already exists; rerun with WRITE_SETUP=0")

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to initialize /app/test_reports/phaud124_manifest.json")

    project = _find_or_create_project(owner)
    site = _find_or_create_site(owner, project["id"])
    supplier = _find_or_create_supplier(owner, site["id"])
    bank = _find_or_create_bank(owner)
    litres_unit = _resolve_litres_unit(owner)
    item = _find_or_create_item(owner, litres_unit)
    vehicle = _find_or_create_vehicle(owner)

    created = _req(owner, "POST", "/api/govt-receipts", (200, 201), json={
        "receipt_date": "2029-04-10",
        "site_id": site["id"],
        "ra_bill_no": "PHAUD124-RA-001",
        "expected_amount": 1000,
        "gross_amount": 1000,
        "tds_deduction": 20,
        "gst_deduction": 0,
        "retention_deduction": 100,
        "other_deduction": 10,
        "net_amount": 870,
        "tds_treatment": "recoverable",
        "gst_treatment": "expense",
        "other_treatment": "expense",
        "retention_basis": "earned",
        "payment_mode": "neft",
        "cheque_no": "PHAUD124-REC-870",
        "bank_account_id": bank["id"],
        "remarks": STORY,
    }).json()["receipt"]
    receipt_id = created["id"]

    # Official review: open -> wait 30s -> verify with checkbox.
    _req(owner, "POST", f"/api/checking/govt_receipts/{receipt_id}/open", 200, json={"page_session_id": f"phaud124-{uuid.uuid4()}"})
    time.sleep(31)
    _req(owner, "POST", f"/api/checking/govt_receipts/{receipt_id}/verify", 200, json={
        "checked_status": "checked",
        "comment": "PHAUD124 reviewed",
        "checkbox_confirmed": True,
    })

    s1 = _req(owner, "POST", f"/api/govt-receipts/{receipt_id}/settlements", (200, 201), json={
        "date": "2029-04-15",
        "reason": "Retention collected",
        "reference": "PHAUD124-RET-C1",
        "component": "retention",
        "kind": "collection",
        "amount": 100,
        "bank_account_id": bank["id"],
    }).json()["event"]

    _req(owner, "POST", f"/api/govt-receipts/{receipt_id}/events/{s1['id']}/reverse", (200, 201), json={
        "date": "2029-04-16",
        "reason": "Retention correction",
        "reference": "PHAUD124-RET-R1",
    })

    _req(owner, "POST", f"/api/govt-receipts/{receipt_id}/settlements", (200, 201), json={
        "date": "2029-04-17",
        "reason": "Retention recollected",
        "reference": "PHAUD124-RET-C2",
        "component": "retention",
        "kind": "collection",
        "amount": 100,
        "bank_account_id": bank["id"],
    })
    _req(owner, "POST", f"/api/govt-receipts/{receipt_id}/settlements", (200, 201), json={
        "date": "2029-04-18",
        "reason": "TDS refund",
        "reference": "PHAUD124-TDS-C1",
        "component": "tds",
        "kind": "collection",
        "amount": 20,
        "bank_account_id": bank["id"],
    })

    # Fuel purchase via bill (stock+payable), payment via bank, then issue+return.
    bill = _req(owner, "POST", "/api/bills", (200, 201), json={
        "bill_date": "2029-04-20",
        "bill_type": "supplier_bill",
        "site_id": site["id"],
        "party_id": supplier["id"],
        "party_type": "supplier",
        "line_items": [{
            "item_id": item["id"],
            "item_name": item["name"],
            "unit": item["unit"],
            "quantity": 10,
            "rate": 100,
            "amount": 1000,
            "tax_percent": 0,
            "tax_amount": 0,
            "total_amount": 1000,
            "track_inventory": True,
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
        "remarks": "PHAUD124 fuel purchase",
    }).json()["bill"]

    payment = _req(owner, "POST", "/api/payments", (200, 201), json={
        "payment_date": "2029-04-21",
        "payment_type": "supplier_payment",
        "site_id": site["id"],
        "party_id": supplier["id"],
        "party_type": "supplier",
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": 1000,
        "reference_no": "PHAUD124-FUEL-PAY-1000",
        "bill_references": [bill["id"]],
        "remarks": "PHAUD124 fuel payment",
    }).json()["payment"]

    issue = _req(owner, "POST", "/api/inventory/consumption", (200, 201), json={
        "consumption_date": "2029-04-22",
        "site_id": site["id"],
        "usage_type": "vehicle_fuel",
        "vehicle_id": vehicle["id"],
        "reference": "PHAUD124-FUEL-ISSUE-1",
        "meter_reading": 1200,
        "meter_unit": "km",
        "issued_to": "PHAUD124 Vehicle",
        "work_description": "Fuel issue",
        "remarks": STORY,
        "items": [{"item_id": item["id"], "item_name": item["name"], "unit": item["unit"], "quantity": 6}],
    }).json()["consumption"]

    _req(owner, "POST", f"/api/inventory/consumptions/{issue['id']}/return", (200, 201), json={
        "return_date": "2029-04-23",
        "reason": "Unused fuel return",
        "items": [{"line_index": 0, "quantity": 1}],
    })

    manifest = {
        "story": STORY,
        "company_code": "XX0000",
        "write_setup_initialized": True,
        "ids": {
            "project_id": project["id"],
            "site_id": site["id"],
            "supplier_id": supplier["id"],
            "bank_id": bank["id"],
            "item_id": item["id"],
            "vehicle_id": vehicle["id"],
            "receipt_id": receipt_id,
            "fuel_bill_id": bill["id"],
            "fuel_payment_id": payment["id"],
            "fuel_issue_id": issue["id"],
        },
        "expected": {
            "receipt": {"gross": 1000.0, "tds_recoverable": 20.0, "retention": 100.0, "other_expense": 10.0, "net": 870.0},
            "bank_before_fuel": 10990.0,
            "fuel": {"after_purchase_qty": 10.0, "after_purchase_value": 1000.0, "after_issue_qty": 4.0, "after_issue_value": 400.0, "after_return_qty": 5.0, "after_return_value": 500.0},
        },
    }
    _save_manifest(manifest)
    manifest["owner"] = owner
    return manifest


def test_01_manifest_and_identity_persisted(ctx):
    """Module: exactly one persisted PHAUD124 manifest with dedicated entities."""
    m = _load_manifest()
    assert m["story"] == STORY
    assert m["ids"]["bank_id"]
    assert m["ids"]["site_id"]
    assert m["ids"]["project_id"]
    assert m["ids"]["item_id"]
    assert m["ids"]["vehicle_id"]


def test_02_receipt_asof_and_final_settled_arithmetic(ctx):
    """Module: as-of and final receipt contract (gross/revenue/expense/cash/receivables)."""
    owner = ctx["owner"]
    rid = ctx["ids"]["receipt_id"]

    before = _receipt_position(owner, rid, "2029-04-11")
    assert round(float(before["cash_received"]), 2) == 870.00
    assert round(float(before["balances"]["tds"]), 2) == 20.00
    assert round(float(before["balances"]["retention"]), 2) == 100.00
    assert round(float(before["revenue_recognized"]), 2) == 1000.00
    assert round(float(before["expense_recognized"]), 2) == 10.00

    final = _receipt_position(owner, rid, "2029-04-30")
    assert final["status"] == "settled"
    assert all(round(float(v), 2) == 0.00 for v in final["balances"].values())
    assert round(float(final["cash_received"]), 2) == 990.00
    assert round(float(final["revenue_recognized"]), 2) == 1000.00
    assert round(float(final["expense_recognized"]), 2) == 10.00


def test_03_receipt_mirrors_once_and_bank_before_fuel(ctx):
    """Module: govt_receipts source mirrors and bank/dashboard single-count contract."""
    owner = ctx["owner"]
    rid = ctx["ids"]["receipt_id"]
    bank_id = ctx["ids"]["bank_id"]

    rows = _req(owner, "GET", "/api/govt-receipts", 200, params={
        "from_date": "2029-04-01",
        "to_date": "2029-04-30",
        "site_id": ctx["ids"]["site_id"],
        "limit": 100,
    }).json().get("receipts", [])
    mirrors = [r for r in rows if r.get("source_receipt_id") == rid]
    assert len(mirrors) == 4
    assert all(round(float(r.get("gross_amount", 0) or 0), 2) == 0.0 for r in mirrors)

    summary = _req(owner, "GET", "/api/govt-receipts-summary", 200, params={
        "from_date": "2029-04-01",
        "to_date": "2029-04-30",
        "site_id": ctx["ids"]["site_id"],
    }).json()["summary"]
    assert round(float(summary["gross"]), 2) == 1000.00
    assert round(float(summary["cash"]), 2) >= 990.00

    assert _bank_closing(owner, bank_id, "2029-04-19") == 10990.00


def test_04_fuel_purchase_issue_return_contract(ctx):
    """Module: fuel stock/value, vehicle allocation, and no duplicate cash/payable on issue/return."""
    owner = ctx["owner"]
    ids = ctx["ids"]

    # Final April state after purchase10L, issue6L, return1L.
    qty_final, val_final = _stock(owner, ids["site_id"], ids["item_id"])
    assert qty_final == 5.0
    assert val_final == 500.0

    ledger = _req(owner, "GET", "/api/inventory/vehicle-fuel", 200, params={
        "site_id": ids["site_id"],
        "vehicle_id": ids["vehicle_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-04-30",
    }).json()
    assert round(float(ledger["totals"]["issued_litres"]), 4) >= 6.0
    assert round(float(ledger["totals"]["returned_litres"]), 4) >= 1.0
    assert round(float(ledger["totals"]["net_litres"]), 4) == 5.0
    assert round(float(ledger["totals"]["net_allocated_cost"]), 2) == 500.0

    assert _bank_closing(owner, ids["bank_id"], "2029-04-30") == 9990.00


def test_05_receipt_negative_validation_and_rejection_side_effect_guard(ctx):
    """Module: net mismatch/subpaise/missing bank/duplicate ref reject with no receipt count drift."""
    owner = ctx["owner"]
    site_id = ctx["ids"]["site_id"]
    bank_id = ctx["ids"]["bank_id"]

    before_count = len(_req(owner, "GET", "/api/govt-receipts", 200, params={"limit": 200}).json().get("receipts", []))

    _req(owner, "POST", "/api/govt-receipts", 422, json={
        "receipt_date": "2029-04-25", "site_id": site_id, "gross_amount": 1000,
        "tds_deduction": 20, "gst_deduction": 0, "retention_deduction": 100, "other_deduction": 10,
        "net_amount": 871, "payment_mode": "neft", "cheque_no": "PH124-NEG-NET", "bank_account_id": bank_id,
    })
    _req(owner, "POST", "/api/govt-receipts", 422, json={
        "receipt_date": "2029-04-25", "site_id": site_id, "gross_amount": 1000,
        "tds_deduction": 0.001, "gst_deduction": 0, "retention_deduction": 0, "other_deduction": 0,
        "net_amount": 999.999, "payment_mode": "neft", "cheque_no": "PH124-NEG-PAISE", "bank_account_id": bank_id,
    })
    _req(owner, "POST", "/api/govt-receipts", 422, json={
        "receipt_date": "2029-04-25", "site_id": site_id, "gross_amount": 10,
        "tds_deduction": 0, "gst_deduction": 0, "retention_deduction": 0, "other_deduction": 0,
        "net_amount": 10, "payment_mode": "neft", "cheque_no": "PH124-NEG-BANK", "bank_account_id": "",
    })
    _req(owner, "POST", "/api/govt-receipts", 409, json={
        "receipt_date": "2029-04-25", "site_id": site_id, "gross_amount": 10,
        "tds_deduction": 0, "gst_deduction": 0, "retention_deduction": 0, "other_deduction": 0,
        "net_amount": 10, "payment_mode": "neft", "cheque_no": "PHAUD124-REC-870", "bank_account_id": bank_id,
    })

    after_count = len(_req(owner, "GET", "/api/govt-receipts", 200, params={"limit": 200}).json().get("receipts", []))
    assert after_count == before_count


def test_06_receipt_negative_settlement_guards(ctx):
    """Module: over-settlement/unreviewed timeline/duplicate reversal/original reversal guards."""
    owner = ctx["owner"]
    rid = ctx["ids"]["receipt_id"]
    bank_id = ctx["ids"]["bank_id"]
    events = _receipt_position(owner, rid, "2029-04-30")["events"]
    first_ret = next(e for e in events if e["kind"] == "collection" and e.get("component") == "retention")

    _req(owner, "POST", f"/api/govt-receipts/{rid}/settlements", 409, json={
        "date": "2029-04-29", "reason": "over settle", "reference": "PH124-OVR", "component": "tds",
        "kind": "collection", "amount": 99, "bank_account_id": bank_id,
    })
    _req(owner, "POST", f"/api/govt-receipts/{rid}/settlements", 409, json={
        "date": "2029-04-12", "reason": "backdated", "reference": "PH124-BACK", "component": "tds",
        "kind": "collection", "amount": 1, "bank_account_id": bank_id,
    })
    _req(owner, "POST", f"/api/govt-receipts/{rid}/events/{first_ret['id']}/reverse", 409, json={
        "date": "2029-04-30", "reason": "dup reverse", "reference": "PH124-DUPREV",
    })
    _req(owner, "POST", f"/api/govt-receipts/{rid}/reverse", 409, json={
        "date": "2029-04-30", "reason": "root reverse while active", "reference": "PH124-ROOTREV",
    })


def test_07_fuel_negative_guards_no_phantom_writes(ctx):
    """Module: vehicle fuel negatives reject and do not add stock transactions."""
    owner = ctx["owner"]
    ids = ctx["ids"]

    baseline = _req(owner, "GET", "/api/inventory/vehicle-fuel", 200, params={
        "site_id": ids["site_id"], "vehicle_id": ids["vehicle_id"], "from_date": "2029-04-01", "to_date": "2029-04-30",
    }).json()
    before_entries = len(baseline.get("entries", []))

    _req(owner, "POST", "/api/inventory/consumption", 400, json={
        "consumption_date": "2029-04-24",
        "site_id": ids["site_id"],
        "usage_type": "vehicle_fuel",
        "vehicle_id": "bad-vehicle-id",
        "reference": "PH124-NEG-V1",
        "meter_unit": "km",
        "items": [{"item_id": ids["item_id"], "item_name": ITEM_NAME, "unit": "litre", "quantity": 1}],
    })
    _req(owner, "POST", "/api/inventory/consumption", 400, json={
        "consumption_date": "2029-04-24",
        "site_id": ids["site_id"],
        "usage_type": "vehicle_fuel",
        "vehicle_id": ids["vehicle_id"],
        "reference": "PH124-NEG-U1",
        "meter_unit": "km",
        "items": [{"item_id": ids["item_id"], "item_name": ITEM_NAME, "unit": "nos", "quantity": 1}],
    })
    _req(owner, "POST", "/api/inventory/consumption", 409, json={
        "consumption_date": "2029-04-24",
        "site_id": ids["site_id"],
        "usage_type": "vehicle_fuel",
        "vehicle_id": ids["vehicle_id"],
        "reference": "PHAUD124-FUEL-ISSUE-1",
        "meter_unit": "km",
        "items": [{"item_id": ids["item_id"], "item_name": ITEM_NAME, "unit": "litre", "quantity": 1}],
    })
    _req(owner, "POST", f"/api/inventory/consumptions/{ids['fuel_issue_id']}/return", 409, json={
        "return_date": "2029-04-24",
        "reason": "over-return",
        "items": [{"line_index": 0, "quantity": 99}],
    })

    after = _req(owner, "GET", "/api/inventory/vehicle-fuel", 200, params={
        "site_id": ids["site_id"], "vehicle_id": ids["vehicle_id"], "from_date": "2029-04-01", "to_date": "2029-04-30",
    }).json()
    assert len(after.get("entries", [])) == before_entries


@pytest.mark.asyncio(loop_scope="session")
async def test_08_mocked_receipt_audit_write_failure_rolls_back_source_and_counter(monkeypatch):
    """Module: MOCKED command-handler rollback after govt source insertion."""
    cid = f"T124-RCPT-{uuid.uuid4().hex[:8]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    bank_id = f"bank-{uuid.uuid4().hex[:8]}"
    user = {"id": f"u-{uuid.uuid4().hex[:8]}", "company_id": cid, "name": "iter124", "is_owner": True, "is_admin": True}

    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iso Site", "status": "active"})
    await raw_db.bank_accounts.insert_one({"id": bank_id, "company_id": cid, "bank_name": "Iso Bank", "status": "active"})
    await raw_db.number_series.insert_one({"company_id": cid, "series_type": "receipt", "financial_year": "2029-30", "current_number": 3})

    async def mocked_audit(*_args, **_kwargs):
        raise HTTPException(503, "MOCKED audit-write failure")

    monkeypatch.setattr("receipt_service.create_audit_log", mocked_audit)

    req = GovtReceiptRequest(
        receipt_date="2029-04-10",
        site_id=site_id,
        gross_amount=100,
        tds_deduction=0,
        gst_deduction=0,
        retention_deduction=0,
        other_deduction=0,
        net_amount=100,
        payment_mode="neft",
        cheque_no="ISO-124-1",
        bank_account_id=bank_id,
    )
    handler = command_handler(lambda user, request: create_receipt(request, user), raw_db)

    token = request_context.set({"method": "POST", "path": "/api/govt-receipts", "key": "iter124-k1"})
    try:
        with pytest.raises(HTTPException) as err:
            await handler(user=user, request=req)
        assert err.value.status_code == 503
    finally:
        request_context.reset(token)

    assert await raw_db.govt_receipts.count_documents({"company_id": cid}) == 0
    assert await raw_db.audit_logs.count_documents({"company_id": cid}) == 0
    command = await raw_db.business_commands.find_one({"company_id": cid}, {"_id": 0, "state": 1})
    assert command and command["state"] == "rolled_back"
    assert await raw_db.business_locks.find_one({"_id": cid}) is None

    await raw_db.govt_receipts.delete_many({"company_id": cid})
    await raw_db.govt_receipt_events.delete_many({"company_id": cid})
    await raw_db.audit_logs.delete_many({"company_id": cid})
    await raw_db.business_commands.delete_many({"company_id": cid})
    command_ids = [r["_id"] for r in await raw_db.business_commands.find({"company_id": cid}, {"_id": 1}).to_list(50)]
    if command_ids:
        await raw_db.business_journal.delete_many({"command_id": {"$in": command_ids}})
    await raw_db.business_locks.delete_many({"_id": cid})
    await raw_db.business_read_versions.delete_many({"_id": cid})
    await raw_db.number_series.delete_many({"company_id": cid})
    await raw_db.bank_accounts.delete_many({"company_id": cid})
    await raw_db.sites.delete_many({"company_id": cid})


@pytest.mark.asyncio(loop_scope="session")
async def test_09_mocked_fuel_issue_failure_rolls_back_stock_and_txn(monkeypatch):
    """Module: MOCKED failure after stock move in vehicle-fuel issue must rollback."""
    cid = f"T124-FUEL-{uuid.uuid4().hex[:8]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    item_id = f"item-{uuid.uuid4().hex[:8]}"
    vehicle_id = f"veh-{uuid.uuid4().hex[:8]}"
    user = {"id": f"u-{uuid.uuid4().hex[:8]}", "company_id": cid, "name": "iter124", "is_owner": True, "is_admin": True}

    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iso Site", "status": "active"})
    await raw_db.vehicles.insert_one({"id": vehicle_id, "company_id": cid, "vehicle_no": "ISO124", "status": "active"})
    await raw_db.inventory_stock.insert_one({"id": f"st-{uuid.uuid4().hex[:8]}", "company_id": cid, "site_id": site_id, "item_id": item_id, "item_name": "Iso Diesel", "unit": "litre", "quantity": 10, "value": 1000})
    await raw_db.stock_transactions.insert_one({
        "id": f"tx-{uuid.uuid4().hex[:8]}",
        "company_id": cid,
        "txn_type": "grn_receive",
        "txn_date": "2029-04-01",
        "site_id": site_id,
        "items": [{"item_id": item_id, "item_name": "Iso Diesel", "unit": "litre", "quantity": 10, "rate": 100, "amount": 1000, "wp_stage_id": None}],
    })

    async def mocked_audit(*_args, **_kwargs):
        raise HTTPException(503, "MOCKED audit-write failure")

    monkeypatch.setattr("consumption_service.create_audit_log", mocked_audit)

    req = ConsumptionRequest(
        consumption_date="2029-04-02",
        site_id=site_id,
        usage_type="vehicle_fuel",
        vehicle_id=vehicle_id,
        reference="ISO124-FUEL-1",
        meter_reading=10,
        meter_unit="km",
        items=[{"item_id": item_id, "item_name": "Iso Diesel", "unit": "litre", "quantity": 2}],
    )
    handler = command_handler(lambda user, request: consume(request, user), raw_db)

    token = request_context.set({"method": "POST", "path": "/api/inventory/consumption", "key": "iter124-k2"})
    try:
        with pytest.raises(HTTPException) as err:
            await handler(user=user, request=req)
        assert err.value.status_code == 503
    finally:
        request_context.reset(token)

    stock = await raw_db.inventory_stock.find_one({"company_id": cid, "site_id": site_id, "item_id": item_id}, {"_id": 0, "quantity": 1, "value": 1})
    assert stock and round(float(stock["quantity"]), 4) == 10.0 and round(float(stock.get("value", 0)), 2) == 1000.0
    assert await raw_db.stock_transactions.count_documents({"company_id": cid, "txn_type": "consumption"}) == 0
    command = await raw_db.business_commands.find_one({"company_id": cid}, {"_id": 0, "state": 1})
    assert command and command["state"] == "rolled_back"

    for coll in ["stock_transactions", "inventory_stock", "audit_logs", "business_commands", "business_journal", "business_read_versions", "sites", "vehicles"]:
        await raw_db[coll].delete_many({"company_id": cid})
    await raw_db.business_locks.delete_many({"_id": cid})


@pytest.mark.asyncio(loop_scope="session")
async def test_10_idempotency_same_key_replay_and_payload_conflict_receipt_command():
    """Module: same key replay is stable; changed payload with same key returns 409."""
    cid = f"T124-IDEMP-{uuid.uuid4().hex[:8]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    bank_id = f"bank-{uuid.uuid4().hex[:8]}"
    user = {"id": f"u-{uuid.uuid4().hex[:8]}", "company_id": cid, "name": "iter124", "is_owner": True, "is_admin": True}

    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iso Site", "status": "active"})
    await raw_db.bank_accounts.insert_one({"id": bank_id, "company_id": cid, "bank_name": "Iso Bank", "status": "active"})
    handler = command_handler(lambda user, request: create_receipt(request, user), raw_db)

    req1 = GovtReceiptRequest(
        receipt_date="2029-04-10", site_id=site_id, gross_amount=10, tds_deduction=0, gst_deduction=0,
        retention_deduction=0, other_deduction=0, net_amount=10, payment_mode="neft", cheque_no="ISO-IDEMP-1", bank_account_id=bank_id,
    )
    token = request_context.set({"method": "POST", "path": "/api/govt-receipts", "key": "same-key"})
    try:
        first = await handler(user=user, request=req1)
        second = await handler(user=user, request=req1)
    finally:
        request_context.reset(token)
    assert first["receipt"]["id"] == second["receipt"]["id"]

    req2 = GovtReceiptRequest(
        receipt_date="2029-04-10", site_id=site_id, gross_amount=11, tds_deduction=0, gst_deduction=0,
        retention_deduction=0, other_deduction=0, net_amount=11, payment_mode="neft", cheque_no="ISO-IDEMP-2", bank_account_id=bank_id,
    )
    token2 = request_context.set({"method": "POST", "path": "/api/govt-receipts", "key": "same-key"})
    try:
        with pytest.raises(HTTPException) as conflict:
            await handler(user=user, request=req2)
        assert conflict.value.status_code == 409
    finally:
        request_context.reset(token2)

    for coll in ["govt_receipts", "govt_receipt_events", "audit_logs", "business_commands", "business_journal", "business_read_versions", "sites", "bank_accounts"]:
        await raw_db[coll].delete_many({"company_id": cid})
    await raw_db.business_locks.delete_many({"_id": cid})
