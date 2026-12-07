"""Read-only: compare rule-v26 Pehle/Baad sheet 'new' side with the live card (ST7301)."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

s = login_session("ST7301", "9111107301")
sh = s.get(f"{BASE_URL}/api/simple-reports/company/rule-v26", params={"date_from": "2020-01-01", "date_to": "2026-12-31"}, timeout=240).json()
print("keys", list(sh.keys()))
print("company", json.dumps(sh.get("company"))[:1200])
c = s.get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": "2020-01-01", "to_date": "2026-12-31"}, timeout=240).json()
print("card total_expense", c["company_totals"]["total_expense"], "status", c["company_totals"]["status_value"])
tr = s.get(f"{BASE_URL}/api/simple-reports/company/rule-change", params={"date_from": "2020-01-01", "date_to": "2026-12-31"}, timeout=240)
print("rule-change", tr.status_code, tr.text[:1500])
