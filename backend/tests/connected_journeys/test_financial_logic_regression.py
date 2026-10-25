"""Connected Journeys financial logic regression (Iteration 93).

# Modules/features covered:
# - Loans period boundaries + year-leap safety using app function `_period_end`
# - Loan interest math + idempotent source creation for CJ-LOAN-MATH-2026
# - Loan validation negatives and cross-tenant child-endpoint isolation
# - Financial module RBAC for salary-v2, fd-bg, and p2 (read-only user)
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import pymongo
import pytest
import requests
from dotenv import dotenv_values

sys.path.append("/app/backend")
from routers.loans import _period_end  # noqa: E402


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")

XX_OWNER_CODE = "XX0000"
XX_OWNER_PHONE = "1"
GC_OWNER_CODE = "GC0001"
GC_OWNER_PHONE = "9000000001"
GC_READONLY_PHONE = "9000000108"

ALLOW_SETUP = os.environ.get("CJ93_ALLOW_SETUP", "0") == "1"

TAG = "CJ-LOAN-MATH-2026"
# Preserve the old, deliberately corrupted baseline loan as failure evidence.
# A fresh deterministic post-fix loan proves the SAME immutable arithmetic;
# negative probes now must reject without changing this record.
LOAN_NAME = f"{TAG}-POST-FIX"
PROJECT_NAME = f"{TAG}-PROJECT"
PROJECT_CODE = "CJLM26PRJ"
SITE_NAME = f"{TAG}-SITE"
SITE_CODE = "CJLM26SITE"
LENDER_NAME = f"{TAG}-LENDER"
LENDER_CODE = "CJLM26LEND"
BANK_NAME = f"{TAG}-BANK"
BANK_ACCOUNT_NAME = f"{TAG}-ACCOUNT"
BANK_ACCOUNT_NO = "123456789012"
BANK_IFSC = "SBIN0001234"

REMARK_PRINCIPAL = f"{TAG}-PRINCIPAL-2026-01-16"
REMARK_INTEREST = f"{TAG}-INTEREST-2026-01-31"
REMARK_NEGATIVE_PROBE = f"{TAG}-NEGATIVE-PROBE"


def _d2(v: Any) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    s = _session()
    res = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": company_code, "phone": phone},
        timeout=120,
    )
    assert res.status_code == 200, f"login failed {company_code}/{phone}: {res.status_code} {res.text[:250]}"
    token = res.json()["token"]
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _req(s: requests.Session, method: str, path: str, expected: int | tuple[int, ...] | None = None, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    if expected is not None:
        exp = expected if isinstance(expected, tuple) else (expected,)
        assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected {exp}, body={r.text[:500]}"
    return r


def _mongo_db():
    env = dotenv_values("/app/backend/.env")
    client = pymongo.MongoClient(env["MONGO_URL"])
    return client[env["DB_NAME"]]


@dataclass
class Evidence:
    scenario: str
    expected: Any
    actual: Any
    status: str


def _record(ctx: dict[str, Any], scenario: str, expected: Any, actual: Any, passed: bool):
    ctx["evidence"].append(Evidence(scenario=scenario, expected=expected, actual=actual, status="PASS" if passed else "FAIL").__dict__)


def _find_exact(items: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    exact = [x for x in items if x.get("name") == name]
    return exact[0] if exact else None


def _get_or_create_project(ctx: dict[str, Any]) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    projects = _req(owner, "GET", "/api/projects?page=1&limit=500", 200).json().get("projects", [])
    exact = _find_exact(projects, PROJECT_NAME)
    if exact:
        return exact
    if not ALLOW_SETUP:
        pytest.skip("CJ93_ALLOW_SETUP=0 and deterministic project missing")
    payload = {
        "name": PROJECT_NAME,
        "code": PROJECT_CODE,
        "description": "Deterministic project for loan math regression",
        "client_name": "CJ Deterministic",
        "work_order_no": "CJLM26-WO",
        "work_order_value": 0,
        "start_date": "2026-01-01",
        "expected_end_date": "2026-12-31",
    }
    created = _req(owner, "POST", "/api/projects", (200, 201), json=payload).json()["project"]
    return created


def _get_or_create_site(ctx: dict[str, Any], project_id: str) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    sites = _req(owner, "GET", "/api/sites?page=1&limit=500", 200).json().get("sites", [])
    exact = [s for s in sites if s.get("name") == SITE_NAME and s.get("project_id") == project_id]
    if exact:
        return exact[0]
    if not ALLOW_SETUP:
        pytest.skip("CJ93_ALLOW_SETUP=0 and deterministic site missing")
    payload = {
        "project_id": project_id,
        "name": SITE_NAME,
        "code": SITE_CODE,
        "address": "Deterministic Regression Site",
        "is_office": False,
    }
    created = _req(owner, "POST", "/api/sites", (200, 201), json=payload).json()["site"]
    return created


def _get_or_create_party(ctx: dict[str, Any], site_id: str) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    # Ensure dynamic party-types defaults are seeded for this tenant.
    _req(owner, "GET", "/api/party-types", 200)
    parties = _req(owner, "GET", "/api/parties?limit=500", 200).json().get("data", [])
    exact = [p for p in parties if p.get("name") == LENDER_NAME and p.get("party_type") == "lender"]
    if exact:
        return exact[0]
    if not ALLOW_SETUP:
        pytest.skip("CJ93_ALLOW_SETUP=0 and deterministic lender party missing")
    payload = {
        "party_type": "lender",
        "name": LENDER_NAME,
        "code": LENDER_CODE,
        "phone": "9000011111",
        "email": "cj-loan-lender@example.com",
        "address": "Deterministic Lender Address",
        "gstin": None,
        "pan": None,
        "bank_name": None,
        "bank_account_no": None,
        "bank_ifsc": None,
        "opening_balance": 0,
        "opening_balance_type": "cr",
        "assigned_site_id": site_id,
        "security_deposit_amount": 0,
    }
    created = _req(owner, "POST", "/api/parties", (200, 201), json=payload).json()["party"]
    return created


def _get_or_create_bank(ctx: dict[str, Any]) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    accounts = _req(owner, "GET", "/api/bank-accounts?page=1&limit=500", 200).json().get("accounts", [])
    exact = [a for a in accounts if a.get("bank_name") == BANK_NAME and a.get("account_name") == BANK_ACCOUNT_NAME]
    if exact:
        return exact[0]
    if not ALLOW_SETUP:
        pytest.skip("CJ93_ALLOW_SETUP=0 and deterministic bank account missing")
    payload = {
        "bank_name": BANK_NAME,
        "account_name": BANK_ACCOUNT_NAME,
        "account_no": BANK_ACCOUNT_NO,
        "ifsc_code": BANK_IFSC,
        "branch": "Deterministic Branch",
        "opening_balance": 0,
        "opening_balance_date": "2026-01-01",
    }
    created = _req(owner, "POST", "/api/bank-accounts", (200, 201), json=payload).json()["account"]
    return created


def _get_or_create_loan(ctx: dict[str, Any]) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    loans = _req(owner, "GET", "/api/loans-v2", 200).json().get("loans", [])
    exact = [l for l in loans if l.get("loan_name") == LOAN_NAME]
    if exact:
        return _req(owner, "GET", f"/api/loans-v2/{exact[0]['id']}", 200).json()

    if not ALLOW_SETUP:
        pytest.skip("CJ93_ALLOW_SETUP=0 and deterministic loan missing")

    project = _get_or_create_project(ctx)
    site = _get_or_create_site(ctx, project["id"])
    party = _get_or_create_party(ctx, site["id"])
    bank = _get_or_create_bank(ctx)

    payload = {
        "lender_type": "PARTY",
        "lender_party_id": party["id"],
        "loan_name": LOAN_NAME,
        "start_date": "2026-01-01",
        "principal_amount": 100000,
        "interest_rate": 12,
        "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY",
        "day_count_convention": "ACTUAL/365",
        "tenure_months": 3,
        "site_id": site["id"],
        "bank_account_id": bank["id"],
        "notes": TAG,
    }
    created = _req(owner, "POST", "/api/loans-v2", (200, 201), json=payload).json()["loan"]
    return _req(owner, "GET", f"/api/loans-v2/{created['id']}", 200).json()


def _find_payment(payments: list[dict[str, Any]], *, dt: str, amount_total: float, alloc_interest: float, alloc_principal: float, remarks: str) -> dict[str, Any] | None:
    for p in payments:
        if (
            p.get("date") == dt
            and _d2(p.get("amount_total", 0)) == _d2(amount_total)
            and _d2(p.get("allocation_interest", 0)) == _d2(alloc_interest)
            and _d2(p.get("allocation_principal", 0)) == _d2(alloc_principal)
            and (p.get("remarks") or "") == remarks
        ):
            return p
    return None


def _ensure_payment(
    ctx: dict[str, Any],
    loan_id: str,
    *,
    dt: str,
    amount_total: float,
    alloc_interest: float,
    alloc_principal: float,
    remarks: str,
) -> dict[str, Any]:
    owner = ctx["xx_owner"]
    existing = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])
    hit = _find_payment(
        existing,
        dt=dt,
        amount_total=amount_total,
        alloc_interest=alloc_interest,
        alloc_principal=alloc_principal,
        remarks=remarks,
    )
    if hit:
        return hit

    if not ALLOW_SETUP:
        pytest.skip(f"CJ93_ALLOW_SETUP=0 and required payment missing: {remarks}")

    payload = {
        "date": dt,
        "amount_total": amount_total,
        "allocation_interest": alloc_interest,
        "allocation_principal": alloc_principal,
        "remarks": remarks,
    }
    created = _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments", (200, 201), json=payload).json()["payment"]
    return created


@pytest.fixture(scope="module")
def ctx() -> dict[str, Any]:
    xx_owner = _login(XX_OWNER_CODE, XX_OWNER_PHONE)
    gc_owner = _login(GC_OWNER_CODE, GC_OWNER_PHONE)
    gc_readonly = _login(GC_OWNER_CODE, GC_READONLY_PHONE)

    xx_me = _req(xx_owner, "GET", "/api/auth/me", 200).json()
    gc_me = _req(gc_owner, "GET", "/api/auth/me", 200).json()
    readonly_me = _req(gc_readonly, "GET", "/api/auth/me", 200).json()

    return {
        "xx_owner": xx_owner,
        "gc_owner": gc_owner,
        "gc_readonly": gc_readonly,
        "xx_me": xx_me,
        "gc_me": gc_me,
        "readonly_me": readonly_me,
        "db": _mongo_db(),
        "evidence": [],
    }


def test_period_end_calendar_edges():
    expected = {
        "monthly": date(2026, 1, 31),
        "quarterly": date(2026, 3, 31),
        "half_yearly": date(2026, 6, 30),
        "yearly": date(2026, 12, 31),
    }
    assert _period_end(date(2026, 1, 1), "MONTHLY") == expected["monthly"]
    assert _period_end(date(2026, 1, 1), "QUARTERLY") == expected["quarterly"]
    assert _period_end(date(2026, 1, 1), "HALF_YEARLY") == expected["half_yearly"]
    assert _period_end(date(2026, 1, 1), "YEARLY") == expected["yearly"]


def test_period_end_yearly_leap_boundary_rule_explicit():
    """Boundary rule: from 2024-02-29 yearly period must end at 2025-02-28 (inclusive)."""
    got = _period_end(date(2024, 2, 29), "YEARLY")
    assert got == date(2025, 2, 28)


def test_cj_loan_math_fixed_expected_values_and_idempotent_sources(ctx):
    owner = ctx["xx_owner"]
    db = ctx["db"]
    xx_company_id = ctx["xx_me"]["company"]["id"]

    loan = _get_or_create_loan(ctx)
    loan_id = loan["id"]

    _ensure_payment(
        ctx,
        loan_id,
        dt="2026-01-16",
        amount_total=25000,
        alloc_interest=0,
        alloc_principal=25000,
        remarks=REMARK_PRINCIPAL,
    )
    _ensure_payment(
        ctx,
        loan_id,
        dt="2026-01-31",
        amount_total=400,
        alloc_interest=400,
        alloc_principal=0,
        remarks=REMARK_INTEREST,
    )

    # DB read-only idempotency verification: exact source rows must not duplicate on rerun.
    p1 = list(
        db.loan_payments_v2.find(
            {
                "company_id": xx_company_id,
                "loan_id": loan_id,
                "remarks": REMARK_PRINCIPAL,
                "date": "2026-01-16",
                "amount_total": 25000,
                "allocation_interest": 0,
                "allocation_principal": 25000,
            },
            {"_id": 0, "id": 1},
        )
    )
    p2 = list(
        db.loan_payments_v2.find(
            {
                "company_id": xx_company_id,
                "loan_id": loan_id,
                "remarks": REMARK_INTEREST,
                "date": "2026-01-31",
                "amount_total": 400,
                "allocation_interest": 400,
                "allocation_principal": 0,
            },
            {"_id": 0, "id": 1},
        )
    )

    schedule_resp = _req(owner, "GET", f"/api/loans-v2/{loan_id}/schedule", 200).json()
    rows = schedule_resp.get("schedule", [])
    by_start = {x["period_start_date"]: x for x in rows}

    jan = by_start.get("2026-01-01")
    feb = by_start.get("2026-02-01")
    mar = by_start.get("2026-03-01")

    expected = {
        "periods": [
            ("2026-01-01", "2026-01-31"),
            ("2026-02-01", "2026-02-28"),
            ("2026-03-01", "2026-03-31"),
        ],
        "jan_interest": "887.67",
        "feb_interest": "690.41",
        "mar_interest": "764.38",
        "jan_interest_paid": "400.00",
        "jan_unpaid": "487.67",
        "loan_interest_due_unpaid": "1942.46",
        "idempotent_source_counts": {REMARK_PRINCIPAL: 1, REMARK_INTEREST: 1},
    }

    loan_latest = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200).json()

    actual = {
        "periods": [(r.get("period_start_date"), r.get("period_end_date")) for r in rows[:3]],
        "jan_interest": str(_d2((jan or {}).get("interest_due_final", -1))),
        "feb_interest": str(_d2((feb or {}).get("interest_due_final", -1))),
        "mar_interest": str(_d2((mar or {}).get("interest_due_final", -1))),
        "jan_interest_paid": str(_d2((jan or {}).get("interest_paid", 0))),
        "jan_unpaid": str(_d2(_d2((jan or {}).get("interest_due_final", 0)) - _d2((jan or {}).get("interest_paid", 0)))),
        "loan_interest_due_unpaid": str(_d2(loan_latest.get("stats", {}).get("interest_due_unpaid", -1))),
        "idempotent_source_counts": {REMARK_PRINCIPAL: len(p1), REMARK_INTEREST: len(p2)},
        "schedule_count": len(rows),
    }

    passed = (
        actual["periods"] == expected["periods"]
        and actual["jan_interest"] == expected["jan_interest"]
        and actual["feb_interest"] == expected["feb_interest"]
        and actual["mar_interest"] == expected["mar_interest"]
        and actual["jan_interest_paid"] == expected["jan_interest_paid"]
        and actual["jan_unpaid"] == expected["jan_unpaid"]
        and actual["loan_interest_due_unpaid"] == expected["loan_interest_due_unpaid"]
        and actual["idempotent_source_counts"] == expected["idempotent_source_counts"]
        and actual["schedule_count"] == 3
    )

    _record(ctx, "loan_math_fixed_expected_values", expected, actual, passed)
    assert passed, f"Loan math mismatch. expected={expected} actual={actual}"


def test_loan_negative_zero_and_allocation_validation(ctx):
    owner = ctx["xx_owner"]
    loan = _get_or_create_loan(ctx)
    loan_id = loan["id"]

    before_payments = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])
    before_disb = _req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json().get("disbursements", [])

    probes = {
        "payment_negative": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            expected=None,
            json={"date": "2026-02-01", "amount_total": -10, "allocation_interest": 0, "allocation_principal": 0, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "payment_zero": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            expected=None,
            json={"date": "2026-02-01", "amount_total": 0, "allocation_interest": 0, "allocation_principal": 0, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "disb_negative": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/disbursements",
            expected=None,
            json={"date": "2026-02-01", "amount": -1, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "disb_zero": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/disbursements",
            expected=None,
            json={"date": "2026-02-01", "amount": 0, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "alloc_mismatch": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            expected=None,
            json={"date": "2026-02-02", "amount_total": 100, "allocation_interest": 100, "allocation_principal": 100, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "date_before_start": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            expected=None,
            json={"date": "2025-12-31", "amount_total": 1, "allocation_interest": 1, "allocation_principal": 0, "remarks": REMARK_NEGATIVE_PROBE},
        ),
        "principal_overpayment": _req(
            owner,
            "POST",
            f"/api/loans-v2/{loan_id}/payments",
            expected=None,
            json={"date": "2026-02-03", "amount_total": 200000, "allocation_interest": 0, "allocation_principal": 200000, "remarks": REMARK_NEGATIVE_PROBE},
        ),
    }

    after_payments = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])
    after_disb = _req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json().get("disbursements", [])

    expected_status = {
        "payment_negative": (400, 422),
        "payment_zero": (400, 422),
        "disb_negative": (400, 422),
        "disb_zero": (400, 422),
        "alloc_mismatch": (400, 422),
        "date_before_start": (400, 422),
        "principal_overpayment": (400, 422),
    }
    actual = {k: v.status_code for k, v in probes.items()}
    mutation = {
        "payments_before": len(before_payments),
        "payments_after": len(after_payments),
        "disbursements_before": len(before_disb),
        "disbursements_after": len(after_disb),
    }
    passed = all(actual[k] in expected_status[k] for k in expected_status) and mutation["payments_before"] == mutation["payments_after"] and mutation["disbursements_before"] == mutation["disbursements_after"]

    _record(
        ctx,
        "loan_negative_zero_allocation_validation",
        {"status_expectations": {k: list(v) for k, v in expected_status.items()}, "no_mutation": True},
        {"status_actual": actual, "mutation": mutation},
        passed,
    )
    assert passed, f"Validation/mutation failure: actual={actual}, mutation={mutation}"


def test_loan_invalid_update_inputs_validated(ctx):
    owner = ctx["xx_owner"]
    loan = _get_or_create_loan(ctx)
    loan_id = loan["id"]

    original = {
        "interest_rate": loan.get("interest_rate"),
        "interest_frequency": loan.get("interest_frequency"),
        "tenure_months": loan.get("tenure_months"),
    }

    bad = _req(
        owner,
        "PUT",
        f"/api/loans-v2/{loan_id}",
        expected=None,
        json={"interest_rate": -5, "interest_frequency": "WEEKLY", "tenure_months": -2, "notes": TAG},
    )

    # Restore baseline if invalid update was wrongly accepted.
    if bad.status_code in (200, 201):
        _req(
            owner,
            "PUT",
            f"/api/loans-v2/{loan_id}",
            200,
            json={
                "interest_rate": original["interest_rate"],
                "interest_frequency": original["interest_frequency"],
                "tenure_months": original["tenure_months"],
                "notes": TAG,
            },
        )

    passed = bad.status_code in (400, 422)
    _record(
        ctx,
        "loan_invalid_update_validation",
        {"status": [400, 422]},
        {"status": bad.status_code, "body": bad.text[:220]},
        passed,
    )
    assert passed, f"Invalid loan update unexpectedly accepted: {bad.status_code}"


def test_cross_tenant_child_endpoints_and_override_isolation(ctx):
    xx_owner = ctx["xx_owner"]
    gc_owner = ctx["gc_owner"]
    loan = _get_or_create_loan(ctx)
    loan_id = loan["id"]

    schedule_rows = _req(xx_owner, "GET", f"/api/loans-v2/{loan_id}/schedule", 200).json().get("schedule", [])
    assert schedule_rows, "Expected deterministic XX loan schedule to exist"
    jan = [s for s in schedule_rows if s.get("period_start_date") == "2026-01-01"][0]
    jan_id = jan["id"]
    jan_val = _d2(jan.get("interest_due_final", 0))

    probe_paths = [
        f"/api/loans-v2/{loan_id}",
        f"/api/loans-v2/{loan_id}/schedule",
        f"/api/loans-v2/{loan_id}/payments",
        f"/api/loans-v2/{loan_id}/disbursements",
        f"/api/loans-v2/{loan_id}/audit",
    ]
    probe_results = {}
    for p in probe_paths:
        r = _req(gc_owner, "GET", p, expected=None)
        probe_results[p] = {"status": r.status_code, "body_snippet": r.text[:180]}

    override = _req(
        gc_owner,
        "PATCH",
        f"/api/loans-v2/{loan_id}/schedule/{jan_id}",
        expected=None,
        json={"interest_due_override": float(jan_val), "reason": "unauthorized-probe"},
    )

    jan_after = [
        s for s in _req(xx_owner, "GET", f"/api/loans-v2/{loan_id}/schedule", 200).json().get("schedule", [])
        if s.get("id") == jan_id
    ][0]
    unchanged = _d2(jan_after.get("interest_due_final", 0)) == jan_val

    passed = all(v["status"] == 404 for v in probe_results.values()) and override.status_code == 404 and unchanged
    _record(
        ctx,
        "cross_tenant_child_read_and_override_isolation",
        {"all_read_status": 404, "override_status": 404, "unchanged": True},
        {
            "read_probes": probe_results,
            "override_status": override.status_code,
            "override_body": override.text[:220],
            "schedule_unchanged": unchanged,
        },
        passed,
    )
    assert passed, "Cross-tenant isolation failure detected"


def test_financial_module_readonly_rbac(ctx):
    readonly = ctx["gc_readonly"]
    readonly_me = ctx["readonly_me"]

    perms = set(readonly_me.get("user", {}).get("permissions", []))
    manage_like = sorted([p for p in perms if "manage" in p or p.endswith("_create")])

    staff_probe = _req(
        readonly,
        "POST",
        "/api/salary-v2/staff",
        expected=None,
        json={
            "name": "CJ RBAC Probe",
            "phone": "9000099999",
            "designation": "Probe",
            "salary_type": "monthly",
            "base_salary": 10000,
            "site_allocations": [],
            "masters_party_id": "NONEXISTENT-CJ-LOAN-MATH-2026",
        },
    )
    payroll_probe = _req(
        readonly,
        "POST",
        "/api/salary-v2/payroll/run",
        expected=None,
        json={"month": "2026-13", "staff_ids": []},
    )
    fd_probe = _req(
        readonly,
        "POST",
        "/api/fd-bg/fd",
        expected=None,
        json={
            "site_id": "UNKNOWN-CJ-SITE",
            "bank_account_id": "UNKNOWN-CJ-BANK",
            "fd_number": "CJ93-RBAC-PROBE-FD",
            "principal_amount": 100,
            "start_date": "2026-02-01",
            "maturity_date": "2026-03-01",
        },
    )
    p2_probe = _req(
        readonly,
        "POST",
        "/api/p2/deals",
        expected=None,
        json={
            "deal_date": "2026-02-01",
            "counterparty_party_id": "UNKNOWN-CJ-PARTY",
            "bill_amount": 100,
            "commission_type": "PERCENT",
            "commission_rate_or_amount": 3,
        },
    )

    expected = {
        "salary_staff_post": 403,
        "salary_payroll_post": 403,
        "fd_post": 403,
        "p2_deal_post": 403,
        "contains_no_manage_permissions": True,
    }
    actual = {
        "salary_staff_post": staff_probe.status_code,
        "salary_payroll_post": payroll_probe.status_code,
        "fd_post": fd_probe.status_code,
        "p2_deal_post": p2_probe.status_code,
        "contains_no_manage_permissions": len(manage_like) == 0,
        "manage_like_permissions_found": manage_like,
    }
    passed = (
        actual["salary_staff_post"] == 403
        and actual["salary_payroll_post"] == 403
        and actual["fd_post"] == 403
        and actual["p2_deal_post"] == 403
        and actual["contains_no_manage_permissions"] is True
    )
    _record(ctx, "readonly_rbac_financial_modules", expected, actual, passed)
    assert passed, f"Read-only RBAC failure: {actual}"


def test_iteration93_financial_logic_evidence_artifact(ctx):
    out = Path("/app/test_reports/connected_journeys/business/iteration93_financial_logic_evidence.json")
    out.parent.mkdir(parents=True, exist_ok=True)

    passed = sum(1 for e in ctx["evidence"] if e["status"] == "PASS")
    failed = sum(1 for e in ctx["evidence"] if e["status"] == "FAIL")
    payload = {
        "tag": TAG,
        "allow_setup": ALLOW_SETUP,
        "counts": {"passed": passed, "failed": failed, "total": len(ctx["evidence"])},
        "evidence": ctx["evidence"],
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    assert out.exists()
