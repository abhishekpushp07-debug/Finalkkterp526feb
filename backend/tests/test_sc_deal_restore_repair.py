"""sc_deals restart repair (2026-12-07): restored auto deals stay live; a fresh entry without a deal lands in the contractor's
OLDEST active auto deal (also where two auto deals exist after the repair); site view lists it with entries. TEST entries cancelled after."""
import os
import sys
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
SC, LR = f"{API}/labour-register/subcontracts", f"{API}/labour-register"
RUN = uuid.uuid4().hex[:6]
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def fx():
    s = login_session("ST7301", "9111107301")
    cid = DB.users.find_one({"phone": "9111107301"}, {"company_id": 1}).get("company_id") if DB.users.find_one({"phone": "9111107301"}) else None
    data = {"s": s, "entries": [], "cid": cid}
    yield data
    for e in data["entries"]:
        r = s.post(f"{LR}/entries/{e}/cancel", json={"reason": "TEST restore repair khatam"}, timeout=60)
        print("cancel", e, r.status_code)


def _pick_group(fx, need_two):
    """A (site, party) in ST7301 whose contractor has a rate-list service; with two active auto deals if need_two."""
    contractors = ok(fx["s"].get(f"{LR}/contractors", timeout=60))["contractors"]
    by_id = {c["id"]: c for c in contractors if c.get("services")}
    groups = {}
    for d in DB.sc_deals.find({"kind": "auto", "status": "active", "party_id": {"$in": list(by_id)}}, {"_id": 0}).sort("created_at", 1):
        groups.setdefault((d["site_id"], d["party_id"]), []).append(d)
    for (site_id, party_id), deals in groups.items():
        if (len(deals) > 1) == need_two:
            return site_id, by_id[party_id], deals
    pytest.skip("no matching group")


def _entry(fx, site_id, party):
    w = party["services"][0]
    body = {"entry_date": TODAY, "site_id": site_id, "party_id": party["id"], "remarks": f"TEST restore {RUN}", "outside_theka": True,
            "charge_on": "work", "work": [{"item_id": w["item_id"], "unit": w["units"][0], "quantity": 2, "rate": 10}]}
    e = ok(fx["s"].post(f"{LR}/entries", json=body, timeout=60))["entry"]
    fx["entries"].append(e["id"])
    return e


@pytest.mark.parametrize("need_two", [True, False])
def test_fresh_entry_lands_in_oldest_active_auto_deal(fx, need_two):
    site_id, party, deals = _pick_group(fx, need_two)
    e = _entry(fx, site_id, party)
    assert e["sc_deal_id"] == deals[0]["id"], (e["sc_deal_id"], [d["id"] for d in deals])
    assert not e.get("subcontract_id") and e["total_amount"] == 20.0
    view = ok(fx["s"].get(f"{SC}/site/{site_id}", timeout=60))
    shown = next(d for d in view["deals"] if d["id"] == deals[0]["id"])
    assert shown["kind"] == "auto" and shown["status"] == "active" and shown["entries"]["count"] > 0
    assert DB.sc_deals.find_one({"id": deals[0]["id"]})["status"] == "active"


def test_no_entry_or_bill_on_a_deleted_deal():
    dead = DB.sc_deals.distinct("id", {"status": "deleted"})
    assert DB.labour_register.count_documents({"sc_deal_id": {"$in": dead}}) == 0
    assert DB.bills.count_documents({"sc_deal_id": {"$in": dead}}) == 0
    assert DB.sc_deals.count_documents({"kind": "auto", "status": "deleted", "delete_reason": "Sirf delete hue stage the"}) == 0
