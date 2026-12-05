"""Test fixture: the Owner adds one direct right to chosen people (Role Access save, the normal way).
Run from /app/backend: python tests/tools/so_grant.py CODE OWNER_PHONE PERMISSION_KEY PHONE [PHONE ...]
(2026-12-05: ST7301 checkers 9111107303 / 9111107304 got operations.inventory.view to check Stock entries, Phase 2.5;
 2026-12-05: same two got operations.site_transfer.view (Site transfers) and masters.opening_balance.view (Openings), Phase 3;
 2026-12-05: same two got operations.stock_count.view (Stock counts), Phase 3)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CODE, OWNER, KEY, *PHONES = sys.argv[1:]
owner = login_session(CODE, OWNER)
people = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}).json()["users"]
for phone in PHONES:
    person = next(u for u in people if u["phone"] == phone)
    now = owner.get(f"{BASE_URL}/api/access-control/users/{person['id']}").json()
    grants = sorted(set(now["direct_permission_keys"]) | {KEY})
    body = {"role_ids": now.get("role_ids") or [], "direct_permission_keys": grants, "expected_revision": now["access_revision"]}
    saved = owner.put(f"{BASE_URL}/api/access-control/users/{person['id']}", json=body)
    print(phone, saved.status_code, saved.text[:160])
