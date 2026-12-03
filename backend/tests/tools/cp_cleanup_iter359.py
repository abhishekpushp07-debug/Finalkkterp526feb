"""Testing-agent cleanup (iteration 359): untag the FU1750 party 'Hhhh', reset Alpha website to '' and show the final state."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from dotenv import dotenv_values  # noqa: E402
from pymongo import MongoClient  # noqa: E402

CP = f"{BASE_URL}/api/client-portal"
ALPHA = "83ad063d-f503-4e9b-b814-64fb25f80647"
o = login_session("FU1750", "9017532522")
print("untag party", o.put(f"{CP}/tag/party/0d02dee2-607f-4158-a327-8ec1a2c953c2", json={"client_id": None}).status_code)
print("alpha portal", o.put(f"{CP}/admin/clients/{ALPHA}/portal", json={"enabled": True, "downloads": True, "website": "",
      "reports": ["cash-day-book", "current-status", "site-cost", "subcontract.cards", "subcontract.report"]}).status_code)
E = dotenv_values("/app/backend/.env")
D = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
print("live clients", list(D.client_companies.find({"deleted": {"$ne": True}}, {"_id": 0, "name": 1, "company_id": 1})))
print("tagged sites", list(D.sites.find({"client_company_id": {"$exists": True, "$nin": [None, ""]}}, {"_id": 0, "name": 1, "client_company_id": 1})))
print("tagged parties", D.parties.count_documents({"client_company_id": {"$exists": True, "$nin": [None, ""]}}))
print("switches", list(D.client_portal.find({}, {"enabled": 1})))
print("live keys", D.client_portal_keys.count_documents({"revoked_at": None}))
print("P13", D.sites.find_one({"id": "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"}, {"_id": 0, "status": 1}))
