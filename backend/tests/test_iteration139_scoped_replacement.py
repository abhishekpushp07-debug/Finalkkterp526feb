"""Iteration139 targeted acceptance: scoped salary access + legacy/comprehensive report scoping."""

from __future__ import annotations

import json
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

XX_PRIMARY_SLIP_ID = "b8a0619d-3b44-4209-b621-e161c28e44f6"
XX_SECONDARY_SLIP_ID = "add58642-089d-462c-8bab-6a69c8895359"
GC_FOREIGN_SLIP_ID = "d5a6b193-a641-4459-a5bb-75b6f5c82f56"
XX_SALARY_SITE_ID = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
PRIMARY_STAFF_NAME = "PHAUD116 Staff Primary"
SECONDARY_STAFF_NAME = "PHAUD117 UI Salary Staff"


def _json(response):
    try:
        return response.json()
    except Exception:
        return {"raw": response.text[:600]}


def _request(session, method: str, path: str, expected=None, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    if expected is not None:
        allowed = expected if isinstance(expected, tuple) else (expected,)
        assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:800]}"
    return resp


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
    approve = _request(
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
    return approve


def _grant(owner_session, emp_id: str, keys: list[str]):
    current = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}", expected=200).json()
    saved = _save_access(owner_session, emp_id, current["access_revision"], current.get("role_ids", []), keys)
    assert saved.status_code == 200, _json(saved)


def _catalog_keys(owner_session) -> set[str]:
    body = _request(owner_session, "GET", "/api/access-control/catalog", expected=200).json()
    return {row["key"] for row in body.get("permissions", []) if row.get("key")}


@pytest.fixture(scope="module")
def owner_session():
    # Module: owner-authenticated setup/teardown for reversible RBAC/site assignment checks.
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    # Module: limited actor runtime requests against real preview auth and rate limits.
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def fixture_data(owner_session):
    # Module: deterministic salary/site fixture IDs + party linkage for route sweeps.
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    company = mongo.companies.find_one({"code": OWNER_CODE}, {"_id": 0, "id": 1})
    assert company and company.get("id")

    primary = mongo.salary_slips.find_one({"company_id": company["id"], "id": XX_PRIMARY_SLIP_ID}, {"_id": 0})
    secondary = mongo.salary_slips.find_one({"company_id": company["id"], "id": XX_SECONDARY_SLIP_ID}, {"_id": 0})
    foreign = mongo.salary_slips.find_one({"id": GC_FOREIGN_SLIP_ID}, {"_id": 0, "id": 1, "company_id": 1, "staff_name": 1, "site_costs": 1})

    assert primary and secondary and foreign, "Frozen salary IDs missing"
    assert primary.get("staff_name") == PRIMARY_STAFF_NAME
    assert secondary.get("staff_name") == SECONDARY_STAFF_NAME
    assert XX_SALARY_SITE_ID in {r.get("site_id") for r in primary.get("site_costs", [])}
    assert XX_SALARY_SITE_ID in {r.get("site_id") for r in secondary.get("site_costs", [])}
    assert foreign.get("company_id") != company["id"]

    xx_sites = [s["id"] for s in mongo.sites.find({"company_id": company["id"]}, {"_id": 0, "id": 1})]
    other_site = next((sid for sid in xx_sites if sid != XX_SALARY_SITE_ID), None)
    assert other_site, "Need at least two XX sites for scoped deny checks"

    primary_staff = mongo.salary_staff.find_one({"company_id": company["id"], "id": primary["staff_id"]}, {"_id": 0, "id": 1, "masters_party_id": 1})
    assert primary_staff and primary_staff.get("masters_party_id")

    return {
        "company_id": company["id"],
        "primary": primary,
        "secondary": secondary,
        "foreign": foreign,
        "allowed_site": XX_SALARY_SITE_ID,
        "other_site": other_site,
        "primary_staff_id": primary_staff["id"],
        "party_id": primary_staff["masters_party_id"],
    }


@pytest.fixture(scope="module")
def employee_state(owner_session):
    # Module: snapshot/restore direct grants and assigned sites for RBAC126 employee.
    users = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee = next((u for u in users if u.get("phone") == EMP_PHONE), None)
    assert employee, "RBAC126 employee missing"
    assert employee.get("designation_id"), "Employee designation is required for reversible site assignment"

    current = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()
    snapshot = {
        "emp_id": employee["id"],
        "role_ids": current.get("role_ids", []),
        "direct_permission_keys": current.get("direct_permission_keys", []),
        "access_revision": current["access_revision"],
        "assigned_site_ids": list(employee.get("assigned_site_ids", [])),
        "designation_id": employee.get("designation_id"),
    }

    reset = _save_access(owner_session, employee["id"], current["access_revision"], [], [])
    assert reset.status_code == 200, _json(reset)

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

    refreshed_users = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee_now = next((u for u in refreshed_users if u.get("phone") == EMP_PHONE), None)
    assert employee_now
    _set_sites(owner_session, employee_now, snapshot["assigned_site_ids"])


def _salary_and_report_permissions(keys: set[str]) -> list[str]:
    wanted = set()
    wanted |= {k for k in keys if k.startswith("finance.salary.") and k.endswith(("view", "export", "edit", "delete", "create", "approve"))}
    wanted |= {k for k in keys if k.startswith("reports.") and k.endswith(".view")}
    if "reports.export.export" in keys:
        wanted.add("reports.export.export")
    return sorted(wanted)


def test_01_salary_scope_authorized_routes_return_200_with_expected_rows(owner_session, employee_session, employee_state, fixture_data):
    # Module: salary-v2 list/slip/payment/report/picker endpoints for explicitly assigned site.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])
    keys = _catalog_keys(owner_session)
    _grant(owner_session, employee_state["emp_id"], _salary_and_report_permissions(keys))

    staff = _request(employee_session, "GET", "/api/salary-v2/staff", expected=200).json()
    assert isinstance(staff.get("staff"), list)
    assert any(r.get("id") == fixture_data["primary"]["staff_id"] for r in staff["staff"])

    slips = _request(employee_session, "GET", "/api/salary-v2/slips", expected=200, params={"site_id": fixture_data["allowed_site"], "limit": 100}).json()
    ids = {row["id"] for row in slips.get("slips", [])}
    assert XX_PRIMARY_SLIP_ID in ids
    assert XX_SECONDARY_SLIP_ID in ids
    assert GC_FOREIGN_SLIP_ID not in ids

    _request(employee_session, "GET", f"/api/salary-v2/slips/{XX_PRIMARY_SLIP_ID}", expected=200)
    _request(employee_session, "GET", "/api/salary-v2/payments", expected=200, params={"site_id": fixture_data["allowed_site"], "limit": 100})
    _request(employee_session, "GET", "/api/salary-v2/home-kpis", expected=200, params={"site_id": fixture_data["allowed_site"]})
    _request(employee_session, "GET", f"/api/salary-v2/pending-slips-by-party/{fixture_data['party_id']}", expected=200)
    _request(employee_session, "GET", f"/api/salary-v2/ledger/{fixture_data['primary_staff_id']}", expected=200)
    _request(employee_session, "GET", "/api/salary-v2/reports/catalog", expected=200)
    _request(employee_session, "GET", "/api/salary-v2/dropdown/staff", expected=200, params={"site_id": fixture_data["allowed_site"]})
    _request(employee_session, "GET", "/api/salary-v2/dropdown/months", expected=200)

    report_paths = [
        "/api/salary-v2/reports/salary-register",
        "/api/salary-v2/reports/site-cost-summary",
        "/api/salary-v2/reports/staff-ledger-summary",
        "/api/salary-v2/reports/payment-status",
        "/api/salary-v2/reports/components-breakdown",
        "/api/salary-v2/reports/designation-summary",
        "/api/salary-v2/reports/total-report",
    ]
    for path in report_paths:
        _request(
            employee_session,
            "GET",
            path,
            expected=200,
            params={"site_id": fixture_data["allowed_site"], "date_from": "2029-01-01", "date_to": "2029-12-31"},
        )

    csv = _request(employee_session, "GET", "/api/salary-v2/export/salary-register", expected=200, params={"site_id": fixture_data["allowed_site"]})
    assert csv.headers.get("content-type", "").startswith("text/csv")
    assert PRIMARY_STAFF_NAME in csv.text
    assert SECONDARY_STAFF_NAME in csv.text
    assert fixture_data["foreign"]["staff_name"] not in csv.text


def test_02_wrong_explicit_site_filters_remain_403(owner_session, employee_session, employee_state, fixture_data):
    # Module: explicit out-of-scope site filter must hard-fail instead of broadening query scope.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])
    denied_slips = _request(employee_session, "GET", "/api/salary-v2/slips", expected=403, params={"site_id": fixture_data["other_site"]})
    denied_export = _request(employee_session, "GET", "/api/salary-v2/export/salary-register", expected=403, params={"site_id": fixture_data["other_site"]})
    denied_legacy_report = _request(employee_session, "GET", "/api/reports/bill-register", expected=403, params={"site_id": fixture_data["other_site"]})
    assert denied_slips.status_code == 403 and denied_export.status_code == 403 and denied_legacy_report.status_code == 403


def test_03_out_of_scope_assignment_excludes_protected_salary_rows(owner_session, employee_session, employee_state, fixture_data):
    # Module: assigned-site change to another site must hide protected salary IDs/names/amounts.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["other_site"]])

    slips = _request(employee_session, "GET", "/api/salary-v2/slips", expected=200, params={"limit": 200}).json().get("slips", [])
    ids = {row.get("id") for row in slips}
    payload = json.dumps(slips)
    assert XX_PRIMARY_SLIP_ID not in ids
    assert XX_SECONDARY_SLIP_ID not in ids
    assert PRIMARY_STAFF_NAME not in payload
    assert SECONDARY_STAFF_NAME not in payload
    assert "1100" not in payload

    csv = _request(employee_session, "GET", "/api/salary-v2/export/salary-register", expected=200)
    assert PRIMARY_STAFF_NAME not in csv.text
    assert SECONDARY_STAFF_NAME not in csv.text


def test_04_foreign_or_cross_tenant_slip_ids_are_not_exposed(owner_session, employee_session, employee_state, fixture_data):
    # Module: tenant and site boundaries stay fail-closed for direct salary record lookups.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])
    _request(employee_session, "GET", f"/api/salary-v2/slips/{GC_FOREIGN_SLIP_ID}", expected=404)


def test_05_denied_staff_update_delete_other_site_no_mutation(owner_session, employee_session, employee_state, fixture_data):
    # Module: update/delete on out-of-scope salary staff stays denied and leaves row unchanged.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["other_site"]])
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]

    before = mongo.salary_staff.find_one({"company_id": fixture_data["company_id"], "id": fixture_data["primary_staff_id"]}, {"_id": 0})
    assert before is not None

    upd = _request(
        employee_session,
        "PUT",
        f"/api/salary-v2/staff/{fixture_data['primary_staff_id']}",
        expected=403,
        json={"designation": "UNAUTHORIZED_EDIT"},
    )
    dele = _request(employee_session, "DELETE", f"/api/salary-v2/staff/{fixture_data['primary_staff_id']}", expected=403)
    assert upd.status_code == 403
    assert dele.status_code == 403

    after = mongo.salary_staff.find_one({"company_id": fixture_data["company_id"], "id": fixture_data["primary_staff_id"]}, {"_id": 0})
    assert after == before


def test_06_mixed_staff_payroll_selection_rejected_without_writes(owner_session, employee_session, employee_state, fixture_data):
    # Module: payroll run with mixed in/out-of-scope staff must reject whole batch before writes.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]

    outsider = mongo.salary_staff.find_one(
        {
            "company_id": fixture_data["company_id"],
            "record_type": "staff_master",
            "id": {"$ne": fixture_data["primary_staff_id"]},
            "site_allocations": {"$elemMatch": {"site_id": {"$ne": fixture_data["allowed_site"]}}},
        },
        {"_id": 0, "id": 1},
    )
    if not outsider:
        pytest.skip("No mixed-site salary staff fixture available for full-batch rejection test")

    test_month = "2030-12"
    before_count = mongo.salary_slips.count_documents({"company_id": fixture_data["company_id"], "month": test_month})
    denied = _request(
        employee_session,
        "POST",
        "/api/salary-v2/payroll/run",
        expected=403,
        json={"month": test_month, "staff_ids": [fixture_data["primary_staff_id"], outsider["id"]]},
    )
    after_count = mongo.salary_slips.count_documents({"company_id": fixture_data["company_id"], "month": test_month})
    assert denied.status_code == 403
    assert after_count == before_count


def test_07_owner_vs_limited_same_scope_salary_register_numeric_invariant(owner_session, employee_session, employee_state, fixture_data):
    # Module: owner vs limited actor with identical site scope must match allowed salary row values.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])
    owner_payload = _request(owner_session, "GET", "/api/salary-v2/reports/salary-register", expected=200, params={"site_id": fixture_data["allowed_site"]}).json()
    emp_payload = _request(employee_session, "GET", "/api/salary-v2/reports/salary-register", expected=200, params={"site_id": fixture_data["allowed_site"]}).json()

    owner_rows = {r.get("slip_id"): r for r in owner_payload.get("data", [])}
    emp_rows = {r.get("slip_id"): r for r in emp_payload.get("data", [])}
    assert XX_PRIMARY_SLIP_ID in owner_rows and XX_PRIMARY_SLIP_ID in emp_rows
    assert round(float(owner_rows[XX_PRIMARY_SLIP_ID].get("gross", 0)), 2) == 1100.00
    assert round(float(emp_rows[XX_PRIMARY_SLIP_ID].get("gross", 0)), 2) == 1100.00


def test_08_reports_route_sweep_no_5xx_and_no_unknown_placeholder_export(owner_session, employee_session, employee_state, fixture_data):
    # Module: all legacy+comprehensive GET report routes sweep with scoped actor and deterministic filters.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])

    legacy = [
        "/api/reports/dues-summary",
        "/api/reports/bill-register",
        "/api/reports/payment-register",
        "/api/reports/expense-register",
        "/api/reports/site-profit",
        "/api/reports/party-outstanding",
        "/api/reports/bank-book",
        "/api/reports/checking-summary",
        "/api/reports/challan-register",
    ]

    catalog = _request(employee_session, "GET", "/api/reports/catalog", expected=200).json()
    advanced = []
    for section in catalog.get("sections", []):
        for report in section.get("reports", []):
            endpoint = report.get("endpoint")
            if not endpoint:
                continue
            path = f"/api/reports{endpoint}"
            if "{" in path:
                path = path.replace("{party_id}", fixture_data["party_id"])
            advanced.append(path)

    all_routes = sorted(set(legacy + advanced))
    route_count = len(all_routes)

    probe = []
    params = {
        "site_id": fixture_data["allowed_site"],
        "from_date": "2029-01-01",
        "to_date": "2029-12-31",
        "period": "custom",
        "party_id": fixture_data["party_id"],
    }
    for route in all_routes:
        res = _request(employee_session, "GET", route, params=params)
        probe.append({"route": route, "status": res.status_code})

    with open("/app/test_reports/iteration139_report_sweep_probe.json", "w", encoding="utf-8") as fh:
        json.dump({"route_count": route_count, "routes": probe}, fh, indent=2)

    # Runtime policy baseline, not a guessed screen count. Budget variance is an
    # explicitly retired compatibility route, not an active report to fabricate.
    from pathlib import Path
    policies = json.loads(Path('/app/backend/access_control/route_policies.json').read_text())
    retired = {'/api/reports' + row['endpoint'] for row in catalog.get('retired_reports', [])}
    expected_routes = {key[4:] for key in policies if key.startswith('GET /api/reports/')
        and '/export/' not in key and not key.endswith('/catalog')} - retired
    expected_routes = {path.replace('{party_id}', fixture_data['party_id']) for path in expected_routes}

    fatal = [row for row in probe if row["status"] >= 500]
    assert not fatal, f"Report routes returned 5xx: {fatal[:8]}"
    assert set(all_routes) == expected_routes
    assert catalog['total_reports'] == len(advanced)

    export = _request(
        employee_session,
        "GET",
        "/api/reports/export/financial/summary",
        expected=200,
        params={"format": "csv", "period": "custom", "from_date": "2029-01-01", "to_date": "2029-12-31", "site_id": fixture_data["allowed_site"]},
    )
    assert len(export.content) > 0
    assert "placeholder" not in export.text.lower()
    assert "success" not in export.text.strip().lower()


def test_09_legacy_exports_still_work_with_scoped_data(owner_session, employee_session, employee_state, fixture_data):
    # Module: legacy excel/pdf exports stay functional and remain scoped to assigned site.
    _set_sites(owner_session, employee_state["user_row"], [fixture_data["allowed_site"]])

    excel = _request(employee_session, "GET", "/api/reports/export/excel", expected=200, params={"report_type": "bill-register", "site_id": fixture_data["allowed_site"]})
    assert len(excel.content) > 200
    assert "application/vnd.openxmlformats" in excel.headers.get("content-type", "") or "application/octet-stream" in excel.headers.get("content-type", "")

    pdf = _request(employee_session, "GET", "/api/reports/export/pdf", expected=200, params={"report_type": "dues-summary", "site_id": fixture_data["allowed_site"]})
    assert len(pdf.content) > 200
    assert "application/pdf" in pdf.headers.get("content-type", "")
