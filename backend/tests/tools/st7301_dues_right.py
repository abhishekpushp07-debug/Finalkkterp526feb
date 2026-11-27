"""Hand tool for a browser check on the throwaway company ST7301 only: `grant view` / `grant view,export` / `revoke`.
Prints the employee's dues-book keys before and after. Always finish with `revoke`."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

KEYS = {"view": "reports.dues_advance_book.view", "export": "reports.dues_advance_book.export"}
owner = login_session("ST7301", "9111107301")
users = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}, timeout=60).json()["users"]
uid = next(u["id"] for u in users if u["phone"] == "9111107302")
now = owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60).json()
mine = lambda access: sorted(k for k in access["permission_keys"] if "dues_advance_book" in k)  # noqa: E731
print("before", mine(now))
keep = {k for k in now["direct_permission_keys"] if "dues_advance_book" not in k}
want = keep | ({KEYS[w] for w in sys.argv[2].split(",")} if sys.argv[1] == "grant" else set())
reply = owner.put(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60, json={"role_ids": now["role_ids"], "direct_permission_keys": sorted(want), "expected_revision": now["access_revision"]})
assert reply.status_code == 200, reply.text
print("after", mine(owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60).json()))
