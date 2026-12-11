"""One-time fixture (pipeline 4.1, 2026-12-11): a CREATE-ONLY employee in ST7301, made like any employee (normal sign-up, owner's Role
Access save = approval). Direct rights: create of the 6 sections behind the 7 app forms, no view of any of them. All sites (no site list).
Run from /app/backend: python tests/owner_app_v4/make_create_only.py   (safe to run again: an existing sign-up is reused)."""
import os
import sys

import requests

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402

CODE, PHONE, NAME, OWNER = "ST7301", "9111107341", "TEST v41 Create Only", "9111107301"
KEYS = ["finance.expense.create", "finance.payment.create", "operations.challan.create", "finance.bill.create", "finance.receipt.create", "finance.p2.create"]

pin = preview_pin()
r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": CODE, "phone": PHONE, "name": NAME, "pin": pin, "confirm_pin": pin}, timeout=60)
print("signup", r.status_code, r.text[:120])
owner = login_session(CODE, OWNER)
people = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}).json()["users"]
new = next(u for u in people if u["phone"] == PHONE)
now = owner.get(f"{BASE_URL}/api/access-control/users/{new['id']}").json()
saved = owner.put(f"{BASE_URL}/api/access-control/users/{new['id']}", json={"role_ids": [], "direct_permission_keys": KEYS, "expected_revision": now["access_revision"]})
print("access", saved.status_code, saved.text[:200], "id", new["id"])
