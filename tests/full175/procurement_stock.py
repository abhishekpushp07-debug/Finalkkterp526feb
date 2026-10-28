"""Full175 procurement + stock lifecycle verification via native APIs (no DB direct writes)."""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")
REPORT_PATH = Path("/app/test_reports/full175/procurement_stock.json")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:2000]}


def _load_json(path: Path, default: dict) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _new_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _hash_payload(payload: dict | None) -> str:
    return hashlib.sha256(json.dumps(payload or {}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _op_request(
    state: dict,
    session: requests.Session,
    company_code: str,
    op_name: str,
    method: str,
    path: str,
    *,
    payload: dict | None = None,
    params: dict | None = None,
    expected_codes: tuple[int, ...] = (200, 201),
) -> dict:
    ops = state.setdefault("operations", {})
    payload_hash = _hash_payload(payload)

    existing_keys = sorted([k for k in ops.keys() if k == op_name or k.startswith(f"{op_name}__r")])
    for k in existing_keys:
        row = ops[k]
        if row.get("status") in {"success", "expected_rejection"} and row.get("payload_hash") == payload_hash:
            return row

    revision = 1
    if existing_keys:
        revision = len(existing_keys) + 1
    op_key = op_name if revision == 1 else f"{op_name}__r{revision}"
    idem = hashlib.sha256(f"{company_code}:{op_key}".encode()).hexdigest()

    row = {
        "op_key": op_key,
        "base_op": op_name,
        "revision": revision,
        "method": method.upper(),
        "path": path,
        "request": payload or {},
        "params": params or {},
        "payload_hash": payload_hash,
        "idempotency_key": idem,
        "started_at": _now(),
        "status": "pending",
    }
    ops[op_key] = row
    _save_json(REPORT_PATH, state)

    headers = {"Idempotency-Key": idem} if method.upper() not in {"GET", "HEAD"} else {}
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=payload, params=params, headers=headers, timeout=180)
    body = _safe_json(resp)

    negative_case = expected_codes and all(c >= 400 for c in expected_codes)
    ok = resp.status_code in expected_codes and (resp.status_code < 300 or negative_case)
    row.update(
        {
            "finished_at": _now(),
            "status_code": resp.status_code,
            "response": body,
            "status": "expected_rejection" if ok and negative_case else "success" if ok else "failed",
        }
    )
    _save_json(REPORT_PATH, state)
    return row


def _api(session: requests.Session, method: str, path: str, expected=(200,), *, json_body=None, params=None):
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, timeout=180)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:800]}"
    return resp.json() if resp.text else {}


def _get_bill_position(session: requests.Session, bill_id: str, as_of: str | None = None) -> dict:
    params = {"as_of": as_of} if as_of else None
    return _api(session, "GET", f"/api/supplier-settlements/bills/{bill_id}/position", expected=(200,), params=params)


def _find_payment_by_remarks(session: requests.Session, site_id: str, party_id: str, remarks: str) -> dict | None:
    rows = _api(
        session,
        "GET",
        "/api/payments",
        expected=(200,),
        params={"site_id": site_id, "party_id": party_id, "limit": 200, "from_date": "2026-01-01", "to_date": "2026-12-31"},
    ).get("payments", [])
    for row in rows:
        if row.get("remarks") == remarks:
            return row
    return None


def _ensure_bill_checked(state: dict, session: requests.Session, company_code: str, bill_id: str) -> None:
    bill = _api(session, "GET", f"/api/bills/{bill_id}", expected=(200,)).get("bill", {})
    if bill.get("checked_status") == "checked":
        return

    check_cycles = state.setdefault("check_cycles", {})
    cycle = int(check_cycles.get(bill_id, 0)) + 1
    check_cycles[bill_id] = cycle
    _save_json(REPORT_PATH, state)

    open_op = _op_request(
        state,
        session,
        company_code,
        f"check_open_bill_{bill_id[:8]}_c{cycle}",
        "POST",
        f"/api/checking/bills/{bill_id}/open",
        payload={"page_session_id": f"full175-{uuid.uuid4().hex[:10]}"},
        expected_codes=(200,),
    )
    remaining = int(open_op.get("response", {}).get("remaining_seconds", 0) or 0)
    if remaining > 0:
        time.sleep(min(remaining + 1, 35))

    verify_payload = {
        "checked_status": "checked",
        "comment": "full175 procurement_stock verification",
        "checkbox_confirmed": True,
    }
    verify = _op_request(
        state,
        session,
        company_code,
        f"check_verify_bill_{bill_id[:8]}_c{cycle}",
        "POST",
        f"/api/checking/bills/{bill_id}/verify",
        payload=verify_payload,
        expected_codes=(200, 429),
    )
    if verify.get("status_code") == 429:
        time.sleep(2)
        _op_request(
            state,
            session,
            company_code,
            f"check_verify_bill_{bill_id[:8]}_c{cycle}",
            "POST",
            f"/api/checking/bills/{bill_id}/verify",
            payload=verify_payload,
            expected_codes=(200,),
        )


def _stock_qty_value(session: requests.Session, site_id: str, item_id: str) -> tuple[float, float]:
    rows = _api(session, "GET", "/api/inventory/stock", expected=(200,), params={"site_id": site_id, "item_id": item_id}).get("stocks", [])
    qty = round(sum(float(r.get("quantity", 0) or 0) for r in rows), 4)
    val = round(sum(float(r.get("value", 0) or 0) for r in rows), 2)
    return qty, val


def _append_unique_issue(state: dict, text: str) -> None:
    issues = state.setdefault("issues", [])
    if text not in issues:
        issues.append(text)


def _append_unique_blocker(state: dict, blocker: dict) -> None:
    blocks = state.setdefault("blockers", [])
    signature = (blocker.get("stage"), blocker.get("issue"), blocker.get("status_code"))
    seen = {(b.get("stage"), b.get("issue"), b.get("status_code")) for b in blocks}
    if signature not in seen:
        blocks.append(blocker)


@pytest.mark.full175
def test_full175_procurement_stock_lifecycle():
    state = _load_json(
        REPORT_PATH,
        {
            "meta": {"created_at": _now(), "story": "full175_procurement_stock"},
            "requests": [],
            "operations": {},
            "stages": {},
            "expected": {},
            "observed": {},
            "oracles": {},
            "source_ids": {},
            "blockers": [],
            "issues": [],
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})

    company_code = manifest.get("company", {}).get("company_code")
    owner_phone = manifest.get("company", {}).get("owner_phone")
    assert company_code and owner_phone, "Manifest missing full175 company credentials"

    anon = _new_session()
    login = anon.post(f"{BASE_URL}/api/auth/login", json={"company_code": company_code, "phone": owner_phone}, timeout=120)
    assert login.status_code == 200, f"login failed: {login.status_code} {login.text[:400]}"
    token = login.json()["token"]
    s = _new_session()
    s.headers.update({"Authorization": f"Bearer {token}"})

    masters = manifest.get("masters", {})
    source_bill_1 = manifest.get("sources", {}).get("bill", {})
    site_a = masters.get("F175A", {}).get("id")
    site_b = masters.get("F175B", {}).get("id")
    supplier_id = masters.get("supplier", {}).get("id")
    item_1 = masters.get("item", {}).get("id")
    original_bank = masters.get("bank", {}).get("id")
    bill_1 = source_bill_1.get("id")
    assert all([site_a, site_b, supplier_id, item_1, original_bank, bill_1]), "Manifest missing required source IDs"

    sites = _api(s, "GET", "/api/sites", expected=(200,), params={"page": 1, "limit": 500}).get("sites", [])
    office = next((x for x in sites if x.get("is_office") is True), None)
    assert office, "No actual is_office site found via native API"
    state["source_ids"]["office_site"] = office.get("id")
    if masters.get("F175O", {}).get("id") == office.get("id"):
        _append_unique_issue(state, "F175O unexpectedly marked as actual office; expected dedicated OFFICE site")

    # Treasury bank + central opening balance
    bank_rows = _api(s, "GET", "/api/bank-accounts", expected=(200,), params={"page": 1, "limit": 500}).get("accounts", [])
    treasury = next((b for b in bank_rows if b.get("bank_name") == "Full175 Treasury Bank" and b.get("account_name") == "Full175 Treasury"), None)
    if not treasury:
        created = _op_request(
            state,
            s,
            company_code,
            "create_treasury_bank",
            "POST",
            "/api/bank-accounts",
            payload={
                "bank_name": "Full175 Treasury Bank",
                "account_name": "Full175 Treasury",
                "account_no": "175500001",
                "ifsc_code": "SBIN0001755",
                "opening_balance": 0,
                "opening_balance_date": "2026-01-01",
            },
            expected_codes=(200, 201),
        )
        assert created.get("status") == "success", f"Treasury bank create failed: {created}"
        treasury = created["response"]["account"]

    masters["treasury_bank"] = treasury
    manifest["masters"] = masters
    _save_json(MANIFEST_PATH, manifest)

    openings = _api(s, "GET", "/api/opening-balances", expected=(200,), params={"page": 1}).get("entries", [])
    treasury_open = next(
        (
            e
            for e in openings
            if e.get("kind") == "bank"
            and e.get("entity_id") == treasury.get("id")
            and e.get("effective_date") == "2026-01-01"
            and float(e.get("amount", 0)) == 50000.0
        ),
        None,
    )
    if not treasury_open:
        draft = _op_request(
            state,
            s,
            company_code,
            "create_treasury_opening",
            "POST",
            "/api/opening-balances",
            payload={
                "kind": "bank",
                "entity_id": treasury["id"],
                "effective_date": "2026-01-01",
                "amount": 50000,
                "direction": "credit",
                "component": "other",
                "reference": "FULL175-TREASURY-OPENING",
                "notes": "full175 treasury opening",
            },
            expected_codes=(200, 201),
        )
        assert draft.get("status") == "success", f"Opening draft failed: {draft}"
        treasury_open = draft["response"]["entry"]

    if treasury_open.get("status") != "posted":
        post = _op_request(
            state,
            s,
            company_code,
            "post_treasury_opening",
            "POST",
            f"/api/opening-balances/{treasury_open['id']}/post",
            payload={"confirmed": True},
            expected_codes=(200,),
        )
        assert post.get("status") == "success", f"Opening post failed: {post}"

    # Existing bill chain: expected facts before new actions
    pos_feb_before = _get_bill_position(s, bill_1, "2026-02-28")["position"]
    assert round(float(pos_feb_before["allocated_amount"]), 2) == 880.0
    assert round(float(pos_feb_before["retention_held"]), 2) == 100.0
    assert round(float(pos_feb_before["payable_now"]), 2) == 40.0

    pay_close_remark = "FULL175-B1-PAY40-CLOSE"
    if not _find_payment_by_remarks(s, site_a, supplier_id, pay_close_remark):
        pay_close = _op_request(
            state,
            s,
            company_code,
            "bill1_pay_close_40",
            "POST",
            "/api/payments",
            payload={
                "payment_date": "2026-03-01",
                "payment_type": "supplier",
                "site_id": site_a,
                "party_id": supplier_id,
                "party_type": "supplier",
                "bank_account_id": original_bank,
                "is_cash": False,
                "amount": 40,
                "allocations": [{"bill_id": bill_1, "amount": 40, "allocation_date": "2026-03-01"}],
                "bill_references": [bill_1],
                "remarks": pay_close_remark,
            },
            expected_codes=(200, 201),
        )
        assert pay_close.get("status") == "success"

    _ensure_bill_checked(state, s, company_code, bill_1)

    rel_40 = _op_request(
        state,
        s,
        company_code,
        "bill1_release_40",
        "POST",
        f"/api/supplier-settlements/bills/{bill_1}/retention",
        payload={"effective_date": "2026-03-02", "amount": 40, "reason": "release part retention for payment"},
        expected_codes=(200, 201),
    )
    assert rel_40.get("status") == "success"

    pay_rel_remark = "FULL175-B1-PAY40-RELEASED"
    if not _find_payment_by_remarks(s, site_a, supplier_id, pay_rel_remark):
        pay_rel = _op_request(
            state,
            s,
            company_code,
            "bill1_pay_released_40",
            "POST",
            "/api/payments",
            payload={
                "payment_date": "2026-03-03",
                "payment_type": "supplier",
                "site_id": site_a,
                "party_id": supplier_id,
                "party_type": "supplier",
                "bank_account_id": original_bank,
                "is_cash": False,
                "amount": 40,
                "allocations": [{"bill_id": bill_1, "amount": 40, "allocation_date": "2026-03-03"}],
                "bill_references": [bill_1],
                "remarks": pay_rel_remark,
            },
            expected_codes=(200, 201),
        )
        assert pay_rel.get("status") == "success"

    pos_jan_bill1 = _get_bill_position(s, bill_1, "2026-01-31")["position"]
    pos_mar_bill1 = _get_bill_position(s, bill_1, "2026-03-31")["position"]
    assert round(float(pos_jan_bill1["invoice_amount"]), 2) == 0.0
    assert round(float(pos_mar_bill1["allocated_amount"]), 2) == 960.0
    assert round(float(pos_mar_bill1["retention_held"]), 2) == 60.0
    assert round(float(pos_mar_bill1["payable_now"]), 2) == 0.0

    original_bank_book = _api(
        s,
        "GET",
        "/api/source-reports/bank-book",
        expected=(200,),
        params={"bank_account_id": original_bank, "from_date": "2026-01-01", "to_date": "2026-03-31"},
    )
    ob_row = original_bank_book.get("banks", [{}])[0]
    assert round(float(ob_row.get("closing_balance", 0)), 2) == 40.0

    # Guard test: duplicate item name+unit should reject.
    dup_item = _op_request(
        state,
        s,
        company_code,
        "guard_duplicate_item_name_unit",
        "POST",
        "/api/items",
        payload={"name": "Full175 Cement", "code": f"F175DUP{uuid.uuid4().hex[:4].upper()}", "unit": "bag"},
        expected_codes=(200, 400, 409),
    )
    if dup_item.get("status_code") == 200:
        _append_unique_issue(state, "Duplicate item name+unit was accepted; expected uniqueness guard rejection")

    # Procurement journey 2 (PO unavailable → explicit blocker)
    po_probe = s.get(f"{BASE_URL}/api/purchase-orders", timeout=120)
    if po_probe.status_code in (404, 405):
        _append_unique_blocker(
            state,
            {
                "stage": "purchase_order",
                "issue": "Native purchase-order API route is unavailable (/api/purchase-orders)",
                "status_code": po_probe.status_code,
            },
        )

    units = _api(s, "GET", "/api/masters/units", expected=(200,), params={"search": "u175kg"}).get("units", [])
    u175 = next((u for u in units if u.get("symbol") == "u175kg"), None)
    if not u175:
        uop = _op_request(
            state,
            s,
            company_code,
            "create_unit_u175kg",
            "POST",
            "/api/masters/units",
            payload={"name": "Unit 175 KG", "symbol": "u175kg", "unit_type": "weight", "conversion_factor": 1.0},
            expected_codes=(200, 201),
        )
        assert uop.get("status") == "success"
        u175 = uop["response"]["unit"]

    items = _api(s, "GET", "/api/items", expected=(200,), params={"limit": 500}).get("data", [])
    item_2_row = next((i for i in items if i.get("code") == "F175AGG"), None)
    if not item_2_row:
        iop = _op_request(
            state,
            s,
            company_code,
            "create_item_2",
            "POST",
            "/api/items",
            payload={"name": "Full175 Aggregate", "code": "F175AGG", "unit": "u175kg"},
            expected_codes=(200, 201),
        )
        assert iop.get("status") == "success"
        item_2_row = iop["response"]["item"]
    item_2 = item_2_row["id"]

    challan_2 = _op_request(
        state,
        s,
        company_code,
        "journey2_challan",
        "POST",
        "/api/challans",
        payload={
            "challan_date": "2026-03-10",
            "site_id": site_a,
            "party_id": supplier_id,
            "party_type": "supplier",
            "line_items": [
                {
                    "item_id": item_2,
                    "item_name": "Full175 Aggregate",
                    "unit": "u175kg",
                    "quantity": 50,
                    "rate": 20,
                    "amount": 1000,
                }
            ],
            "grand_total": 1000,
            "gst_percent": 0,
            "gst_amount": 0,
            "remarks": "FULL175-CH2-RECEIPT",
        },
        expected_codes=(200, 201),
    )
    assert challan_2.get("status") == "success"
    challan_2_id = challan_2["response"]["challan"]["id"]

    _op_request(state, s, company_code, "journey2_challan_approve", "POST", f"/api/challans/{challan_2_id}/approve", payload={}, expected_codes=(200,))

    qty_before_convert, _ = _stock_qty_value(s, site_a, item_2)
    conv = _op_request(
        state,
        s,
        company_code,
        "journey2_convert_bill",
        "POST",
        f"/api/challans/{challan_2_id}/convert-to-bill",
        payload={"bill_date": "2026-03-20", "due_date": "2026-04-10"},
        expected_codes=(200, 201),
    )
    assert conv.get("status") == "success"
    bill_2 = conv["response"]["bill"]["id"]

    bill2_detail = _api(s, "GET", f"/api/bills/{bill_2}", expected=(200,)).get("bill", {})
    upd = _op_request(
        state,
        s,
        company_code,
        "journey2_update_bill_retention_withholding",
        "PUT",
        f"/api/bills/{bill_2}",
        payload={
            "bill_date": bill2_detail["bill_date"],
            "bill_type": bill2_detail["bill_type"],
            "site_id": bill2_detail["site_id"],
            "party_id": bill2_detail["party_id"],
            "party_type": bill2_detail["party_type"],
            "source_challan_id": bill2_detail.get("source_challan_id"),
            "line_items": bill2_detail["line_items"],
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
            "due_date": "2026-04-10",
            "retention_amount": 100,
            "withholding_amount": 20,
            "remarks": "FULL175-BILL2-1000-W20-R100",
        },
        expected_codes=(200,),
    )
    assert upd.get("status") == "success"
    qty_after_convert, _ = _stock_qty_value(s, site_a, item_2)
    assert round(qty_before_convert, 4) == round(qty_after_convert, 4) == 50.0

    for op_name, date_, amount_, remark_ in [
        ("journey2_pay_200", "2026-03-25", 200, "FULL175-B2-PAY-200"),
        ("journey2_pay_680", "2026-03-28", 680, "FULL175-B2-PAY-680"),
    ]:
        if not _find_payment_by_remarks(s, site_a, supplier_id, remark_):
            row = _op_request(
                state,
                s,
                company_code,
                op_name,
                "POST",
                "/api/payments",
                payload={
                    "payment_date": date_,
                    "payment_type": "supplier",
                    "site_id": site_a,
                    "party_id": supplier_id,
                    "party_type": "supplier",
                    "bank_account_id": treasury["id"],
                    "is_cash": False,
                    "amount": amount_,
                    "allocations": [{"bill_id": bill_2, "amount": amount_, "allocation_date": date_}],
                    "bill_references": [bill_2],
                    "remarks": remark_,
                },
                expected_codes=(200, 201),
            )
            assert row.get("status") == "success"

    _ensure_bill_checked(state, s, company_code, bill_2)
    rel2 = _op_request(
        state,
        s,
        company_code,
        "journey2_release_40",
        "POST",
        f"/api/supplier-settlements/bills/{bill_2}/retention",
        payload={"effective_date": "2026-04-05", "amount": 40, "reason": "release part retention for chain"},
        expected_codes=(200, 201),
    )
    assert rel2.get("status") == "success"

    if not _find_payment_by_remarks(s, site_a, supplier_id, "FULL175-B2-PAY-40"):
        p40 = _op_request(
            state,
            s,
            company_code,
            "journey2_pay_40",
            "POST",
            "/api/payments",
            payload={
                "payment_date": "2026-04-06",
                "payment_type": "supplier",
                "site_id": site_a,
                "party_id": supplier_id,
                "party_type": "supplier",
                "bank_account_id": treasury["id"],
                "is_cash": False,
                "amount": 40,
                "allocations": [{"bill_id": bill_2, "amount": 40, "allocation_date": "2026-04-06"}],
                "bill_references": [bill_2],
                "remarks": "FULL175-B2-PAY-40",
            },
            expected_codes=(200, 201),
        )
        assert p40.get("status") == "success"

    _ensure_bill_checked(state, s, company_code, bill_2)
    remit = _op_request(
        state,
        s,
        company_code,
        "journey2_withholding_remit_20",
        "POST",
        f"/api/supplier-settlements/bills/{bill_2}/withholding-remittances",
        payload={
            "effective_date": "2026-04-07",
            "amount": 20,
            "reason": "withholding remittance full175",
            "bank_account_id": treasury["id"],
            "reference": "FULL175-TAX-REM-20",
        },
        expected_codes=(200, 201),
    )
    assert remit.get("status") == "success"

    pos_b2_feb = _get_bill_position(s, bill_2, "2026-02-28")["position"]
    pos_b2_mar = _get_bill_position(s, bill_2, "2026-03-31")["position"]
    pos_b2_apr = _get_bill_position(s, bill_2, "2026-04-30")["position"]
    assert round(float(pos_b2_feb["invoice_amount"]), 2) == 0.0
    assert round(float(pos_b2_mar["allocated_amount"]), 2) == 880.0
    assert round(float(pos_b2_mar["payable_now"]), 2) == 0.0
    assert round(float(pos_b2_mar["retention_held"]), 2) == 100.0
    assert round(float(pos_b2_mar["withholding_due"]), 2) == 20.0
    assert round(float(pos_b2_apr["allocated_amount"]), 2) == 920.0
    assert round(float(pos_b2_apr["retention_held"]), 2) == 60.0
    assert round(float(pos_b2_apr["payable_now"]), 2) == 0.0
    assert round(float(pos_b2_apr["withholding_due"]), 2) == 0.0

    treasury_book = _api(
        s,
        "GET",
        "/api/source-reports/bank-book",
        expected=(200,),
        params={"bank_account_id": treasury["id"], "from_date": "2026-01-01", "to_date": "2026-04-30"},
    )
    tb_row = treasury_book.get("banks", [{}])[0]
    assert round(float(tb_row.get("closing_balance", 0)), 2) == 49060.0

    # Stock lifecycle from first receipt
    qty_a_start, val_a_start = _stock_qty_value(s, site_a, item_1)
    qty_b_start, val_b_start = _stock_qty_value(s, site_b, item_1)

    cons = _op_request(
        state,
        s,
        company_code,
        "stock_consume_30",
        "POST",
        "/api/inventory/consumption",
        payload={
            "consumption_date": "2026-03-12",
            "site_id": site_a,
            "items": [{"item_id": item_1, "item_name": "Full175 Cement", "unit": "bag", "quantity": 30}],
            "work_description": "full175 usage",
            "remarks": "FULL175-CONSUME-30",
        },
        expected_codes=(200, 201),
    )
    assert cons.get("status") == "success"
    cons_id = cons["response"]["consumption"]["id"]

    ret = _op_request(
        state,
        s,
        company_code,
        "stock_return_5",
        "POST",
        f"/api/inventory/consumptions/{cons_id}/return",
        payload={"return_date": "2026-03-13", "reason": "unused bags", "items": [{"line_index": 0, "quantity": 5}]},
        expected_codes=(200, 201),
    )
    assert ret.get("status") == "success"

    qty_a_after_use, val_a_after_use = _stock_qty_value(s, site_a, item_1)

    tr_create = _op_request(
        state,
        s,
        company_code,
        "stock_transfer_create_20",
        "POST",
        "/api/site-transfers",
        payload={
            "transfer_date": "2026-03-15",
            "source_site_id": site_a,
            "destination_site_id": site_b,
            "line_items": [{"item_id": item_1, "item_name": "Full175 Cement", "unit": "bag", "quantity": 20}],
            "remarks": "FULL175-TRF-20",
        },
        expected_codes=(200, 201),
    )
    assert tr_create.get("status") == "success"
    transfer_id = tr_create["response"]["transfer"]["id"]

    _op_request(state, s, company_code, "stock_transfer_approve", "POST", f"/api/site-transfers/{transfer_id}/approve", payload={}, expected_codes=(200,))
    _op_request(state, s, company_code, "stock_transfer_dispatch", "POST", f"/api/site-transfers/{transfer_id}/dispatch", payload={}, expected_codes=(200,))

    qty_a_dispatched, val_a_dispatched = _stock_qty_value(s, site_a, item_1)
    qty_b_dispatched, val_b_dispatched = _stock_qty_value(s, site_b, item_1)

    recv = _op_request(
        state,
        s,
        company_code,
        "stock_transfer_receive_15",
        "POST",
        f"/api/site-transfers/{transfer_id}/receive",
        payload={"receipt_date": "2026-03-16", "items": [{"line_index": 0, "quantity": 15, "disputed_quantity": 0}]},
        expected_codes=(200, 201),
    )
    assert recv.get("status") == "success"

    qty_a_partial, _ = _stock_qty_value(s, site_a, item_1)
    qty_b_partial, _ = _stock_qty_value(s, site_b, item_1)

    ret_tr = _op_request(
        state,
        s,
        company_code,
        "stock_transfer_return_5",
        "POST",
        f"/api/site-transfers/{transfer_id}/return",
        payload={"receipt_date": "2026-03-17", "reason": "remaining cargo returned", "items": [{"line_index": 0, "quantity": 5, "disputed_quantity": 0}]},
        expected_codes=(200, 201),
    )
    assert ret_tr.get("status") == "success"

    _op_request(state, s, company_code, "stock_transfer_close", "POST", f"/api/site-transfers/{transfer_id}/close", payload={}, expected_codes=(200,))

    t_final = _api(s, "GET", f"/api/site-transfers/{transfer_id}", expected=(200,)).get("transfer", {})
    line0 = (t_final.get("line_items") or [{}])[0]
    assert round(float(line0.get("pending_quantity", 0)), 4) == 0.0
    assert round(float(line0.get("carrying_rate", 0)), 2) == 10.0

    qty_a_final, val_a_final = _stock_qty_value(s, site_a, item_1)
    qty_b_final, val_b_final = _stock_qty_value(s, site_b, item_1)
    company_qty_pre_transfer = round(qty_a_after_use + qty_b_start, 4)
    company_qty_final = round(qty_a_final + qty_b_final, 4)
    company_val_pre_transfer = round(val_a_after_use + val_b_start, 2)
    company_val_final = round(val_a_final + val_b_final, 2)
    assert company_qty_final == company_qty_pre_transfer
    assert company_val_final == company_val_pre_transfer
    assert round(qty_a_final, 4) == 60.0
    assert round(qty_b_final, 4) == 15.0

    state["meta"]["updated_at"] = _now()
    state["source_ids"].update(
        {
            "bill_1": bill_1,
            "bill_2": bill_2,
            "challan_2": challan_2_id,
            "transfer_1": transfer_id,
            "consumption_1": cons_id,
            "treasury_bank": treasury["id"],
        }
    )
    state["expected"] = {
        "bill1": {
            "as_of_2026_02_28": {"allocated": 880, "retention_held": 100, "payable_now": 40},
            "as_of_2026_03_31": {"allocated": 960, "retention_held": 60, "payable_now": 0},
            "original_bank_closing": 40,
        },
        "bill2": {
            "as_of_2026_03_31": {"allocated": 880, "retention_held": 100, "payable_now": 0, "withholding_due": 20},
            "as_of_2026_04_30": {"allocated": 920, "retention_held": 60, "payable_now": 0, "withholding_due": 0},
            "treasury_closing": 49060,
        },
        "stock": {
            "consumption": -30,
            "return": 5,
            "transfer_out": 20,
            "partial_receive": 15,
            "return_to_source": 5,
            "company_quantity_conserved": True,
            "company_value_conserved": True,
        },
    }
    state["observed"] = {
        "bill1_mar": pos_mar_bill1,
        "bill2_mar": pos_b2_mar,
        "bill2_apr": pos_b2_apr,
        "original_bank": ob_row,
        "treasury_bank": tb_row,
        "stock": {
            "qty_a_start": qty_a_start,
            "qty_a_after_use": qty_a_after_use,
            "qty_a_final": qty_a_final,
            "qty_b_start": qty_b_start,
            "qty_b_final": qty_b_final,
            "company_qty_pre_transfer": company_qty_pre_transfer,
            "company_qty_final": company_qty_final,
            "company_val_pre_transfer": company_val_pre_transfer,
            "company_val_final": company_val_final,
        },
    }
    state["issues"] = list(dict.fromkeys(state.get("issues", [])))
    unique_blockers = []
    seen_blockers = set()
    for b in state.get("blockers", []):
        sig = (b.get("stage"), b.get("issue"), b.get("status_code"))
        if sig not in seen_blockers:
            seen_blockers.add(sig)
            unique_blockers.append(b)
    state["blockers"] = unique_blockers

    state["stages"] = {
        "procurement_existing_bill": "completed",
        "procurement_second_journey": "completed_with_po_blocker" if state.get("blockers") else "completed",
        "stock_lifecycle": "completed",
    }
    state["oracles"] = {
        "double_receipt_prevented": qty_before_convert == qty_after_convert,
        "transfer_pending_zero": round(float(line0.get("pending_quantity", 0)), 4) == 0.0,
        "transfer_carrying_rate_preserved": round(float(line0.get("carrying_rate", 0)), 2) == 10.0,
    }
    latest_by_base: dict[str, dict] = {}
    for row in state.get("operations", {}).values():
        base = row.get("base_op") or row.get("op_key")
        rev = int(row.get("revision", 1) or 1)
        prior = latest_by_base.get(base)
        if not prior or int(prior.get("revision", 1) or 1) <= rev:
            latest_by_base[base] = row

    unresolved_failed = [
        r.get("op_key")
        for r in latest_by_base.values()
        if r.get("status") == "failed" and not str(r.get("base_op", "")).startswith("guard_duplicate_item_name_unit")
    ]
    state["final_state"] = {
        "completed_operation_count": len([v for v in latest_by_base.values() if v.get("status") in {"success", "expected_rejection"}]),
        "failed_operation_count": len(unresolved_failed),
        "incomplete_stages": sorted(set([b.get("stage") for b in state.get("blockers", []) if b.get("stage")])),
    }

    _save_json(REPORT_PATH, state)

    # Hard-fail if real operation failures occurred.
    failed_ops = [
        r.get("op_key")
        for r in latest_by_base.values()
        if r.get("status") == "failed" and not str(r.get("base_op", "")).startswith("guard_duplicate_item_name_unit")
    ]
    assert not failed_ops, f"Operation failures present: {failed_ops}"
