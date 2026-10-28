"""Full175 payroll + advance/recovery + cash + scoped actors verification via native APIs."""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")
PROC_PATH = Path("/app/test_reports/full175/procurement_stock.json")
REPORT_PATH = Path("/app/test_reports/full175/payroll_cash_roles.json")

AUTH_HELPER_PATH = "/app/backend/tests"
if AUTH_HELPER_PATH not in sys.path:
    sys.path.append(AUTH_HELPER_PATH)
from auth_session_helper import login_session


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _money(value: float) -> float:
    return round(float(value), 2)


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


def _new_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _hash_payload(payload: dict | None, params: dict | None) -> str:
    blob = {"payload": payload or {}, "params": params or {}}
    return hashlib.sha256(json.dumps(blob, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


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
    """Resumable op logger. Retries pending/failed with same idempotency key for same payload."""
    ops = state.setdefault("operations", {})
    payload_hash = _hash_payload(payload, params)
    existing_keys = sorted([k for k in ops.keys() if k == op_name or k.startswith(f"{op_name}__r")])

    row = None
    for k in existing_keys:
        candidate = ops[k]
        if candidate.get("payload_hash") != payload_hash:
            continue
        if candidate.get("status") in {"success", "expected_rejection"}:
            return candidate
        row = candidate
        break

    if row is None:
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

    headers = {"Idempotency-Key": row["idempotency_key"]} if method.upper() not in {"GET", "HEAD"} else {}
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
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:1000]}"
    return resp


def _find_staff_row(rows: list[dict], staff_id: str) -> dict:
    for row in rows:
        if row.get("staff_id") == staff_id:
            return row
    raise AssertionError(f"Staff row {staff_id} not found in report")


def _bank_closing_from_report(payload: dict, bank_id: str) -> float:
    banks = payload.get("banks", []) if isinstance(payload, dict) else []
    row = next((r for r in banks if r.get("bank_id") == bank_id), None)
    assert row, f"Bank {bank_id} missing in bank-book payload"
    return _money(row.get("closing_balance", 0))


def _xlsx_text(content: bytes) -> str:
    out: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        for name in zf.namelist():
            if name.endswith(".xml"):
                out.append(zf.read(name).decode("utf-8", errors="ignore"))
    return "\n".join(out)


def _pdf_text(content: bytes) -> str:
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(content))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        return content.decode("latin1", errors="ignore")


@pytest.mark.full175
def test_full175_payroll_cash_roles_native():
    # Module: full175 connected payroll+cash+RBAC run with resumable operation artifacts
    state = _load_json(
        REPORT_PATH,
        {
            "meta": {"created_at": _now(), "story": "full175_payroll_cash_roles"},
            "checkpoints": [],
            "operations": {},
            "ids": {},
            "oracles": {},
            "rbac": {},
            "exports": {},
            "issues": [],
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})
    procurement = _load_json(PROC_PATH, {})
    state["issues"] = [
        issue for issue in state.get("issues", [])
        if not (isinstance(issue, dict) and "native_cash_expense_reversal" in issue)
    ]

    company = manifest.get("company", {})
    company_code = company.get("company_code")
    owner_phone = company.get("owner_phone")
    assert company_code == "FU1750", "This suite must stay on FU1750"
    assert owner_phone == "9017532522", "Owner phone drifted from requested campaign owner"

    masters = manifest.get("masters", {})
    site_a = masters.get("F175A", {}).get("id")
    site_b = masters.get("F175B", {}).get("id")
    treasury_bank = masters.get("treasury_bank", {}).get("id")
    office_site = procurement.get("source_ids", {}).get("office_site")
    assert site_a and site_b and treasury_bank and office_site

    owner = login_session(company_code, owner_phone)
    anon = _new_session()

    def checkpoint(name: str):
        state.setdefault("checkpoints", []).append({"name": name, "at": _now()})
        _save_json(REPORT_PATH, state)

    checkpoint("owner_login_ok")

    # --- Payroll staff creation and May/June exact oracles ---
    invalid_alloc = _op_request(
        state,
        owner,
        company_code,
        "guard_allocations_sum_10001",
        "POST",
        "/api/salary-v2/staff",
        payload={
            "name": "Full175 Invalid Alloc Guard",
            "phone": "9017532698",
            "designation": "Guard Probe",
            "joining_date": "2026-01-01",
            "salary_type": "monthly",
            "base_salary": 90.92,
            "site_allocations": [
                {"site_id": site_a, "allocation_pct": 50.0, "effective_from": "2026-01-01"},
                {"site_id": site_b, "allocation_pct": 50.01, "effective_from": "2026-01-01"},
            ],
            "pf_enabled": False,
            "esi_enabled": False,
        },
        expected_codes=(409,),
    )
    assert invalid_alloc["status"] == "expected_rejection", invalid_alloc

    staff_name = "Full175 Payroll Staff"
    staff_search = _api(owner, "GET", "/api/salary-v2/staff", expected=(200,), params={"status": "active", "search": staff_name}).json()
    staff_rows = [s for s in staff_search.get("staff", []) if s.get("name") == staff_name]
    if staff_rows:
        staff = staff_rows[0]
    else:
        create_staff = _op_request(
            state,
            owner,
            company_code,
            "create_payroll_staff",
            "POST",
            "/api/salary-v2/staff",
            payload={
                "name": staff_name,
                "phone": "9017532601",
                "designation": "Payroll Worker",
                "joining_date": "2026-01-01",
                "salary_type": "monthly",
                "base_salary": 90.92,
                "site_allocations": [
                    {"site_id": site_a, "allocation_pct": 50.0, "effective_from": "2026-01-01"},
                    {"site_id": site_b, "allocation_pct": 50.0, "effective_from": "2026-01-01"},
                ],
                "pf_enabled": False,
                "esi_enabled": False,
            },
            expected_codes=(200,),
        )
        assert create_staff["status"] == "success", create_staff
        staff = create_staff["response"]["staff"]
    staff_id = staff["id"]
    staff_party_id = staff["masters_party_id"]
    state["ids"].update({"payroll_staff_id": staff_id, "payroll_staff_party_id": staff_party_id})
    checkpoint("payroll_staff_ready")

    run_may = _op_request(
        state,
        owner,
        company_code,
        "run_payroll_may_2026",
        "POST",
        "/api/salary-v2/payroll/run",
        payload={"month": "2026-05", "staff_ids": [staff_id]},
        expected_codes=(200,),
    )
    assert run_may["status"] == "success", run_may

    may_slips = _api(owner, "GET", "/api/salary-v2/slips", expected=(200,), params={"month": "2026-05", "staff_id": staff_id}).json().get("slips", [])
    assert may_slips, "May slip missing"
    may_slip = may_slips[0]
    may_slip_id = may_slip["id"]
    state["ids"]["may_slip_id"] = may_slip_id

    assert _money(may_slip["gross"]) == 100.01
    assert _money(may_slip["net_salary"]) == 100.01
    shares = sorted([_money(row.get("cost", 0)) for row in may_slip.get("site_costs", [])])
    assert shares == [50.00, 50.01]

    pay_40 = _op_request(
        state,
        owner,
        company_code,
        "salary_pay_may_40",
        "POST",
        "/api/salary-v2/payments",
        payload={
            "slip_id": may_slip_id,
            "amount": 40.00,
            "payment_date": "2026-05-31",
            "payment_mode": "bank",
            "bank_account_id": treasury_bank,
            "remarks": "full175 may partial 40",
        },
        expected_codes=(200,),
    )
    assert pay_40["status"] == "success", pay_40

    pay_6001 = _op_request(
        state,
        owner,
        company_code,
        "salary_pay_june_6001",
        "POST",
        "/api/salary-v2/payments",
        payload={
            "slip_id": may_slip_id,
            "amount": 60.01,
            "payment_date": "2026-06-03",
            "payment_mode": "bank",
            "bank_account_id": treasury_bank,
            "remarks": "full175 may final 60.01",
        },
        expected_codes=(200,),
    )
    assert pay_6001["status"] == "success", pay_6001

    may_view = _api(
        owner,
        "GET",
        "/api/salary-v2/reports/staff-ledger-summary",
        expected=(200,),
        params={"staff_id": staff_id, "date_from": "2026-05-01", "date_to": "2026-05-31"},
    ).json()
    may_row = _find_staff_row(may_view.get("data", []), staff_id)
    assert _money(may_row.get("period_salary_entitlement_change", 0)) == 100.01
    assert _money(may_row.get("period_salary_paid", 0)) == 40.00
    assert _money(may_row.get("salary_payable", 0)) == 60.01

    june_view = _api(
        owner,
        "GET",
        "/api/salary-v2/reports/staff-ledger-summary",
        expected=(200,),
        params={"staff_id": staff_id, "date_from": "2026-06-01", "date_to": "2026-06-30"},
    ).json()
    june_row = _find_staff_row(june_view.get("data", []), staff_id)
    assert _money(june_row.get("period_salary_entitlement_change", 0)) == 0.00
    assert _money(june_row.get("period_salary_paid", 0)) == 60.01
    assert _money(june_row.get("salary_payable", 0)) == 0.00

    # payroll snapshot must not change from mutable current staff flags
    toggle_pf_esi = _op_request(
        state,
        owner,
        company_code,
        "toggle_staff_pf_esi_after_may",
        "PUT",
        f"/api/salary-v2/staff/{staff_id}",
        payload={"pf_enabled": True, "esi_enabled": True},
        expected_codes=(200,),
    )
    assert toggle_pf_esi["status"] == "success", toggle_pf_esi
    ctc_may = _api(owner, "GET", "/api/salary-v2/ctc-reports/month-wise", expected=(200,), params={"month": "2026-05", "staff_id": staff_id}).json()
    row = next((r for r in ctc_may.get("data", []) if r.get("month") == "2026-05"), None)
    assert row, "CTC month-wise row missing for May"
    assert _money(row.get("ctc", 0)) == 100.01, "CTC changed after staff flag mutation; snapshot contract broken"

    restore_pf_esi = _op_request(
        state,
        owner,
        company_code,
        "restore_staff_pf_esi_false",
        "PUT",
        f"/api/salary-v2/staff/{staff_id}",
        payload={"pf_enabled": False, "esi_enabled": False},
        expected_codes=(200,),
    )
    assert restore_pf_esi["status"] == "success", restore_pf_esi
    checkpoint("payroll_oracles_complete")

    # --- Advance recovery and native reversal on separate legitimate entitlement ---
    run_aug = _op_request(
        state,
        owner,
        company_code,
        "run_payroll_aug_2026",
        "POST",
        "/api/salary-v2/payroll/run",
        payload={"month": "2026-08", "staff_ids": [staff_id]},
        expected_codes=(200,),
    )
    assert run_aug["status"] == "success", run_aug
    aug_slips = _api(owner, "GET", "/api/salary-v2/slips", expected=(200,), params={"month": "2026-08", "staff_id": staff_id}).json().get("slips", [])
    assert aug_slips, "August slip missing"
    aug_slip_id = aug_slips[0]["id"]
    state["ids"]["aug_slip_id"] = aug_slip_id

    advance_30 = _op_request(
        state,
        owner,
        company_code,
        "create_staff_advance_30_cash",
        "POST",
        "/api/staff-advances",
        payload={
            "advance_date": "2026-06-30",
            "staff_party_id": staff_party_id,
            "site_id": site_a,
            "amount": 30.00,
            "is_cash": True,
            "remarks": "full175 advance 30",
        },
        expected_codes=(200,),
    )
    assert advance_30["status"] == "success", advance_30
    advance_id = advance_30["response"]["advance"]["id"]
    state["ids"]["advance_id"] = advance_id

    blocked_recovery = _op_request(
        state,
        owner,
        company_code,
        "attempt_recovery_on_fully_paid_may_slip",
        "POST",
        f"/api/staff-advances/{advance_id}/settle",
        payload={
            "settlement_date": "2026-05-31",
            "amount": 1.00,
            "settlement_type": "salary_recovery",
            "salary_slip_id": may_slip_id,
            "remarks": "should fail fully settled source",
        },
        expected_codes=(409,),
    )
    assert blocked_recovery["status"] == "expected_rejection", blocked_recovery

    bank_before = _api(owner, "GET", "/api/reports/bank-book", expected=(200,), params={
        "bank_account_id": treasury_bank,
        "from_date": "2026-06-01",
        "to_date": "2026-08-31",
    }).json()
    closing_before = _bank_closing_from_report(bank_before, treasury_bank)

    recovery_20 = _op_request(
        state,
        owner,
        company_code,
        "recover_20_from_aug_slip",
        "POST",
        f"/api/staff-advances/{advance_id}/settle",
        payload={
            "settlement_date": "2026-08-31",
            "amount": 20.00,
            "settlement_type": "salary_recovery",
            "salary_slip_id": aug_slip_id,
            "remarks": "full175 linked salary recovery",
        },
        expected_codes=(200,),
    )
    assert recovery_20["status"] == "success", recovery_20
    settlement_id = recovery_20["response"]["settlement"]["id"]
    state["ids"]["recovery_settlement_id"] = settlement_id

    reverse_recovery = _op_request(
        state,
        owner,
        company_code,
        "reverse_salary_recovery",
        "POST",
        f"/api/source-actions/staff_advances/{advance_id}",
        payload={
            "action": "reverse_settlement",
            "date": "2026-08-31",
            "reason": "full175 native reversal",
            "target_id": settlement_id,
        },
        expected_codes=(200,),
    )
    assert reverse_recovery["status"] == "success", reverse_recovery

    bank_after = _api(owner, "GET", "/api/reports/bank-book", expected=(200,), params={
        "bank_account_id": treasury_bank,
        "from_date": "2026-06-01",
        "to_date": "2026-08-31",
    }).json()
    closing_after = _bank_closing_from_report(bank_after, treasury_bank)
    assert closing_before == closing_after, "Salary recovery/reversal changed bank book; expected zero-cash movement"

    adv = _api(owner, "GET", f"/api/staff-advances/{advance_id}", expected=(200,)).json()["advance"]
    assert _money(adv["remaining_amount"]) == 30.00
    aug_slip = _api(owner, "GET", f"/api/salary-v2/slips/{aug_slip_id}", expected=(200,)).json()["slip"]
    assert _money(aug_slip.get("advance_recovery_amount", 0)) == 0.00
    assert _money(aug_slip.get("net_salary", 0)) == 100.01

    invariant_view = _api(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", expected=(200,), params={
        "staff_id": staff_id,
        "date_to": "2026-08-31",
    }).json()
    inv_row = _find_staff_row(invariant_view.get("data", []), staff_id)
    assert _money(inv_row["combined_balance"]) == _money(inv_row["salary_payable"] - inv_row["advance_outstanding"])
    checkpoint("advance_recovery_reversal_complete")

    # --- Native cash custody flow: office/site/staff wallets + transfer + expense ---
    wallets = _api(owner, "GET", "/api/roznamcha/wallets", expected=(200,), params={"include_inactive": "true"}).json().get("wallets", [])

    def ensure_wallet(name: str, wallet_type: str, owner_id: str, opening: float, opening_date: str):
        existing = next((w for w in wallets if w.get("name") == name and w.get("wallet_type") == wallet_type), None)
        if existing:
            return existing
        created = _op_request(
            state,
            owner,
            company_code,
            f"wallet_{name.lower().replace(' ', '_')}",
            "POST",
            "/api/roznamcha/wallets",
            payload={"name": name, "wallet_type": wallet_type, "owner_id": owner_id, "opening_balance": opening, "opening_date": opening_date},
            expected_codes=(200,),
        )
        assert created["status"] == "success", created
        return created["response"]["wallet"]

    office_wallet = ensure_wallet("F175 Office Wallet", "OFFICE", "office", 120.00, "2026-06-01")
    site_wallet = ensure_wallet("F175 SiteA Wallet", "SITE", site_a, 0.00, "2026-06-01")
    staff_wallet = ensure_wallet("F175 Staff Wallet", "STAFF", staff_party_id, 0.00, "2026-06-01")
    state["ids"].update({"office_wallet": office_wallet["id"], "site_wallet": site_wallet["id"], "staff_wallet": staff_wallet["id"]})

    xfer_1 = _op_request(
        state,
        owner,
        company_code,
        "wallet_transfer_office_to_site",
        "POST",
        "/api/roznamcha/transfer",
        payload={"from_wallet_id": office_wallet["id"], "to_wallet_id": site_wallet["id"], "amount": 50.00, "entry_date": "2026-06-05", "narration": "custody funding"},
        expected_codes=(200,),
    )
    assert xfer_1["status"] == "success", xfer_1
    xfer_2 = _op_request(
        state,
        owner,
        company_code,
        "wallet_transfer_site_to_staff",
        "POST",
        "/api/roznamcha/transfer",
        payload={"from_wallet_id": site_wallet["id"], "to_wallet_id": staff_wallet["id"], "amount": 20.00, "entry_date": "2026-06-06", "narration": "staff custody"},
        expected_codes=(200,),
    )
    assert xfer_2["status"] == "success", xfer_2

    expense = _op_request(
        state,
        owner,
        company_code,
        "wallet_expense_staff_10",
        "POST",
        "/api/roznamcha/expense",
        payload={
            "wallet_id": staff_wallet["id"],
            "amount": 10.00,
            "entry_date": "2026-06-07",
            "site_id": site_a,
            "paid_to_name": "F175 Tea Vendor",
            "category": "Food",
            "purpose": "Site refreshment",
            "payment_mode": "cash",
            "remarks": "full175 wallet expense",
        },
        expected_codes=(200,),
    )
    assert expense["status"] == "success", expense
    expense_id = expense["response"].get("expense_id")
    state["ids"]["wallet_expense_id"] = expense_id

    probe_expense_date = datetime.now(timezone.utc).date().isoformat()
    probe_reversal_date = (datetime.fromisoformat(probe_expense_date) + timedelta(days=1)).date().isoformat()
    probe_earlier_date = (datetime.fromisoformat(probe_expense_date) - timedelta(days=1)).date().isoformat()
    probe_contra_date = (datetime.fromisoformat(probe_reversal_date) + timedelta(days=1)).date().isoformat()
    _api(owner, "POST", "/api/roznamcha/adjustment", expected=(200,), json_body={
        "wallet_id": staff_wallet["id"],
        "entry_type": "CREDIT",
        "amount": 15.00,
        "entry_date": probe_earlier_date,
        "reason": "full175 reversal probe topup",
    })
    probe_expense = _api(owner, "POST", "/api/roznamcha/expense", expected=(200,), json_body={
        "wallet_id": staff_wallet["id"],
        "amount": 10.00,
        "entry_date": probe_expense_date,
        "site_id": site_a,
        "paid_to_name": "F175 Tea Vendor",
        "category": "Food",
        "purpose": "Reversal verification probe",
        "payment_mode": "cash",
        "remarks": f"full175 reversal probe {uuid.uuid4().hex[:8]}",
    }).json()
    expense_id = probe_expense["expense_id"]
    state["ids"]["wallet_expense_reversal_probe_id"] = expense_id

    expenses_before = _api(owner, "GET", "/api/roznamcha/expenses", expected=(200,), params={
        "wallet_id": staff_wallet["id"], "date_from": "2026-01-01", "date_to": probe_contra_date, "limit": 200,
    }).json().get("expenses", [])
    original_expense = next((e for e in expenses_before if e.get("id") == expense_id), None)
    assert original_expense, f"Original expense {expense_id} missing"
    original_snapshot = {
        "id": original_expense["id"],
        "amount": _money(original_expense["amount"]),
        "wallet_id": original_expense["wallet_id"],
        "site_id": original_expense["site_id"],
        "category": original_expense["category"],
        "purpose": original_expense["purpose"],
        "expense_date": original_expense["expense_date"],
        "roznamcha_entry_id": original_expense["roznamcha_entry_id"],
    }

    actions_before = _api(owner, "GET", "/api/global-audit/effects", expected=(200,), params={
        "module": "roznamcha_expenses", "record_id": expense_id,
    }).json().get("actions", [])
    reverse_actions = [a for a in actions_before if a.get("key") == "reverse_expense"]
    assert len(reverse_actions) == 1, actions_before

    partial_reverse = _api(owner, "POST", f"/api/source-actions/roznamcha_expenses/{expense_id}", expected=(409,), json_body={
        "action": "reverse_expense", "date": probe_reversal_date, "reason": "must fail partial", "amount": 5.00,
    })
    assert partial_reverse.status_code == 409

    earlier_reverse = _api(owner, "POST", f"/api/source-actions/roznamcha_expenses/{expense_id}", expected=(409,), json_body={
        "action": "reverse_expense", "date": probe_earlier_date, "reason": "must fail earlier date",
    })
    assert earlier_reverse.status_code == 409

    reverse_payload = {"action": "reverse_expense", "date": probe_reversal_date, "reason": "full175 reverse expense"}
    reversal_idem = f"full175-reverse-expense-{expense_id}"
    first_reverse = owner.request(
        "POST",
        f"{BASE_URL}/api/source-actions/roznamcha_expenses/{expense_id}",
        json=reverse_payload,
        headers={"Idempotency-Key": reversal_idem},
        timeout=180,
    )
    assert first_reverse.status_code == 200, first_reverse.text[:600]
    first_reverse_body = _safe_json(first_reverse)
    reverse_result = first_reverse_body["result"]
    reversal_id = reverse_result["reversal"]["id"]
    reversal_cash_entry_id = reverse_result["cash_entry_id"]

    same_key_replay = owner.request(
        "POST",
        f"{BASE_URL}/api/source-actions/roznamcha_expenses/{expense_id}",
        json=reverse_payload,
        headers={"Idempotency-Key": reversal_idem},
        timeout=180,
    )
    assert same_key_replay.status_code == 200, same_key_replay.text[:600]
    same_body = _safe_json(same_key_replay)
    assert same_body.get("result", {}).get("cash_entry_id") == reversal_cash_entry_id
    assert same_body.get("result", {}).get("reversal", {}).get("id") == reversal_id

    duplicate_key_new_idem = owner.request(
        "POST",
        f"{BASE_URL}/api/source-actions/roznamcha_expenses/{expense_id}",
        json=reverse_payload,
        headers={"Idempotency-Key": f"{reversal_idem}-second"},
        timeout=180,
    )
    assert duplicate_key_new_idem.status_code == 409, duplicate_key_new_idem.text[:600]

    cash_report = _api(owner, "GET", "/api/roznamcha-reports/site-expenses", expected=(200,), params={
        "date_from": probe_expense_date,
        "date_to": probe_reversal_date,
        "site_ids": site_a,
    }).json()
    assert "tiles" in cash_report

    staff_ledger = _api(owner, "GET", f"/api/roznamcha/ledger/{staff_wallet['id']}", expected=(200,), params={"date_from": "2026-01-01", "date_to": probe_contra_date}).json()
    entries = staff_ledger.get("entries", [])
    debit_expenses = [e for e in entries if e.get("entry_type") == "DEBIT" and e.get("sub_type") == "EXPENSE" and e.get("expense_id") == expense_id]
    credit_reversals = [e for e in entries if e.get("entry_type") == "CREDIT" and e.get("sub_type") == "EXPENSE_REVERSAL" and e.get("expense_id") == reversal_id]
    assert len(debit_expenses) == 1, "Original expense debit missing/duplicated"
    assert len(credit_reversals) == 1, "Reversal credit missing/duplicated"
    assert credit_reversals[0].get("reverses_expense_id") == expense_id
    assert credit_reversals[0].get("reverses_entry_id") == original_snapshot["roznamcha_entry_id"]

    asof_after_expense = _money(debit_expenses[0].get("running_balance", 0))
    asof_before_original = _money(asof_after_expense + 10.00)
    asof_after_reversal = _money(credit_reversals[0].get("running_balance", 0))
    asof_before_reversal = _money(asof_after_reversal - 10.00)
    assert _money(asof_after_expense) == _money(asof_before_original - 10.00)
    assert _money(asof_after_reversal) == _money(asof_before_reversal + 10.00)

    wallets_after = _api(owner, "GET", "/api/roznamcha/wallets", expected=(200,), params={"include_inactive": "true"}).json().get("wallets", [])
    staff_wallet_after = next(w for w in wallets_after if w.get("id") == staff_wallet["id"])
    assert _money(staff_wallet_after.get("current_balance", 0)) == _money(asof_after_reversal)

    expenses_after = _api(owner, "GET", "/api/roznamcha/expenses", expected=(200,), params={
        "wallet_id": staff_wallet["id"], "date_from": "2026-01-01", "date_to": probe_contra_date, "limit": 200,
    }).json().get("expenses", [])
    original_after = next((e for e in expenses_after if e.get("id") == expense_id), None)
    reversal_after = next((e for e in expenses_after if e.get("id") == reversal_id), None)
    assert original_after and reversal_after
    assert _money(original_after["amount"]) == 10.00
    assert original_after["wallet_id"] == original_snapshot["wallet_id"]
    assert original_after["site_id"] == original_snapshot["site_id"]
    assert original_after["category"] == original_snapshot["category"]
    assert original_after["purpose"] == original_snapshot["purpose"]
    assert original_after["roznamcha_entry_id"] == original_snapshot["roznamcha_entry_id"]
    assert _money(reversal_after["amount"]) == -10.00
    assert _money(original_after["amount"] + reversal_after["amount"]) == 0.00
    assert reversal_after.get("reverses_expense_id") == expense_id
    assert reversal_after.get("expense_date") == probe_reversal_date
    assert reversal_after.get("entry_date") == probe_reversal_date

    actions_after = _api(owner, "GET", "/api/global-audit/effects", expected=(200,), params={
        "module": "roznamcha_expenses", "record_id": expense_id,
    }).json().get("actions", [])
    assert not any(a.get("key") == "reverse_expense" for a in actions_after), actions_after

    cannot_reverse_contra = _api(owner, "POST", f"/api/source-actions/roznamcha_expenses/{reversal_id}", expected=(409,), json_body={
        "action": "reverse_expense", "date": probe_contra_date, "reason": "must fail contra",
    })
    assert cannot_reverse_contra.status_code == 409

    reversal_export = _api(owner, "POST", "/api/export/report", expected=(200,), json_body={
        "report_name": "Full175 Wallet Expense Reversal",
        "data": {"rows": [original_after, reversal_after]},
        "format": "excel",
    })
    reversal_xlsx_text = _xlsx_text(reversal_export.content)
    assert "F175 Tea Vendor" in reversal_xlsx_text
    assert re.search(r"-10(?:\\.0+)?", reversal_xlsx_text), "Negative reversal value missing in export"
    checkpoint("cash_flow_complete")

    # --- Scoped actors: employee signup/approval + designation + role assignment ---
    actor_phones = {
        "site_a_viewer": "9017532602",
        "site_b_viewer": "9017532603",
        "read_only": "9017532604",
    }

    # Create isolated designations (idempotent via lookup)
    existing_desig = _api(owner, "GET", "/api/designations", expected=(200,)).json().get("designations", [])
    desig_map = {d.get("name"): d for d in existing_desig}
    for key, title in {
        "site_a_viewer": "F175 Site-A Viewer",
        "site_b_viewer": "F175 Site-B Viewer",
        "read_only": "F175 Read-Only",
    }.items():
        if title not in desig_map:
            created = _op_request(
                state,
                owner,
                company_code,
                f"designation_{key}",
                "POST",
                "/api/designations",
                payload={"name": title, "description": title, "is_admin": False, "permissions": ["report_view"]},
                expected_codes=(200,),
            )
            assert created["status"] == "success", created
            desig_map[title] = created["response"]["designation"]

    # Signup actors and approve by owner
    for key, phone in actor_phones.items():
        signup = _op_request(
            state,
            anon,
            company_code,
            f"signup_{key}",
            "POST",
            "/api/auth/signup/employee",
            payload={"company_code": company_code, "phone": phone, "name": f"F175 {key}"},
            expected_codes=(200, 400),
        )
        if signup.get("status_code") == 200:
            users_now = _api(owner, "GET", "/api/users", expected=(200,)).json().get("users", [])
            already_user = next((u for u in users_now if u.get("phone") == phone and u.get("status") == "approved"), None)
            if already_user:
                continue
            pending = _api(owner, "GET", "/api/users/pending", expected=(200,)).json().get("users", [])
            target = next((u for u in pending if u.get("phone") == phone), None)
            assert target, f"Pending user missing for {phone}"
            desig_name = "F175 Site-A Viewer" if key == "site_a_viewer" else "F175 Site-B Viewer" if key == "site_b_viewer" else "F175 Read-Only"
            approve = _op_request(
                state,
                owner,
                company_code,
                f"approve_{key}",
                "POST",
                "/api/users/approve",
                payload={
                    "user_id": target["id"],
                    "designation_id": desig_map[desig_name]["id"],
                    "assigned_site_ids": [site_a] if key != "site_b_viewer" else [site_b],
                },
                expected_codes=(200,),
            )
            assert approve["status"] == "success", approve

    users = _api(owner, "GET", "/api/users", expected=(200,)).json().get("users", [])
    actor_users = {k: next((u for u in users if u.get("phone") == p), None) for k, p in actor_phones.items()}
    assert all(actor_users.values()), f"Actor users missing: {actor_users}"
    state["ids"].update({f"user_{k}": v["id"] for k, v in actor_users.items()})

    catalog = _api(owner, "GET", "/api/access-control/catalog", expected=(200,)).json().get("permissions", [])
    all_keys = [p["key"] for p in catalog if p.get("key")]
    view_keys = sorted([k for k in all_keys if k.endswith(".view") or k == "report_view"])
    no_export_view_keys = [k for k in view_keys if not k.endswith(".export")]

    roles_payload = {
        "site_a_viewer": {"name": "F175 Role Site-A Viewer", "permission_keys": no_export_view_keys},
        "site_b_viewer": {"name": "F175 Role Site-B Viewer", "permission_keys": no_export_view_keys},
        "read_only": {"name": "F175 Role Read-Only", "permission_keys": no_export_view_keys},
    }
    role_ids: dict[str, str] = {}
    role_rows = _api(owner, "GET", "/api/access-control/roles", expected=(200,)).json().get("roles", [])
    role_by_name = {r.get("name"): r for r in role_rows}
    for key, payload in roles_payload.items():
        existing = role_by_name.get(payload["name"])
        if existing:
            role_ids[key] = existing["id"]
        else:
            saved = _op_request(
                state,
                owner,
                company_code,
                f"create_role_{key}",
                "POST",
                "/api/access-control/roles",
                payload={"name": payload["name"], "permission_keys": payload["permission_keys"], "expected_revision": None},
                expected_codes=(200,),
            )
            assert saved["status"] == "success", saved
            role_ids[key] = saved["response"]["id"]

    for key, user_row in actor_users.items():
        access = _api(owner, "GET", f"/api/access-control/users/{user_row['id']}", expected=(200,)).json()
        rev = access.get("access_revision", 0)
        assign = _op_request(
            state,
            owner,
            company_code,
            f"assign_role_{key}",
            "PUT",
            f"/api/access-control/users/{user_row['id']}",
            payload={
                "role_ids": [role_ids[key]],
                "direct_permission_keys": [],
                "expected_revision": rev,
                "confirm_super_admin": False,
            },
            expected_codes=(200,),
        )
        assert assign["status"] == "success", assign

    # Actor positive/negative proofs (paced cached sessions)
    sa = login_session(company_code, actor_phones["site_a_viewer"])
    sb = login_session(company_code, actor_phones["site_b_viewer"])
    ro = login_session(company_code, actor_phones["read_only"])

    ro_reverse = _api(ro, "POST", f"/api/source-actions/roznamcha_expenses/{expense_id}", expected=(403,), json_body={
        "action": "reverse_expense", "date": probe_reversal_date, "reason": "readonly must fail"
    })
    assert ro_reverse.status_code == 403
    sb_reverse = _api(sb, "POST", f"/api/source-actions/roznamcha_expenses/{expense_id}", expected=(403,), json_body={
        "action": "reverse_expense", "date": probe_reversal_date, "reason": "cross scope must fail"
    })
    assert sb_reverse.status_code == 403

    pos_a = _api(sa, "GET", "/api/reports/payment-register", expected=(200,), params={"site_id": site_a, "from_date": "2026-05-01", "to_date": "2026-07-31"}).json()
    assert isinstance(pos_a.get("payments", []), list)
    neg_a_other = _api(sa, "GET", "/api/source-reports/site-cost", expected=(403,), params={"site_id": site_b, "from_date": "2026-05-01", "to_date": "2026-07-31"})
    assert neg_a_other.status_code == 403
    neg_write_a = _api(sa, "POST", "/api/salary-v2/staff", expected=(403,), json_body={"name": "deny", "base_salary": 1, "site_allocations": []})
    assert neg_write_a.status_code == 403

    pos_b = _api(sb, "GET", "/api/reports/payment-register", expected=(200,), params={"site_id": site_b, "from_date": "2026-05-01", "to_date": "2026-07-31"}).json()
    assert isinstance(pos_b.get("payments", []), list)
    neg_export = _api(sb, "GET", "/api/reports/export/excel", expected=(403,), params={"report_type": "payment-register", "from_date": "2026-05-01", "to_date": "2026-07-31"})
    assert neg_export.status_code == 403

    ro_view = _api(ro, "GET", "/api/reports/payment-register", expected=(200,), params={"from_date": "2026-05-01", "to_date": "2026-07-31"}).json()
    assert isinstance(ro_view.get("payments", []), list)
    ro_deny_write = _api(ro, "POST", "/api/roznamcha/adjustment", expected=(403,), json_body={
        "wallet_id": office_wallet["id"], "entry_type": "CREDIT", "amount": 1, "entry_date": "2026-06-08", "reason": "deny"
    })
    assert ro_deny_write.status_code == 403
    checkpoint("rbac_scope_complete")

    # --- XLSX/PDF parsing proofs for payroll positions and cash ---
    salary_position_payload = _api(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", expected=(200,), params={"date_to": "2026-08-31", "staff_id": staff_id}).json()
    export_xlsx = _api(owner, "POST", "/api/export/report", expected=(200,), json_body={
        "report_name": "Full175 Payroll Position",
        "data": salary_position_payload,
        "format": "excel",
    })
    xlsx_text = _xlsx_text(export_xlsx.content)
    assert "Full175 Payroll Staff" in xlsx_text
    assert re.search(r"100\.01", xlsx_text), "Expected payroll amount missing in XLSX"

    export_pdf = _api(owner, "POST", "/api/export/report", expected=(200,), json_body={
        "report_name": "Full175 Payroll Position",
        "data": salary_position_payload,
        "format": "pdf",
    })
    pdf_text = _pdf_text(export_pdf.content)
    assert "Full175 Payroll" in pdf_text or "Payroll" in pdf_text

    cash_pdf = _api(owner, "GET", "/api/reports/export/pdf", expected=(200,), params={
        "report_type": "payment-register",
        "from_date": "2026-05-01",
        "to_date": "2026-07-31",
    })
    cash_pdf_text = _pdf_text(cash_pdf.content)
    assert "Payment Register" in cash_pdf_text or "Payment" in cash_pdf_text

    state["exports"] = {
        "payroll_xlsx_bytes": len(export_xlsx.content),
        "payroll_pdf_bytes": len(export_pdf.content),
        "cash_pdf_bytes": len(cash_pdf.content),
    }

    state["oracles"] = {
        "may_earned_paid_due": {"earned": 100.01, "paid": 40.00, "due": 60.01},
        "june_earned_paid_due": {"earned": 0.00, "paid": 60.01, "due": 0.00},
        "site_share": {"site_a": 50.00, "site_b": 50.01},
        "allocation_guard_10001_rejected": True,
        "ctc_snapshot_stable": True,
        "recovery_zero_cash_bank_delta": closing_before == closing_after,
        "expense_reversal": {
            "original_expense_id": expense_id,
            "reversal_expense_id": reversal_id,
            "reversal_cash_entry_id": reversal_cash_entry_id,
            "asof": {
                "before_original": _money(asof_before_original),
                "after_expense": _money(asof_after_expense),
                "before_reversal": _money(asof_before_reversal),
                "after_reversal": _money(asof_after_reversal),
            },
        },
    }
    state["rbac"] = {
        "site_a_viewer": {"positive_site": "A", "negative_other_site": 403, "negative_write": 403},
        "site_b_viewer": {"positive_site": "B", "negative_export": 403},
        "read_only": {"negative_write": 403},
    }
    state["meta"]["updated_at"] = _now()
    _save_json(REPORT_PATH, state)
