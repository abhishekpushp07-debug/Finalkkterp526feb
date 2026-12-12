"""One-time fixture (plan 12 Dec C): a second CREATE-ONLY employee in ST7301, made like any employee (normal sign-up, owner's Role
Access save = approval). Direct rights: create of the 6 new app forms (Site Transfer, Labour, Trip, Kiraya, Fee, Other Income), no view of any of them. All sites (no site list).
Run from /app/backend: python tests/owner_app_v4/make_create_six.py   (safe to run again: an existing sign-up is reused)."""
import os
import sys

import requests

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402

CODE, PHONE, NAME, OWNER = "ST7301", "9111107342", "TEST v42 Create Only Six", "9111107301"
KEYS = ["operations.site_transfer.create", "operations.labour_register.create", "operations.trip_register.create", "operations.kiraya_register.create",
        "operations.fee_register.create", "operations.other_income.create", "finance.bill.create"]   # a Fee entry is itself a bill (website rule)

pin = preview_pin()
r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": CODE, "phone": PHONE, "name": NAME, "pin": pin, "confirm_pin": pin}, timeout=60)
print("signup", r.status_code, r.text[:120])
owner = login_session(CODE, OWNER)
people = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}).json()["users"]
new = next(u for u in people if u["phone"] == PHONE)
now = owner.get(f"{BASE_URL}/api/access-control/users/{new['id']}").json()
saved = owner.put(f"{BASE_URL}/api/access-control/users/{new['id']}", json={"role_ids": [], "direct_permission_keys": KEYS, "expected_revision": now["access_revision"]})
print("access", saved.status_code, saved.text[:200], "id", new["id"])
