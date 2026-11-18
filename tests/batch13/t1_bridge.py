"""T1 probe: dump Q21 bridge rows for a window (read-only). args: df dt [site] [office]"""
import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

s = login_session("FU1750", "9017532522")
U = f"{BASE_URL}/api/simple-reports/company/detailed-analysis"
df, dt = sys.argv[1], sys.argv[2]
site = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
office = sys.argv[4] if len(sys.argv) > 4 else "true"
p = {"date_from": df, "date_to": dt, "include_office": office, "view": "report"}
if site:
    p["site_ids"] = site
d = s.get(U, params=p).json()
secs = d["sections"]
print("SECTION KEYS", list(secs.keys()))
for k, v in secs.items():
    if k == "summary":
        print("summary", v)
        continue
    txt = json.dumps(v)
    if "insights" in txt.lower() and ("bridge" in k.lower() or "line" in txt.lower()[:500]):
        print("==", k, txt[:200])
        rows = v.get("rows", []) if isinstance(v, dict) else v
        for r in rows:
            print("  ", json.dumps(r)[:260])
p.pop("view")
ins = s.get(U, params=p).json()
print("INSIGHTS grand_totals", json.dumps(ins.get("grand_totals"))[:600])
print("INSIGHTS profit_components", json.dumps(ins.get("profit_components"))[:1200])
