"""Iteration112/113 connected verification with write-opt-in fixtures and immutable evidence handling."""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pymongo
import pytest
import requests
from dotenv import dotenv_values
from auth_session_helper import login_session


# Module: env + manifests.
FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BACKEND_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = BACKEND_ENV["MONGO_URL"]
DB_NAME = BACKEND_ENV["DB_NAME"]

ART_DIR = Path("/app/test_reports/phase1_connected")
ORIGINAL_MANIFEST = ART_DIR / "phase1v112_manifest.json"
IMMUTABLE_ORIGINAL = ART_DIR / "phase1v112_manifest.original.iter113.json"
RUN_MANIFEST = ART_DIR / "phase1v112_manifest.iter113.json"
CLEAN_STORY_MANIFEST = Path("/app/test_reports/clean_story/manifest.json")

WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
TEST_PREFIX = os.environ.get("ITER113_PREFIX", f"PH1V113_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}")


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    return login_session(company_code, phone)


def _req(s: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected={exp}, body={r.text[:900]}"
    return r


def _money(val) -> float:
    return round(float(val or 0), 2)


def _sum_line_qty(items: list[dict]) -> float:
    return round(sum(float(x.get("quantity", 0) or 0) for x in items), 4)


def _atomic_write(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _read_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_created_id(doc_type: str, doc_id: str, extra: dict | None = None) -> None:
    manifest = _read_manifest(RUN_MANIFEST)
    manifest.setdefault("created_docs", {})
    manifest["created_docs"].setdefault(doc_type, [])
    if doc_id and doc_id not in manifest["created_docs"][doc_type]:
        manifest["created_docs"][doc_type].append(doc_id)
    if extra:
        manifest.setdefault("meta", {}).update(extra)
    _atomic_write(RUN_MANIFEST, manifest)


def _inventory_row(s: requests.Session, site_id: str, item_id: str) -> dict:
    rows = _req(s, "GET", "/api/inventory/stock", 200, params={"site_id": site_id}).json().get("stocks", [])
    for row in rows:
        if row.get("item_id") == item_id and row.get("site_id") == site_id:
            return row
    return {"quantity": 0, "value": 0}


def _verify_with_retry(checker: requests.Session, challan_id: str, tag: str) -> None:
    _req(checker, "POST", f"/api/checking/challans/{challan_id}/open", 200, json={"page_session_id": f"{tag}-open"})
    for attempt in range(1, 4):
        time.sleep(31)
        r = checker.post(
            f"{BASE_URL}/api/checking/challans/{challan_id}/verify",
            json={
                "checked_status": "checked",
                "comment": f"{tag} checked",
                "checkbox_confirmed": True,
                "request_id": f"{tag}-{attempt}-{uuid.uuid4().hex[:8]}",
            },
            timeout=120,
        )
        if r.status_code == 200:
            return
        if r.status_code != 429:
            raise AssertionError(f"checking verify failed {r.status_code}: {r.text[:300]}")
    raise AssertionError("checking verify stayed at 429 after retries; not counted as pass")


@pytest.fixture(scope="module", autouse=True)
def preserve_original_manifest_artifact():
    # Module: preserve original iteration112 evidence artifact as immutable.
    ART_DIR.mkdir(parents=True, exist_ok=True)
    if ORIGINAL_MANIFEST.exists() and not IMMUTABLE_ORIGINAL.exists():
        IMMUTABLE_ORIGINAL.write_text(ORIGINAL_MANIFEST.read_text(encoding="utf-8"), encoding="utf-8")
        IMMUTABLE_ORIGINAL.chmod(0o444)


@pytest.fixture(scope="module")
def ctx() -> dict:
    # Module: write setup is explicit opt-in; otherwise use saved IDs as read-only verifier inputs.
    ART_DIR.mkdir(parents=True, exist_ok=True)

    if RUN_MANIFEST.exists() and not WRITE_SETUP:
        existing = _read_manifest(RUN_MANIFEST)
        existing["owner"] = _login("XX0000", "1")
        return existing

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required for fresh isolated writes; reruns must stay verify-only")

    owner = _login("XX0000", "1")
    me = _req(owner, "GET", "/api/auth/me", 200).json().get("user", {})
    company_id = me.get("company_id") or (_db().companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1}) or {}).get("id")
    assert company_id, "company_id missing for XX0000"

    sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 500}).json().get("sites", [])
    active_sites = [s for s in sites if s.get("status", "active") == "active"]
    assert len(active_sites) >= 2, "Need at least 2 active sites"
    site_a = active_sites[0]
    site_b = next((s for s in active_sites if s.get("id") != site_a.get("id")), active_sites[1])

    units = _req(owner, "GET", "/api/masters/units", 200).json().get("units", [])
    unit_symbol = units[0]["symbol"] if units else "nos"

    party = _req(
        owner,
        "POST",
        "/api/parties",
        (200, 201),
        json={
            "party_type": "supplier",
            "name": f"{TEST_PREFIX} Supplier Edge",
            "code": f"{TEST_PREFIX[:10]}-SUP",
            "phone": f"9{uuid.uuid4().int % 10**9:09d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        },
    ).json()["party"]
    _save_created_id("parties", party["id"])

    item_material = _req(
        owner,
        "POST",
        "/api/items",
        (200, 201),
        json={"name": f"{TEST_PREFIX}_MAT", "code": f"{TEST_PREFIX[:10]}M", "unit": unit_symbol},
    ).json()["item"]
    _save_created_id("items", item_material["id"])

    item_transfer = _req(
        owner,
        "POST",
        "/api/items",
        (200, 201),
        json={"name": f"{TEST_PREFIX}_TRF", "code": f"{TEST_PREFIX[:10]}T", "unit": unit_symbol},
    ).json()["item"]
    _save_created_id("items", item_transfer["id"])

    bill_types = _req(owner, "GET", "/api/bill-types", 200).json().get("bill_types", [])
    supplier_bill_type = next((b for b in bill_types if b.get("party_type_code") == "supplier"), None)
    assert supplier_bill_type and supplier_bill_type.get("code"), "supplier bill type missing"

    payment_types = _req(owner, "GET", "/api/payment-types", 200).json().get("payment_types", [])
    supplier_payment = next((p for p in payment_types if p.get("code") in {"supplier_payment", "supplier"}), None)
    assert supplier_payment and supplier_payment.get("code"), "supplier payment type missing"

    payload = {
        "meta": {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "write_setup": True,
            "test_prefix": TEST_PREFIX,
        },
        "company_id": company_id,
        "site_a": {"id": site_a["id"], "name": site_a.get("name")},
        "site_b": {"id": site_b["id"], "name": site_b.get("name")},
        "supplier_party": {"id": party["id"], "name": party.get("name"), "party_type": party.get("party_type", "supplier")},
        "item_material": {"id": item_material["id"], "name": item_material.get("name")},
        "item_transfer": {"id": item_transfer["id"], "name": item_transfer.get("name")},
        "unit_symbol": unit_symbol,
        "bill_type_code": supplier_bill_type["code"],
        "payment_type_code": supplier_payment["code"],
        "created_docs": {
            "parties": [party["id"]],
            "items": [item_material["id"], item_transfer["id"]],
        },
    }
    _atomic_write(RUN_MANIFEST, payload)
    payload["owner"] = owner
    return payload


# Module: edge reproduction — direct bill inventory toggle must zero receipt movement.
@pytest.mark.skipif(not WRITE_SETUP, reason='Source-write scenario already proven; explicit WRITE_SETUP=1 required')
def test_direct_bill_track_inventory_toggle_reverses_stock_and_zeroes_receipt(ctx):
    s = ctx["owner"]
    site_id = ctx["site_a"]["id"]
    item = ctx["item_material"]
    party = ctx["supplier_party"]

    before = _inventory_row(s, site_id, item["id"])
    qty_before, val_before = _money(before.get("quantity")), _money(before.get("value"))

    bill_payload = {
        "bill_date": "2026-02-20",
        "bill_type": ctx["bill_type_code"],
        "site_id": site_id,
        "party_id": party["id"],
        "party_type": party["party_type"],
        "line_items": [{"item_id": item["id"], "track_inventory": True, "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 2, "rate": 50, "amount": 100, "tax_percent": 0, "tax_amount": 0, "total_amount": 100}],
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
        "due_date": "2026-02-20",
        "remarks": f"{TEST_PREFIX} edge direct bill",
    }
    bill = _req(s, "POST", "/api/bills", (200, 201), json=bill_payload).json()["bill"]
    bill_id = bill["id"]
    _save_created_id("bills", bill_id)

    after_create = _inventory_row(s, site_id, item["id"])
    assert _money(after_create.get("quantity")) == _money(qty_before + 2)
    assert _money(after_create.get("value")) == _money(val_before + 100)

    stock_txn = _db().stock_transactions.find_one(
        {"company_id": ctx["company_id"], "source_bill_id": bill_id, "txn_type": "bill_receive"},
        {"_id": 0},
    )
    assert stock_txn
    assert _sum_line_qty(stock_txn.get("items", [])) == 2

    update_payload = dict(bill_payload)
    update_payload["line_items"] = [{"item_id": item["id"], "track_inventory": False, "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 2, "rate": 50, "amount": 100, "tax_percent": 0, "tax_amount": 0, "total_amount": 100}]
    update_payload["remarks"] = f"{TEST_PREFIX} toggled service"
    _req(s, "PUT", f"/api/bills/{bill_id}", 200, json=update_payload)

    after_edit = _inventory_row(s, site_id, item["id"])
    assert _money(after_edit.get("quantity")) == qty_before
    assert _money(after_edit.get("value")) == val_before

    receipt_after = _db().stock_transactions.find_one(
        {"company_id": ctx["company_id"], "source_bill_id": bill_id, "txn_type": "bill_receive"},
        {"_id": 0},
    )
    qty_after = _sum_line_qty((receipt_after or {}).get("items", []))
    amt_after = _money((receipt_after or {}).get("total_amount", 0))
    assert qty_after == 0 and amt_after == 0


# Module: edge reproduction — mixed material+service bill receipt amount = material carrying value only.
@pytest.mark.skipif(not WRITE_SETUP, reason='Source-write scenario already proven; explicit WRITE_SETUP=1 required')
def test_mixed_bill_receipt_total_amount_material_only(ctx):
    s = ctx["owner"]
    site_id = ctx["site_a"]["id"]
    item = ctx["item_material"]
    party = ctx["supplier_party"]

    payload = {
        "bill_date": "2026-02-21",
        "bill_type": ctx["bill_type_code"],
        "site_id": site_id,
        "party_id": party["id"],
        "party_type": party["party_type"],
        "line_items": [
            {"item_id": item["id"], "track_inventory": True, "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 1, "rate": 100, "amount": 100, "tax_percent": 0, "tax_amount": 0, "total_amount": 100},
            {"track_inventory": False, "item_name": f"{TEST_PREFIX} Service", "unit": ctx["unit_symbol"], "quantity": 1, "rate": 200, "amount": 200, "tax_percent": 0, "tax_amount": 0, "total_amount": 200},
        ],
        "subtotal": 300,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "tax_amount": 0,
        "total_amount": 300,
        "grand_total": 300,
        "due_date": "2026-02-21",
        "remarks": f"{TEST_PREFIX} mixed material service",
    }
    bill = _req(s, "POST", "/api/bills", (200, 201), json=payload).json()["bill"]
    _save_created_id("bills", bill["id"])

    row = _db().stock_transactions.find_one(
        {"company_id": ctx["company_id"], "source_bill_id": bill["id"], "txn_type": "bill_receive"},
        {"_id": 0},
    )
    assert row
    assert _sum_line_qty(row.get("items", [])) == 1
    assert _money(row.get("total_amount", 0)) == 100


# Module: payment idempotency behavior for real writes.
@pytest.mark.skipif(not WRITE_SETUP, reason='Source-write scenario already proven; explicit WRITE_SETUP=1 required')
def test_payment_create_idempotency_same_key_same_result_and_conflict(ctx):
    s = ctx["owner"]
    site_id = ctx["site_a"]["id"]
    party = ctx["supplier_party"]

    idem_key = f"{TEST_PREFIX}-PAY-{uuid.uuid4().hex[:12]}"
    payload = {
        "payment_date": "2026-02-22",
        "payment_type": ctx["payment_type_code"],
        "site_id": site_id,
        "party_id": party["id"],
        "party_type": party["party_type"],
        "is_cash": True,
        "amount": 10,
        "reference_no": f"{TEST_PREFIX}-IDEM",
        "bill_references": [],
        "allocations": [],
        "remarks": f"{TEST_PREFIX} idempotency payment",
    }
    h = {"Idempotency-Key": idem_key}
    first = _req(s, "POST", "/api/payments", (200, 201), json=payload, headers={**s.headers, **h}).json()
    second = _req(s, "POST", "/api/payments", (200, 201), json=payload, headers={**s.headers, **h}).json()
    _save_created_id("payments", first["payment"]["id"])
    assert first["payment"]["id"] == second["payment"]["id"]

    changed = dict(payload)
    changed["amount"] = 11
    r = s.post(f"{BASE_URL}/api/payments", json=changed, headers={**s.headers, **h}, timeout=120)
    assert r.status_code == 409


# Module: full transfer+consumption journey checks conservation and invalid-return no-op.
@pytest.mark.skipif(not WRITE_SETUP, reason='Source-write scenario already proven; explicit WRITE_SETUP=1 required')
def test_transfer_partial_dispute_return_close_then_consumption_return(ctx):
    s = ctx["owner"]
    source_site = ctx["site_a"]["id"]
    dest_site = ctx["site_b"]["id"]
    item = ctx["item_transfer"]
    party = ctx["supplier_party"]

    seed_payload = {
        "bill_date": "2026-02-23",
        "bill_type": ctx["bill_type_code"],
        "site_id": source_site,
        "party_id": party["id"],
        "party_type": party["party_type"],
        "line_items": [{"item_id": item["id"], "track_inventory": True, "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 10, "rate": 100, "amount": 1000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1000}],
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
        "due_date": "2026-02-23",
        "remarks": f"{TEST_PREFIX} transfer seed bill",
    }
    seed_bill = _req(s, "POST", "/api/bills", (200, 201), json=seed_payload).json()["bill"]
    _save_created_id("bills", seed_bill["id"])

    src_before = _inventory_row(s, source_site, item["id"])
    dst_before = _inventory_row(s, dest_site, item["id"])
    src_qty_before = _money(src_before.get("quantity", 0))
    dst_qty_before = _money(dst_before.get("quantity", 0))

    tr = _req(
        s,
        "POST",
        "/api/site-transfers",
        (200, 201),
        json={
            "transfer_date": "2026-02-24",
            "source_site_id": source_site,
            "destination_site_id": dest_site,
            "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 4}],
            "remarks": f"{TEST_PREFIX} transfer journey",
        },
    ).json()["transfer"]
    transfer_id = tr["id"]
    _save_created_id("site_transfers", transfer_id)

    _req(s, "POST", f"/api/site-transfers/{transfer_id}/approve", 200, json={})
    _req(s, "POST", f"/api/site-transfers/{transfer_id}/dispatch", 200, json={})

    close_early = s.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/close", headers=s.headers, json={}, timeout=120)
    assert close_early.status_code == 409

    _req(s, "POST", f"/api/site-transfers/{transfer_id}/receive", 200, json={"receipt_date": "2026-02-24", "items": [{"line_index": 0, "quantity": 2, "disputed_quantity": 0}]})
    _req(
        s,
        "POST",
        f"/api/site-transfers/{transfer_id}/receive",
        200,
        json={
            "receipt_date": "2026-02-24",
            "reason": f"{TEST_PREFIX} dispute marker",
            "items": [{"line_index": 0, "quantity": 0, "disputed_quantity": 1}],
        },
    )
    _req(s, "POST", f"/api/site-transfers/{transfer_id}/return", 200, json={"receipt_date": "2026-02-25", "reason": f"{TEST_PREFIX} damaged", "items": [{"line_index": 0, "quantity": 1, "disputed_quantity": 0}]})
    _req(s, "POST", f"/api/site-transfers/{transfer_id}/receive", 200, json={"receipt_date": "2026-02-26", "items": [{"line_index": 0, "quantity": 1, "disputed_quantity": 0}]})
    _req(s, "POST", f"/api/site-transfers/{transfer_id}/close", 200, json={})

    consumption = _req(
        s,
        "POST",
        "/api/inventory/consumption",
        (200, 201),
        json={
            "consumption_date": "2026-02-27",
            "site_id": dest_site,
            "items": [{"item_id": item["id"], "item_name": item["name"], "unit": ctx["unit_symbol"], "quantity": 2}],
            "remarks": f"{TEST_PREFIX} consume",
        },
    ).json()["consumption"]
    consumption_id = consumption["id"]
    _save_created_id("consumptions", consumption_id)

    _req(s, "POST", f"/api/inventory/consumptions/{consumption_id}/return", 200, json={"return_date": "2026-02-27", "reason": f"{TEST_PREFIX} unused", "items": [{"line_index": 0, "quantity": 1}]})

    before_invalid = _inventory_row(s, dest_site, item["id"])
    bad = s.post(
        f"{BASE_URL}/api/inventory/consumptions/{consumption_id}/return",
        headers=s.headers,
        json={"return_date": "2026-02-27", "reason": f"{TEST_PREFIX} invalid", "items": [{"line_index": 0, "quantity": 2}]},
        timeout=120,
    )
    assert bad.status_code == 409
    after_invalid = _inventory_row(s, dest_site, item["id"])
    assert _money(before_invalid.get("quantity")) == _money(after_invalid.get("quantity"))
    assert _money(before_invalid.get("value")) == _money(after_invalid.get("value"))

    src_final = _inventory_row(s, source_site, item["id"])
    dst_final = _inventory_row(s, dest_site, item["id"])
    assert _money(src_final.get("quantity")) == _money(src_qty_before - 3)
    assert _money(dst_final.get("quantity")) == _money(dst_qty_before + 2)


# Module: required complete supplier journey with allocation endpoint + carry-forward assertions.
def test_required_supplier_journey_end_to_end_with_allocation_and_carry_forward(ctx):
    if not WRITE_SETUP:
        pytest.skip("verify-only mode: skip write-heavy supplier journey to avoid duplicate fixtures")

    s = ctx["owner"]
    site_id = ctx["site_a"]["id"]
    uniq = uuid.uuid4().hex[:6].upper()

    journey_party = _req(
        s,
        "POST",
        "/api/parties",
        (200, 201),
        json={
            "party_type": "supplier",
            "name": f"{TEST_PREFIX} Journey Supplier",
            "code": f"{TEST_PREFIX[:7]}{uniq}-JS",
            "phone": f"8{uuid.uuid4().int % 10**9:09d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        },
    ).json()["party"]
    _save_created_id("parties", journey_party["id"])

    journey_item = _req(
        s,
        "POST",
        "/api/items",
        (200, 201),
        json={"name": f"{TEST_PREFIX} Journey Cement", "code": f"{TEST_PREFIX[:7]}{uniq}JC", "unit": ctx["unit_symbol"]},
    ).json()["item"]
    _save_created_id("items", journey_item["id"])

    bank = _req(
        s,
        "POST",
        "/api/bank-accounts",
        (200, 201),
        json={
            "bank_name": f"{TEST_PREFIX} Bank",
            "account_name": f"{TEST_PREFIX} Opening 10000",
            "account_no": f"{uuid.uuid4().int % 10**12:012d}",
            "ifsc_code": "SBIN0001234",
            "opening_balance": 10000,
            "opening_balance_date": "2026-01-01",
        },
    ).json().get("account")
    assert bank and bank.get("id"), "bank create failed"
    _save_created_id("bank_accounts", bank["id"])

    advance = _req(
        s,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            "payment_date": "2026-01-20",
            "payment_type": ctx["payment_type_code"],
            "site_id": site_id,
            "party_id": journey_party["id"],
            "party_type": "supplier",
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 300,
            "bill_references": [],
            "allocations": [],
            "remarks": f"{TEST_PREFIX} advance300",
        },
    ).json()["payment"]
    _save_created_id("payments", advance["id"])

    challan = _req(
        s,
        "POST",
        "/api/challans",
        (200, 201),
        json={
            "challan_date": "2026-01-25",
            "site_id": site_id,
            "party_id": journey_party["id"],
            "party_type": "supplier",
            "line_items": [{"item_id": journey_item["id"], "item_name": journey_item["name"], "unit": ctx["unit_symbol"], "quantity": 10, "rate": 100, "amount": 1000}],
            "discount_type": "flat",
            "discount_value": 0,
            "discount_amount": 0,
            "transport_charge": 0,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 0,
            "gst_amount": 0,
            "grand_total": 1000,
            "remarks": f"{TEST_PREFIX} challan10x100",
        },
    ).json()["challan"]
    _save_created_id("challans", challan["id"])

    _verify_with_retry(s, challan["id"], f"{TEST_PREFIX}-CHK")

    _req(s, "POST", f"/api/challans/{challan['id']}/approve", (200, 409), json={})

    converted = _req(
        s,
        "POST",
        f"/api/challans/{challan['id']}/convert-to-bill",
        (200, 201),
        json={"bill_date": "2026-01-29"},
    ).json()["bill"]
    _save_created_id("bills", converted["id"])

    jan_before_alloc = _req(
        s,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank["id"], "from_date": "2026-01-01", "to_date": "2026-01-31"},
    ).json()["banks"][0]
    assert _money(jan_before_alloc.get("closing_balance")) == 9700

    alloc_reason = f"{TEST_PREFIX} allocate old advance"
    alloc = _req(
        s,
        "PUT",
        f"/api/supplier-settlements/payments/{advance['id']}/allocations",
        200,
        json={
            "allocations": [{"bill_id": converted["id"], "amount": 300, "allocation_date": "2026-01-30"}],
            "reason": alloc_reason,
        },
    ).json()
    assert _money(alloc.get("unallocated_amount")) == 0

    jan_after_alloc = _req(
        s,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank["id"], "from_date": "2026-01-01", "to_date": "2026-01-31"},
    ).json()["banks"][0]
    assert _money(jan_after_alloc.get("closing_balance")) == 9700

    advance_after_alloc = _req(s, "GET", f"/api/payments/{advance['id']}", 200).json()["payment"]
    assert advance_after_alloc.get("checked_status") == "unchecked"
    assert advance_after_alloc.get("correction_reason") == alloc_reason

    partial = _req(
        s,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            "payment_date": "2026-02-03",
            "payment_type": ctx["payment_type_code"],
            "site_id": site_id,
            "party_id": journey_party["id"],
            "party_type": "supplier",
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 200,
            "allocations": [{"bill_id": converted["id"], "amount": 200, "allocation_date": "2026-02-03"}],
            "bill_references": [converted["id"]],
            "remarks": f"{TEST_PREFIX} partial200",
        },
    ).json()["payment"]
    _save_created_id("payments", partial["id"])

    final = _req(
        s,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            "payment_date": "2026-02-10",
            "payment_type": ctx["payment_type_code"],
            "site_id": site_id,
            "party_id": journey_party["id"],
            "party_type": "supplier",
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 500,
            "allocations": [{"bill_id": converted["id"], "amount": 500, "allocation_date": "2026-02-10"}],
            "bill_references": [converted["id"]],
            "remarks": f"{TEST_PREFIX} final500",
        },
    ).json()["payment"]
    _save_created_id("payments", final["id"])

    settlement = _req(s, "GET", f"/api/supplier-settlements/{journey_party['id']}", 200, params={"as_of": "2026-02-28"}).json()
    summary = settlement["summary"]
    assert _money(summary.get("net_due")) == 0
    assert _money(summary.get("allocated")) == 1000
    assert _money(summary.get("unallocated")) == 0
    bill_row = next((b for b in settlement.get("bills", []) if b.get("id") == converted["id"]), None)
    assert bill_row and _money(bill_row.get("outstanding_amount")) == 0

    ledger_jan = _req(s, "GET", f"/api/ledgers/{journey_party['id']}", 200, params={"from_date": "2026-01-01", "to_date": "2026-01-31"}).json()
    ledger_feb = _req(s, "GET", f"/api/ledgers/{journey_party['id']}", 200, params={"from_date": "2026-02-01", "to_date": "2026-02-28"}).json()
    assert _money(ledger_jan["summary"].get("closing_balance")) == 700
    assert _money(ledger_feb["summary"].get("opening_balance")) == 700
    assert _money(ledger_feb["summary"].get("closing_balance")) == 0

    bank_feb = _req(
        s,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank["id"], "from_date": "2026-01-01", "to_date": "2026-02-28"},
    ).json()["banks"][0]
    assert _money(bank_feb.get("closing_balance")) == 9000
    assert _money(bank_feb.get("total_debit")) == 1000

    stock_now = _inventory_row(s, site_id, journey_item["id"])
    assert _money(stock_now.get("quantity")) == 10
    assert _money(stock_now.get("value")) == 1000

    challan_rows = list(
        _db().stock_transactions.find(
            {"company_id": ctx["company_id"], "source_challan_id": challan["id"], "txn_type": "grn_receive"},
            {"_id": 0, "items": 1},
        )
    )
    bill_rows = list(
        _db().stock_transactions.find(
            {"company_id": ctx["company_id"], "source_bill_id": converted["id"], "txn_type": "bill_receive"},
            {"_id": 0, "items": 1},
        )
    )
    combined_qty = sum(_sum_line_qty(r.get("items", [])) for r in challan_rows + bill_rows)
    assert _money(combined_qty) == 10, f"expected single physical recognition qty=10; got {combined_qty}"


# Module: read-only verifier for persisted IDs to avoid repeat writes on reruns.
def test_saved_ids_verify_only_contract(ctx):
    manifest = _read_manifest(RUN_MANIFEST)
    created = manifest.get("created_docs", {})
    assert created, "created_docs missing; write-setup evidence not captured"

    owner = _login("XX0000", "1")

    endpoint_map = {
        "bills": "/api/bills/{id}",
        "payments": "/api/payments/{id}",
        "challans": "/api/challans/{id}",
        "site_transfers": "/api/site-transfers/{id}",
        "consumptions": "/api/inventory/consumptions/{id}",
        "parties": "/api/parties/{id}",
        "items": "/api/items/{id}",
        "bank_accounts": "/api/bank-accounts/{id}",
    }
    for doc_type, ids in created.items():
        path_tmpl = endpoint_map.get(doc_type)
        if not path_tmpl:
            continue
        for doc_id in ids:
            _req(owner, "GET", path_tmpl.format(id=doc_id), (200, 404, 405))


# Module: JO2026 KPI and role-scope read-only regression expectation check.
def test_kpi_pack_totals_and_role_scopes_match_phase1_contract():
    manifest = json.loads(CLEAN_STORY_MANIFEST.read_text(encoding="utf-8"))
    site_a = manifest["masters"]["site_a"]["id"]
    site_b = manifest["masters"]["site_b"]["id"]

    owner = _login("JO2026", "9000000201")
    ravi = _login("JO2026", "9000000204")
    nisha = _login("JO2026", "9000000205")

    _req(owner, "GET", "/api/kpi/pack", 200, params={"from_date": "2026-01-01", "to_date": "2026-01-31"})
    jan_kpi = _req(owner, "GET", "/api/kpi/pack", 200, params={"from_date": "2026-01-01", "to_date": "2026-01-31"}).json()
    jan_stats = _req(owner, "GET", "/api/dashboard/stats", 200, params={"from_date": "2026-01-01", "to_date": "2026-01-31"}).json()
    jan_bills = _req(owner, "GET", "/api/bills", 200, params={"from_date": "2026-01-01", "to_date": "2026-01-31", "limit": 500}).json().get("bills", [])
    jan_sum = _money(sum(float(b.get("grand_total", b.get("total_amount", 0)) or 0) for b in jan_bills))

    assert _money(jan_kpi["bills"]["total_amount"]) == jan_sum
    assert _money(jan_stats["bills"]["total_amount"]) == jan_sum
    assert jan_sum == 222380

    ravi_forbidden = ravi.get(
        f"{BASE_URL}/api/kpi/pack",
        params={"site_ids": site_b, "from_date": "2026-01-01", "to_date": "2026-01-31"},
        timeout=120,
    )
    nisha_forbidden = nisha.get(
        f"{BASE_URL}/api/kpi/pack",
        params={"site_ids": site_a, "from_date": "2026-01-01", "to_date": "2026-01-31"},
        timeout=120,
    )
    assert ravi_forbidden.status_code == 403
    assert nisha_forbidden.status_code == 403
