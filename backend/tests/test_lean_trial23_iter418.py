"""Lean audit trials 2 + 3 (2026-12-06), read-only.
Trial 2 Checking: no stored decision after its rule by the maker (2026-11-22) or by the first checker as 2nd Opinion (2026-12-04),
  none before the entry existed (tools/lean/trial_checking.py).
Trial 3 Site privacy: the Audit trail list (/api/audit-logs) answered every site's history to a site-limited person who holds the
  right (PR1212 "TEST P12 Site A Person": 272 rows, other sites' BILL/CH/PAY numbers). Now: only his sites' rows + his own actions;
  the Owner still gets the whole company."""
import os
import re
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))
sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from auth_session_helper import login_session

API = "http://localhost:8001/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def site_a_person():
    phone = re.search(r"TEST P12 Site A Person[^\n]*?([6-9]\d{9})", open("/app/memory/test_credentials.md").read()).group(1)
    return phone, DB.users.find_one({"phone": phone, "company_id": DB.companies.find_one({"code": "PR1212"})["id"]}, {"_id": 0})


def test_checking_rules_hold_in_stored_decisions():
    import trial_checking
    assert trial_checking.main() == 0


def test_site_limited_audit_trail_shows_only_his_sites():
    phone, person = site_a_person()
    mine = set(person["assigned_site_ids"])
    cid = person["company_id"]
    others = {s["id"] for s in DB.sites.find({"company_id": cid}, {"_id": 0, "id": 1})} - mine
    other_numbers = {d[k] for coll, k in (("bills", "bill_no"), ("payments", "payment_no"), ("challans", "challan_no"))
                     for d in DB[coll].find({"company_id": cid, "site_id": {"$in": list(others)}}, {"_id": 0, k: 1}) if d.get(k)}
    s = login_session("PR1212", phone)
    r = s.get(f"{API}/audit-logs", params={"limit": 500}, timeout=60)
    assert r.status_code == 200
    logs = r.json()["logs"]
    assert logs and all(row.get("site_id") in mine or row.get("user_id") == person["id"] for row in logs)
    text = r.text
    assert not [n for n in other_numbers if n in text]
    visible = DB.audit_logs.distinct("entity_type", {"company_id": cid, "$or": [{"site_id": {"$in": list(mine)}}, {"user_id": person["id"]}]})
    assert set(r.json()["entity_types"]) == {t for t in visible if t}   # the filter list names only types he can see


def test_owner_audit_trail_is_whole_company():
    s = login_session("ST7301", "9111107301")
    total = s.get(f"{API}/audit-logs", params={"limit": 1}, timeout=60).json()["total"]
    cid = DB.companies.find_one({"code": "ST7301"})["id"]
    assert abs(total - DB.audit_logs.count_documents({"company_id": cid})) <= 2   # a save landing in between
