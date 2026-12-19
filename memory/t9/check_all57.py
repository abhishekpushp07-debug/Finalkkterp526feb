"""Read-only: website = phone check for every phone report (ST7301 Owner). Usage: python3 check_all57.py > log"""
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{B}/api/owner-app/v1"
s = login_session("ST7301", "9111107301")
sys.path.insert(0, "/app/backend")
from owner_app import registry, forms  # noqa: E402,F401
ids = [k for k, v in registry.REPORTS.items() if v.get("read")]
print("reports", len(ids), flush=True)
bad = 0
for rid in ids:
    try:
        j = s.get(f"{V}/check/{rid}", timeout=280).json()
    except Exception as e:  # noqa: BLE001
        j = {"ok": False, "error": repr(e)}
    if not j.get("ok") and not j.get("nothing_to_compare"):
        bad += 1
        print("BAD", rid, j.get("error"), [c for c in j.get("checks", []) if not c.get("ok")][:2], flush=True)
print("done bad", bad, flush=True)
