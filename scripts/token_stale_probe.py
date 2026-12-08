import requests

BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"


def login(code, phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": code, "phone": phone}, timeout=60)
    r.raise_for_status()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}", "Content-Type": "application/json"})
    return s


def main():
    owner = login(OWNER_CODE, OWNER_PHONE)
    emp = login(OWNER_CODE, EMP_PHONE)  # login BEFORE grant update

    users = owner.get(f"{BASE}/api/users", timeout=60).json()["users"]
    e = next(u for u in users if str(u.get("phone")) == EMP_PHONE)
    access = owner.get(f"{BASE}/api/access-control/users/{e['id']}", timeout=60).json()
    snap = {
        "role_ids": access.get("role_ids", []),
        "direct_permission_keys": access.get("direct_permission_keys", []),
        "access_revision": access.get("access_revision"),
        "assigned_site_ids": e.get("assigned_site_ids", []),
        "designation_id": e.get("designation_id"),
    }

    try:
        owner.put(
            f"{BASE}/api/access-control/users/{e['id']}",
            json={
                "role_ids": access.get("role_ids", []),
                "direct_permission_keys": ["finance.fd_bg.view", "finance.fd_bg.create", "masters.site.view"],
                "expected_revision": access.get("access_revision"),
                "confirm_super_admin": False,
            },
            timeout=60,
        )
        owner.post(
            f"{BASE}/api/users/approve",
            json={
                "user_id": e["id"],
                "designation_id": e.get("designation_id"),
                "assigned_site_ids": ["6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"],
            },
            timeout=60,
        )

        rr = emp.get(f"{BASE}/api/fd-bg/bg", timeout=60)
        print("same token after grant update -> /api/fd-bg/bg", rr.status_code, rr.text[:180])
    finally:
        latest = owner.get(f"{BASE}/api/access-control/users/{e['id']}", timeout=60).json()
        owner.put(
            f"{BASE}/api/access-control/users/{e['id']}",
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
                "user_id": e["id"],
                "designation_id": snap["designation_id"],
                "assigned_site_ids": snap["assigned_site_ids"],
            },
            timeout=60,
        )


if __name__ == "__main__":
    main()