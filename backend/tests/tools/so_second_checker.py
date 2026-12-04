"""One-time fixture (2026-12, Checking 2nd Opinion): a second checker in ST7301, made like any employee.

Normal employee sign-up, then the Owner gives the same direct rights as "Step Checker" (Role Access save = approval).
Run from /app/backend: python tests/tools/so_second_checker.py   (safe to run again: an existing sign-up is reused)."""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402

PHONE, NAME, FIRST = "9111107304", "Step Checker Two", "9111107303"

pin = preview_pin()
r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": "ST7301", "phone": PHONE, "name": NAME, "pin": pin, "confirm_pin": pin}, timeout=60)
print("signup", r.status_code, r.text[:120])
owner = login_session("ST7301", "9111107301")
people = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}).json()["users"]
new, old = (next(u for u in people if u["phone"] == p) for p in (PHONE, FIRST))
keys = owner.get(f"{BASE_URL}/api/access-control/users/{old['id']}").json()
now = owner.get(f"{BASE_URL}/api/access-control/users/{new['id']}").json()
grants = sorted(keys["direct_permission_keys"])
assert grants, sorted(keys)
body = {"role_ids": [], "direct_permission_keys": grants, "expected_revision": now["access_revision"]}
saved = owner.put(f"{BASE_URL}/api/access-control/users/{new['id']}", json=body)
print("access", saved.status_code, saved.text[:200])
