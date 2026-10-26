"""Iteration123: Expanded V2 loan regression (public PHAUD122/123 + pure source-contract checks)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException
from pydantic import ValidationError

from auth_session_helper import login_session
from loan_models import DisbReq, PayReq
from loan_positions import calculate_position, validate_timeline
from transaction_queries import site_scope


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")

LENDER_ID = "4ae9836b-6dcd-4da9-aa06-af12eb44437d"
STORY_BANK_ID = "3654f536-c0eb-4ec6-8ef6-90a3233bee10"
WRONG_BANK_ID = "4d4ac66e-5497-48e4-95eb-92c9934a7247"
SITE_ID = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"

PHAUD122_MANIFEST = Path("/app/test_reports/phaud122_manifest.json")
PHAUD123_MANIFEST = Path("/app/test_reports/phaud123_manifest.json")


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:800]}"
    return res


@pytest.fixture(scope="module")
def owner_xx0000() -> requests.Session:
    # Module: no new auth provisioning; reuse existing XX0000 owner credential.
    return login_session("XX0000", "1")


def _find_loan_by_name(rows: list[dict], name: str) -> dict:
    found = [r for r in rows if (r.get("loan_name") or "") == name]
    assert found, f"Loan '{name}' not found"
    # latest by created_at desc due list endpoint ordering
    return found[0]


def _contains_exact_credit_or_debit(source_totals: dict, amount: float) -> bool:
    for value in (source_totals or {}).values():
        if not isinstance(value, dict):
            continue
        credit = round(float(value.get("credit", 0) or 0), 2)
        debit = round(float(value.get("debit", 0) or 0), 2)
        target = round(amount, 2)
        if credit == target or debit == -target:
            return True
    return False


def test_01_public_phaud123_ui_roundtrip_persisted_with_exact_ids(owner_xx0000):
    # Module: public UI-written journey (create/draw/prepay/repay/refund/close) invariants.
    closed = _req(owner_xx0000, "GET", "/api/loans-v2", 200, params={"status": "closed", "search": "PHAUD123 UI round-trip"}).json()["loans"]
    loan = _find_loan_by_name(closed, "PHAUD123 UI round-trip")

    assert loan["lender_party_id"] == LENDER_ID
    assert loan["site_id"] == SITE_ID
    assert loan["status"] == "closed"
    assert loan.get("closed_date") == "2029-03-04"

    loan_id = loan["id"]
    detail = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-03-04"}).json()
    position = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-03-04"}).json()

    stats = position["stats"]
    assert round(float(stats["principal_outstanding"]), 2) == 0.00
    assert round(float(stats["interest_accrued_total"]), 2) == 0.00
    assert round(float(stats["interest_accrued_unpaid"]), 2) == 0.00
    assert round(float(stats["prepaid_interest"]), 2) == 0.00
    assert round(float(stats["interest_paid_total"]), 2) == 0.00
    assert detail["status"] == "closed"

    disb = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json()["disbursements"]
    assert len(disb) == 1
    assert disb[0]["date"] == "2029-03-01"
    assert round(float(disb[0]["amount"]), 2) == 100.00
    assert disb[0]["bank_account_id"] == STORY_BANK_ID

    payments = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json()["payments"]
    assert any(p.get("event_type") == "payment" and round(float(p["allocation_interest"]), 2) == 10.00 for p in payments)
    assert any(p.get("event_type") == "payment" and round(float(p["allocation_principal"]), 2) == 100.00 for p in payments)
    refund_rows = [p for p in payments if p.get("event_type") == "interest_refund"]
    assert len(refund_rows) == 1
    assert round(float(refund_rows[0]["amount_total"]), 2) == -10.00
    assert refund_rows[0].get("bank_account_id") == STORY_BANK_ID
    assert refund_rows[0].get("source_payment_id")

    page1 = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "payments", "limit": 2}).json()
    assert page1["entries"]
    if page1.get("next_cursor"):
        page2 = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "payments", "limit": 2, **page1["next_cursor"]}).json()
        assert {r["id"] for r in page1["entries"]}.isdisjoint({r["id"] for r in page2["entries"]})

    story_bank = _req(owner_xx0000, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": STORY_BANK_ID,
        "from_date": "2029-01-01",
        "to_date": "2029-03-31",
    }).json()["banks"][0]
    assert round(float(story_bank["closing_balance"]), 2) == 9900.00

    payload = {
        "story": "PHAUD123-ui-closed-loop",
        "company_code": "XX0000",
        "loan": {
            "id": loan_id,
            "name": loan["loan_name"],
            "status": loan["status"],
            "closed_date": loan.get("closed_date"),
            "lender_party_id": loan.get("lender_party_id"),
            "site_id": loan.get("site_id"),
        },
        "bank": {"id": STORY_BANK_ID, "closing_balance": round(float(story_bank["closing_balance"]), 2)},
        "position_as_of_2029_03_04": {
            "principal_outstanding": round(float(stats["principal_outstanding"]), 2),
            "interest_accrued_total": round(float(stats["interest_accrued_total"]), 2),
            "interest_accrued_unpaid": round(float(stats["interest_accrued_unpaid"]), 2),
            "prepaid_interest": round(float(stats["prepaid_interest"]), 2),
        },
    }
    # Readonly regression must compare frozen evidence, never rewrite its oracle.
    assert PHAUD123_MANIFEST.exists()
    assert json.loads(PHAUD123_MANIFEST.read_text(encoding="utf-8")) == payload


def test_02_public_phaud122_variance_confirmed_no_rewrite(owner_xx0000):
    # Module: preserve historical PHAUD122 variance and source conservation evidence.
    assert PHAUD122_MANIFEST.exists(), "Expected existing /app/test_reports/phaud122_manifest.json"
    manifest = json.loads(PHAUD122_MANIFEST.read_text(encoding="utf-8"))
    loan_id = manifest["ids"]["loan_id"]

    jan = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-01-31"}).json()
    feb = _req(owner_xx0000, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-02-16"}).json()
    assert round(float(jan["stats"]["interest_accrued_total"]), 2) == 31.00
    assert round(float(jan["stats"]["prepaid_interest"]), 2) == 69.00
    assert round(float(jan["stats"]["principal_outstanding"]), 2) == 1000.00
    assert round(float(feb["stats"]["interest_accrued_total"]), 2) == 38.50
    assert round(float(feb["stats"]["prepaid_interest"]), 2) == 61.50

    story_bank = _req(owner_xx0000, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": STORY_BANK_ID,
        "from_date": "2029-01-01",
        "to_date": "2029-02-28",
    }).json()["banks"][0]
    wrong_bank = _req(owner_xx0000, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": WRONG_BANK_ID,
        "from_date": "2029-01-01",
        "to_date": "2029-02-28",
    }).json()["banks"][0]

    assert round(float(story_bank["closing_balance"]), 2) == 9900.00
    assert _contains_exact_credit_or_debit(wrong_bank.get("source_totals", {}), 61.50)


def _base_loan(**overrides):
    loan = {
        "id": "loan-pure-1",
        "company_id": "co-pure-1",
        "start_date": "2029-01-01",
        "principal_amount": 1000.0,
        "principal_basis": "drawdowns",
        "interest_rate": 36.5,
        "interest_frequency": "MONTHLY",
        "day_count_convention": "ACTUAL/365",
        "interest_contract_version": 2,
        "tenure_months": 2,
    }
    loan.update(overrides)
    return loan


def _base_sources(**overrides):
    src = {
        "draws": [{"date": "2029-01-01", "amount": 1000.0}],
        "payments": [],
        "rates": [],
        "overrides": [],
        "schedules": [
            {"id": "loan-pure-1:2029-01-01", "period_start_date": "2029-01-01", "period_end_date": "2029-01-31"},
            {"id": "loan-pure-1:2029-02-01", "period_start_date": "2029-02-01", "period_end_date": "2029-02-28"},
        ],
    }
    src.update(overrides)
    return src


def test_03_targeted_future_prepay_does_not_settle_older_due():
    # Module: targeted-prepay segregation contract.
    loan = _base_loan(id="loan-pure-1")
    sources = _base_sources(
        payments=[
            {
                "date": "2029-01-31",
                "linked_schedule_id": "loan-pure-1:2029-02-01",
                "allocation_interest": 31.0,
                "allocation_principal": 0.0,
                "amount_total": 31.0,
            }
        ]
    )
    pos = calculate_position(loan, sources, "2029-01-31")
    jan = next(r for r in pos["schedule"] if r["period_start_date"] == "2029-01-01")
    assert round(float(jan["interest_accrued"]), 2) == 31.00
    assert round(float(jan["interest_earned_covered"]), 2) == 0.00
    assert round(float(pos["stats"]["interest_due_unpaid"]), 2) == 31.00
    assert round(float(pos["stats"]["prepaid_interest"]), 2) == 31.00


def test_04_dated_override_does_not_rewrite_earlier_asof():
    # Module: override effective-date chronology contract.
    loan = _base_loan(id="loan-pure-2")
    sources = _base_sources(
        schedules=[
            {"id": "loan-pure-2:2029-01-01", "period_start_date": "2029-01-01", "period_end_date": "2029-01-31"},
            {"id": "loan-pure-2:2029-02-01", "period_start_date": "2029-02-01", "period_end_date": "2029-02-28"},
        ],
        overrides=[
            {
                "id": "ovr-1",
                "schedule_id": "loan-pure-2:2029-01-01",
                "effective_date": "2029-02-15",
                "amount": 50.0,
            }
        ],
    )
    pre = calculate_position(loan, sources, "2029-02-10")
    post = calculate_position(loan, sources, "2029-02-20")
    jan_pre = next(r for r in pre["schedule"] if r["period_start_date"] == "2029-01-01")
    jan_post = next(r for r in post["schedule"] if r["period_start_date"] == "2029-01-01")
    assert round(float(jan_pre["interest_due_final"]), 2) == 31.00
    assert round(float(jan_post["interest_due_final"]), 2) == 50.00


def test_05_interest_continues_past_tenure_until_asof_horizon():
    # Module: post-tenure accrual horizon contract.
    loan = _base_loan(id="loan-pure-3", start_date="2029-01-15", tenure_months=1)
    sources = {
        "draws": [{"date": "2029-01-15", "amount": 1000.0}],
        "payments": [],
        "rates": [],
        "overrides": [],
        "schedules": [],
    }
    pos = calculate_position(loan, sources, "2029-03-20")
    starts = [r["period_start_date"] for r in pos["schedule"]]
    # Tenure=1 month planned horizon ends in Feb, but schedule still extends to as_of horizon.
    assert "2029-03-01" in starts


def test_06_zero_interest_opening_balance_no_invented_cash():
    # Module: zero-interest opening debt contract.
    loan = _base_loan(
        id="loan-pure-4",
        principal_basis="opening_balance",
        interest_rate=0.0,
        principal_amount=100.0,
        day_count_convention="ACTUAL/360",
    )
    sources = {"draws": [], "payments": [], "rates": [], "overrides": [], "schedules": []}
    pos = calculate_position(loan, sources, "2029-01-31")
    assert round(float(pos["stats"]["principal_outstanding"]), 2) == 100.00
    assert round(float(pos["stats"]["interest_accrued_total"]), 2) == 0.00
    assert round(float(pos["stats"]["interest_paid_total"]), 2) == 0.00
    assert round(float(pos["stats"]["prepaid_interest"]), 2) == 0.00


def test_07_day_count_boundaries_actual360_vs_30_360_exact_values():
    # Module: day-count boundary exactness contract.
    common = {
        "draws": [{"date": "2029-01-01", "amount": 3600.0}],
        "payments": [],
        "rates": [],
        "overrides": [],
        "schedules": [],
    }
    loan_actual360 = _base_loan(id="loan-dc-a", principal_amount=3600.0, interest_rate=10.0, day_count_convention="ACTUAL/360")
    loan_30_360 = _base_loan(id="loan-dc-b", principal_amount=3600.0, interest_rate=10.0, day_count_convention="30/360")

    pos_a = calculate_position(loan_actual360, common, "2029-01-31")
    pos_b = calculate_position(loan_30_360, common, "2029-01-31")
    assert round(float(pos_a["stats"]["interest_accrued_total"]), 2) == 31.00
    assert round(float(pos_b["stats"]["interest_accrued_total"]), 2) == 30.00


def test_08_subpaise_negative_nan_validations_are_rejected_exactly():
    # Module: command-model precision/NaN/negative guards.
    with pytest.raises(ValidationError):
        DisbReq(date="2029-01-01", amount=0.001)
    with pytest.raises(ValidationError):
        DisbReq(date="2029-01-01", amount=-1)
    with pytest.raises(ValidationError):
        PayReq(date="2029-01-01", amount_total=10, allocation_interest=float("nan"), allocation_principal=0)


def test_09_principal_future_prefix_overrepayment_guard_raises_409():
    # Module: timeline funding guard for future-prefix overrepayment.
    loan = _base_loan(id="loan-pure-9")
    sources = {
        "draws": [{"date": "2029-01-10", "amount": 100.0}],
        "payments": [{"date": "2029-01-05", "allocation_principal": 50.0, "allocation_interest": 0.0, "amount_total": 50.0, "linked_schedule_id": ""}],
        "rates": [],
        "overrides": [],
        "schedules": [],
    }
    with pytest.raises(HTTPException) as exc:
        validate_timeline(loan, sources)
    assert exc.value.status_code == 409
    assert "Principal would become negative" in str(exc.value.detail)


def test_10_site_role_isolation_with_in_memory_actors_only():
    # Module: role/company/site isolation using in-memory actor dictionaries.
    owner = {"is_owner": True, "is_admin": True, "assigned_site_ids": ["A"]}
    restricted = {"is_owner": False, "is_admin": False, "assigned_site_ids": ["A"]}
    assert site_scope(owner, "B") == {"site_id": {"$in": ["B"]}}
    with pytest.raises(HTTPException) as exc:
        site_scope(restricted, "B")
    assert exc.value.status_code == 403
    assert site_scope(restricted, None) == {"site_id": {"$in": ["A"]}}


def test_11_after_close_public_writes_rejected_without_preclose_confusion(owner_xx0000):
    # Module: closed-loan write denial contract (public APIs real).
    closed = _req(owner_xx0000, "GET", "/api/loans-v2", 200, params={"status": "closed", "search": "PHAUD123 UI round-trip"}).json()["loans"]
    loan = _find_loan_by_name(closed, "PHAUD123 UI round-trip")
    loan_id = loan["id"]

    d = _req(owner_xx0000, "POST", f"/api/loans-v2/{loan_id}/disbursements", 409, json={"date": "2029-03-05", "amount": 1, "bank_account_id": STORY_BANK_ID, "remarks": "post-close reject"}).json()
    p = _req(owner_xx0000, "POST", f"/api/loans-v2/{loan_id}/payments", 409, json={"date": "2029-03-05", "amount_total": 1, "allocation_principal": 0, "allocation_interest": 1, "bank_account_id": STORY_BANK_ID, "remarks": "post-close reject"}).json()
    r = _req(owner_xx0000, "POST", f"/api/loans-v2/{loan_id}/interest-refunds", 409, json={"date": "2029-03-05", "amount": 1, "reason": "post-close reject", "bank_account_id": STORY_BANK_ID}).json()
    c = _req(owner_xx0000, "POST", f"/api/loans-v2/{loan_id}/close", 409, json={"date": "2029-03-05", "reason": "already closed"}).json()

    details = " ".join(str(x.get("detail", "")) for x in (d, p, r, c))
    assert "Loan must be active" in details


def test_12_by_party_endpoint_active_only_is_intentional(owner_xx0000):
    # Module: active-only repayment picker contract for by-party API.
    rows = _req(owner_xx0000, "GET", f"/api/loans-v2/by-party/{LENDER_ID}", 200).json().get("loans", [])
    assert all(r.get("status") == "active" for r in rows)
    assert all((r.get("loan_name") or "") != "PHAUD123 UI round-trip" for r in rows)
