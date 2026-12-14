import json, sys
sys.path.append("/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

m = json.load(open("/app/test_reports/full175/manifest.json"))
a, b = m["masters"]["F175A"]["id"], m["masters"]["F175B"]["id"]
s = login_session("FU1750", "9017532522")
R = f"{BASE_URL}/api/simple-reports"
for p in ({"date_to": "2026-12-31"}, {"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": a}):
    j = s.get(f"{R}/sites/due-snapshot", params=p, timeout=180).json()
    print(p, "table", j["table"], "tiles", j["tiles"])
    for k in ("invoice_positions", "settlement_events", "payment_sources"):
        print("  ", k, len(j[k]), j[k][:2])
j = s.get(f"{R}/company/money-summary", params={"date_from": "2026-01-01", "date_to": "2026-12-31"}, timeout=180).json()
for k in ("payables", "accounts", "blocks"):
    for r in j["sections"][k][:3]:
        print(k, r)
