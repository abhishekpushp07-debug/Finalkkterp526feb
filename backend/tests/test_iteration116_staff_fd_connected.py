"""Iteration116: staff advance/payroll/recovery/refund + FD/BG closure connected contracts."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


# Module: runtime config and manifest persistence for connected story
FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phaud116_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"


def _req(s: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected={exp}, body={r.text[:800]}"
    return r


def _json_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _json_read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _find_or_create_staff_party(owner: requests.Session, name: str, code: str, phone: str) -> dict:
    parties = _req(owner, "GET", "/api/parties", 200).json().get("parties", [])
    for p in parties:
        if p.get("party_type") == "staff" and p.get("name") == name:
            return p
    payload = {
        "party_type": "staff",
        "name": name,
        "code": code,
        "phone": phone,
        "opening_balance": 0,
        "opening_balance_type": "cr",
    }
    return _req(owner, "POST", "/api/parties", (200, 201), json=payload).json()["party"]


def _find_or_create_salary_staff(owner: requests.Session, party_id: str, site_id: str) -> dict:
    rows = _req(owner, "GET", "/api/salary-v2/staff", 200).json().get("staff", [])
    for row in rows:
        if row.get("masters_party_id") == party_id:
            return row
    staff_create = {
        "name": "PHAUD116 Staff Primary",
        "phone": "9000001161",
        "designation": "Audited Worker",
        "salary_type": "monthly",
        "base_salary": 1000,
        "site_allocations": [{"site_id": site_id, "allocation_pct": 100}],
        "masters_party_id": party_id,
    }
    return _req(owner, "POST", "/api/salary-v2/staff", (200, 201), json=staff_create).json()["staff"]


@pytest.fixture(scope="module")
def ctx():
    """Module: setup/read-only switch and deterministic PHAUD116 fixture resolution."""
    owner = login_session("XX0000", "1")
    if MANIFEST_PATH.exists() and not WRITE_SETUP:
        manifest = _json_read(MANIFEST_PATH)
        manifest["owner"] = owner
        return manifest

    if MANIFEST_PATH.exists() and WRITE_SETUP:
        pytest.skip("PHAUD116 manifest already exists; use WRITE_SETUP=0 for readonly verification")

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to create PHAUD116 fixture")

    sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
    active_sites = [s for s in sites if s.get("status", "active") == "active"]
    assert active_sites, "No active site available in XX0000"
    site_id = active_sites[0]["id"]

    # Staff story: deterministic names, no random scratch records per run
    staff_party = _find_or_create_staff_party(owner, "PHAUD116 Staff Primary", "PHAUD116S", "9000001161")
    staff = _find_or_create_salary_staff(owner, staff_party["id"], site_id)

    bank_payload = {
        "bank_name": "PHAUD116 Staff Bank",
        "account_name": "PHAUD116 Salary Account",
        "account_no": "1160000011",
        "ifsc_code": "SBIN0001160",
        "branch": "HQ",
        "opening_balance": 10000,
        "opening_balance_date": "2027-01-01",
    }
    bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json=bank_payload).json()["account"]

    adv = _req(owner, "POST", "/api/staff-advances", (200, 201), json={
        "advance_date": "2027-01-10",
        "staff_party_id": staff_party["id"],
        "site_id": site_id,
        "amount": 600,
        "is_cash": False,
        "bank_account_id": bank["id"],
        "remarks": "PHAUD116 Jan advance",
    }).json()["advance"]

    _req(owner, "POST", "/api/salary-v2/payroll/run", 200, json={
        "month": "2027-01",
        "staff_ids": [staff["id"]],
        "override_components": {staff["id"]: {"advance_recovery": 400}},
    })
    slips = _req(owner, "GET", "/api/salary-v2/slips", 200, params={
        "month": "2027-01",
        "staff_id": staff["id"],
        "limit": 20,
    }).json()["slips"]
    assert slips, "January slip missing"
    jan_slip = slips[0]

    salary_pay = _req(owner, "POST", "/api/salary-v2/payments", (200, 201), json={
        "slip_id": jan_slip["id"],
        "amount": 700,
        "payment_date": "2027-02-05",
        "payment_mode": "bank",
        "bank_account_id": bank["id"],
        "remarks": "PHAUD116 Feb payout",
    }).json()["payment"]

    refund = _req(owner, "POST", f"/api/staff-advances/{adv['id']}/settle", (200, 201), json={
        "settlement_date": "2027-02-10",
        "amount": 200,
        "settlement_type": "bank_refund",
        "bank_account_id": bank["id"],
        "remarks": "PHAUD116 bank refund",
    }).json()

    # Additional generic cash-only advance -> refund (no bank mutation)
    cash_adv = _req(owner, "POST", "/api/staff-advances", (200, 201), json={
        "advance_date": "2027-01-15",
        "staff_party_id": staff_party["id"],
        "site_id": site_id,
        "amount": 100,
        "is_cash": True,
        "remarks": "PHAUD116 cash advance",
    }).json()["advance"]
    _req(owner, "POST", f"/api/staff-advances/{cash_adv['id']}/settle", (200, 201), json={
        "settlement_date": "2027-01-20",
        "amount": 100,
        "settlement_type": "cash_refund",
        "remarks": "PHAUD116 cash refund",
    })

    # FD/BG coherent story
    fd_bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json={
        "bank_name": "PHAUD116 FD Bank",
        "account_name": "PHAUD116 FD Account",
        "account_no": "1160000022",
        "ifsc_code": "SBIN0001161",
        "branch": "HQ",
        "opening_balance": 5000,
        "opening_balance_date": "2027-01-01",
    }).json()["account"]
    fd = _req(owner, "POST", "/api/fd-bg/fd", (200, 201), json={
        "site_id": site_id,
        "bank_account_id": fd_bank["id"],
        "fd_number": "PHAUD116-FD-1",
        "principal_amount": 2000,
        "start_date": "2027-01-03",
        "maturity_date": "2027-12-31",
    }).json()["fd"]
    bg = _req(owner, "POST", "/api/fd-bg/bg", (200, 201), json={
        "site_id": site_id,
        "bg_number": "PHAUD116-BG-1",
        "bank_account_id": fd_bank["id"],
        "beneficiary_name": "PHAUD116 Beneficiary",
        "bg_amount": 1200,
        "issue_date": "2027-01-04",
        "expiry_date": "2027-08-31",
        "linked_fd_id": fd["id"],
    }).json()["bg"]
    _req(owner, "POST", f"/api/fd-bg/bg/{bg['id']}/charges", (200, 201), json={
        "charge_date": "2027-01-05",
        "charge_type": "COMMISSION",
        "amount": 50,
        "gst_amount": 0,
        "remarks": "PHAUD116 fee",
    })
    _req(owner, "POST", f"/api/fd-bg/bg/{bg['id']}/close", 200)
    fd_close = _req(owner, "POST", f"/api/fd-bg/fd/{fd['id']}/close", (200, 201), json={
        "amount_received": 2100,
        "interest_earned": 100,
        "close_date": "2027-01-10",
        "interest_to_site": True,
    }).json()

    payload = {
        "story": "PHAUD116",
        "company_code": "XX0000",
        "site_id": site_id,
        "staff_party_id": staff_party["id"],
        "staff_id": staff["id"],
        "staff_bank_id": bank["id"],
        "advance_id": adv["id"],
        "jan_slip_id": jan_slip["id"],
        "salary_payment_id": salary_pay["id"],
        "refund_payment_id": refund["payment"]["id"],
        "cash_advance_id": cash_adv["id"],
        "fd_bank_id": fd_bank["id"],
        "fd_id": fd["id"],
        "bg_id": bg["id"],
        "fd_close_cash_movement_id": fd_close["cash_movement"]["id"],
    }
    _json_write(MANIFEST_PATH, payload)
    payload["owner"] = owner
    return payload


def test_staff_story_balances_and_ledgers(ctx):
    # Feature: connected staff lifecycle with frozen expected values
    owner = ctx["owner"]
    advance = _req(owner, "GET", f"/api/staff-advances/{ctx['advance_id']}", 200).json()["advance"]
    assert round(float(advance["remaining_amount"]), 2) == 0.0

    jan_bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ctx["staff_bank_id"],
        "from_date": "2027-01-01",
        "to_date": "2027-01-31",
    }).json()["banks"][0]
    assert round(float(jan_bank["opening_balance"]), 2) == 10000.0
    assert round(float(jan_bank["closing_balance"]), 2) == 9400.0

    feb_bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ctx["staff_bank_id"],
        "from_date": "2027-02-01",
        "to_date": "2027-02-28",
    }).json()["banks"][0]
    assert round(float(feb_bank["opening_balance"]), 2) == 9400.0
    assert round(float(feb_bank["closing_balance"]), 2) == 8900.0

    jan_ledger = _req(owner, "GET", f"/api/ledgers/{ctx['staff_party_id']}", 200, params={
        "from_date": "2027-01-01",
        "to_date": "2027-01-31",
    }).json()["summary"]
    assert round(float(jan_ledger["opening_balance"]), 2) == 0.0
    assert round(float(jan_ledger["total_debit"]), 2) == 1100.0
    assert round(float(jan_ledger["total_credit"]), 2) == 600.0
    assert round(float(jan_ledger["closing_balance"]), 2) == 500.0

    feb_ledger = _req(owner, "GET", f"/api/ledgers/{ctx['staff_party_id']}", 200, params={
        "from_date": "2027-02-01",
        "to_date": "2027-02-28",
    }).json()["summary"]
    assert round(float(feb_ledger["opening_balance"]), 2) == 500.0
    assert round(float(feb_ledger["total_credit"]), 2) == 500.0
    assert round(float(feb_ledger["closing_balance"]), 2) == 0.0


def test_salary_ledger_and_home_kpis_alignment(ctx):
    # Feature: salary ledger + KPI canonical basis alignment
    owner = ctx["owner"]
    salary_ledger = _req(owner, "GET", f"/api/salary-v2/ledger/{ctx['staff_id']}", 200).json()
    assert round(float(salary_ledger["summary"]["outstanding"]), 2) == 0.0
    assert round(float(salary_ledger["summary"]["total_salary_due"]), 2) == 1100.0
    assert round(float(salary_ledger["summary"]["total_paid"]), 2) == 1100.0

    jan_kpi = _req(owner, "GET", "/api/salary-v2/home-kpis", 200, params={
        "staff_id": ctx["staff_id"],
        "site_id": ctx["site_id"],
        "date_from": "2027-01-01",
        "date_to": "2027-01-31",
    }).json()
    assert round(float(jan_kpi["cost_to_company"]), 2) == 1100.0
    assert round(float(jan_kpi["advance_salary"]), 2) == 200.0
    assert round(float(jan_kpi["total_dues"]), 2) == 700.0, "February cash must not settle January as-of dues"

    feb_kpi = _req(owner, "GET", "/api/salary-v2/home-kpis", 200, params={
        "staff_id": ctx["staff_id"],
        "site_id": ctx["site_id"],
        "date_from": "2027-02-01",
        "date_to": "2027-02-28",
    }).json()
    assert round(float(feb_kpi["total_dues"]), 2) == 0.0
    assert round(float(feb_kpi["advance_salary"]), 2) == 0.0
    assert feb_kpi.get("cost_basis", {}).get("basis") == "v2_gross_accrual_plus_explicit_legacy_cash"


def test_fd_bg_lifecycle_and_bank_effects(ctx):
    # Feature: FD/BG linked closure with one principal return + one interest income + one BG expense
    owner = ctx["owner"]

    blocked_close = owner.post(
        f"{BASE_URL}/api/fd-bg/fd/{ctx['fd_id']}/close",
        json={"amount_received": 2100, "interest_earned": 100, "close_date": "2027-01-09", "interest_to_site": True},
        timeout=120,
    )
    assert blocked_close.status_code in (400, 409)

    fd_book = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ctx["fd_bank_id"],
        "from_date": "2027-01-01",
        "to_date": "2027-01-31",
    }).json()["banks"][0]
    assert round(float(fd_book["opening_balance"]), 2) == 5000.0
    assert round(float(fd_book["closing_balance"]), 2) == 5050.0

    fd_detail = _req(owner, "GET", f"/api/fd-bg/fd/{ctx['fd_id']}", 200).json()
    assert round(float(fd_detail["fd"].get("interest_earned", 0)), 2) == 100.0
    cash_rows = [r for r in fd_detail.get("cash_movements", []) if r.get("movement_type") == "closure"]
    assert len(cash_rows) == 1
    assert round(float(cash_rows[0]["amount"]), 2) == 2100.0

    # principal return not income; BG fee should remain expense once
    bg_detail = _req(owner, "GET", f"/api/fd-bg/bg/{ctx['bg_id']}", 200).json()
    assert round(float(bg_detail["bg"].get("total_charges", 0)), 2) == 50.0


def test_negative_contracts_staff_advance_and_salary_edit_guards(ctx):
    # Feature: validation and fail-closed contracts for advances/recovery/slip edits
    owner = ctx["owner"]

    over_settle = owner.post(
        f"{BASE_URL}/api/staff-advances/{ctx['advance_id']}/settle",
        json={
            "settlement_date": "2027-02-11",
            "amount": 1,
            "settlement_type": "bank_refund",
            "bank_account_id": ctx["staff_bank_id"],
            "remarks": "over settle",
        },
        timeout=120,
    )
    assert over_settle.status_code == 409

    missing_type = owner.post(
        f"{BASE_URL}/api/staff-advances/{ctx['advance_id']}/settle",
        json={"settlement_date": "2027-02-10", "amount": 1, "remarks": "bad"},
        timeout=120,
    )
    assert missing_type.status_code == 422

    bad_precision = owner.post(
        f"{BASE_URL}/api/staff-advances/{ctx['advance_id']}/settle",
        json={
            "settlement_date": "2027-02-10",
            "amount": 0.111,
            "settlement_type": "cash_refund",
            "remarks": "bad",
        },
        timeout=120,
    )
    assert bad_precision.status_code in (400, 422)

    before_advance = owner.post(
        f"{BASE_URL}/api/staff-advances/{ctx['cash_advance_id']}/settle",
        json={
            "settlement_date": "2027-01-01",
            "amount": 1,
            "settlement_type": "cash_refund",
            "remarks": "predate",
        },
        timeout=120,
    )
    assert before_advance.status_code == 400

    slip = _req(owner, "GET", f"/api/salary-v2/slips/{ctx['jan_slip_id']}", 200).json()["slip"]
    paid_guard = owner.put(
        f"{BASE_URL}/api/salary-v2/slips/{ctx['jan_slip_id']}",
        json={
            "earnings": [{"name": "Basic", "type": "fixed", "value": 100, "amount": 100}],
            "deductions": slip.get("deductions", []),
            "correction_reason": "guard test",
        },
        timeout=120,
    )
    assert paid_guard.status_code == 409

    advance_deduction_direct_edit = owner.put(
        f"{BASE_URL}/api/salary-v2/slips/{ctx['jan_slip_id']}",
        json={
            "deductions": [{"name": "Advance Recovery", "code": "advance_recovery", "type": "fixed", "value": 450, "amount": 450}],
            "correction_reason": "direct edit attempt",
        },
        timeout=120,
    )
    assert advance_deduction_direct_edit.status_code == 409


def test_checking_endpoints_and_route_contracts(ctx):
    # Feature: checking/open support for staff_advances and salary_slips + route contract probes
    owner = ctx["owner"]

    open_adv = _req(
        owner,
        "POST",
        f"/api/checking/staff_advances/{ctx['advance_id']}/open",
        200,
        json={"page_session_id": "PHAUD116-open-adv"},
    ).json()
    assert "remaining_seconds" in open_adv

    open_slip = _req(
        owner,
        "POST",
        f"/api/checking/salary_slips/{ctx['jan_slip_id']}/open",
        200,
        json={"page_session_id": "PHAUD116-open-slip"},
    ).json()
    assert "remaining_seconds" in open_slip

    # Existing public routes are the product contract. No invented alias is required.
    staff = _req(owner, "GET", f"/api/salary-v2/ledger/{ctx['staff_id']}", 200).json()
    party = _req(owner, "GET", f"/api/ledgers/{ctx['staff_party_id']}", 200).json()
    assert staff["summary"]["closing_balance"] == party["summary"]["closing_balance"] == 0


def test_unauthorized_checker_role_cannot_verify(ctx):
    # Feature: role safety - read-only actor cannot verify checked status
    readonly = login_session("JO2026", "9000000208")
    denied = readonly.post(
        f"{BASE_URL}/api/checking/staff_advances/{ctx['advance_id']}/verify",
        json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "unauthorized test"},
        timeout=120,
    )
    assert denied.status_code == 403


def test_bank_accounts_payload_contract_for_salary_bank_field(ctx):
    # Feature: bank list contract consumed by SalaryBankField
    owner = ctx["owner"]
    payload = _req(owner, "GET", "/api/bank-accounts", 200).json()
    assert "accounts" in payload
    assert any(row.get("id") == ctx["staff_bank_id"] for row in payload["accounts"])
