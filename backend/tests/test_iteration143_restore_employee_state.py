"""Iteration143 cleanup: restore RBAC126 employee direct grants/sites to empty baseline."""

from __future__ import annotations

from auth_session_helper import login_session


BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"


def test_restore_rbac126_employee_empty_grants_and_sites():
    owner = login_session(OWNER_CODE, OWNER_PHONE)

    users = owner.get(f"{BASE}/api/users", timeout=120).json().get("users", [])
    employee = next((u for u in users if str(u.get("phone")) == EMP_PHONE), None)
    assert employee, "RBAC126 employee missing"

    access = owner.get(f"{BASE}/api/access-control/users/{employee['id']}", timeout=120)
    assert access.status_code == 200, access.text
    rev = access.json().get("access_revision")

    save = owner.put(
        f"{BASE}/api/access-control/users/{employee['id']}",
        json={
            "role_ids": [],
            "direct_permission_keys": [],
            "expected_revision": rev,
            "confirm_super_admin": False,
        },
        timeout=120,
    )
    assert save.status_code == 200, save.text

    approve = owner.post(
        f"{BASE}/api/users/approve",
        json={
            "user_id": employee["id"],
            "designation_id": employee.get("designation_id"),
            "assigned_site_ids": [],
        },
        timeout=120,
    )
    assert approve.status_code == 200, approve.text
