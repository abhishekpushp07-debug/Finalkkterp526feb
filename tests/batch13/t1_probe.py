"""T1 probe: print current B13 receipt position + summary (read-only)."""
import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

RID = "0403fe47-dc29-4617-a202-dedb33af72c8"
s = login_session("FU1750", "9017532522")
print("TOKEN", s.headers.get("Authorization", "")[:20])
p = s.get(f"{BASE_URL}/api/govt-receipts/{RID}/position").json()
print(json.dumps({k: v for k, v in p.items() if k != "events"}, indent=1))
for e in p.get("events", []):
    print("EV", e.get("id"), e.get("event_type") or e.get("type"), e.get("component"), e.get("kind"), e.get("amount"), e.get("date"), e.get("reversed"), e.get("reference"))
summ = s.get(f"{BASE_URL}/api/govt-receipts-summary").json()
print("SUMMARY", json.dumps(summ)[:800])
