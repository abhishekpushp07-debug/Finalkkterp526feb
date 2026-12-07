"""Contractor deals C7 (owner 2026-12-07): the Old Deals tab is gone; the Owner retires the old deals once (reason needed): their
bills become final Rejected (count nowhere), Fixed-part Rs 0 records are cancelled, other part entries join the contractor's
automatic deal (amount unchanged), the deals are marked deleted. Run once on ST7301 preview; the test checks the state after."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api/labour-register"


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def test_munshi_cannot_retire(owner):
    munshi = login_session("ST7301", "9111107302")
    assert munshi.get(f"{API}/deals/retire", timeout=60).status_code == 403
    assert munshi.post(f"{API}/deals/retire", json={"reason": "TEST C7"}, timeout=60).status_code == 403


def test_retire_once_then_nothing_left(owner):
    cid = DB.companies.find_one({"code": "ST7301"}, {"id": 1})["id"]
    left = owner.get(f"{API}/deals/retire", timeout=60).json()
    if left["deals"]:
        assert owner.post(f"{API}/deals/retire", json={"reason": ""}, timeout=60).status_code == 400
        done = owner.post(f"{API}/deals/retire", json={"reason": "TEST C7 sirf testing thi (owner)"}, timeout=60)
        assert done.status_code == 200, done.text
        assert done.json()["deals"] == left["deals"]
    assert owner.get(f"{API}/deals/retire", timeout=60).json() == {"deals": 0, "bills": 0, "entries": 0}
    assert owner.post(f"{API}/deals/retire", json={"reason": "TEST C7 again"}, timeout=60).status_code == 409
    assert DB.labour_deals.count_documents({"company_id": cid, "status": {"$ne": "deleted"}}) == 0
    ids = DB.labour_deals.distinct("id", {"company_id": cid})
    assert DB.bills.count_documents({"company_id": cid, "deal_id": {"$in": ids}, "deal_part_id": {"$nin": [None, ""]}, "checked_status": {"$ne": "rejected"}}) == 0
    assert DB.labour_register.count_documents({"company_id": cid, "deal_part_id": {"$nin": [None, ""]}}) == 0
    moved = list(DB.labour_register.find({"company_id": cid, "old_deal_part": {"$exists": True}}, {"_id": 0}))
    assert moved and all(e["status"] == "cancelled" or e.get("sc_deal_id") for e in moved)
    assert owner.get(f"{API}/deals", timeout=60).json()["deals"] == []
