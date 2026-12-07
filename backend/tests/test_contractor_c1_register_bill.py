"""Contractor deals C1 (owner 2026-12-07): a 'Register se bill' bill made from Subcontract entries shows on that subcontract's card;
an entry outside every subcontract does not; old register bills learn their subcontracts once (metadata only, amounts untouched)."""
import os
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
SW, SC, LR = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register"
WORK = "TEST S5 Fixture Work"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


@pytest.fixture(scope="module")
def fx():
    s = login_session("ST7301", "9111107301")
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    work = next(w for w in s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == WORK)
    theka = next(t for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"] and t["party_id"] == party["id"])
    return {"s": s, "site": site, "party": party, "work": work, "theka": theka, "w": party["services"][0]}


def _entry(fx, inside=True):
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST C1",
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 2, "rate": 7}],
            **({"work_id": fx["work"]["id"]} if inside else {"outside_theka": True, "charge_on": "work"})}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["entry"]


def _register_bill(fx, entry):
    r = fx["s"].post(f"{LR}/bill", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "entry_ids": [entry["id"]],
                                         "bill_date": TODAY, "remarks": "TEST C1 register bill"}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["bill"]


def _link():
    run = subprocess.run([sys.executable, "-c", "import asyncio; from register_billing import link_old_bills; asyncio.run(link_old_bills())"],
                         cwd="/app/backend", capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-800:]


def _card_bills(fx):
    view = fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60).json()["thekas"]
    return {b["id"]: b for b in next(t for t in view if t["id"] == fx["theka"]["id"])["billing"]["bills"]}


def test_register_bill_of_subcontract_entry_shows_on_card(fx):
    entry = _entry(fx)
    assert entry["subcontract_id"] == fx["theka"]["id"] and entry["total_amount"] == 40.0   # theka work rate 20 x 2
    bill = _register_bill(fx, entry)
    assert bill["subcontract_ids"] == [fx["theka"]["id"]]
    assert bill["register_refs"][0]["theka_id"] == fx["theka"]["id"] and bill["register_refs"][0]["work_name"] == WORK
    card = _card_bills(fx)
    assert bill["id"] in card and card[bill["id"]]["share"] == 40.0 and card[bill["id"]]["grand_total"] == 40.0


def test_register_bill_outside_subcontract_stays_off_card(fx):
    entry = _entry(fx, inside=False)
    assert not entry.get("subcontract_id") and entry["total_amount"] == 14.0
    bill = _register_bill(fx, entry)
    assert not bill.get("subcontract_ids")
    assert bill["id"] not in _card_bills(fx)


def test_old_register_bill_learns_its_subcontract_once(fx):
    bill = _register_bill(fx, _entry(fx))
    before = DB.bills.find_one({"id": bill["id"]}, {"_id": 0})
    DB.bills.update_one({"id": bill["id"]}, {"$unset": {"subcontract_ids": ""}, "$set": {"register_refs": [
        {k: v for k, v in r.items() if k not in ("theka_id", "work_name")} for r in before["register_refs"]]}})
    assert bill["id"] not in _card_bills(fx)
    _link()
    after = DB.bills.find_one({"id": bill["id"]}, {"_id": 0})
    assert after["subcontract_ids"] == [fx["theka"]["id"]] and after["register_refs"] == before["register_refs"]
    assert {k: after[k] for k in ("grand_total", "subtotal", "line_items", "checked_status")} == {k: before[k] for k in ("grand_total", "subtotal", "line_items", "checked_status")}
    assert bill["id"] in _card_bills(fx)
    _link()      # once: nothing changes on a second run
    assert DB.bills.find_one({"id": bill["id"]}, {"_id": 0}) == after
