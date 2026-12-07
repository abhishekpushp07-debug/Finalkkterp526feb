"""Iter 423: two TEST entries for UI checks (one rate-list -> auto deal, one on the UI deal's stage). Prints ids."""
import sys, os
sys.path.insert(0, "/app/backend/tests")
from datetime import datetime
from zoneinfo import ZoneInfo
from pymongo import MongoClient
from dotenv import dotenv_values
from auth_session_helper import BASE_URL, login_session
e = dotenv_values("/app/backend/.env"); DB = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
s = login_session("ST7301", "9111107301")
LR = f"{BASE_URL}/api/labour-register"
site = next(x for x in s.get(f"{BASE_URL}/api/masters/site-works/sites").json()["sites"] if x["name"] == "TEST P13 Photo Site")
party = next(c for c in s.get(f"{LR}/contractors").json()["contractors"] if c["name"] == "Ramesh hz24270")
deal = DB.sc_deals.find_one({"name": "TEST UI Deal 423a"}, {"_id": 0})
stage = DB.subcontracts.find_one({"deal_id": deal["id"], "status": "active"}, {"_id": 0})
w = party["services"][0]
base = {"entry_date": TODAY, "site_id": site["id"], "party_id": party["id"], "remarks": "TEST UI 423",
        "work": [{"item_id": w["item_id"], "unit": stage["lines"][0].get("unit") or w["units"][0], "quantity": 2, "rate": 1}]}
r1 = s.post(f"{LR}/entries", json={**base, "outside_theka": True}); print("loose", r1.status_code, r1.json().get("entry", r1.json()).get("id"))
r2 = s.post(f"{LR}/entries", json={**base, "subcontract_id": stage["id"]}); print("staged", r2.status_code, r2.json().get("entry", r2.json()).get("id"), r2.json().get("entry", {}).get("total_amount"))
print("deal", deal["id"], "stage", stage["id"], "site", site["id"], "party", party["id"])
