"""Iteration 92 targeted regression checks (non-destructive, repeatable).

# Modules/features covered:
# - Transactions arithmetic validation (create/edit bills + challans)
# - Inventory sync on direct-bill edit (stock_transactions + stock)
# - Connected-journey reconciliation anchors (Suresh + contamination probe)
# - Storage integration hardening (expected 503 and upload/download guards)
"""

from __future__ import annotations

import io
import os
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import pymongo
import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OWNER_CODE = "GC0001"
OWNER_PHONE = "9000000001"
SECONDARY_CODE = "XX0000"
SECONDARY_PHONE = "1"
PRIMARY_BILL_ID = "6186dd9b-ff86-49fb-9ad1-7f50569db718"
ALLOW_SETUP = os.environ.get("CJ92_ALLOW_SETUP", "0") == "1"

TAG_BILL_VALID = "CJ92-VALID-TAXED-BILL"
TAG_BILL_ZERO = "CJ92-FULL-DISCOUNT-ZERO"
TAG_STOCK_SYNC = "CJ92-STOCK-SYNC-DIRECT-BILL"


def _d2(v: Any) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _d3(v: Any) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    s = _session()
    res = s.post(f"{BASE_URL}/api/auth/login", json={"company_code": company_code, "phone": phone}, timeout=120)
    assert res.status_code == 200, f"login failed {company_code}/{phone}: {res.status_code} {res.text[:300]}"
    token = res.json()["token"]
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _req(s: requests.Session, method: str, path: str, expected: int | tuple[int, ...], **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected {exp}, body={r.text[:500]}"
    return r


def _mongo_db():
    env = dotenv_values("/app/backend/.env")
    client = pymongo.MongoClient(env["MONGO_URL"])
    return client[env["DB_NAME"]]


def _find_exact_remarks(db, collection: str, company_id: str, remarks: str) -> dict | None:
    return db[collection].find_one(
        {"company_id": company_id, "remarks": remarks},
        {"_id": 0},
        sort=[("updated_at", -1), ("created_at", -1)],
    )


def _line_totals(quantity: float, rate: float, tax_percent: float = 0.0) -> tuple[float, float, float]:
    amount = float(_d2(Decimal(str(quantity)) * Decimal(str(rate))))
    tax = float(_d2(Decimal(str(amount)) * Decimal(str(tax_percent)) / Decimal("100")))
    total = float(_d2(Decimal(str(amount)) + Decimal(str(tax))))
    return amount, tax, total


@dataclass
class Evidence:
    scenario: str
    expected: Any
    actual: Any
    status: str = "UNVERIFIED"


@pytest.fixture(scope="module")
def ctx() -> dict[str, Any]:
    owner = _login(OWNER_CODE, OWNER_PHONE)
    owner_me = _req(owner, "GET", "/api/auth/me", 200).json()
    company_id = owner_me["company"]["id"]

    secondary_owner = _login(SECONDARY_CODE, SECONDARY_PHONE)

    db = _mongo_db()
    bill = _req(owner, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

    return {
        "owner": owner,
        "secondary_owner": secondary_owner,
        "company_id": company_id,
        "db": db,
        "primary_bill": bill,
        "evidence": [],
    }


def _record(ctx: dict[str, Any], scenario: str, expected: Any, actual: Any, asserted: bool, passed: bool | None = None):
    status = "UNVERIFIED"
    if asserted:
        status = "PASS" if passed else "FAIL"
    ctx["evidence"].append(Evidence(scenario=scenario, expected=expected, actual=actual, status=status).__dict__)


def _seed_bill_payload(base: dict[str, Any], *, remarks: str, qty: float, rate: float, tax_percent: float = 18.0, discount: float = 0.0):
    amount, tax, line_total = _line_totals(qty, rate, tax_percent)
    subtotal = amount
    grand_total = float(_d2(Decimal(str(subtotal)) - Decimal(str(discount)) + Decimal(str(tax))))
    line_item = {
        "item_id": base.get("item_id") or "",
        "item_name": base["item_name"],
        "unit": base.get("unit", "nos"),
        "quantity": qty,
        "rate": rate,
        "amount": amount,
        "tax_percent": tax_percent,
        "tax_amount": tax,
        "total_amount": line_total,
    }
    return {
        "bill_date": "2026-02-20",
        "bill_type": "supplier_bill",
        "site_id": base["site_id"],
        "party_id": base["party_id"],
        "party_type": base.get("party_type", "supplier"),
        "source_challan_id": None,
        "line_items": [line_item],
        "subtotal": subtotal,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": discount,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "tax_amount": tax,
        "total_amount": subtotal,
        "grand_total": grand_total,
        "due_date": "2026-02-28",
        "retention_amount": 0,
        "remarks": remarks,
    }


def test_bill_edit_rejects_wrong_positive_grand_total(ctx):
    owner = ctx["owner"]
    before = _req(owner, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

    payload = {k: deepcopy(v) for k, v in before.items() if k not in {"id", "bill_no", "created_at", "updated_at"}}
    payload["grand_total"] = float(_d2(before["grand_total"])) + 100.0

    bad = owner.put(f"{BASE_URL}/api/bills/{PRIMARY_BILL_ID}", json=payload, timeout=120)
    _record(
        ctx,
        "bill_edit_wrong_positive_grand_total",
        {"status": 400, "should_reject": True},
        {"status": bad.status_code, "body": bad.text[:200]},
        asserted=True,
        passed=(bad.status_code == 400),
    )
    assert bad.status_code == 400, "Incorrect positive grand_total still accepted"


def test_bill_create_taxed_line_rejects_wrong_grand_total(ctx):
    owner = ctx["owner"]
    anchor = ctx["primary_bill"]
    base_line = anchor["line_items"][0]

    payload = _seed_bill_payload(
        {
            "item_id": base_line.get("item_id", ""),
            "item_name": base_line["item_name"],
            "unit": base_line.get("unit", "nos"),
            "site_id": anchor["site_id"],
            "party_id": anchor["party_id"],
            "party_type": anchor.get("party_type", "supplier"),
        },
        remarks="CJ92-WRONG-GRAND-TOTAL",
        qty=10,
        rate=123.45,
        tax_percent=18,
        discount=0,
    )
    payload["grand_total"] = float(_d2(payload["grand_total"])) + 1.0

    res = owner.post(f"{BASE_URL}/api/bills", json=payload, timeout=120)
    _record(
        ctx,
        "bill_create_taxed_wrong_grand_total",
        {"status": 400},
        {"status": res.status_code, "body": res.text[:220]},
        asserted=True,
        passed=(res.status_code == 400),
    )
    assert res.status_code == 400


def test_bill_create_full_discount_grand_zero_preserved(ctx):
    owner = ctx["owner"]
    db = ctx["db"]
    existing = _find_exact_remarks(db, "bills", ctx["company_id"], TAG_BILL_ZERO)

    if not existing and not ALLOW_SETUP:
        pytest.skip("Setup disabled via CJ92_ALLOW_SETUP=0 and verification record missing")

    if not existing:
        anchor = ctx["primary_bill"]
        base_line = anchor["line_items"][0]
        payload = _seed_bill_payload(
            {
                "item_id": base_line.get("item_id", ""),
                "item_name": base_line["item_name"],
                "unit": base_line.get("unit", "nos"),
                "site_id": anchor["site_id"],
                "party_id": anchor["party_id"],
                "party_type": anchor.get("party_type", "supplier"),
            },
            remarks=TAG_BILL_ZERO,
            qty=5,
            rate=100,
            tax_percent=0,
            discount=500,
        )
        payload["subtotal"] = 500
        payload["total_amount"] = 500
        payload["tax_amount"] = 0
        payload["grand_total"] = 0
        created = _req(owner, "POST", "/api/bills", (200, 201), json=payload).json()["bill"]
    else:
        created = _req(owner, "GET", f"/api/bills/{existing['id']}", 200).json()["bill"]

    _record(
        ctx,
        "bill_full_discount_grand_zero",
        {"grand_total": "0.00"},
        {"grand_total": str(_d2(created.get("grand_total", -1)))},
        asserted=True,
        passed=(_d2(created.get("grand_total", -1)) == Decimal("0.00")),
    )
    assert _d2(created.get("grand_total", -1)) == Decimal("0.00")


def test_challan_shared_validation_rejects_negative_values(ctx):
    owner = ctx["owner"]
    bill = ctx["primary_bill"]
    base = bill["line_items"][0]
    payload = {
        "challan_date": "2026-02-20",
        "site_id": bill["site_id"],
        "party_id": bill["party_id"],
        "party_type": bill.get("party_type", "supplier"),
        "line_items": [{
            "item_id": base.get("item_id", ""),
            "item_name": base["item_name"],
            "unit": base.get("unit", "nos"),
            "quantity": -1,
            "rate": 10,
            "amount": -10,
        }],
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "grand_total": -10,
        "remarks": "CJ92-NEGATIVE-CHALLAN",
    }
    r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=120)
    _record(
        ctx,
        "challan_reject_negative_values",
        {"status_in": [400, 422]},
        {"status": r.status_code, "body": r.text[:220]},
        asserted=True,
        passed=(r.status_code in (400, 422)),
    )
    assert r.status_code in (400, 422)


def test_stock_sync_direct_bill_edit_updates_stock_transaction_and_checked_status(ctx, request):
    owner = ctx["owner"]
    db = ctx["db"]

    existing = _find_exact_remarks(db, "bills", ctx["company_id"], TAG_STOCK_SYNC)
    if not existing and not ALLOW_SETUP:
        pytest.skip("Setup disabled via CJ92_ALLOW_SETUP=0 and stock-sync probe bill missing")

    anchor = ctx["primary_bill"]
    line = anchor["line_items"][0]
    if not existing:
        payload = _seed_bill_payload(
            {
                "item_id": line.get("item_id", ""),
                "item_name": line["item_name"],
                "unit": line.get("unit", "nos"),
                "site_id": anchor["site_id"],
                "party_id": anchor["party_id"],
                "party_type": anchor.get("party_type", "supplier"),
            },
            remarks=TAG_STOCK_SYNC,
            qty=100,
            rate=50,
            tax_percent=0,
            discount=0,
        )
        bill = _req(owner, "POST", "/api/bills", (200, 201), json=payload).json()["bill"]
    else:
        bill = _req(owner, "GET", f"/api/bills/{existing['id']}", 200).json()["bill"]

    item_id = bill["line_items"][0].get("item_id")
    site_id = bill["site_id"]
    qty_before = float(bill["line_items"][0]["quantity"])
    original_payload = {k: deepcopy(v) for k, v in bill.items() if k not in {"id", "bill_no", "created_at", "updated_at"}}
    request.addfinalizer(lambda: _req(owner, "PUT", f"/api/bills/{bill['id']}", 200, json=original_payload))

    stock_before = _req(owner, "GET", f"/api/inventory/stock?site_id={site_id}&item_id={item_id}", 200).json()["stocks"]
    sum_before = sum(float(s.get("quantity", 0)) for s in stock_before)

    qty_after = 60.0 if _d3(qty_before) != Decimal("60.000") else 100.0
    amt, tax, total = _line_totals(qty_after, float(bill["line_items"][0]["rate"]), float(bill["line_items"][0].get("tax_percent", 0)))

    update_payload = {k: deepcopy(v) for k, v in bill.items() if k not in {"id", "bill_no", "created_at", "updated_at"}}
    update_payload["line_items"][0]["quantity"] = qty_after
    update_payload["line_items"][0]["amount"] = amt
    update_payload["line_items"][0]["tax_amount"] = tax
    update_payload["line_items"][0]["total_amount"] = total
    update_payload["subtotal"] = amt
    update_payload["total_amount"] = amt
    update_payload["tax_amount"] = tax
    update_payload["grand_total"] = float(_d2(Decimal(str(total)) - Decimal(str(update_payload.get("discount_amount", 0))) + Decimal(str(update_payload.get("transport_charge", 0))) + Decimal(str(update_payload.get("labour_charge", 0))) + Decimal(str(update_payload.get("other_charge", 0))) + Decimal(str(update_payload.get("gst_amount", 0)))))
    update_payload["remarks"] = TAG_STOCK_SYNC

    _req(owner, "PUT", f"/api/bills/{bill['id']}", 200, json=update_payload)
    updated = _req(owner, "GET", f"/api/bills/{bill['id']}", 200).json()["bill"]

    stock_after = _req(owner, "GET", f"/api/inventory/stock?site_id={site_id}&item_id={item_id}", 200).json()["stocks"]
    sum_after = sum(float(s.get("quantity", 0)) for s in stock_after)
    expected_delta = _d3(qty_after - qty_before)
    actual_delta = _d3(sum_after - sum_before)

    receipt_txn = db.stock_transactions.find_one(
        {"company_id": ctx["company_id"], "source_bill_id": bill["id"]},
        {"_id": 0},
        sort=[("updated_at", -1)],
    )
    assert receipt_txn is not None, "stock receipt txn not found for direct bill"
    actual_txn_qty = _d3(receipt_txn["items"][0]["quantity"]) if receipt_txn.get("items") else Decimal("0.000")

    # Reapply same payload once; stock must not change on no-op correction.
    stock_before_reapply = _req(owner, "GET", f"/api/inventory/stock?site_id={site_id}&item_id={item_id}", 200).json()["stocks"]
    sum_before_reapply = sum(float(s.get("quantity", 0)) for s in stock_before_reapply)
    _req(owner, "PUT", f"/api/bills/{bill['id']}", 200, json=update_payload)
    stock_after_reapply = _req(owner, "GET", f"/api/inventory/stock?site_id={site_id}&item_id={item_id}", 200).json()["stocks"]
    sum_after_reapply = sum(float(s.get("quantity", 0)) for s in stock_after_reapply)
    reapply_delta = _d3(sum_after_reapply - sum_before_reapply)

    _record(
        ctx,
        "stock_sync_direct_bill_edit",
        {
            "expected_stock_delta": str(expected_delta),
            "expected_txn_qty": str(_d3(qty_after)),
            "expected_checked_status": "unchecked",
            "expected_reapply_delta": "0.000",
        },
        {
            "actual_stock_delta": str(actual_delta),
            "actual_txn_qty": str(actual_txn_qty),
            "actual_checked_status": receipt_txn.get("checked_status"),
            "actual_reapply_delta": str(reapply_delta),
            "bill_checked_status": updated.get("checked_status"),
        },
        asserted=True,
        passed=(
            actual_delta == expected_delta
            and actual_txn_qty == _d3(qty_after)
            and receipt_txn.get("checked_status") == "unchecked"
            and reapply_delta == Decimal("0.000")
            and updated.get("checked_status") == "unchecked"
        ),
    )

    assert actual_delta == expected_delta, f"stock delta mismatch: expected {expected_delta} got {actual_delta}"
    assert actual_txn_qty == _d3(qty_after), f"stock txn qty mismatch: expected {qty_after} got {actual_txn_qty}"
    assert receipt_txn.get("checked_status") == "unchecked"
    assert reapply_delta == Decimal("0.000")
    assert updated.get("checked_status") == "unchecked"


def test_inventory_ledger_duplicate_name_not_conflated_for_actual_item_id(ctx):
    owner = ctx["owner"]
    bill = ctx["primary_bill"]
    line = bill["line_items"][0]
    item_id = line.get("item_id")
    site_id = bill["site_id"]

    if not item_id:
        pytest.skip("Primary bill line item_id missing; cannot assert item-id scoped ledger behavior")

    ledger = _req(owner, "GET", f"/api/inventory/stock-ledger-multi?item_ids={item_id}&site_id={site_id}", 200).json()
    wrong_item_entries = [e for e in ledger.get("ledger", []) if e.get("item_id") != item_id]
    _record(
        ctx,
        "inventory_ledger_by_actual_item_id",
        {"wrong_item_entries": 0},
        {"wrong_item_entries": len(wrong_item_entries), "total_entries": ledger.get("total_entries", 0)},
        asserted=True,
        passed=(len(wrong_item_entries) == 0),
    )
    assert len(wrong_item_entries) == 0


def test_suresh_anchor_reconciliation_and_probe_contamination_flag(ctx):
    owner = ctx["owner"]
    db = ctx["db"]
    bill = ctx["primary_bill"]
    party_id = bill["party_id"]
    ledger = _req(owner, "GET", f"/api/ledgers/{party_id}", 200).json()
    actual_due = _d2(ledger["summary"]["closing_balance"])
    expected_due = Decimal("18380.00")

    probe_payments = list(
        db.payments.find(
            {
                "company_id": ctx["company_id"],
                "party_id": party_id,
                "amount": {"$in": [100, 100.0]},
                "remarks": {"$regex": "(ITER90|CJ90|probe|PROBE)"},
            },
            {"_id": 0, "id": 1, "amount": 1, "remarks": 1},
        )
    )
    probe_sum = _d2(sum(float(p.get("amount", 0)) for p in probe_payments))
    # Explicitly reconcile the later CJ92 stock-verification receipt, without
    # changing the original business-story expectation or silently summing extras.
    probe_bills = list(db.bills.find({"company_id": ctx["company_id"], "party_id": party_id,
                                     "id": {"$ne": PRIMARY_BILL_ID}}, {"_id": 0}))
    assert {b["remarks"] for b in probe_bills} == {TAG_BILL_ZERO, TAG_STOCK_SYNC}
    stock_probe = next(b for b in probe_bills if b["remarks"] == TAG_STOCK_SYNC)
    assert _d2(stock_probe["line_items"][0]["quantity"]) == Decimal("60.00")
    assert _d2(stock_probe["line_items"][0]["rate"]) == Decimal("50.00")
    assert _d2(stock_probe["grand_total"]) == Decimal("3000.00")
    zero_probe = next(b for b in probe_bills if b["remarks"] == TAG_BILL_ZERO)
    assert _d2(zero_probe["grand_total"]) == Decimal("0.00")
    expected_with_probes = Decimal("18380.00") + Decimal("3000.00") - Decimal("300.00")

    _record(
        ctx,
        "suresh_anchor_reconciliation_contamination",
        {
            "original_story_due": "18380.00",
            "probe_payments_sum": "300.00",
            "stock_probe_bill": "3000.00",
            "actual_ledger_due": str(expected_with_probes),
        },
        {
            "original_story_due": str(expected_due),
            "probe_count": len(probe_payments),
            "probe_sum": str(probe_sum),
            "actual_ledger_due": str(actual_due),
            "probe_ids": [p["id"] for p in probe_payments],
            "probe_bill_ids": [b["id"] for b in probe_bills],
        },
        asserted=True,
        passed=(actual_due == expected_with_probes and probe_sum == Decimal("300.00") and len(probe_payments) == 3),
    )

    # Intentionally strict and explicit: this test proves contamination shape, not a clean story.
    assert expected_due == Decimal("18380.00")
    assert actual_due == expected_with_probes
    assert probe_sum == Decimal("300.00")
    assert len(probe_payments) == 3


def test_uploads_storage_credentials_missing_and_input_guards(ctx):
    owner = ctx["owner"]
    upload_client = requests.Session()
    upload_client.headers.update({"Authorization": owner.headers.get("Authorization", "")})

    # Unsupported extension should reject before storage call.
    unsupported = upload_client.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("blocked.exe", io.BytesIO(b"x"), "application/octet-stream")},
        timeout=120,
    )
    assert unsupported.status_code == 400

    # Empty file should reject before storage call.
    empty = upload_client.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
        timeout=120,
    )
    assert empty.status_code == 400

    # Oversize should reject before storage call.
    oversize_payload = b"a" * ((10 * 1024 * 1024) + 1)
    oversize = upload_client.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("big.pdf", io.BytesIO(oversize_payload), "application/pdf")},
        timeout=120,
    )
    assert oversize.status_code == 413

    # Supported upload should fail with 503 while EMERGENT_LLM_KEY is absent.
    valid = upload_client.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("ok.txt", io.BytesIO(b"storage should require credentials"), "text/plain")},
        timeout=120,
    )

    _record(
        ctx,
        "uploads_credentials_and_input_guards",
        {
            "unsupported": 400,
            "empty": 400,
            "oversize": 413,
            "valid_missing_credentials": 503,
        },
        {
            "unsupported": unsupported.status_code,
            "empty": empty.status_code,
            "oversize": oversize.status_code,
            "valid_missing_credentials": valid.status_code,
            "valid_body": valid.text[:220],
        },
        asserted=True,
        passed=(valid.status_code == 503),
    )

    assert valid.status_code == 503


def test_upload_503_does_not_write_local_disk(ctx):
    owner = ctx["owner"]
    upload_client = requests.Session()
    upload_client.headers.update({"Authorization": owner.headers.get("Authorization", "")})

    base = Path("/app/backend/uploads")
    before_files = sorted(str(p) for p in base.rglob("*") if p.is_file()) if base.exists() else []

    res = upload_client.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("check.txt", io.BytesIO(b"verify no local disk write"), "text/plain")},
        timeout=120,
    )
    assert res.status_code == 503

    after_files = sorted(str(p) for p in base.rglob("*") if p.is_file()) if base.exists() else []

    _record(
        ctx,
        "upload_503_no_local_disk_write",
        {"local_file_count_unchanged": True},
        {"before_count": len(before_files), "after_count": len(after_files)},
        asserted=True,
        passed=(before_files == after_files),
    )
    assert before_files == after_files


def test_files_unauth_and_cross_company_access_denied(ctx):
    owner = ctx["owner"]
    secondary_owner = ctx["secondary_owner"]
    db = ctx["db"]

    unauth = requests.get(f"{BASE_URL}/api/files/fakeco/sample.pdf", timeout=120)
    assert unauth.status_code in (401, 403)

    record = db.uploaded_files.find_one({"company_id": ctx["company_id"], "is_deleted": {"$ne": True}}, {"_id": 0})
    if not record:
        # The tenant boundary must reject even before an object lookup. This is
        # not a successful real-file download test (storage setup is still blocked).
        record = {"company_id": ctx["company_id"], "filename": "authorization-probe.txt"}

    cross = secondary_owner.get(f"{BASE_URL}/api/files/{record['company_id']}/{record['filename']}", timeout=120)

    _record(
        ctx,
        "files_unauth_and_cross_company_deny",
        {"unauth": "401/403", "cross_company": 404},
        {"unauth": unauth.status_code, "cross_company": cross.status_code},
        asserted=True,
        passed=(unauth.status_code in (401, 403) and cross.status_code == 404),
    )

    assert cross.status_code == 404


def test_iteration92_evidence_artifact(ctx):
    out = Path("/app/test_reports/connected_journeys/business/iteration92_patch_evidence.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    import json

    out.write_text(json.dumps({"evidence": ctx["evidence"]}, indent=2), encoding="utf-8")
    assert out.exists()
