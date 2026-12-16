"""Read-only sweep: every phone report (first 50 + forms via GET /check, Naye 25 + forms via GET /check/{id}) for one company's Owner.
Prints each report that does not tie (failed checks with left / right) so it can be looked at. Usage: python3 sweep75.py CODE PHONE"""
import json
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import first50

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{API}/api/owner-app/v1"
code, phone = sys.argv[1], sys.argv[2]
s = login_session(code, phone)
rows = s.get(f"{V}/check", timeout=280).json().get("reports", [])
naye = [*first50.NEW_25, *(v for k in first50.NEW_25 for v in first50.DIKHAO.get(k, ()))]
for rid in naye:
    r = s.get(f"{V}/check/{rid}", timeout=200)
    rows.append(r.json() if r.ok else {"report": {"id": rid}, "ok": False, "error": f"HTTP {r.status_code}: {r.text[:150]}"})
bad = [r for r in rows if not r.get("ok") and not r.get("nothing_to_compare") and not r.get("nothing_to_pick")]
print(code, "reports", len(rows), "ok", sum(bool(r.get("ok")) for r in rows), "nothing_to_compare", sum(bool(r.get("nothing_to_compare")) for r in rows),
      "nothing_to_pick", sum(bool(r.get("nothing_to_pick")) for r in rows), "bad", len(bad), flush=True)
for r in bad:
    fails = [{k: c.get(k) for k in ("name", "left", "right")} for c in r.get("checks") or [] if not c.get("ok")][:4]
    print(" BAD", r["report"]["id"], "error:", (r.get("error") or "")[:160], json.dumps(fails, ensure_ascii=False, default=str)[:600], flush=True)
