"""Iter 423 cleanup: cancel TEST UI entries, reverse TEST UI wallet spend, close TEST UI stage + deal (no hard delete)."""
import sys
sys.path.insert(0, "/app/backend/tests")
from datetime import datetime
from zoneinfo import ZoneInfo
from pymongo import MongoClient
from dotenv import dotenv_values
from auth_session_helper import BASE_URL, login_session
e = dotenv_values("/app/backend/.env"); DB = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
s = login_session("ST7301", "9111107301"); A = f"{BASE_URL}/api"
for eid in ["b82fb64e-56fc-44f7-8699-e57c6303df75", "285084d9-6d41-46bf-8103-ae88a9282eaf"]:
    r = s.post(f"{A}/labour-register/entries/{eid}/cancel", json={"reason": "TEST UI 423 khatam"}); print("cancel", eid[:8], r.status_code, r.text[:120])
x = DB.roznamcha_expenses.find_one({"remarks": "TEST UI 423 wallet deal"}, {"_id": 0, "id": 1})
r = s.post(f"{A}/roznamcha/expenses/{x['id']}/reverse", json={"date": TODAY, "reason": "TEST UI 423 khatam"}); print("reverse spend", r.status_code, r.text[:100])
deal = DB.sc_deals.find_one({"name": "TEST UI Deal 423a"}, {"_id": 0, "id": 1})
for t in DB.subcontracts.find({"deal_id": deal["id"], "status": "active"}, {"_id": 0, "id": 1}):
    print("close stage", s.put(f"{A}/labour-register/subcontracts/{t['id']}", json={"status": "closed", "reason": "TEST UI 423 khatam"}).status_code)
print("close deal", s.put(f"{A}/labour-register/subcontracts/deals/{deal['id']}", json={"status": "closed", "reason": "TEST UI 423 khatam"}).status_code)
