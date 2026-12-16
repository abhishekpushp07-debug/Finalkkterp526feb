"""Probe (read only): Party Transactions, catalog size per role, Company Insights tiles."""
import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{API}/api/owner-app/v1"
for code, phone, who in (("ST7301", "9111107301", "owner"), ("ST7301", "9111107302", "supervisor"), ("WA2606", "9111102607", "checker")):
    s = login_session(code, phone)
    cat = s.get(f"{V}/catalog").json()
    groups = cat.get("groups", [])
    n = sum(len(g["reports"]) for g in groups)
    print(who, code, "catalog reports", n, "| home lines", len((cat.get("home") or {}).get("lines", []) if isinstance(cat.get("home"), dict) else cat.get("home") or []))
    me = s.get(f"{API}/api/auth/me").json()["user"]
    print("   perms", len(me.get("permission_keys") or []), [k for k in (me.get("permission_keys") or []) if k.startswith("reports")][:30], "sites", len(me.get("assigned_site_ids") or []))
    r = s.get(f"{V}/reports/quick.people.transactions", timeout=120)
    print("   party transactions", r.status_code, r.text[:300])
