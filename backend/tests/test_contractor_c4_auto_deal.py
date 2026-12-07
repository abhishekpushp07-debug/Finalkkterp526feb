"""Contractor deals C4 (owner 2026-12-07): an entry written without a deal joins the contractor's automatic deal at the site
(priced from his rate list, amounts unchanged) and shows under "Fix deals"; the Owner names it (a normal deal) or moves its
rate-list entries to another deal of the same contractor; a deal with entries is never deleted. TEST entries are cancelled after."""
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
SW, SC, LR = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register"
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
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    data = {"s": s, "site": site, "party": party, "w": party["services"][0], "entries": [], "deals": []}
    yield data
    for e in data["entries"]:
        s.post(f"{LR}/entries/{e}/cancel", json={"reason": "TEST C4 khatam"}, timeout=60)
    for d in data["deals"]:
        s.put(f"{SC}/deals/{d}", json={"status": "closed", "reason": "TEST C4 khatam"}, timeout=60)


def _entry(fx, qty=3):
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": f"TEST C4 {RUN}", "outside_theka": True,
            "charge_on": "work", "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": qty, "rate": 10}]}
    e = ok(fx["s"].post(f"{LR}/entries", json=body, timeout=60))["entry"]
    fx["entries"].append(e["id"])
    return e


def _view(fx):
    return ok(fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60))


def test_entry_without_deal_joins_the_automatic_deal(fx):
    e1, e2 = _entry(fx), _entry(fx, 5)
    deal = DB.sc_deals.find_one({"id": e1["sc_deal_id"]}, {"_id": 0})
    assert deal and deal["kind"] == "auto" and deal["status"] == "active" and e2["sc_deal_id"] == deal["id"]
    assert (e1["total_amount"], e2["total_amount"], e1.get("subcontract_id")) == (30.0, 50.0, None)       # rate list price, unchanged
    shown = next(d for d in _view(fx)["deals"] if d["id"] == deal["id"])
    assert shown["entries"]["rate_list"] >= 2 and shown["entries"]["count"] >= 2
    listed = ok(fx["s"].get(f"{LR}/entries", params={"deal_id": deal["id"], "status": "active"}, timeout=60))["entries"]
    assert {e1["id"], e2["id"]} <= {e["id"] for e in listed} and all(e["sc_deal_id"] == deal["id"] for e in listed)
    fx["auto"] = deal


def test_move_rate_list_entries_to_another_deal(fx):
    auto = fx["auto"]
    target = ok(fx["s"].post(f"{SC}/deals", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "name": f"TEST C4 Plaster {RUN}"}, timeout=60))["deal"]
    fx["deals"].append(target["id"])
    moved_id = fx["entries"][0]
    url = f"{SC}/deals/{auto['id']}/move-entries"
    assert fx["s"].post(url, json={"entry_ids": [moved_id], "to_deal_id": target["id"], "reason": ""}, timeout=60).status_code == 400   # reason needed
    assert fx["s"].post(url, json={"entry_ids": [moved_id], "to_deal_id": auto["id"], "reason": "TEST C4"}, timeout=60).status_code == 409
    res = ok(fx["s"].post(url, json={"entry_ids": [moved_id], "to_deal_id": target["id"], "reason": "TEST C4 sahi deal"}, timeout=60))
    assert res["moved"] == 1
    doc = DB.labour_register.find_one({"id": moved_id}, {"_id": 0})
    assert doc["sc_deal_id"] == target["id"] and doc["total_amount"] == 30.0 and doc["deal_moves"][-1]["reason"] == "TEST C4 sahi deal"
    again = fx["s"].post(url, json={"entry_ids": [moved_id], "to_deal_id": target["id"], "reason": "TEST C4"}, timeout=60)
    assert again.status_code == 409       # no longer in the auto deal


def test_edit_keeps_the_deal_and_a_deal_with_entries_is_not_deleted(fx):
    moved_id = fx["entries"][0]
    before = DB.labour_register.find_one({"id": moved_id}, {"_id": 0})
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": f"TEST C4 {RUN} badla", "outside_theka": True,
            "charge_on": "work", "reason": "TEST C4 matra", "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 4, "rate": 10}]}
    after = ok(fx["s"].put(f"{LR}/entries/{moved_id}", json=body, timeout=60))["entry"]
    assert after["sc_deal_id"] == before["sc_deal_id"] and after["total_amount"] == 40.0
    gone = fx["s"].post(f"{SC}/deals/{before['sc_deal_id']}/delete", json={"reason": "TEST C4 delete"}, timeout=60)
    assert gone.status_code == 409 and "entries" in gone.json()["detail"]


def test_naming_the_auto_deal_makes_it_normal_and_a_new_auto_deal_follows(fx):
    auto = fx["auto"]
    named = ok(fx["s"].put(f"{SC}/deals/{auto['id']}", json={"name": f"TEST C4 Named {RUN}", "reason": "TEST C4 naam"}, timeout=60))["deal"]
    fx["deals"].append(auto["id"])
    assert named["kind"] == "deal"
    e3 = _entry(fx, 1)
    fresh = DB.sc_deals.find_one({"id": e3["sc_deal_id"]}, {"_id": 0})
    assert fresh["id"] != auto["id"] and fresh["kind"] == "auto" and fresh["status"] == "active"
    still = DB.labour_register.find_one({"id": fx["entries"][1]}, {"_id": 0, "sc_deal_id": 1})
    assert still["sc_deal_id"] == auto["id"]      # old entries stay in the named deal


def test_old_entries_and_register_bills_learned_their_deal(fx):
    loose = {"sc_deal_id": {"$exists": False}, "subcontract_id": {"$in": [None, ""]}, "deal_part_id": {"$in": [None, ""]}, "status": {"$in": ["active", "cancelled"]}}
    assert DB.labour_register.count_documents(loose) == 0
    assert DB.bills.count_documents({"source": "labour_register", "sc_deal_id": {"$exists": False}}) == 0


def test_tiles_keep_the_period_totals_when_a_tile_filters_the_list(fx):
    base = {"site_ids": fx["site"]["id"], "party_id": fx["party"]["id"], "date_from": TODAY, "date_to": TODAY, "status": "active"}
    whole = ok(fx["s"].get(f"{LR}/entries", params=base, timeout=60))
    unbilled = ok(fx["s"].get(f"{LR}/entries", params={**base, "billed": "false"}, timeout=60))
    assert unbilled["totals"] == whole["totals"] and all(not e.get("bill_id") for e in unbilled["entries"])


def test_restart_never_removes_a_deal_that_has_entries():
    import subprocess
    for _ in range(2):      # the clean-up runs on every start; two starts in a row
        done = subprocess.run([sys.executable, "-c", "import asyncio; from sc_deals import migrate; asyncio.run(migrate())"],
                              cwd="/app/backend", capture_output=True, text=True, timeout=240)
        assert done.returncode == 0, done.stderr[-800:]
    dead = DB.sc_deals.distinct("id", {"status": "deleted"})
    assert DB.labour_register.count_documents({"sc_deal_id": {"$in": dead}}) == 0
    assert DB.bills.count_documents({"sc_deal_id": {"$in": dead}}) == 0
    assert DB.sc_deals.count_documents({"kind": "auto", "status": "deleted", "delete_reason": "Sirf delete hue stage the"}) == 0
    assert DB.sc_deals.count_documents({"kind": "auto", "status": "active", "created_by": "system"}) > 0
