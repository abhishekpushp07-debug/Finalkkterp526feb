"""T1 iter392 probe: rejected loan entries absent from loan reports / exports (read only)."""
import json
import sys
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY

API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
REJ = {"B": "26b34afb-4135-46ed-a4c3-3e16b74bd555", "RC": "350a367d-3edb-4fa1-ac9e-b97001ad712b", "D": "6f9730fe-d012-43bd-af4d-c154fe583497",
       "L1": "cbb6be99-ec3a-4f51-b390-24f94d9288bf", "D1": "d8481be3-dd46-47f0-968d-8ff7ab3d5c40"}
LIVE = {"C": "2e673f0f-6fd1-40b7-af17-38c11795f2b5", "A": "5d69ecb0-f421-4042-8eb8-4d55863b2cb9", "F": "ce3b1510-de7c-47db-822e-af45917227e0"}
o = login_session("ST7301", "9111107301")
for name, url, params in [
    ("lender-interest", f"{API}/simple-reports/people/lender-interest", {"date_from": "2026-11-01", "date_to": TODAY}),
    ("loan-interest", f"{API}/source-reports/loan-interest", {"from_date": "2026-11-01", "to_date": TODAY, "loan_id": LOAN}),
    ("loan-interest-csv", f"{API}/source-reports/loan-interest/export", {"from_date": "2026-11-01", "to_date": TODAY, "loan_id": LOAN}),
    ("loan-payments", f"{API}/loans-v2/{LOAN}/payments", {}),
    ("loan-disbursements", f"{API}/loans-v2/{LOAN}/disbursements", {}),
    ("position", f"{API}/loans-v2/{LOAN}/position", {"as_of": TODAY}),
]:
    r = o.get(url, params=params)
    t = r.text
    print(name, r.status_code, "rejected ids present:", [k for k, v in REJ.items() if v in t], "| live ids present:", [k for k, v in LIVE.items() if v in t])
    if name == "loan-interest" and r.status_code == 200:
        rows = r.json().get("rows", [])
        print("   rows:", [{k: x.get(k) for k in ("period_interest_cash", "closing_principal", "closing_prepaid")} for x in rows][:3])
    if name == "loan-payments" and r.status_code == 200:
        d = r.json()
        print("   keys:", list(d.keys())[:8])
