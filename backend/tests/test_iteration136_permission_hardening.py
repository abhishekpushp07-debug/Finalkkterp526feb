"""Iteration136: permission hardening contracts for route guards and override semantics."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"
M122 = Path("/app/test_reports/phaud122_manifest.json")


def _json(response):
    try:
        return response.json()
    except Exception:
        return {"raw": response.text[:500]}


def _save_access(owner_session, emp_id, expected_revision, role_ids, direct_keys):
    for _ in range(2):
        resp = owner_session.put(
            f"{BASE_URL}/api/access-control/users/{emp_id}",
            json={
                "role_ids": role_ids,
                "direct_permission_keys": sorted(set(direct_keys)),
                "expected_revision": expected_revision,
                "confirm_super_admin": False,
            },
            timeout=60,
        )
        if resp.status_code == 200:
            return resp
        if resp.status_code != 409:
            return resp
        latest = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
        assert latest.status_code == 200, _json(latest)
        expected_revision = latest.json()["access_revision"]
    return resp


@pytest.fixture(scope="module")
def owner_session():
    # Module: owner access-control writes used for temporary reversible employee grants.
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    # Module: RBAC126 employee runtime checks with unchanged JWT.
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def employee_access(owner_session):
    users = owner_session.get(f"{BASE_URL}/api/access-control/users", params={"search": "RBAC126"}, timeout=60)
    assert users.status_code == 200, _json(users)
    row = next((u for u in users.json().get("users", []) if u.get("phone") == EMP_PHONE), None)
    assert row, users.json()
    emp_id = row["id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert current.status_code == 200, _json(current)
    body = current.json()
    snapshot = {
        "emp_id": emp_id,
        "role_ids": body.get("role_ids", []),
        "direct_permission_keys": body.get("direct_permission_keys", []),
        "access_revision": body["access_revision"],
    }

    # Deterministic start: zero grants for strict negative tests.
    reset = _save_access(owner_session, emp_id, body["access_revision"], [], [])
    assert reset.status_code == 200, _json(reset)

    yield {"emp_id": emp_id, "snapshot": snapshot}

    latest = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert latest.status_code == 200, _json(latest)
    restore = _save_access(
        owner_session,
        emp_id,
        latest.json()["access_revision"],
        snapshot["role_ids"],
        snapshot["direct_permission_keys"],
    )
    assert restore.status_code == 200, _json(restore)


def _grant(owner_session, employee_access, keys):
    emp_id = employee_access["emp_id"]
    now = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert now.status_code == 200, _json(now)
    body = now.json()
    save = _save_access(owner_session, emp_id, body["access_revision"], body.get("role_ids", []), keys)
    assert save.status_code == 200, _json(save)


def test_public_health_endpoints_anonymous_and_method_isolation():
    # Module: public route boundaries for /api/health, /api/readyz, /api/livez.
    import requests

    anon = requests.Session()
    health = anon.get(f"{BASE_URL}/api/health", timeout=30)
    readyz = anon.get(f"{BASE_URL}/api/readyz", timeout=30)
    livez = anon.get(f"{BASE_URL}/api/livez", timeout=30)
    assert health.status_code == 200, _json(health)
    assert readyz.status_code == 200, _json(readyz)
    assert livez.status_code == 200, _json(livez)

    # Different HTTP method must not inherit GET public scope.
    not_inherited = anon.post(f"{BASE_URL}/api/readyz", timeout=30)
    assert not_inherited.status_code in (401, 403, 405), _json(not_inherited)


def test_zero_grants_reject_business_and_override_mutations(owner_session, employee_session, employee_access):
    # Module: zero-access employee must fail business calls and semantic override routes with 403.
    _grant(owner_session, employee_access, [])

    project = employee_session.get(f"{BASE_URL}/api/projects", timeout=60)
    lock = employee_session.post(f"{BASE_URL}/api/salary-v2/slips/{uuid4()}/lock", timeout=60)
    unlock = employee_session.post(f"{BASE_URL}/api/salary-v2/slips/{uuid4()}/unlock", timeout=60)
    loan_rate = employee_session.post(f"{BASE_URL}/api/loans-v2/{uuid4()}/rate-changes", json={"date": "2029-01-01", "interest_rate": 19.5}, timeout=60)
    challan_convert = employee_session.post(f"{BASE_URL}/api/challans/{uuid4()}/convert-to-bill", json={"bill_date": "2029-01-01", "due_date": "2029-01-15"}, timeout=60)
    transfer_quick = employee_session.post(f"{BASE_URL}/api/site-transfers/{uuid4()}/quick-complete", timeout=60)

    assert project.status_code == 403, _json(project)
    assert lock.status_code == 403, _json(lock)
    assert unlock.status_code == 403, _json(unlock)
    assert loan_rate.status_code == 403, _json(loan_rate)
    assert challan_convert.status_code == 403, _json(challan_convert)
    assert transfer_quick.status_code == 403, _json(transfer_quick)


def test_positive_grants_pass_gate_then_fail_as_not_found(owner_session, employee_session, employee_access):
    # Module: direct grants for override permissions should pass guard and then hit 404/validation path.
    keys = [
        "finance.salary.approve",
        "finance.salary.edit",
        "finance.loan.edit",
        "operations.challan.convert",
        "operations.site_transfer.approve",
    ]
    _grant(owner_session, employee_access, keys)

    lock = employee_session.post(f"{BASE_URL}/api/salary-v2/slips/{uuid4()}/lock", timeout=60)
    unlock = employee_session.post(f"{BASE_URL}/api/salary-v2/slips/{uuid4()}/unlock", timeout=60)
    assert lock.status_code == 404, _json(lock)
    assert unlock.status_code == 404, _json(unlock)

    loan_rate = employee_session.post(
        f"{BASE_URL}/api/loans-v2/{uuid4()}/rate-changes",
        json={"date": "2029-01-01", "interest_rate": 18.5, "reason": "contract test"},
        timeout=60,
    )
    challan_convert = employee_session.post(
        f"{BASE_URL}/api/challans/{uuid4()}/convert-to-bill",
        json={"bill_date": "2029-01-01", "due_date": "2029-01-15"},
        timeout=60,
    )
    transfer_quick = employee_session.post(f"{BASE_URL}/api/site-transfers/{uuid4()}/quick-complete", timeout=60)
    assert loan_rate.status_code == 404, _json(loan_rate)
    assert challan_convert.status_code == 404, _json(challan_convert)
    assert transfer_quick.status_code == 404, _json(transfer_quick)


def test_report_export_requires_source_view_permission(owner_session, employee_session, employee_access):
    # Module: export-only cannot read generic report export without matching source view.
    _grant(owner_session, employee_access, ["reports.export.export"])
    denied = employee_session.get(
        f"{BASE_URL}/api/reports/export/excel",
        params={"report_type": "bill-register"},
        timeout=60,
    )
    assert denied.status_code == 403, _json(denied)

    _grant(owner_session, employee_access, ["reports.export.export", "reports.bill_register.view"])
    allowed = employee_session.get(
        f"{BASE_URL}/api/reports/export/excel",
        params={"report_type": "bill-register"},
        timeout=60,
    )
    assert allowed.status_code == 200, _json(allowed)
    ctype = allowed.headers.get("content-type", "")
    assert "application/vnd.openxmlformats" in ctype or "application/octet-stream" in ctype, ctype
    assert len(allowed.content) > 0


def test_source_report_export_requires_view_plus_export(owner_session, employee_session, employee_access):
    # Module: source report export needs same-source view and export (frozen manifest loan id).
    assert M122.exists(), f"Missing manifest {M122}"
    loan_id = json.loads(M122.read_text(encoding="utf-8"))["ids"]["loan_id"]

    _grant(owner_session, employee_access, ["reports.loan_interest.export"])
    no_view = employee_session.get(
        f"{BASE_URL}/api/source-reports/loan-interest/export",
        params={"from_date": "2029-01-01", "to_date": "2029-01-31", "loan_id": loan_id},
        timeout=60,
    )
    assert no_view.status_code == 403, _json(no_view)

    _grant(owner_session, employee_access, ["reports.loan_interest.view", "reports.loan_interest.export"])
    yes = employee_session.get(
        f"{BASE_URL}/api/source-reports/loan-interest/export",
        params={"from_date": "2029-01-01", "to_date": "2029-01-31", "loan_id": loan_id},
        timeout=60,
    )
    assert yes.status_code == 200, _json(yes)
