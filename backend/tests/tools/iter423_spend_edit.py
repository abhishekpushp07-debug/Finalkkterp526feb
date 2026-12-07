"""Iter 423: edit the TEST UI wallet spend's deal via API (to Common, back to deal) and check mirrored payment; print owner perms."""
import sys
sys.path.insert(0, "/app/backend/tests")
from pymongo import MongoClient
from dotenv import dotenv_values
from auth_session_helper import BASE_URL, login_session
e = dotenv_values("/app/backend/.env"); DB = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
s = login_session("ST7301", "9111107301")
me = s.get(f"{BASE_URL}/api/auth/me").json()
perms = me.get("permissions") or me.get("user", {}).get("permissions")
print("role", me.get("role") or me.get("user", {}).get("role"), "is_admin", me.get("is_admin") or me.get("user", {}).get("is_admin"),
      "has roznamcha.edit", (perms and "finance.roznamcha.edit" in perms))
x = DB.roznamcha_expenses.find_one({"remarks": "TEST UI 423 wallet deal"}, {"_id": 0})
body = {"wallet_id": x["wallet_id"], "amount": 4, "entry_date": x["expense_date"], "site_id": x["site_id"], "remarks": x["remarks"],
        "correction_reason": "TEST UI 423 deal to common", "sc_deal_id": None}
r = s.put(f"{BASE_URL}/api/roznamcha/expenses/{x['id']}", json=body); print("edit->common", r.status_code, r.text[:150])
print("payment deal", DB.payments.find_one({"id": x["wallet_payment_id"]}, {"_id": 0, "sc_deal_id": 1}))
other = DB.sc_deals.find_one({"company_id": x["company_id"], "site_id": {"$ne": x["site_id"]}, "status": "active"}, {"_id": 0, "id": 1})
if other:
    r = s.put(f"{BASE_URL}/api/roznamcha/expenses/{x['id']}", json={**body, "sc_deal_id": other["id"], "correction_reason": "TEST wrong deal"}); print("edit->other site deal", r.status_code)
r = s.put(f"{BASE_URL}/api/roznamcha/expenses/{x['id']}", json={**body, "sc_deal_id": x["sc_deal_id"], "correction_reason": "TEST UI 423 back to deal"}); print("edit->deal", r.status_code)
print("payment deal", DB.payments.find_one({"id": x["wallet_payment_id"]}, {"_id": 0, "sc_deal_id": 1, "sc_deal_name": 1}))
