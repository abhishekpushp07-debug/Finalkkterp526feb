"""Iteration137: targeted security-scope verification for permission hardening gaps."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pymongo
import pytest
from dotenv import dotenv_values
from fastapi import HTTPException
from fastapi.routing import APIRoute

from auth_session_helper import login_session
from access_control import catalog as access_catalog
from access_control.rules import BASELINE, route_policy
from access_control.service import validate_keys


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]
OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"
GC_OWNER_CODE = "GC0001"
GC_OWNER_PHONE = "9000000001"
M122 = Path("/app/test_reports/phaud122_manifest.json")

# Frozen deterministic salary/source IDs from /app/plan/PERMISSION_FIXTURE_138.md
XX_COMPANY_ID = "014a960f-19ad-41ef-9348-f27d67d563a1"
XX_PRIMARY_SLIP_ID = "b8a0619d-3b44-4209-b621-e161c28e44f6"
XX_SECONDARY_SLIP_ID = "add58642-089d-462c-8bab-6a69c8895359"
XX_SALARY_SITE_ID = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
GC_FOREIGN_SLIP_ID = "d5a6b193-a641-4459-a5bb-75b6f5c82f56"
GC_FOREIGN_SITE_ID = "14603a2b-a620-4700-a858-2c0bece7c668"
PRIMARY_STAFF_NAME = "PHAUD116 Staff Primary"
SECONDARY_STAFF_NAME = "PHAUD117 UI Salary Staff"
FOREIGN_STAFF_NAME = "Pooja Engineer"
PRIMARY_GROSS = 1100.0


def _json(response):
    try:
        return response.json()
    except Exception:
        return {"raw": response.text[:500]}


def _request(session, method: str, path: str, **kwargs):
    return session.request(method, f"{BASE_URL}{path}", timeout=90, **kwargs)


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
        )
        if resp.status_code == 200:
            return resp
        if resp.status_code != 409:
            return resp
        latest = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}")
        assert latest.status_code == 200, _json(latest)
        expected_revision = latest.json()["access_revision"]
    return resp


def _set_sites(owner_session, employee_row: dict, site_ids: list[str]):
    approve = _request(
        owner_session,
        "POST",
        "/api/users/approve",
        json={
            "user_id": employee_row["id"],
            "designation_id": employee_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        },
    )
    assert approve.status_code == 200, _json(approve)


def _grant(owner_session, emp_id: str, keys: list[str]):
    current = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}")
    assert current.status_code == 200, _json(current)
    body = current.json()
    saved = _save_access(owner_session, emp_id, body["access_revision"], body.get("role_ids", []), keys)
    assert saved.status_code == 200, _json(saved)


def _salary_scope_fixture() -> dict | None:
    """Deterministic salary/source fixture from frozen plan IDs; no source writes."""
    client = pymongo.MongoClient(MONGO_URL)
    db = client[DB_NAME]
    company = db.companies.find_one({"code": OWNER_CODE}, {"_id": 0, "id": 1})
    if not company or company.get("id") != XX_COMPANY_ID:
        return None

    primary = db.salary_slips.find_one(
        {"company_id": XX_COMPANY_ID, "id": XX_PRIMARY_SLIP_ID},
        {"_id": 0, "id": 1, "staff_name": 1, "month": 1, "gross": 1, "site_costs": 1, "is_locked": 1, "updated_at": 1, "revision": 1},
    )
    secondary = db.salary_slips.find_one(
        {"company_id": XX_COMPANY_ID, "id": XX_SECONDARY_SLIP_ID},
        {"_id": 0, "id": 1, "staff_name": 1, "month": 1, "gross": 1, "site_costs": 1, "is_locked": 1, "updated_at": 1, "revision": 1},
    )
    foreign = db.salary_slips.find_one(
        {"id": GC_FOREIGN_SLIP_ID},
        {"_id": 0, "id": 1, "company_id": 1, "staff_name": 1, "site_costs": 1},
    )

    if not primary or not secondary or not foreign:
        return None

    primary_sites = {row.get("site_id") for row in primary.get("site_costs", []) if row.get("site_id")}
    secondary_sites = {row.get("site_id") for row in secondary.get("site_costs", []) if row.get("site_id")}
    if primary_sites != {XX_SALARY_SITE_ID} or secondary_sites != {XX_SALARY_SITE_ID}:
        return None
    if foreign.get("company_id") == XX_COMPANY_ID:
        return None
    foreign_sites = {row.get("site_id") for row in foreign.get("site_costs", []) if row.get("site_id")}
    if GC_FOREIGN_SITE_ID not in foreign_sites:
        return None

    xx_sites = [s["id"] for s in db.sites.find({"company_id": XX_COMPANY_ID}, {"_id": 0, "id": 1})]
    other_xx_site = next((sid for sid in xx_sites if sid != XX_SALARY_SITE_ID), None)
    if not other_xx_site:
        return None

    return {
        "company_id": XX_COMPANY_ID,
        "salary_site": XX_SALARY_SITE_ID,
        "other_xx_site": other_xx_site,
        "primary": primary,
        "secondary": secondary,
        "foreign": foreign,
        "foreign_slip_id": GC_FOREIGN_SLIP_ID,
    }


@pytest.fixture(scope="module")
def owner_session():
    # Module: owner-only grant/site-scope setup and restoration.
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    # Module: real RBAC126 employee requests with live auth.
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def employee_state(owner_session):
    users = _request(owner_session, "GET", "/api/users")
    assert users.status_code == 200, _json(users)
    employee = next((u for u in users.json().get("users", []) if u.get("phone") == EMP_PHONE), None)
    assert employee, "RBAC126 employee user row missing"
    assert employee.get("designation_id"), "Employee designation_id required for reversible approve-based scope updates"

    current = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}")
    assert current.status_code == 200, _json(current)
    body = current.json()

    snapshot = {
        "emp_id": employee["id"],
        "role_ids": body.get("role_ids", []),
        "direct_permission_keys": body.get("direct_permission_keys", []),
        "access_revision": body["access_revision"],
        "assigned_site_ids": list(employee.get("assigned_site_ids", [])),
        "designation_id": employee.get("designation_id"),
    }

    reset = _save_access(owner_session, employee["id"], body["access_revision"], [], [])
    assert reset.status_code == 200, _json(reset)

    yield {"emp_id": employee["id"], "user_row": employee, "snapshot": snapshot}

    latest = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}")
    assert latest.status_code == 200, _json(latest)
    restored = _save_access(
        owner_session,
        employee["id"],
        latest.json()["access_revision"],
        snapshot["role_ids"],
        snapshot["direct_permission_keys"],
    )
    assert restored.status_code == 200, _json(restored)

    refreshed_users = _request(owner_session, "GET", "/api/users")
    assert refreshed_users.status_code == 200, _json(refreshed_users)
    employee_now = next((u for u in refreshed_users.json().get("users", []) if u.get("phone") == EMP_PHONE), None)
    assert employee_now, "RBAC126 employee disappeared"
    _set_sites(owner_session, employee_now, snapshot["assigned_site_ids"])


def test_01_route_baseline_matches_reviewed_snapshot_with_no_review_required_in_baseline():
    # Module: static route baseline integrity (exact method/template inventory).
    assert len(BASELINE) == 650
    assert BASELINE['POST /api/source-actions/{module}/{record_id}']['permission'] == 'audit.history.view'
    assert BASELINE['GET /api/global-audit/effects']['permission'] == 'audit.history.view'
    assert all(identity.count(" ") == 1 for identity in BASELINE)
    assert all(not row.get("review_required") for row in BASELINE.values())


def test_02_catalog_route_coverage_matches_snapshot_and_unreviewed_zero(owner_session):
    # Module: runtime catalog reports exact coverage and no pending review-required routes.
    catalog = _request(owner_session, "GET", "/api/access-control/catalog")
    assert catalog.status_code == 200, _json(catalog)
    body = catalog.json()
    rc = body["route_coverage"]
    assert rc["total"] == len(BASELINE)
    assert rc["unreviewed"] == 0
    assert rc["protected"] > 0
    assert all(not row.get("review_required") for row in body.get("permissions", []))


def test_03_structural_new_routes_cannot_inherit_public_or_grants_and_validate_keys_blocks_unreviewed():
    # Module: pure-function route policy + key validation contracts.
    async def _health_post_probe():
        return {"ok": True}

    async def _new_business_probe():
        return {"ok": True}

    health_post_route = APIRoute(path="/api/health", endpoint=_health_post_probe, methods=["POST"])
    business_route = APIRoute(path="/api/security-scope-probe", endpoint=_new_business_probe, methods=["GET"])

    post_policy = route_policy(health_post_route, "POST")
    get_policy = route_policy(business_route, "GET")

    assert post_policy["kind"] == "business"
    assert post_policy.get("review_required") is True
    assert post_policy["permission"].startswith("unreviewed.route_")

    assert get_policy["kind"] == "business"
    assert get_policy.get("review_required") is True
    assert get_policy["permission"].startswith("unreviewed.route_")

    key = "unreviewed.synthetic.view"
    access_catalog.CATALOG[key] = {"review_required": True}
    try:
        with pytest.raises(HTTPException) as exc:
            validate_keys([key])
        assert exc.value.status_code == 409
    finally:
        access_catalog.CATALOG.pop(key, None)


def test_04_public_health_method_isolation_real_api():
    # Module: existing public GET endpoints should not make other methods public.
    import requests

    anon = requests.Session()
    ready = anon.get(f"{BASE_URL}/api/readyz", timeout=30)
    assert ready.status_code in (200, 503), _json(ready)

    health_post = anon.post(f"{BASE_URL}/api/health", timeout=30)
    assert health_post.status_code in (401, 403, 405), _json(health_post)


def test_05_salary_create_vs_approve_edit_split_for_lock_unlock(owner_session, employee_session, employee_state):
    # Module: lock requires approve, unlock requires edit (not create).
    emp_id = employee_state["emp_id"]
    slip_id = str(uuid4())

    _grant(owner_session, emp_id, ["finance.salary.create"])
    create_lock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/lock")
    create_unlock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/unlock")
    assert create_lock.status_code == 403, _json(create_lock)
    assert create_unlock.status_code == 403, _json(create_unlock)

    _grant(owner_session, emp_id, ["finance.salary.approve"])
    approve_lock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/lock")
    approve_unlock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/unlock")
    assert approve_lock.status_code == 404, _json(approve_lock)
    assert approve_unlock.status_code == 403, _json(approve_unlock)

    _grant(owner_session, emp_id, ["finance.salary.edit"])
    edit_lock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/lock")
    edit_unlock = _request(employee_session, "POST", f"/api/salary-v2/slips/{slip_id}/unlock")
    assert edit_lock.status_code == 403, _json(edit_lock)
    assert edit_unlock.status_code == 404, _json(edit_unlock)


def test_06_other_create_permissions_cannot_execute_semantic_overrides(owner_session, employee_session, employee_state):
    # Module: create permissions cannot call convert/rate-change/quick-complete/review actions.
    emp_id = employee_state["emp_id"]

    _grant(owner_session, emp_id, ["operations.challan.create"])
    challan = _request(
        employee_session,
        "POST",
        f"/api/challans/{uuid4()}/convert-to-bill",
        json={"bill_date": "2029-01-01", "due_date": "2029-01-15"},
    )
    assert challan.status_code == 403, _json(challan)

    _grant(owner_session, emp_id, ["finance.loan.create"])
    loan_rate = _request(
        employee_session,
        "POST",
        f"/api/loans-v2/{uuid4()}/rate-changes",
        json={"date": "2029-01-01", "interest_rate": 18.5, "reason": "rbac-separation"},
    )
    assert loan_rate.status_code == 403, _json(loan_rate)

    _grant(owner_session, emp_id, ["operations.site_transfer.create"])
    transfer = _request(employee_session, "POST", f"/api/site-transfers/{uuid4()}/quick-complete")
    assert transfer.status_code == 403, _json(transfer)

    _grant(owner_session, emp_id, ["finance.roznamcha.create"])
    check_create = _request(employee_session, "POST", f"/api/roznamcha/expenses/{uuid4()}/check")
    assert check_create.status_code == 403, _json(check_create)

    _grant(owner_session, emp_id, ["finance.roznamcha.approve"])
    check_approve = _request(employee_session, "POST", f"/api/roznamcha/expenses/{uuid4()}/check")
    assert check_approve.status_code == 404, _json(check_approve)


def test_07_cross_tenant_existing_salary_slip_stays_404_even_with_approve(owner_session, employee_session, employee_state):
    # Module: real foreign-tenant source IDs must not leak through lock/unlock.
    fixture = _salary_scope_fixture()
    if not fixture or not fixture.get("foreign_slip_id"):
        pytest.fail("Frozen salary fixture missing: expected GC0001 foreign slip/id linkage")

    _grant(owner_session, employee_state["emp_id"], ["finance.salary.approve", "finance.salary.edit"])
    foreign_id = fixture["foreign_slip_id"]
    lock = _request(employee_session, "POST", f"/api/salary-v2/slips/{foreign_id}/lock")
    unlock = _request(employee_session, "POST", f"/api/salary-v2/slips/{foreign_id}/unlock")
    assert lock.status_code == 404, _json(lock)
    assert unlock.status_code == 404, _json(unlock)


def test_08_out_of_scope_salary_lock_is_403_and_source_unchanged(owner_session, employee_session, employee_state):
    # Module: actual in-tenant slip with non-allowed allocation must reject lock and remain unchanged.
    fixture = _salary_scope_fixture()
    if not fixture:
        pytest.fail("Frozen salary fixture missing for out-of-scope lock check")

    target = fixture["primary"]
    restricted_site = fixture["other_xx_site"]
    company_id = fixture["company_id"]
    emp_row = employee_state["user_row"]

    _set_sites(owner_session, emp_row, [restricted_site])
    _grant(owner_session, employee_state["emp_id"], ["finance.salary.approve"])

    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    before = mongo.salary_slips.find_one({"company_id": company_id, "id": target["id"]}, {"_id": 0})
    assert before is not None
    audit_before_v2 = mongo.audit_logs.count_documents(
        {
            "company_id": company_id,
            "module_name": "salary",
            "record_id": target["id"],
            "audit_version": 2,
        }
    )
    audit_before_legacy = mongo.audit_logs.count_documents(
        {
            "company_id": company_id,
            "entity_type": "salary_slip",
            "entity_id": target["id"],
            "$or": [{"audit_version": {"$exists": False}}, {"audit_version": {"$ne": 2}}],
        }
    )

    denied = _request(employee_session, "POST", f"/api/salary-v2/slips/{target['id']}/lock")
    assert denied.status_code == 403, _json(denied)

    after = mongo.salary_slips.find_one({"company_id": company_id, "id": target["id"]}, {"_id": 0})
    audit_after_v2 = mongo.audit_logs.count_documents(
        {
            "company_id": company_id,
            "module_name": "salary",
            "record_id": target["id"],
            "audit_version": 2,
        }
    )
    audit_after_legacy = mongo.audit_logs.count_documents(
        {
            "company_id": company_id,
            "entity_type": "salary_slip",
            "entity_id": target["id"],
            "$or": [{"audit_version": {"$exists": False}}, {"audit_version": {"$ne": 2}}],
        }
    )
    assert after == before
    assert audit_after_v2 == audit_before_v2
    assert audit_after_legacy == audit_before_legacy


def test_09_site_restricted_salary_export_filters_rows_and_blocks_unauthorized_site(owner_session, employee_session, employee_state):
    # Module: salary.view+salary.export scoped export behavior + legacy payroll/report fail-closed checks.
    fixture = _salary_scope_fixture()
    if not fixture:
        pytest.fail("Frozen salary fixture missing for export assertions")

    allowed_site = fixture["salary_site"]
    wrong_site = fixture["other_xx_site"]
    primary = fixture["primary"]
    secondary = fixture["secondary"]

    _set_sites(owner_session, employee_state["user_row"], [allowed_site])
    _grant(owner_session, employee_state["emp_id"], ["finance.salary.view", "finance.salary.export"])

    scoped_export = _request(employee_session, "GET", "/api/salary-v2/export/salary-register")
    assert scoped_export.status_code == 200, _json(scoped_export)
    assert scoped_export.headers.get("content-type", "").startswith("text/csv")
    csv_body = scoped_export.text
    assert PRIMARY_STAFF_NAME in csv_body
    assert SECONDARY_STAFF_NAME in csv_body
    assert FOREIGN_STAFF_NAME not in csv_body
    assert "1100" in csv_body

    bad_site = _request(employee_session, "GET", "/api/salary-v2/export/salary-register", params={"site_id": wrong_site})
    assert bad_site.status_code == 403, _json(bad_site)

    _set_sites(owner_session, employee_state["user_row"], [wrong_site])
    out_of_scope_export = _request(employee_session, "GET", "/api/salary-v2/export/salary-register")
    assert out_of_scope_export.status_code == 200, _json(out_of_scope_export)
    assert PRIMARY_STAFF_NAME not in out_of_scope_export.text
    assert SECONDARY_STAFF_NAME not in out_of_scope_export.text

    legacy_salary = _request(employee_session, "GET", "/api/salary-v2/reports/salary-register")
    legacy_reports = _request(employee_session, "GET", "/api/reports/bill-register")
    # Iteration139 replaces the temporary blanket block with actual row scope.
    # A default-scope list is usable but cannot contain the inaccessible source.
    assert legacy_salary.status_code == 200, _json(legacy_salary)
    assert PRIMARY_STAFF_NAME not in legacy_salary.text
    assert SECONDARY_STAFF_NAME not in legacy_salary.text
    explicit_wrong = _request(employee_session, "GET", "/api/salary-v2/reports/salary-register", params={"site_id": fixture["salary_site"]})
    assert explicit_wrong.status_code == 403, _json(explicit_wrong)
    assert legacy_reports.status_code == 403, _json(legacy_reports)

    owner_export = _request(owner_session, "GET", "/api/salary-v2/export/salary-register")
    assert owner_export.status_code == 200, _json(owner_export)
    assert owner_export.headers.get("content-type", "").startswith("text/csv")
    assert PRIMARY_STAFF_NAME in owner_export.text
    assert SECONDARY_STAFF_NAME in owner_export.text
    assert FOREIGN_STAFF_NAME not in owner_export.text


def test_10_source_export_needs_matching_source_view_even_with_other_report_views(owner_session, employee_session, employee_state):
    # Module: delegated source guard exactness (unrelated report view must not pass).
    assert M122.exists(), f"Missing manifest {M122}"
    m122 = json.loads(M122.read_text(encoding="utf-8"))
    loan_id = m122["ids"]["loan_id"]
    loan_site_id = m122["ids"].get("loan_site_id")
    if loan_site_id:
        _set_sites(owner_session, employee_state["user_row"], [loan_site_id])

    _grant(owner_session, employee_state["emp_id"], ["reports.loan_interest.export", "reports.bank_book.view"])
    unrelated = _request(
        employee_session,
        "GET",
        "/api/source-reports/loan-interest/export",
        params={"from_date": "2029-01-01", "to_date": "2029-01-31", "loan_id": loan_id},
    )
    assert unrelated.status_code == 403, _json(unrelated)

    _grant(owner_session, employee_state["emp_id"], ["reports.loan_interest.export", "reports.loan_interest.view"])
    allowed = _request(
        employee_session,
        "GET",
        "/api/source-reports/loan-interest/export",
        params={"from_date": "2029-01-01", "to_date": "2029-01-31", "loan_id": loan_id},
    )
    assert allowed.status_code == 200, _json(allowed)
    assert allowed.headers.get("content-type", "").startswith("text/csv")
