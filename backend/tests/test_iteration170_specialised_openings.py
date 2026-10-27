"""Iteration 170: specialised opening kinds and settlement flows (manifest-reuse safe)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException

from auth_session_helper import login_session
from loan_positions import calculate_position


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/opening169_specialised_manifest.json")


def _req(session: requests.Session, method: str, path: str, expected, *, json_body=None, params=None):
    headers = {"Idempotency-Key": f"it170-{uuid.uuid4()}"} if method.upper() in {"POST", "PUT", "PATCH", "DELETE"} else None
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, headers=headers, timeout=180)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, (
        f"{method} {path}\nrequest={json.dumps(json_body or {}, ensure_ascii=False)}\n"
        f"status={resp.status_code}\nresponse={resp.text[:1200]}"
    )
    return resp


def _save_manifest(ctx: dict):
    MANIFEST_PATH.write_text(json.dumps({k: v for k, v in ctx.items() if k != "owner"}, indent=2), encoding="utf-8")


@pytest.fixture(scope="module")
def ctx():
    """Module: build/reuse dedicated specialised cohort in XX0000 without touching old opening167 fixture."""
    owner = login_session("XX0000", "1")
    if MANIFEST_PATH.exists():
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        return {**data, "owner": owner, "reuse": True}

    tag = f"IT169SP-{uuid.uuid4().hex[:6]}"

    project = _req(owner, "POST", "/api/projects", (200, 201), json_body={
        "name": f"{tag} Project", "code": f"{tag[-6:].upper()}", "start_date": "2033-01-01"
    }).json()["project"]
    site = _req(owner, "POST", "/api/sites", (200, 201), json_body={
        "project_id": project["id"], "name": f"{tag} Site", "code": f"{tag[-5:].upper()}A",
        "address": "Iteration 170 specialised opening cohort", "is_office": False
    }).json()["site"]

    supplier = _req(owner, "POST", "/api/parties", (200, 201), json_body={
        "party_type": "supplier", "name": f"{tag} Supplier", "code": f"{tag[-6:]}SU",
        "phone": f"93{uuid.uuid4().int % 10**8:08d}", "opening_balance": 0,
        "opening_balance_type": "cr", "assigned_site_id": site["id"],
    }).json()["party"]

    staff_party = _req(owner, "POST", "/api/parties", (200, 201), json_body={
        "party_type": "staff", "name": f"{tag} Staff Party", "code": f"{tag[-6:]}ST",
        "phone": f"94{uuid.uuid4().int % 10**8:08d}", "opening_balance": 0,
        "opening_balance_type": "cr", "assigned_site_id": site["id"],
    }).json()["party"]

    salary_staff = _req(owner, "POST", "/api/salary-v2/staff", (200, 201), json_body={
        "name": f"{tag} Payroll Staff",
        "phone": f"95{uuid.uuid4().int % 10**8:08d}",
        "designation": "Worker",
        "joining_date": "2032-12-01",
        "salary_type": "monthly",
        "base_salary": 0,
        "site_allocations": [{"site_id": site["id"], "allocation_pct": 100, "effective_from": "2033-01-01"}],
        "masters_party_id": staff_party["id"],
        "status": "active",
    }).json()["staff"]

    bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json_body={
        "bank_name": f"{tag} Bank",
        "account_name": f"{tag} Ops",
        "account_no": f"170{uuid.uuid4().int % 10**8:08d}",
        "ifsc_code": "SBIN0001700",
        "branch": "HQ",
        "opening_balance": 0,
        "opening_balance_date": "2033-01-01",
    }).json()["account"]

    lender = _req(owner, "POST", "/api/parties", (200, 201), json_body={
        "party_type": "lender", "name": f"{tag} Lender", "code": f"{tag[-6:]}LE",
        "phone": f"96{uuid.uuid4().int % 10**8:08d}", "opening_balance": 0,
        "opening_balance_type": "cr",
    }).json()["party"]

    loan = _req(owner, "POST", "/api/loans-v2", (200, 201), json_body={
        "lender_type": "PARTY",
        "lender_party_id": lender["id"],
        "loan_name": f"{tag} Loan",
        "start_date": "2033-01-01",
        "principal_amount": 1000,
        "principal_basis": "drawdowns",
        "interest_rate": 0,
        "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY",
        "day_count_convention": "ACTUAL/365",
        "tenure_months": 12,
        "site_id": site["id"],
        "notes": "Iteration 170 specialised opening loan",
    }).json()["loan"]

    payments = _req(owner, "GET", f"/api/loans-v2/{loan['id']}/payments", 200).json().get("payments", [])
    assert payments == []

    state = {
        "tag": tag,
        "project_id": project["id"],
        "site_id": site["id"],
        "supplier_id": supplier["id"],
        "staff_party_id": staff_party["id"],
        "salary_staff_id": salary_staff["id"],
        "bank_id": bank["id"],
        "loan_id": loan["id"],
        "openings": {},
        "settlements": {},
    }
    _save_manifest(state)
    return {**state, "owner": owner, "reuse": False}


def _create_and_post_opening(owner: requests.Session, payload: dict, label: str, ctx: dict, failures: list[dict]):
    if ctx["openings"].get(label):
        _req(owner, "GET", f"/api/opening-balances/{ctx['openings'][label]}", 200)
        return
    try:
        created = _req(owner, "POST", "/api/opening-balances", (200, 201), json_body=payload).json()["entry"]
        posted = _req(owner, "POST", f"/api/opening-balances/{created['id']}/post", 200, json_body={"confirmed": True}).json()["entry"]
        assert posted["status"] == "posted"
        ctx["openings"][label] = created["id"]
    except AssertionError as exc:
        failures.append({"label": label, "request": payload, "error": str(exc)})


def _bank_balance(owner: requests.Session, bank_id: str, to_date: str) -> float:
    row = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id, "from_date": "2033-01-01", "to_date": to_date
    }).json()["banks"][0]
    return float(row.get("closing_balance", 0) or 0)


def test_01_create_and_post_specialised_openings(ctx):
    """Module: create/post bank + loan principal + five specialised opening kinds; attempt independently."""
    owner = ctx["owner"]
    site_id, supplier_id, staff_id, loan_id = ctx["site_id"], ctx["supplier_id"], ctx["salary_staff_id"], ctx["loan_id"]
    tag = ctx["tag"]

    payloads = {
        "bank": {"kind": "bank", "entity_id": ctx["bank_id"], "effective_date": "2033-01-01", "amount": 10000,
                  "direction": "credit", "reference": f"{tag}-BANK", "notes": "Initial cash bridge"},
        "loan": {"kind": "loan", "entity_id": loan_id, "effective_date": "2033-01-01", "amount": 1000,
                  "direction": "credit", "reference": f"{tag}-LOANPRN", "notes": "Principal carry-forward"},
        "supplier_retention": {"kind": "supplier_retention", "entity_id": supplier_id, "site_id": site_id,
                               "effective_date": "2033-01-01", "amount": 100, "direction": "credit",
                               "reference": f"{tag}-RET", "notes": "Retention held opening"},
        "supplier_tax": {"kind": "supplier_tax", "entity_id": supplier_id, "site_id": site_id,
                         "effective_date": "2033-01-01", "amount": 40, "direction": "credit",
                         "reference": f"{tag}-TAX", "notes": "Withholding payable opening"},
        "salary_arrears": {"kind": "salary_arrears", "entity_id": staff_id, "site_id": site_id,
                           "effective_date": "2033-01-01", "amount": 300, "direction": "credit",
                           "reference": f"{tag}-SAL", "notes": "Salary arrears opening"},
        "loan_interest_due": {"kind": "loan_interest_due", "entity_id": loan_id, "effective_date": "2033-01-01",
                              "amount": 200, "direction": "credit", "reference": f"{tag}-LID",
                              "notes": "Prior unpaid interest"},
        "loan_interest_credit": {"kind": "loan_interest_credit", "entity_id": loan_id, "effective_date": "2033-01-01",
                                 "amount": 100, "direction": "credit", "reference": f"{tag}-LIC",
                                 "notes": "Prepaid interest credit"},
    }

    failures = []
    for key in ["bank", "loan", "supplier_retention", "supplier_tax", "salary_arrears", "loan_interest_due", "loan_interest_credit"]:
        _create_and_post_opening(owner, payloads[key], key, ctx, failures)

    _save_manifest(ctx)
    assert not failures, f"opening failures: {json.dumps(failures, indent=2)}"


def test_02_retention_release_then_pay(ctx):
    """Module: retention release/pay workflow; pay-before-release must fail; release is non-cash."""
    owner = ctx["owner"]
    opening_id = ctx["openings"].get("supplier_retention")
    assert opening_id, "supplier_retention opening id missing"

    if ctx["reuse"]:
        position = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200,
                        params={"as_of": "2033-12-31"}).json()
        assert position["retention_held"] == 40
        assert position["payable_now"] == 0
        return

    _req(owner, "POST", f"/api/opening-balances/{opening_id}/verify", (200, 409))

    before_bank = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
    pre_pay = owner.post(f"{BASE_URL}/api/opening-balances/{opening_id}/settlements", json={
        "action": "pay", "date": "2033-01-03", "amount": 60, "bank_account_id": ctx["bank_id"],
        "reference": "RET-PRE", "reason": "Pay before release",
    }, timeout=180)
    assert pre_pay.status_code >= 400, f"expected failure before release, got {pre_pay.status_code} {pre_pay.text[:400]}"

    _req(owner, "POST", f"/api/opening-balances/{opening_id}/settlements", (200, 201), json_body={
        "action": "release", "date": "2033-01-03", "amount": 60,
        "reference": "RET-REL", "reason": "Release held retention",
    })

    after_release_bank = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
    assert round(after_release_bank - before_bank, 2) == 0.0

    position = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200, params={"as_of": "2033-01-03"}).json()
    assert round(float(position.get("retention_held", 0)), 2) == 40.0
    assert round(float(position.get("payable_now", 0)), 2) == 60.0

    _req(owner, "POST", f"/api/opening-balances/{opening_id}/settlements", (200, 201), json_body={
        "action": "pay", "date": "2033-01-03", "amount": 60, "bank_account_id": ctx["bank_id"],
        "reference": "RET-PAY", "reason": "Pay released retention",
    })
    position2 = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200, params={"as_of": "2033-12-31"}).json()
    assert round(float(position2.get("retention_held", 0)), 2) == 40.0
    assert round(float(position2.get("payable_now", 0)), 2) == 0.0


def test_03_tax_remit_flow(ctx):
    """Module: supplier tax remittance reduces withholding due and debits bank once."""
    owner = ctx["owner"]
    opening_id = ctx["openings"].get("supplier_tax")
    assert opening_id, "supplier_tax opening id missing"
    if ctx["reuse"]:
        position = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200,
                        params={"as_of": "2033-12-31"}).json()
        assert position["withholding_due"] == 25
        return
    _req(owner, "POST", f"/api/opening-balances/{opening_id}/verify", (200, 409))

    bank_before = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
    _req(owner, "POST", f"/api/opening-balances/{opening_id}/settlements", (200, 201), json_body={
        "action": "remit", "date": "2033-01-03", "amount": 15, "bank_account_id": ctx["bank_id"],
        "reference": "TAX-REM", "reason": "Tax remittance",
    })
    bank_after = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
    assert round(bank_after - bank_before, 2) == -15.0

    position = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200, params={"as_of": "2033-12-31"}).json()
    assert round(float(position.get("withholding_due", 0)), 2) == 25.0


def test_04_salary_arrears_payment_single_bank_impact(ctx):
    """Module: salary arrears payment updates due/cash and avoids duplicated cash effect."""
    owner = ctx["owner"]
    opening_id = ctx["openings"].get("salary_arrears")
    assert opening_id, "salary_arrears opening id missing"

    before = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200, params={"as_of": "2033-01-02"}).json()
    assert round(float(before.get("remaining", 0)), 2) == 300.0
    assert round(float(before.get("cash_paid", 0)), 2) == 0.0

    if not ctx["reuse"]:
        bank_before = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
        _req(owner, "POST", f"/api/opening-balances/{opening_id}/settlements", (200, 201), json_body={
            "action": "pay", "date": "2033-01-03", "amount": 120, "bank_account_id": ctx["bank_id"],
            "reference": "SAL-PAY", "reason": "Arrears payout",
        })
        bank_after = _bank_balance(owner, ctx["bank_id"], "2033-01-03")
        assert round(bank_after - bank_before, 2) == -120.0

    after = _req(owner, "GET", f"/api/opening-balances/{opening_id}/position", 200, params={"as_of": "2033-12-31"}).json()
    assert round(float(after.get("remaining", 0)), 2) == 180.0
    assert round(float(after.get("cash_paid", 0)), 2) == 120.0
    assert round(float(after.get("new_salary_cost", 0)), 2) == 0.0

    salary_payments = _req(owner, "GET", "/api/salary-v2/payments", 200, params={
        "staff_id": ctx["salary_staff_id"], "date_from": "2033-01-01", "date_to": "2033-12-31", "limit": 200,
    }).json()["payments"]
    hit = [p for p in salary_payments if p.get("slip_id") == opening_id and round(float(p.get("amount", 0)), 2) == 120.0]
    assert len(hit) == 1

    ledger = _req(owner, "GET", f"/api/salary-v2/ledger/{ctx['salary_staff_id']}", 200, params={
        "date_from": "2033-01-01", "date_to": "2033-12-31"
    }).json()["summary"]
    assert round(float(ledger.get("total_paid", 0)), 2) >= 120.0


def test_05_loan_opening_due_and_credit_flows(ctx):
    """Module: loan opening due/credit remain separate; pay/refund updates only expected pools and cash."""
    owner = ctx["owner"]
    due_opening = ctx["openings"].get("loan_interest_due")
    credit_opening = ctx["openings"].get("loan_interest_credit")
    assert due_opening and credit_opening

    if ctx["reuse"]:
        stats = _req(owner, "GET", f"/api/loans-v2/{ctx['loan_id']}/position", 200,
                     params={"as_of": "2033-12-31"}).json()["stats"]
        assert stats["opening_interest_remaining"] == 150
        assert stats["prepaid_interest"] == 60
        assert stats["interest_paid_total"] == 10
        assert stats["interest_accrued_total"] == 0
        return

    bank_before = _bank_balance(owner, ctx["bank_id"], "2033-01-04")
    _req(owner, "POST", f"/api/opening-balances/{due_opening}/settlements", (200, 201), json_body={
        "action": "pay", "date": "2033-01-04", "amount": 50, "bank_account_id": ctx["bank_id"],
        "reference": "LID-P50", "reason": "Pay opening due",
    })

    overpay = owner.post(f"{BASE_URL}/api/opening-balances/{due_opening}/settlements", json={
        "action": "pay", "date": "2033-01-04", "amount": 500, "bank_account_id": ctx["bank_id"],
        "reference": "LID-OVR", "reason": "Overpay should fail",
    }, timeout=180)
    assert overpay.status_code >= 400

    _req(owner, "POST", f"/api/opening-balances/{credit_opening}/settlements", (200, 201), json_body={
        "action": "refund", "date": "2033-01-04", "amount": 40, "bank_account_id": ctx["bank_id"],
        "reference": "LIC-R40", "reason": "Refund prepaid credit",
    })

    over_refund = owner.post(f"{BASE_URL}/api/opening-balances/{credit_opening}/settlements", json={
        "action": "refund", "date": "2033-01-04", "amount": 1000, "bank_account_id": ctx["bank_id"],
        "reference": "LIC-OVR", "reason": "Refund excess should fail",
    }, timeout=180)
    assert over_refund.status_code >= 400

    bank_after = _bank_balance(owner, ctx["bank_id"], "2033-01-04")
    assert round(bank_after - bank_before, 2) == -10.0  # -50 + 40

    due_position = _req(owner, "GET", f"/api/opening-balances/{due_opening}/position", 200, params={"as_of": "2033-12-31"}).json()
    assert round(float(due_position.get("opening_interest_remaining", 0)), 2) == 150.0

    loan_position = _req(owner, "GET", f"/api/loans-v2/{ctx['loan_id']}/position", 200, params={"as_of": "2033-12-31"}).json()["stats"]
    assert round(float(loan_position.get("prepaid_interest", 0)), 2) == 60.0
    assert round(float(loan_position.get("opening_interest_remaining", 0)), 2) == 150.0
    assert round(float(loan_position.get("interest_paid_total", 0)), 2) == 10.0
    assert round(float(loan_position.get("interest_accrued_total", 0)), 2) == 0.0


def test_06_cash_bridge_expected_9795(ctx):
    """Module: cumulative bank bridge after required operations equals expected 9795."""
    owner = ctx["owner"]
    closing = _bank_balance(owner, ctx["bank_id"], "2033-12-31")
    assert round(closing, 2) == 9795.0


def test_07_unit_credit_not_consuming_old_arrears_and_reversal_restore():
    """Module: isolated loan-position unit checks for opening pools behavior."""
    loan = {
        "id": "L1", "company_id": "C1", "start_date": "2033-01-01", "status": "active", "closed_date": None,
        "interest_contract_version": 2, "interest_rate": 0, "interest_frequency": "MONTHLY", "day_count_convention": "ACTUAL/365",
        "principal_amount": 1000, "principal_basis": "opening_balance", "tenure_months": 12,
        "interest_openings": [
            {"source_id": "ODUE", "kind": "loan_interest_due", "effective_date": "2033-01-01", "amount": 200},
            {"source_id": "OCR", "kind": "loan_interest_credit", "effective_date": "2033-01-01", "amount": 100},
        ],
    }
    base_sources = {"draws": [], "payments": [], "rates": [], "overrides": [], "schedules": []}

    pos = calculate_position(loan, base_sources, "2033-12-31")["stats"]
    assert pos["opening_interest_remaining"] == 200
    assert pos["prepaid_interest"] == 100
    assert pos["interest_paid_total"] == 0

    pay_and_reverse = {
        **base_sources,
        "payments": [
            {"id": "P1", "date": "2033-01-05", "amount_total": 60, "allocation_principal": 0, "allocation_interest": 60, "linked_schedule_id": "ODUE"},
            {"id": "R1", "date": "2033-01-06", "amount_total": -60, "allocation_principal": 0, "allocation_interest": -60, "linked_schedule_id": "ODUE", "reverses_payment_id": "P1"},
        ],
    }
    pos2 = calculate_position(loan, pay_and_reverse, "2033-12-31")["stats"]
    assert pos2["opening_interest_remaining"] == 200
    assert pos2["interest_paid_total"] == 0

    with pytest.raises(HTTPException):
        calculate_position(loan, {
            **base_sources,
            "payments": [{"id": "P2", "date": "2033-01-07", "amount_total": 250, "allocation_principal": 0, "allocation_interest": 250, "linked_schedule_id": "ODUE"}],
        }, "2033-12-31")
