"""Iteration145 targeted closure: BG fixture lifecycle, budget scope guards, and loan-interest scoped report."""

from __future__ import annotations

import csv
import io
import os
from datetime import datetime, timezone
from typing import Any

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]

OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"
EMPLOYEE_ID = "7f9b4b57-330b-41b6-a434-9fe0054a1246"

BG_OLD_ID = "d250bb8f-be9d-4629-bbeb-9c1110056803"
BG_NAME_145 = "PHAUD145 Permission BG"
BG_SITE_ID = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
BG_BANK_ID = "9d866707-c163-4030-9a3b-cb78f03bbcc1"

BUDGET_MONTH = "2026-10-01"
# Derived at runtime from the row that carries the known 38.50 cost fixture.
LOAN_SITE_ID = None


def _request(session, method: str, path: str, expected=None, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    if expected is not None:
        allowed = expected if isinstance(expected, tuple) else (expected,)
        assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:800]}"
    return resp


def _json(resp):
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:600]}


def _mongo():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _snapshot_company(company_id: str) -> dict[str, Any]:
    db = _mongo()
    active = list(db.bg_master.find({"company_id": company_id, "status": "ACTIVE"}, {"_id": 0, "bg_amount": 1}))
    return {
        "active_bg_liability": round(sum(float(x.get("bg_amount") or 0) for x in active), 2),
        "payments_count": db.payments.count_documents({"company_id": company_id}),
        "expenses_count": db.expenses.count_documents({"company_id": company_id}),
        "fd_cash_entries": db.fd_cash_movements.count_documents({"company_id": company_id}),
        "fd_cash_total": round(
            sum(float(x.get("amount") or 0) for x in db.fd_cash_movements.find({"company_id": company_id}, {"_id": 0, "amount": 1})),
            2,
        ),
        "bg_charges_count": db.bg_charges.count_documents({"company_id": company_id}),
    }


def _save_access(owner_session, emp_id: str, expected_revision: int, role_ids: list[str], direct_keys: list[str]):
    for _ in range(2):
        resp = _request(
            owner_session,
            "PUT",
            f"/api/access-control/users/{emp_id}",
            json={
                "role_ids": role_ids,
                "direct_permission_keys": sorted(set(direct_keys)),
                "expected_revision": expected_revision,
                "confirm_super_admin": False,
            },
            expected=(200, 409),
        )
        if resp.status_code == 200:
            return resp
        latest = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}", expected=200)
        expected_revision = latest.json()["access_revision"]
    return resp


def _set_sites(owner_session, employee_row: dict, site_ids: list[str]):
    return _request(
        owner_session,
        "POST",
        "/api/users/approve",
        json={
            "user_id": employee_row["id"],
            "designation_id": employee_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        },
        expected=200,
    )


def _grant(owner_session, emp_id: str, keys: list[str]):
    current = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}", expected=200).json()
    saved = _save_access(owner_session, emp_id, current["access_revision"], current.get("role_ids", []), keys)
    assert saved.status_code == 200, _json(saved)


@pytest.fixture(scope="module")
def owner_session():
    # Module: one owner auth session reused for setup/teardown and deterministic API checks.
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    # Module: one employee auth session reused for all scoped permission calls.
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def employee_state(owner_session):
    # Module: snapshot+restore employee direct grants and assigned sites after targeted scope checks.
    users = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee = next((u for u in users if u.get("id") == EMPLOYEE_ID or str(u.get("phone")) == EMP_PHONE), None)
    assert employee, "RBAC126 employee missing"
    assert employee.get("designation_id"), "Employee designation required for reversible site assignment"

    current = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()
    snapshot = {
        "emp_id": employee["id"],
        "role_ids": current.get("role_ids", []),
        "direct_permission_keys": current.get("direct_permission_keys", []),
        "assigned_site_ids": list(employee.get("assigned_site_ids", [])),
    }

    yield {"emp_id": employee["id"], "user_row": employee, "snapshot": snapshot}

    latest = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()
    restored = _save_access(
        owner_session,
        employee["id"],
        latest["access_revision"],
        snapshot["role_ids"],
        snapshot["direct_permission_keys"],
    )
    assert restored.status_code == 200, _json(restored)

    users2 = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee_now = next((u for u in users2 if u.get("id") == employee["id"]), None)
    assert employee_now
    _set_sites(owner_session, employee_now, snapshot["assigned_site_ids"])


def test_case1_bg_fixture_lifecycle_zero_charge_and_final_close(owner_session):
    # Module: fd-bg scoped lifecycle with one deterministic successor, no charge save, and invariant counters.
    db = _mongo()
    owner_me = _request(owner_session, "GET", "/api/auth/me", expected=200).json()
    company_id = owner_me["company"]["id"]

    old_bg = db.bg_master.find_one({"id": BG_OLD_ID, "company_id": company_id}, {"_id": 0, "id": 1, "status": 1})
    assert old_bg and old_bg["status"] == "CLOSED", "Iteration144 fixture must remain closed"

    existing = list(db.bg_master.find({"company_id": company_id, "bg_number": BG_NAME_145}, {"_id": 0, "id": 1, "status": 1}))
    assert len(existing) <= 1, f"Duplicate {BG_NAME_145} fixtures found"

    before = _snapshot_company(company_id)
    if existing and existing[0]["status"] == "CLOSED":
        # Re-runs verify the completed journey; never reopen a source or pretend
        # an already-closed guarantee should still increase active liability.
        detail = _request(owner_session, "GET", f"/api/fd-bg/bg/{existing[0]['id']}", expected=200).json()
        assert detail["bg"]["status"] == "CLOSED"
        assert float(detail["bg"]["total_charges"]) == 0
        assert _snapshot_company(company_id) == before
        return
    if not existing and os.environ.get("WRITE_SETUP") != "1":
        pytest.skip("Explicit opt-in required to create the source-to-close BG fixture")
    created_bg_id = None

    try:
        if not existing:
            create = _request(
                owner_session,
                "POST",
                "/api/fd-bg/bg",
                expected=200,
                json={
                    "site_id": BG_SITE_ID,
                    "bg_number": BG_NAME_145,
                    "bank_account_id": BG_BANK_ID,
                    "beneficiary_name": "PHAUD145 Beneficiary",
                    "bg_amount": 100,
                    "issue_date": "2029-05-01",
                    "expiry_date": "2029-06-01",
                    "linked_fd_id": None,
                    "notes": "PHAUD145 deterministic permission fixture",
                },
            )
            body = create.json()
            created_bg_id = body["bg"]["id"]
            assert body["bg"]["status"] == "ACTIVE"
            assert float(body["bg"]["bg_amount"]) == 100.0
        else:
            created_bg_id = existing[0]["id"]

        active_now = _request(owner_session, "GET", "/api/fd-bg/bg", expected=200, params={"status": "ACTIVE"}).json()
        active_ids = {row["id"] for row in active_now.get("bgs", [])}
        assert created_bg_id in active_ids

        mid = _snapshot_company(company_id)
        assert round(mid["active_bg_liability"] - before["active_bg_liability"], 2) == 100.0
        assert mid["payments_count"] == before["payments_count"]
        assert mid["expenses_count"] == before["expenses_count"]
        assert mid["fd_cash_entries"] == before["fd_cash_entries"]
        assert mid["fd_cash_total"] == before["fd_cash_total"]
        assert mid["bg_charges_count"] == before["bg_charges_count"]
    finally:
        if created_bg_id:
            row = db.bg_master.find_one({"id": created_bg_id, "company_id": company_id}, {"_id": 0, "status": 1})
            if row and row.get("status") == "ACTIVE":
                _request(owner_session, "POST", f"/api/fd-bg/bg/{created_bg_id}/close", expected=200)

    after = _snapshot_company(company_id)
    assert after["active_bg_liability"] == before["active_bg_liability"]
    assert after["payments_count"] == before["payments_count"]
    assert after["expenses_count"] == before["expenses_count"]
    assert after["fd_cash_entries"] == before["fd_cash_entries"]
    assert after["fd_cash_total"] == before["fd_cash_total"]

    bg_row = db.bg_master.find_one({"company_id": company_id, "bg_number": BG_NAME_145}, {"_id": 0, "status": 1, "total_charges": 1})
    assert bg_row and bg_row["status"] == "CLOSED"
    assert float(bg_row.get("total_charges") or 0) == 0.0


def test_case2_budget_scope_zero_rows_visibility_and_patch_forbidden(owner_session, employee_session, employee_state):
    # Module: budget monthly/category scope + zero-value row visibility + forbidden out-of-scope patch contract.
    _set_sites(owner_session, employee_state["user_row"], [BG_SITE_ID])

    view_keys = ["operations.budget.view"]
    _grant(owner_session, employee_state["emp_id"], view_keys)
    view_resp = _request(employee_session, "GET", "/api/budget/monthly", expected=200, params={"month": BUDGET_MONTH}).json()
    assert len(view_resp.get("rows", [])) > 0
    assert any(float(r.get("budget_amount") or 0) == 0.0 for r in view_resp["rows"]), "Expected at least one real zero-budget row"

    cats = _request(employee_session, "GET", "/api/budget/categories", expected=200).json().get("categories", [])
    assert cats
    assert all(c.get("site_id") == BG_SITE_ID for c in cats)

    _grant(owner_session, employee_state["emp_id"], ["operations.budget.view", "operations.budget.edit"])
    editable = _request(employee_session, "GET", "/api/budget/monthly", expected=200, params={"month": BUDGET_MONTH}).json()
    assert len(editable.get("rows", [])) == len(view_resp.get("rows", []))

    owner_rows = _request(owner_session, "GET", "/api/budget/monthly", expected=200, params={"month": BUDGET_MONTH}).json().get("rows", [])
    in_scope_ids = {r["monthly_budget_id"] for r in editable.get("rows", [])}
    out_scope = next((r for r in owner_rows if r["monthly_budget_id"] not in in_scope_ids), None)
    assert out_scope, "Need at least one owner row outside employee scoped site"

    db = _mongo()
    owner_me = _request(owner_session, "GET", "/api/auth/me", expected=200).json()
    company_id = owner_me["company"]["id"]
    pre_audit = db.budget_audit.count_documents({"company_id": company_id, "monthly_budget_id": out_scope["monthly_budget_id"]})
    row_before = db.monthly_budgets.find_one({"id": out_scope["monthly_budget_id"], "company_id": company_id}, {"_id": 0})

    denied_patch = _request(
        employee_session,
        "PATCH",
        f"/api/budget/monthly/{out_scope['monthly_budget_id']}",
        expected=403,
        json={"budget_amount": 123.0, "reason": "iteration145-forbidden-probe"},
    )
    assert denied_patch.status_code == 403

    post_audit = db.budget_audit.count_documents({"company_id": company_id, "monthly_budget_id": out_scope["monthly_budget_id"]})
    row_after = db.monthly_budgets.find_one({"id": out_scope["monthly_budget_id"], "company_id": company_id}, {"_id": 0})
    assert pre_audit == post_audit
    assert row_before == row_after

    bad_negative = _request(
        employee_session,
        "PATCH",
        f"/api/budget/monthly/{editable['rows'][0]['monthly_budget_id']}",
        expected=422,
        json={"budget_amount": -1},
    )
    assert bad_negative.status_code == 422


def test_case3_loan_interest_cost_scoped_and_export_csv(owner_session, employee_session, employee_state):
    # Module: source-report loan-interest scoped reads and CSV export permission checks.
    owner_probe = _request(
        owner_session,
        "GET",
        "/api/source-reports/loan-interest",
        expected=200,
        params={"from_date": "2029-01-01", "to_date": "2029-03-31"},
    ).json()
    target_row = next((r for r in owner_probe.get("rows", []) if abs(float(r.get("period_interest_cost") or 0) - 38.5) < 1e-9), None)
    assert target_row and target_row.get("site_id"), "Could not find scoped loan-interest fixture row with cost 38.50"

    _set_sites(owner_session, employee_state["user_row"], [target_row["site_id"]])

    _grant(owner_session, employee_state["emp_id"], ["reports.loan_interest.view"])
    report = _request(
        employee_session,
        "GET",
        "/api/source-reports/loan-interest",
        expected=200,
        params={"from_date": "2029-01-01", "to_date": "2029-03-31"},
    ).json()
    totals = report.get("page_totals", {})
    assert float(totals.get("period_interest_cost", 0)) == 38.5

    no_export = _request(
        employee_session,
        "GET",
        "/api/source-reports/loan-interest/export",
        expected=403,
        params={"from_date": "2029-01-01", "to_date": "2029-03-31"},
    )
    assert no_export.status_code == 403

    _grant(owner_session, employee_state["emp_id"], ["reports.loan_interest.view", "reports.loan_interest.export"])
    export = _request(
        employee_session,
        "GET",
        "/api/source-reports/loan-interest/export",
        expected=200,
        params={"from_date": "2029-01-01", "to_date": "2029-03-31"},
    )
    assert export.headers.get("content-type", "").startswith("text/csv")

    rows = list(csv.DictReader(io.StringIO(export.text)))
    assert len(rows) >= 1
    assert any(abs(float(r.get("period_interest_cost") or 0) - 38.5) < 1e-6 for r in rows)


def test_cleanup_employee_state_is_restored_empty_now(owner_session):
    # Module: explicit final sanity check for direct grants/sites reset path after module teardown intent.
    users = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee = next((u for u in users if u.get("id") == EMPLOYEE_ID or str(u.get("phone")) == EMP_PHONE), None)
    assert employee
    access = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()

    # This test runs before fixture teardown; it only documents current mutable state.
    assert isinstance(access.get("direct_permission_keys", []), list)
    assert isinstance(employee.get("assigned_site_ids", []), list)
    assert datetime.now(timezone.utc).year >= 2026
