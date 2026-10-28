"""Full175 continuation: Loan + FD/BG + P2 + Govt receipts + other income with native APIs."""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values
from pypdf import PdfReader


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")
REPORT_PATH = Path("/app/test_reports/full175/finance_receipts.json")

AUTH_HELPER_PATH = "/app/backend/tests"
if AUTH_HELPER_PATH not in sys.path:
    sys.path.append(AUTH_HELPER_PATH)
from auth_session_helper import login_session


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _money(value: Any) -> float:
    return round(float(value or 0), 2)


def _load_json(path: Path, default: dict) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:4000]}


def _hash_blob(payload: dict | None, params: dict | None) -> str:
    return hashlib.sha256(json.dumps({"payload": payload or {}, "params": params or {}}, sort_keys=True).encode()).hexdigest()


def _op_request(
    state: dict,
    session: requests.Session,
    company_code: str,
    op_key: str,
    method: str,
    path: str,
    *,
    payload: dict | None = None,
    params: dict | None = None,
    expected_codes: tuple[int, ...] = (200, 201),
) -> dict:
    """Single stable operation key: same op+payload always reuses same Idempotency-Key."""
    ops = state.setdefault("operations", {})
    payload_hash = _hash_blob(payload, params)
    row = ops.get(op_key)

    if row and row.get("payload_hash") != payload_hash:
        raise AssertionError(f"Payload changed for op {op_key}; create a new op key explicitly")
    if row and row.get("status") in {"success", "expected_rejection"}:
        return row

    idem = row.get("idempotency_key") if row else hashlib.sha256(f"{company_code}:{op_key}".encode()).hexdigest()
    if not row:
        row = {
            "op_key": op_key,
            "method": method.upper(),
            "path": path,
            "request": payload or {},
            "params": params or {},
            "payload_hash": payload_hash,
            "idempotency_key": idem,
            "status": "pending",
            "first_started_at": _now(),
            "attempts": [],
        }
        ops[op_key] = row

    row["attempts"].append({"started_at": _now()})
    state.setdefault("checkpoints", []).append({
        "name": f"pre_mutation_{op_key}",
        "at": _now(),
        "idempotency_key": idem,
    })
    _save_json(REPORT_PATH, state)

    headers = {"Idempotency-Key": idem} if method.upper() not in {"GET", "HEAD"} else {}
    try:
        resp = session.request(method.upper(), f"{BASE_URL}{path}", json=payload, params=params, headers=headers, timeout=180)
        body = _safe_json(resp)
        negative_case = expected_codes and all(c >= 400 for c in expected_codes)
        ok = resp.status_code in expected_codes and (resp.status_code < 300 or negative_case)
        row.update(
            {
                "status_code": resp.status_code,
                "response": body,
                "last_finished_at": _now(),
                "status": "expected_rejection" if ok and negative_case else "success" if ok else "failed",
            }
        )
    except Exception as exc:
        row.update({"status": "failed", "error": str(exc), "last_finished_at": _now()})
    _save_json(REPORT_PATH, state)
    return row


def _api(session: requests.Session, method: str, path: str, expected=(200,), *, json_body=None, params=None):
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, timeout=180)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:1200]}"
    return resp


def _xlsx_text(content: bytes) -> str:
    parts: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        for name in zf.namelist():
            if name.endswith(".xml"):
                parts.append(zf.read(name).decode("utf-8", errors="ignore"))
    return "\n".join(parts)


def _pdf_text(content: bytes) -> str:
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(content)).pages)


def _list_parties(owner: requests.Session, party_type: str) -> list[dict]:
    out: list[dict] = []
    cursor = None
    for _ in range(30):
        params = {"party_type": party_type, "limit": 100}
        if cursor:
            params["cursor"] = cursor
        page = _api(owner, "GET", "/api/parties", expected=(200,), params=params).json()
        rows = page.get("data", [])
        out.extend(rows)
        cursor = (page.get("page") or {}).get("next_cursor")
        if not cursor:
            break
    return out


def _ensure_checked_bill(state: dict, owner: requests.Session, company_code: str, bill_id: str) -> None:
    bill = _api(owner, "GET", f"/api/bills/{bill_id}", expected=(200,)).json().get("bill", {})
    if bill.get("checked_status") == "checked":
        return
    op_open = _op_request(
        state,
        owner,
        company_code,
        f"check_open_{bill_id[:8]}",
        "POST",
        f"/api/checking/bills/{bill_id}/open",
        payload={"page_session_id": f"full175-fin-{bill_id[:8]}"},
        expected_codes=(200,),
    )
    wait_s = int(op_open.get("response", {}).get("remaining_seconds", 0) or 0)
    if wait_s > 0:
        time.sleep(min(wait_s + 1, 35))
    verify = _op_request(
        state,
        owner,
        company_code,
        f"check_verify_{bill_id[:8]}",
        "POST",
        f"/api/checking/bills/{bill_id}/verify",
        payload={"checked_status": "checked", "checkbox_confirmed": True, "comment": "full175 finance_receipts"},
        expected_codes=(200,),
    )
    assert verify.get("status") == "success", verify


@pytest.mark.full175
def test_full175_finance_receipts_native():
    state = _load_json(
        REPORT_PATH,
        {
            "meta": {"created_at": _now(), "story": "full175_finance_receipts"},
            "checkpoints": [],
            "operations": {},
            "ids": {},
            "expected": {},
            "observed": {},
            "export_proofs": {},
            "blockers": [],
            "issues": [],
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})

    company_code = manifest.get("company", {}).get("company_code")
    owner_phone = manifest.get("company", {}).get("owner_phone")
    assert company_code == "FU1750", "Must continue FU1750 campaign"
    assert owner_phone == "9017532522", "Must continue same owner"

    masters = manifest.get("masters", {})
    site_a = masters.get("F175A", {}).get("id")
    site_b = masters.get("F175B", {}).get("id")
    bank_id = masters.get("treasury_bank", {}).get("id") or masters.get("bank", {}).get("id")
    assert site_a and site_b and bank_id, "Missing required master IDs in manifest"

    owner = login_session(company_code, owner_phone)

    # real office site from native listing
    sites = _api(owner, "GET", "/api/sites", expected=(200,), params={"page": 1, "limit": 500}).json().get("sites", [])
    office = next((s for s in sites if s.get("is_office") is True), None)
    assert office, "Actual office site missing"
    office_id = office["id"]

    try:
        # ---------- LOAN ----------
        lenders = _list_parties(owner, "lender")
        lender = next((p for p in lenders if p.get("code") == "F175LNDR"), None)
        if not lender:
            lrow = _op_request(
                state,
                owner,
                company_code,
                "create_lender_f175",
                "POST",
                "/api/parties",
                payload={"party_type": "lender", "name": "Full175 Lender", "code": "F175LNDR", "opening_balance": 0},
                expected_codes=(200, 201, 400),
            )
            if lrow.get("status_code") in (200, 201):
                lender = lrow["response"]["party"]
            else:
                lenders = _list_parties(owner, "lender")
                lender = next((p for p in lenders if p.get("code") == "F175LNDR"), None)
        assert lender, "Unable to create/reuse lender"

        loan_create = _op_request(
            state,
            owner,
            company_code,
            "loan_create_f175_jan",
            "POST",
            "/api/loans-v2",
            payload={
                "lender_type": "PARTY",
                "lender_party_id": lender["id"],
                "loan_name": "FULL175 Loan Jan 2026",
                "start_date": "2026-01-01",
                "principal_amount": 1000,
                "principal_basis": "drawdowns",
                "interest_rate": 36.5,
                "interest_frequency": "MONTHLY",
                "repayment_type": "INTEREST_ONLY",
                "day_count_convention": "ACTUAL/365",
                "site_id": site_a,
                "bank_account_id": bank_id,
                "notes": "full175 finance receipts loan",
            },
            expected_codes=(200, 201),
        )
        assert loan_create.get("status") == "success", loan_create
        loan_id = loan_create["response"]["loan"]["id"]

        draw_1000 = _op_request(
            state,
            owner,
            company_code,
            "loan_draw_1000",
            "POST",
            f"/api/loans-v2/{loan_id}/disbursements",
            payload={"date": "2026-01-01", "amount": 1000, "bank_account_id": bank_id, "remarks": "full175 principal draw"},
            expected_codes=(200,),
        )
        assert draw_1000.get("status") == "success", draw_1000
        draw_id = draw_1000["response"]["disbursement"]["id"]

        pos_jan = _api(owner, "GET", f"/api/loans-v2/{loan_id}/position", expected=(200,), params={"as_of": "2026-01-31"}).json()["stats"]
        assert _money(pos_jan.get("principal_outstanding")) == 1000.0
        assert _money(pos_jan.get("interest_accrued_total")) == 31.0

        pay_interest_100 = _op_request(
            state,
            owner,
            company_code,
            "loan_pay_interest_100",
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            payload={"date": "2026-02-01", "amount_total": 100, "allocation_principal": 0, "allocation_interest": 100, "bank_account_id": bank_id, "remarks": "full175 interest cash100"},
            expected_codes=(200,),
        )
        assert pay_interest_100.get("status") == "success", pay_interest_100
        pay_interest_id = pay_interest_100["response"]["payment"]["id"]

        pos_after_interest = _api(owner, "GET", f"/api/loans-v2/{loan_id}/position", expected=(200,), params={"as_of": "2026-02-01"}).json()["stats"]
        assert _money(pos_after_interest.get("interest_paid_total")) == 100.0
        # As-of 2026-02-01 includes one more accrual day beyond January.
        assert _money(pos_after_interest.get("prepaid_interest")) == 68.0
        assert _money(pos_after_interest.get("interest_accrued_total")) == 32.0

        refund_20 = _op_request(
            state,
            owner,
            company_code,
            "loan_interest_refund_20",
            "POST",
            f"/api/loans-v2/{loan_id}/interest-refunds",
            payload={"date": "2026-02-02", "reason": "full175 refund", "amount": 20, "bank_account_id": bank_id},
            expected_codes=(200,),
        )
        assert refund_20.get("status") == "success", refund_20

        pay_principal_200 = _op_request(
            state,
            owner,
            company_code,
            "loan_pay_principal_200",
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            payload={"date": "2026-02-03", "amount_total": 200, "allocation_principal": 200, "allocation_interest": 0, "bank_account_id": bank_id, "remarks": "full175 principal repay 200"},
            expected_codes=(200,),
        )
        assert pay_principal_200.get("status") == "success", pay_principal_200

        draw_extra = _op_request(
            state,
            owner,
            company_code,
            "loan_draw_extra_50",
            "POST",
            f"/api/loans-v2/{loan_id}/disbursements",
            payload={"date": "2026-02-04", "amount": 50, "bank_account_id": bank_id, "remarks": "full175 extra draw for reversal"},
            expected_codes=(200,),
        )
        extra_draw_id = draw_extra["response"]["disbursement"]["id"]

        reverse_extra_draw = _op_request(
            state,
            owner,
            company_code,
            "loan_reverse_extra_draw_50",
            "POST",
            f"/api/source-actions/loans_v2/{loan_id}",
            payload={"action": "reverse_drawdown", "date": "2026-02-05", "reason": "full175 reverse extra draw", "target_id": extra_draw_id},
            expected_codes=(200,),
        )
        assert reverse_extra_draw.get("status") == "success", reverse_extra_draw

        reverse_same_draw_again = _op_request(
            state,
            owner,
            company_code,
            "loan_reverse_extra_draw_again_guard",
            "POST",
            f"/api/source-actions/loans_v2/{loan_id}",
            payload={"action": "reverse_drawdown", "date": "2026-02-05", "reason": "full175 reverse guard", "target_id": extra_draw_id},
            expected_codes=(409,),
        )
        assert reverse_same_draw_again.get("status") == "expected_rejection", reverse_same_draw_again

        # ---------- FD + BG ----------
        fd_create = _op_request(
            state,
            owner,
            company_code,
            "fd_create_100_funded",
            "POST",
            "/api/fd-bg/fd",
            payload={
                "site_id": site_a,
                "bank_account_id": bank_id,
                "fd_number": "F175-FD-100",
                "principal_amount": 100,
                "start_date": "2026-01-10",
                "maturity_date": "2026-12-31",
                "interest_rate": 0,
                "funding_basis": "funded",
            },
            expected_codes=(200, 409),
        )
        if fd_create.get("status_code") == 200:
            fd_id = fd_create["response"]["fd"]["id"]
        else:
            fds = _api(owner, "GET", "/api/fd-bg/fd", expected=(200,), params={"site_id": site_a}).json().get("fds", [])
            row = next((f for f in fds if f.get("fd_number") == "F175-FD-100"), None)
            assert row, "FD reuse lookup failed"
            fd_id = row["id"]

        bg_create = _op_request(
            state,
            owner,
            company_code,
            "bg_create_link_fd",
            "POST",
            "/api/fd-bg/bg",
            payload={
                "site_id": site_a,
                "bg_number": "F175-BG-60",
                "bank_account_id": bank_id,
                "beneficiary_name": "Full175 Beneficiary",
                "bg_amount": 60,
                "issue_date": "2026-01-11",
                "expiry_date": "2026-12-31",
                "linked_fd_id": fd_id,
                "lien_amount": 60,
            },
            expected_codes=(200, 409),
        )
        if bg_create.get("status_code") == 200:
            bg_id = bg_create["response"]["bg"]["id"]
        else:
            bgs = _api(owner, "GET", "/api/fd-bg/bg", expected=(200,), params={"site_id": site_a}).json().get("bgs", [])
            row = next((b for b in bgs if b.get("bg_number") == "F175-BG-60"), None)
            assert row, "BG reuse lookup failed"
            bg_id = row["id"]

        rel_40 = _op_request(
            state,
            owner,
            company_code,
            "fd_release_40_i2_l1",
            "POST",
            f"/api/source-actions/fd_master/{fd_id}",
            payload={"action": "release", "date": "2026-01-12", "reason": "full175 fd release", "amount": 40, "interest": 2, "principal_loss": 1},
            expected_codes=(200,),
        )
        assert rel_40.get("status") == "success", rel_40

        fd_detail_after_rel = _api(owner, "GET", f"/api/fd-bg/fd/{fd_id}", expected=(200,)).json()
        mov_id = (fd_detail_after_rel.get("cash_movements") or [{}])[0].get("id")
        assert mov_id, "FD movement id missing"

        reverse_rel = _op_request(
            state,
            owner,
            company_code,
            "fd_reverse_release_40",
            "POST",
            f"/api/source-actions/fd_master/{fd_id}",
            payload={"action": "reverse_release", "target_id": mov_id, "date": "2026-01-13", "reason": "full175 fd reverse"},
            expected_codes=(200,),
        )
        assert reverse_rel.get("status") == "success", reverse_rel

        reverse_again_guard = _op_request(
            state,
            owner,
            company_code,
            "fd_reverse_release_again_guard",
            "POST",
            f"/api/source-actions/fd_master/{fd_id}",
            payload={"action": "reverse_release", "target_id": mov_id, "date": "2026-01-13", "reason": "full175 fd reverse guard"},
            expected_codes=(409,),
        )
        assert reverse_again_guard.get("status") == "expected_rejection", reverse_again_guard

        rel_40_again = _op_request(
            state,
            owner,
            company_code,
            "fd_release_40_i2_l1_again",
            "POST",
            f"/api/source-actions/fd_master/{fd_id}",
            payload={"action": "release", "date": "2026-01-14", "reason": "full175 fd release final", "amount": 40, "interest": 2, "principal_loss": 1},
            expected_codes=(200,),
        )
        assert rel_40_again.get("status") == "success", rel_40_again

        lien_before = _api(owner, "GET", f"/api/fd-bg/bg/{bg_id}", expected=(200,)).json()["bg"]
        assert _money(lien_before.get("lien_amount")) == 60.0

        lien_change = _op_request(
            state,
            owner,
            company_code,
            "bg_change_lien_30",
            "POST",
            f"/api/source-actions/bg_master/{bg_id}",
            payload={"action": "change_lien", "date": "2026-01-15", "reason": "full175 free fd", "amount": 30},
            expected_codes=(200,),
        )
        assert lien_change.get("status") == "success", lien_change

        fd_detail = _api(owner, "GET", f"/api/fd-bg/fd/{fd_id}", expected=(200,)).json()["fd"]
        bg_detail = _api(owner, "GET", f"/api/fd-bg/bg/{bg_id}", expected=(200,)).json()["bg"]
        assert _money(fd_detail.get("principal_remaining")) == 60.0
        assert _money(fd_detail.get("interest_earned")) == 2.0
        assert _money(fd_detail.get("principal_loss")) == 1.0
        assert _money(bg_detail.get("lien_amount")) == 30.0

        # ---------- P2 ----------
        suppliers = _list_parties(owner, "supplier")
        p2_party = next((p for p in suppliers if p.get("code") == "F175P2SUP"), None)
        if not p2_party:
            prow = _op_request(
                state,
                owner,
                company_code,
                "create_p2_supplier",
                "POST",
                "/api/parties",
                payload={"party_type": "supplier", "name": "Full175 P2 Supplier", "code": "F175P2SUP", "assigned_site_id": site_a, "opening_balance": 0, "opening_balance_type": "cr"},
                expected_codes=(200, 201, 400),
            )
            if prow.get("status_code") in (200, 201):
                p2_party = prow["response"]["party"]
            else:
                suppliers = _list_parties(owner, "supplier")
                p2_party = next((p for p in suppliers if p.get("code") == "F175P2SUP"), None)
        assert p2_party, "P2 supplier unavailable"

        deal_row = _op_request(
            state,
            owner,
            company_code,
            "p2_create_deal_20000_15000",
            "POST",
            "/api/p2/deals",
            payload={"deal_date": "2026-04-01", "counterparty_party_id": p2_party["id"], "bill_amount": 20000, "commission_type": "FLAT", "commission_rate_or_amount": 15000, "notes": "FULL175-P2-DEAL-MAIN"},
            expected_codes=(200,),
        )
        assert deal_row.get("status") == "success", deal_row
        deal_id = deal_row["response"]["deal"]["id"]

        rec_2k = _op_request(
            state,
            owner,
            company_code,
            "p2_receipt_2000",
            "POST",
            "/api/p2/receipts",
            payload={"p2_deal_id": deal_id, "receipt_date": "2026-04-05", "amount_received": 2000, "mode": "bank", "bank_account_id": bank_id, "reference_no": "F175P2R2000", "remarks": "full175 partial"},
            expected_codes=(200,),
        )
        assert rec_2k.get("status") == "success", rec_2k

        rec_3k = _op_request(
            state,
            owner,
            company_code,
            "p2_receipt_3000",
            "POST",
            "/api/p2/receipts",
            payload={"p2_deal_id": deal_id, "receipt_date": "2026-04-10", "amount_received": 3000, "mode": "bank", "bank_account_id": bank_id, "reference_no": "F175P2R3000", "remarks": "full175 final"},
            expected_codes=(200,),
        )
        assert rec_3k.get("status") == "success", rec_3k

        deal_view = _api(owner, "GET", f"/api/p2/deals/{deal_id}", expected=(200,)).json()["deal"]
        receipts = _api(owner, "GET", f"/api/p2/deals/{deal_id}", expected=(200,)).json()["receipts"]
        assert _money(deal_view.get("bill_amount")) == 20000.0
        assert _money(deal_view.get("commission_amount")) == 15000.0
        assert _money(deal_view.get("net_receivable_amount")) == 5000.0
        assert _money(deal_view.get("received_total")) == 5000.0
        assert _money(deal_view.get("pending_amount")) == 0.0
        assert deal_view.get("office_site_id") == office_id
        assert sorted([_money(r.get("amount_received")) for r in receipts]) == [2000.0, 3000.0]

        # ---------- GOVT RECEIPT + LIFECYCLE ----------
        gr_create = _op_request(
            state,
            owner,
            company_code,
            "govt_receipt_create_1000",
            "POST",
            "/api/govt-receipts",
            payload={
                "receipt_date": "2026-04-12",
                "site_id": site_a,
                "ra_bill_no": "F175-GR-001",
                "expected_amount": 1000,
                "gross_amount": 1000,
                "tds_deduction": 0,
                "gst_deduction": 20,
                "retention_deduction": 100,
                "other_deduction": 10,
                "net_amount": 870,
                "tds_treatment": "expense",
                "gst_treatment": "recoverable",
                "other_treatment": "expense",
                "retention_basis": "deferred",
                "payment_mode": "neft",
                "cheque_no": "F175-GR-001-NEFT",
                "bank_account_id": bank_id,
                "remarks": "full175 govt receipt",
            },
            expected_codes=(200,),
        )
        assert gr_create.get("status") == "success", gr_create
        receipt_id = gr_create["response"]["receipt"]["id"]

        # verify before settlements
        _ensure_checked_bill(state, owner, company_code, manifest.get("sources", {}).get("bill", {}).get("id", "")) if manifest.get("sources", {}).get("bill", {}).get("id") else None
        # checking flow for govt receipt
        op_open_r = _op_request(
            state,
            owner,
            company_code,
            "check_open_govt_receipt",
            "POST",
            f"/api/checking/govt_receipts/{receipt_id}/open",
            payload={"page_session_id": "full175-fin-gr"},
            expected_codes=(200,),
        )
        rs = int(op_open_r.get("response", {}).get("remaining_seconds", 0) or 0)
        if rs > 0:
            time.sleep(min(rs + 1, 35))
        op_verify_r = _op_request(
            state,
            owner,
            company_code,
            "check_verify_govt_receipt",
            "POST",
            f"/api/checking/govt_receipts/{receipt_id}/verify",
            payload={"checked_status": "checked", "checkbox_confirmed": True, "comment": "full175 govt receipt verify"},
            expected_codes=(200,),
        )
        assert op_verify_r.get("status") == "success", op_verify_r

        rpos_before = _api(owner, "GET", f"/api/govt-receipts/{receipt_id}/position", expected=(200,), params={"as_of": "2026-04-12"}).json()
        assert _money(rpos_before["balances"].get("retention")) == 100.0
        assert _money(rpos_before["balances"].get("gst")) == 20.0
        assert _money(rpos_before.get("cash_received")) == 870.0

        ret_collect_40 = _op_request(
            state,
            owner,
            company_code,
            "govt_retention_collect_40",
            "POST",
            f"/api/govt-receipts/{receipt_id}/settlements",
            payload={"date": "2026-04-15", "reason": "full175 partial retention", "reference": "F175-RET40", "component": "retention", "kind": "collection", "amount": 40, "bank_account_id": bank_id},
            expected_codes=(200,),
        )
        event_40_id = ret_collect_40["response"]["event"]["id"]

        reverse_40 = _op_request(
            state,
            owner,
            company_code,
            "govt_reverse_retention_40",
            "POST",
            f"/api/govt-receipts/{receipt_id}/events/{event_40_id}/reverse",
            payload={"date": "2026-04-16", "reason": "full175 reverse partial", "reference": "F175-RET40-R"},
            expected_codes=(200,),
        )
        assert reverse_40.get("status") == "success", reverse_40

        ret_collect_100 = _op_request(
            state,
            owner,
            company_code,
            "govt_retention_collect_100",
            "POST",
            f"/api/govt-receipts/{receipt_id}/settlements",
            payload={"date": "2026-04-17", "reason": "full175 final retention", "reference": "F175-RET100", "component": "retention", "kind": "collection", "amount": 100, "bank_account_id": bank_id},
            expected_codes=(200,),
        )
        assert ret_collect_100.get("status") == "success", ret_collect_100

        rpos_after = _api(owner, "GET", f"/api/govt-receipts/{receipt_id}/position", expected=(200,), params={"as_of": "2026-04-17"}).json()
        assert _money(rpos_after["balances"].get("retention")) == 0.0
        assert _money(rpos_after["balances"].get("gst")) == 20.0
        assert _money(rpos_after.get("cash_received")) == 970.0

        # ---------- OTHER INCOME ----------
        oi_create = _op_request(
            state,
            owner,
            company_code,
            "other_income_150",
            "POST",
            "/api/other-income/entries",
            payload={
                "site_id": site_a,
                "income_source": "Service Income",
                "received_from": "Full175 Misc Client",
                "income_date": "2026-04-20",
                "payment_mode": "bank",
                "cash_amount": 0,
                "bank_amount": 150,
                "bank_account_id": bank_id,
                "reference_no": "F175-OI-150",
                "remarks": "full175 other income",
            },
            expected_codes=(200,),
        )
        assert oi_create.get("status") == "success", oi_create
        oi_id = oi_create["response"]["entry"]["id"]

        oi_delete = _op_request(
            state,
            owner,
            company_code,
            "other_income_void_delete",
            "DELETE",
            f"/api/other-income/entries/{oi_id}",
            payload={},
            expected_codes=(200,),
        )
        assert oi_delete.get("status") == "success", oi_delete
        state.setdefault("issues", []).append("Native other-income has delete (void) but no dated reversal/contra API")

        # recreate 150 kept for reports
        oi_live = _op_request(
            state,
            owner,
            company_code,
            "other_income_150_live",
            "POST",
            "/api/other-income/entries",
            payload={
                "site_id": site_a,
                "income_source": "Service Income",
                "received_from": "Full175 Misc Client",
                "income_date": "2026-04-21",
                "payment_mode": "bank",
                "cash_amount": 0,
                "bank_amount": 150,
                "bank_account_id": bank_id,
                "reference_no": "F175-OI-150-LIVE",
                "remarks": "full175 other income live",
            },
            expected_codes=(200,),
        )
        assert oi_live.get("status") == "success", oi_live

        # ---------- Export proofs: loan, FD, receipt ----------
        loan_report = _api(
            owner,
            "GET",
            "/api/simple-reports/people/lender-interest",
            expected=(200,),
            params={"date_from": "2026-01-01", "date_to": "2026-04-30", "site_ids": site_a},
        ).json()
        loan_row = next((r for r in loan_report.get("sections", {}).get("positions", []) if r.get("source_id") == loan_id), None)
        assert loan_row, "Loan row missing in lender-interest report"

        fd_report = _api(
            owner,
            "GET",
            "/api/fd-bg-reports/fd-ledger",
            expected=(200,),
            params={"date_from": "2026-01-01", "date_to": "2026-04-30", "site_ids": site_a},
        ).json()
        assert fd_report.get("sections") is not None

        rec_report = _api(
            owner,
            "GET",
            "/api/reports/financial/receipts-analysis",
            expected=(200,),
            params={"from_date": "2026-01-01", "to_date": "2026-04-30", "site_id": site_a},
        ).json()
        rec_row = next((r for r in rec_report.get("sections", {}).get("positions", []) if r.get("source_id") == receipt_id), None)
        assert rec_row, "Receipt row missing in receipts-analysis"

        for export_key, payload in [
            ("loan", loan_report),
            ("fd", fd_report),
            ("receipt", rec_report),
        ]:
            x = _api(owner, "POST", "/api/export/report", expected=(200,), json_body={"report_name": f"F175 {export_key}", "data": payload, "format": "excel"})
            p = _api(owner, "POST", "/api/export/report", expected=(200,), json_body={"report_name": f"F175 {export_key}", "data": payload, "format": "pdf"})
            x_text = _xlsx_text(x.content)
            p_text = _pdf_text(p.content)
            if export_key == "loan":
                assert str(loan_id) in x_text
                assert (loan_row.get("loan_no") or "") in p_text or "Loan" in p_text
            elif export_key == "fd":
                assert str(fd_id) in x_text
                assert "FD" in p_text or "Deposit" in p_text
            else:
                assert str(receipt_id) in x_text
                assert "Receipt" in p_text or "Government" in p_text
            state.setdefault("export_proofs", {})[export_key] = {
                "xlsx_bytes": len(x.content),
                "pdf_bytes": len(p.content),
                "xlsx_has_id": True,
            }

        # ---------- Collect expected/observed ----------
        state["ids"].update(
            {
                "loan_id": loan_id,
                "loan_draw_id": draw_id,
                "loan_interest_payment_id": pay_interest_id,
                "fd_id": fd_id,
                "bg_id": bg_id,
                "p2_deal_id": deal_id,
                "govt_receipt_id": receipt_id,
                "other_income_entry_id": oi_live["response"]["entry"]["id"],
                "real_office_site_id": office_id,
            }
        )
        state["expected"] = {
            "loan": {"jan_accrued": 31.0, "interest_cash": 100.0, "prepaid_after_interest": 69.0, "interest_refund": 20.0, "principal_repay": 200.0},
            "fd_bg": {"fd_principal": 100.0, "release_principal": 40.0, "interest_income": 2.0, "principal_loss": 1.0, "principal_remaining": 60.0, "bg_lien_initial": 60.0, "bg_lien_after_change": 30.0},
            "p2": {"gross": 20000.0, "commission": 15000.0, "net": 5000.0, "receipts": [2000.0, 3000.0]},
            "govt_receipt": {"gross": 1000.0, "permanent_expense": 10.0, "recoverable_tax": 20.0, "retention": 100.0, "cash_component": 870.0},
            "other_income": {"cash_bank_income": 150.0},
        }
        state["observed"] = {
            "loan_pos_jan": pos_jan,
            "loan_pos_after_interest": pos_after_interest,
            "fd": fd_detail,
            "bg": bg_detail,
            "p2_deal": deal_view,
            "govt_before": rpos_before,
            "govt_after": rpos_after,
            "receipt_report_row": rec_row,
        }

        manifest.setdefault("sources", {})["finance_receipts"] = {
            "loan_id": loan_id,
            "fd_id": fd_id,
            "bg_id": bg_id,
            "p2_deal_id": deal_id,
            "govt_receipt_id": receipt_id,
            "other_income_entry_id": oi_live["response"]["entry"]["id"],
            "updated_at": _now(),
        }
        _save_json(MANIFEST_PATH, manifest)

    finally:
        state.setdefault("meta", {})["updated_at"] = _now()
        _save_json(REPORT_PATH, state)
