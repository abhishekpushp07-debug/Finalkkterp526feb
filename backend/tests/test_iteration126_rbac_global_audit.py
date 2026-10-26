"""Iteration 126: tenant RBAC and global audit core contracts (public API)."""

from __future__ import annotations

import os
import time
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
EMP_NAME = "RBAC126 Employee"
ROLE_A_NAME = "RBAC126_ROLE_A"
ROLE_B_NAME = "RBAC126_ROLE_B"
MANIFEST = Path("/app/test_reports/rbac126_fixture_manifest.json")


def _json(response):
    try:
        return response.json()
    except Exception:
        return {"raw": response.text[:500]}


def _write_manifest(payload):
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _save_access(owner_session, emp_id, expected_revision, role_ids, direct_keys):
    """Save employee access with one retry for optimistic revision races."""
    for _ in range(2):
        resp = owner_session.put(
            f"{BASE_URL}/api/access-control/users/{emp_id}",
            json={
                "role_ids": role_ids,
                "direct_permission_keys": direct_keys,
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
    """Owner session for access-control/admin checks."""
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    """Approved employee session (non-admin) for permission checks."""
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def owner_and_employee(owner_session):
    """Resolve owner + RBAC126 employee identities from public APIs."""
    users_resp = owner_session.get(f"{BASE_URL}/api/access-control/users", params={"search": "RBAC126"}, timeout=60)
    assert users_resp.status_code == 200, _json(users_resp)
    rows = users_resp.json().get("users", [])
    employee = next((u for u in rows if u.get("phone") == EMP_PHONE or u.get("name") == EMP_NAME), None)
    assert employee, rows

    me_resp = owner_session.get(f"{BASE_URL}/api/auth/me", timeout=60)
    assert me_resp.status_code == 200, _json(me_resp)
    owner_id = me_resp.json()["user"]["id"]
    return {"owner_id": owner_id, "employee_id": employee["id"]}


@pytest.fixture(scope="module", autouse=True)
def reset_employee_access(owner_session, owner_and_employee):
    """Freeze RBAC126 fixture: deterministic start/end state with no residual grants."""
    emp_id = owner_and_employee["employee_id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert current.status_code == 200, _json(current)
    body = current.json()

    # REQUIRED discipline: begin from zero role/direct grants for reusable employee.
    reset = _save_access(owner_session, emp_id, body["access_revision"], [], [])
    assert reset.status_code == 200, _json(reset)

    refreshed = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert refreshed.status_code == 200, _json(refreshed)
    after = refreshed.json()
    assert after.get("role_ids", []) == [], after
    assert after.get("direct_permission_keys", []) == [], after

    _write_manifest({
        "fixture": "iteration126_rbac",
        "employee_phone": EMP_PHONE,
        "employee_id": emp_id,
        "initial_zero_confirmed": True,
    })
    yield

    final_current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert final_current.status_code == 200, _json(final_current)
    final_reset = _save_access(owner_session, emp_id, final_current.json()["access_revision"], [], [])
    assert final_reset.status_code == 200, _json(final_reset)

    final_verify = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert final_verify.status_code == 200, _json(final_verify)
    final_body = final_verify.json()
    assert final_body.get("role_ids", []) == [], final_body
    assert final_body.get("direct_permission_keys", []) == [], final_body

    _write_manifest({
        "fixture": "iteration126_rbac",
        "employee_phone": EMP_PHONE,
        "employee_id": emp_id,
        "initial_zero_confirmed": True,
        "final_zero_confirmed": True,
        "role_names": [ROLE_A_NAME, ROLE_B_NAME],
    })


@pytest.fixture(scope="module")
def role_ids(owner_session):
    """Reuse deterministic RBAC126 roles (create once, then update in-place)."""
    rows = owner_session.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
    assert rows.status_code == 200, _json(rows)
    by_name = {r.get("name"): r for r in rows.json().get("roles", [])}

    if ROLE_A_NAME in by_name:
        role_a = by_name[ROLE_A_NAME]
        update_a = owner_session.put(
            f"{BASE_URL}/api/access-control/roles/{role_a['id']}",
            json={
                "name": ROLE_A_NAME,
                "permission_keys": ["masters.project.view"],
                "expected_revision": role_a.get("revision", 1),
            },
            timeout=60,
        )
        assert update_a.status_code == 200, _json(update_a)
        role_a_id = role_a["id"]
    else:
        create_a = owner_session.post(
            f"{BASE_URL}/api/access-control/roles",
            json={"name": ROLE_A_NAME, "permission_keys": ["masters.project.view"]},
            timeout=60,
        )
        assert create_a.status_code == 200, _json(create_a)
        role_a_id = create_a.json()["id"]

    rows2 = owner_session.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
    assert rows2.status_code == 200, _json(rows2)
    by_name2 = {r.get("name"): r for r in rows2.json().get("roles", [])}
    if ROLE_B_NAME in by_name2:
        role_b = by_name2[ROLE_B_NAME]
        update_b = owner_session.put(
            f"{BASE_URL}/api/access-control/roles/{role_b['id']}",
            json={
                "name": ROLE_B_NAME,
                "permission_keys": ["masters.unit.view", "masters.bank.view"],
                "expected_revision": role_b.get("revision", 1),
            },
            timeout=60,
        )
        assert update_b.status_code == 200, _json(update_b)
        role_b_id = role_b["id"]
    else:
        create_b = owner_session.post(
            f"{BASE_URL}/api/access-control/roles",
            json={"name": ROLE_B_NAME, "permission_keys": ["masters.unit.view", "masters.bank.view"]},
            timeout=60,
        )
        assert create_b.status_code == 200, _json(create_b)
        role_b_id = create_b.json()["id"]

    return {"role_a": role_a_id, "role_b": role_b_id}


# Access control catalog + route-policy contracts
def test_catalog_has_expected_permissions_and_coverage(owner_session):
    resp = owner_session.get(f"{BASE_URL}/api/access-control/catalog", timeout=60)
    assert resp.status_code == 200, _json(resp)
    body = resp.json()
    keys = {row["key"] for row in body["permissions"]}
    assert "masters.project.view" in keys
    assert "masters.unit.view" in keys
    assert "masters.vehicle.view" in keys
    assert body["route_coverage"]["protected"] > 200


def test_auth_vs_permission_status_codes(employee_session):
    unauth = employee_session.get(f"{BASE_URL}/api/projects", headers={"Authorization": ""}, timeout=60)
    assert unauth.status_code == 401, _json(unauth)

    forbidden = employee_session.get(f"{BASE_URL}/api/projects", timeout=60)
    assert forbidden.status_code == 403, _json(forbidden)


def test_new_employee_zero_access_for_business_endpoints(employee_session):
    projects = employee_session.get(f"{BASE_URL}/api/projects", timeout=60)
    units = employee_session.get(f"{BASE_URL}/api/masters/units", timeout=60)
    assert projects.status_code == 403, _json(projects)
    assert units.status_code == 403, _json(units)


# Roles/direct grants union + immediate effect checks
def test_assign_roles_and_direct_grant_then_union_effective(owner_session, employee_session, owner_and_employee, role_ids):
    emp_id = owner_and_employee["employee_id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    assert current.status_code == 200, _json(current)
    rev = current.json()["access_revision"]

    save = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": [role_ids["role_a"], role_ids["role_b"]],
            "direct_permission_keys": ["masters.project.edit"],
            "expected_revision": rev,
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert save.status_code == 200, _json(save)

    # same JWT should reflect immediately
    view_projects = employee_session.get(f"{BASE_URL}/api/projects", timeout=60)
    no_create = employee_session.post(
        f"{BASE_URL}/api/projects",
        json={"name": f"RBAC126-P-{uuid4().hex[:5]}", "code": f"R{uuid4().hex[:3].upper()}"},
        timeout=60,
    )
    assert view_projects.status_code == 200, _json(view_projects)
    assert no_create.status_code == 403, _json(no_create)


def test_role_permission_edit_is_immediate_without_relogin(owner_session, employee_session, role_ids):
    role_list = owner_session.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
    assert role_list.status_code == 200, _json(role_list)
    role_a = next(r for r in role_list.json()["roles"] if r["id"] == role_ids["role_a"])

    add_create = owner_session.put(
        f"{BASE_URL}/api/access-control/roles/{role_ids['role_a']}",
        json={
            "name": role_a["name"],
            "permission_keys": ["masters.project.view", "masters.project.create"],
            "expected_revision": role_a.get("revision", 1),
        },
        timeout=60,
    )
    assert add_create.status_code == 200, _json(add_create)

    created = employee_session.post(
        f"{BASE_URL}/api/projects",
        json={"name": f"RBAC126 Audit Project {uuid4().hex[:5]}", "code": f"R{uuid4().hex[:3].upper()}", "work_order_value": 5000},
        timeout=60,
    )
    assert created.status_code == 200, _json(created)
    project = created.json().get("project", created.json())
    project_id = project["id"]

    updated = employee_session.put(
        f"{BASE_URL}/api/projects/{project_id}",
        json={"name": project["name"], "code": project["code"], "work_order_value": 5500},
        timeout=60,
    )
    assert updated.status_code == 200, _json(updated)

    # remove create from role and verify immediate revoke on same session
    refreshed = owner_session.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
    role_a2 = next(r for r in refreshed.json()["roles"] if r["id"] == role_ids["role_a"])
    revoke = owner_session.put(
        f"{BASE_URL}/api/access-control/roles/{role_ids['role_a']}",
        json={
            "name": role_a2["name"],
            "permission_keys": ["masters.project.view"],
            "expected_revision": role_a2.get("revision", 1),
        },
        timeout=60,
    )
    assert revoke.status_code == 200, _json(revoke)

    denied_after_revoke = employee_session.post(
        f"{BASE_URL}/api/projects",
        json={"name": f"RBAC126-P-{uuid4().hex[:5]}", "code": f"R{uuid4().hex[:3].upper()}"},
        timeout=60,
    )
    assert denied_after_revoke.status_code == 403, _json(denied_after_revoke)

    # save IDs for audit tests
    os.environ["RBAC126_PROJECT_ID"] = project_id


def test_remove_direct_grant_and_verify_edit_denied(owner_session, employee_session, owner_and_employee, role_ids):
    emp_id = owner_and_employee["employee_id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60)
    rev = current.json()["access_revision"]
    save = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": [role_ids["role_a"], role_ids["role_b"]],
            "direct_permission_keys": [],
            "expected_revision": rev,
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert save.status_code == 200, _json(save)

    pid = os.environ.get("RBAC126_PROJECT_ID")
    assert pid
    denied_edit = employee_session.put(
        f"{BASE_URL}/api/projects/{pid}",
        json={"work_order_value": 5600},
        timeout=60,
    )
    assert denied_edit.status_code == 403, _json(denied_edit)


# Concurrency/protection/input validation contracts
def test_stale_expected_revision_returns_409(owner_session, owner_and_employee, role_ids):
    emp_id = owner_and_employee["employee_id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60).json()
    stale = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": [role_ids["role_a"]],
            "direct_permission_keys": [],
            "expected_revision": max(0, current["access_revision"] - 1),
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert stale.status_code == 409, _json(stale)


def test_invalid_permission_rejected_and_unknown_role_rejected(owner_session, owner_and_employee):
    bad_role = owner_session.post(
        f"{BASE_URL}/api/access-control/roles",
        json={"name": f"RBAC126_BAD_{uuid4().hex[:5]}", "permission_keys": ["fake.permission.key"]},
        timeout=60,
    )
    assert bad_role.status_code == 400, _json(bad_role)

    emp_id = owner_and_employee["employee_id"]
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60).json()
    bad_assign = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": ["not-a-role-id"],
            "direct_permission_keys": [],
            "expected_revision": current["access_revision"],
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert bad_assign.status_code == 400, _json(bad_assign)


def test_protected_super_admin_role_and_owner_restriction_409(owner_session, owner_and_employee):
    roles = owner_session.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
    assert roles.status_code == 200, _json(roles)
    protected = next(r for r in roles.json()["roles"] if r.get("protected"))

    edit = owner_session.put(
        f"{BASE_URL}/api/access-control/roles/{protected['id']}",
        json={"name": protected["name"], "permission_keys": [], "expected_revision": protected.get("revision", 1)},
        timeout=60,
    )
    delete = owner_session.delete(f"{BASE_URL}/api/access-control/roles/{protected['id']}", timeout=60)
    assert edit.status_code == 409, _json(edit)
    assert delete.status_code == 409, _json(delete)

    owner_id = owner_and_employee["owner_id"]
    owner_access = owner_session.get(f"{BASE_URL}/api/access-control/users/{owner_id}", timeout=60).json()
    restrict_owner = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{owner_id}",
        json={
            "role_ids": [],
            "direct_permission_keys": [],
            "expected_revision": owner_access["access_revision"],
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert restrict_owner.status_code == 409, _json(restrict_owner)


def test_designation_endpoints_cannot_escalate(owner_session):
    rows = owner_session.get(f"{BASE_URL}/api/designations", timeout=60)
    assert rows.status_code == 200, _json(rows)
    normal = next(d for d in rows.json()["designations"] if (d.get("name") or "").strip().lower() not in ("super admin",) and not d.get("is_admin"))
    escalate = owner_session.put(
        f"{BASE_URL}/api/designations/{normal['id']}",
        json={
            "name": normal["name"],
            "description": normal.get("description"),
            "is_admin": True,
            "permissions": normal.get("permissions", []),
        },
        timeout=60,
    )
    assert escalate.status_code == 409, _json(escalate)


# Global audit contracts around mutation adapter events
def test_global_audit_events_for_project_create_update(owner_session):
    pid = os.environ.get("RBAC126_PROJECT_ID")
    assert pid

    # allow write to settle and query history
    time.sleep(1)
    history = owner_session.get(
        f"{BASE_URL}/api/global-audit/record",
        params={"module": "projects", "record_id": pid},
        timeout=60,
    )
    assert history.status_code == 200, _json(history)
    events = history.json().get("events", [])
    assert any(e.get("action") == "created" for e in events)
    assert any(e.get("action") == "updated" for e in events)
    assert all(e.get("audit_version") == 2 for e in events)


def test_global_audit_for_master_unit_delete_and_non_super_denied(owner_session, employee_session):
    # temporarily grant unit create+delete to employee for source mutation coverage
    users = owner_session.get(f"{BASE_URL}/api/access-control/users", params={"search": "RBAC126"}, timeout=60).json()["users"]
    emp_id = next(u["id"] for u in users if u.get("phone") == EMP_PHONE)
    current = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60).json()
    save = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": current.get("role_ids", []),
            "direct_permission_keys": sorted(set(current.get("direct_permission_keys", []) + ["masters.unit.create", "masters.unit.delete", "masters.unit.view"])),
            "expected_revision": current["access_revision"],
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert save.status_code == 200, _json(save)

    unit = employee_session.post(
        f"{BASE_URL}/api/masters/units",
        json={"name": f"RBAC126 Unit {uuid4().hex[:5]}", "symbol": f"R{uuid4().hex[:3].upper()}", "unit_type": "count", "conversion_factor": 1},
        timeout=60,
    )
    assert unit.status_code == 200, _json(unit)
    unit_id = unit.json().get("unit", unit.json()).get("id")
    assert unit_id

    delete = employee_session.delete(f"{BASE_URL}/api/masters/units/{unit_id}", timeout=60)
    assert delete.status_code == 200, _json(delete)

    denied_central = employee_session.get(f"{BASE_URL}/api/global-audit", timeout=60)
    assert denied_central.status_code == 403, _json(denied_central)

    # record history requires explicit permission and source view
    grant_history = owner_session.get(f"{BASE_URL}/api/access-control/users/{emp_id}", timeout=60).json()
    grant_save = owner_session.put(
        f"{BASE_URL}/api/access-control/users/{emp_id}",
        json={
            "role_ids": grant_history.get("role_ids", []),
            "direct_permission_keys": sorted(set(grant_history.get("direct_permission_keys", []) + ["audit.history.view"])),
            "expected_revision": grant_history["access_revision"],
            "confirm_super_admin": False,
        },
        timeout=60,
    )
    assert grant_save.status_code == 200, _json(grant_save)

    time.sleep(1)
    record_history = employee_session.get(
        f"{BASE_URL}/api/global-audit/record",
        params={"module": "units", "record_id": unit_id},
        timeout=60,
    )
    assert record_history.status_code == 200, _json(record_history)
    events = record_history.json().get("events", [])
    assert events, record_history.json()
    assert any(e.get("action") == "deleted" for e in events), events
