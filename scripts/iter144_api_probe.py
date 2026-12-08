import json
import requests

BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"


def login(code, phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": code, "phone": phone}, timeout=60)
    r.raise_for_status()
    token = r.json()["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    return s


def main():
    owner = login(OWNER_CODE, OWNER_PHONE)
    emp = login(OWNER_CODE, EMP_PHONE)

    users = owner.get(f"{BASE}/api/users", timeout=60).json()["users"]
    employee = next(u for u in users if str(u.get("phone")) == EMP_PHONE)

    access = owner.get(f"{BASE}/api/access-control/users/{employee['id']}", timeout=60).json()
    snap = {
        "role_ids": access.get("role_ids", []),
        "direct_permission_keys": access.get("direct_permission_keys", []),
        "access_revision": access.get("access_revision"),
        "assigned_site_ids": employee.get("assigned_site_ids", []),
        "designation_id": employee.get("designation_id"),
    }

    try:
        save = owner.put(
            f"{BASE}/api/access-control/users/{employee['id']}",
            json={
                "role_ids": access.get("role_ids", []),
                "direct_permission_keys": ["finance.fd_bg.view", "finance.fd_bg.create", "masters.site.view"],
                "expected_revision": access.get("access_revision"),
                "confirm_super_admin": False,
            },
            timeout=60,
        )
        print("save", save.status_code)

        ap = owner.post(
            f"{BASE}/api/users/approve",
            json={
                "user_id": employee["id"],
                "designation_id": employee.get("designation_id"),
                "assigned_site_ids": ["6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"],
            },
            timeout=60,
        )
        print("approve", ap.status_code)

        me = emp.get(f"{BASE}/api/auth/me", timeout=60)
        print("me", me.status_code)
        print("permission_keys sample", me.json().get("user", {}).get("permission_keys", [])[:12])
        print("permissions sample", me.json().get("user", {}).get("permissions", [])[:12])

        for path in [
            "/api/fd-bg/bg",
            "/api/bank-accounts",
            "/api/fd-bg/fd",
        ]:
            rr = emp.get(f"{BASE}{path}", timeout=60)
            body = rr.text[:220]
            print(path, rr.status_code, body)

    finally:
        latest = owner.get(f"{BASE}/api/access-control/users/{employee['id']}", timeout=60).json()
        owner.put(
            f"{BASE}/api/access-control/users/{employee['id']}",
            json={
                "role_ids": snap["role_ids"],
                "direct_permission_keys": snap["direct_permission_keys"],
                "expected_revision": latest.get("access_revision"),
                "confirm_super_admin": False,
            },
            timeout=60,
        )
        owner.post(
            f"{BASE}/api/users/approve",
            json={
                "user_id": employee["id"],
                "designation_id": snap["designation_id"],
                "assigned_site_ids": snap["assigned_site_ids"],
            },
            timeout=60,
        )


if __name__ == "__main__":
    main()