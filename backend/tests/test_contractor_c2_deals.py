"""Contractor deals C2 (owner 2026-12-07): deal = contractor + site + name, holding stages (Subcontracts on Site Works).
Many deals of one contractor on the same work; one work once per deal; entry picks the stage; one bill = one deal.
Kept fixture work 'TEST C2 Shared Work' on TEST P13 Photo Site; every run makes two TEST deals and closes them at the end."""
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
SW, SC, LR, SB = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register", f"{API}/labour-register/subcontract-bills"
WORK = "TEST C2 Shared Work"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
RUN = uuid.uuid4().hex[:6]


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
    work = next((w for w in s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == WORK), None) \
        or ok(s.post(SW, json={"site_id": site["id"], "name": WORK}, timeout=60))["work"]
    w, a = party["services"][0], party["services"][1]
    deals, stages = [], []
    for name, rate in ((f"TEST C2 Painting {RUN}", 30), (f"TEST C2 Furnishing {RUN}", 45)):
        deal = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": name}, timeout=60))["deal"]
        stage = ok(s.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": party["id"], "deal_id": deal["id"],
                                    "lines": [{"kind": "work", "item_id": w["item_id"], "unit": w["units"][0], "rate": rate},
                                              {"kind": "attendance", "item_id": a["item_id"], "rate": 600}]}, timeout=60))["theka"]
        deals.append(deal)
        stages.append(stage)
    data = {"s": s, "site": site, "party": party, "work": work, "deals": deals, "stages": stages, "w": w, "a": a}
    yield data
    for st in stages:
        s.put(f"{SC}/{st['id']}", json={"status": "closed", "reason": "TEST C2 khatam"}, timeout=60)
    for d in deals:
        s.put(f"{SC}/deals/{d['id']}", json={"status": "closed", "reason": "TEST C2 khatam"}, timeout=60)


def _entry(fx, **where):
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST C2",
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 2, "rate": 1}], **where}
    return fx["s"].post(f"{LR}/entries", json=body, timeout=60)


def test_migration_every_live_stage_has_a_deal_and_its_entries_know_it(fx):
    assert DB.subcontracts.count_documents({"status": {"$ne": "deleted"}, "deal_id": {"$in": [None, ""]}}) == 0
    assert DB.subcontracts.count_documents({"deal_id": {"$exists": False}}) == 0
    assert DB.labour_register.count_documents({"subcontract_id": {"$nin": [None, ""]}, "sc_deal_id": {"$exists": False}}) == 0
    view = ok(fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60))
    names = {d["id"]: d["name"] for d in view["deals"]}
    assert {d["id"] for d in fx["deals"]} <= set(names) and "Deal 1" in names.values()
    assert all(t["deal_id"] in names for t in view["thekas"])


def test_two_deals_same_contractor_same_work_and_once_per_deal(fx):
    a, b = fx["stages"]
    assert a["work_id"] == b["work_id"] == fx["work"]["id"] and a["deal_id"] != b["deal_id"]
    again = fx["s"].post(SC, json={"site_id": fx["site"]["id"], "work_id": fx["work"]["id"], "party_id": fx["party"]["id"], "deal_id": fx["deals"][0]["id"]}, timeout=60)
    assert again.status_code == 409 and "pehle se" in again.json()["detail"]
    dup = fx["s"].post(f"{SC}/deals", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "name": fx["deals"][0]["name"].upper()}, timeout=60)
    assert dup.status_code == 409


def test_entry_picks_the_stage_and_its_rates(fx):
    r = _entry(fx, work_id=fx["work"]["id"])
    assert r.status_code == 400 and "Deal ka stage" in r.json()["detail"]
    e1, e2 = (ok(_entry(fx, subcontract_id=st["id"]))["entry"] for st in fx["stages"])
    assert (e1["total_amount"], e1["sc_deal_id"], e1["subcontract_id"]) == (60.0, fx["deals"][0]["id"], fx["stages"][0]["id"])
    assert (e2["total_amount"], e2["sc_deal_id"]) == (90.0, fx["deals"][1]["id"])
    fx["entries"] = (e1, e2)


def test_one_bill_one_deal(fx):
    e1, e2 = fx["entries"]
    base = {"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY, "remarks": "TEST C2 bill"}
    mixed = fx["s"].post(SB, json={**base, "entry_ids": [e1["id"], e2["id"]]}, timeout=60)
    assert mixed.status_code == 400 and "ek hi deal" in mixed.json()["detail"]
    reg_mixed = fx["s"].post(f"{LR}/bill", json={**base, "entry_ids": [e1["id"], e2["id"]]}, timeout=60)
    assert reg_mixed.status_code == 400 and "ek hi deal" in reg_mixed.json()["detail"]
    assert DB.labour_register.count_documents({"id": {"$in": [e1["id"], e2["id"]]}, "bill_id": {"$nin": [None, ""]}}) == 0   # claim given back
    billable = ok(fx["s"].get(f"{SB}/billable", params={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "deal_id": fx["deals"][0]["id"]}, timeout=60))
    assert [t["id"] for t in billable["thekas"]] == [fx["stages"][0]["id"]]
    bill = ok(fx["s"].post(SB, json={**base, "deal_id": fx["deals"][0]["id"], "entry_ids": [e1["id"]]}, timeout=60))["bill"]
    assert bill["sc_deal_id"] == fx["deals"][0]["id"] and bill["grand_total"] == 60.0
    outside = fx["s"].post(SB, json={**base, "deal_id": fx["deals"][0]["id"], "entry_ids": [e2["id"]]}, timeout=60)
    assert outside.status_code == 409
    reg = ok(fx["s"].post(f"{LR}/bill", json={**base, "entry_ids": [e2["id"]]}, timeout=60))["bill"]
    assert reg["sc_deal_id"] == fx["deals"][1]["id"] and reg["subcontract_ids"] == [fx["stages"][1]["id"]]


def test_deal_rename_close_reopen_and_delete_rules(fx):
    deal, stage = fx["deals"][1], fx["stages"][1]
    no_reason = fx["s"].put(f"{SC}/deals/{deal['id']}", json={"name": f"TEST C2 Furniture {RUN}"}, timeout=60)
    assert no_reason.status_code == 400
    renamed = ok(fx["s"].put(f"{SC}/deals/{deal['id']}", json={"name": f"TEST C2 Furniture {RUN}", "reason": "TEST naam"}, timeout=60))["deal"]
    assert renamed["name"] == f"TEST C2 Furniture {RUN}" and renamed["history"][-1]["changes"]["name"]["from"] == deal["name"]
    ok(fx["s"].put(f"{SC}/deals/{deal['id']}", json={"status": "closed", "reason": "TEST band"}, timeout=60))
    blocked = _entry(fx, subcontract_id=stage["id"])
    assert blocked.status_code == 409 and "band" in blocked.json()["detail"]
    ok(fx["s"].put(f"{SC}/deals/{deal['id']}", json={"status": "active", "reason": "TEST chalu"}, timeout=60))
    used = fx["s"].post(f"{SC}/deals/{deal['id']}/delete", json={"reason": "TEST delete"}, timeout=60)
    assert used.status_code == 409
    empty = ok(fx["s"].post(f"{SC}/deals", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "name": f"TEST C2 Khaali {RUN}"}, timeout=60))["deal"]
    ok(fx["s"].post(f"{SC}/deals/{empty['id']}/delete", json={"reason": "TEST khaali deal"}, timeout=60))
    assert DB.sc_deals.find_one({"id": empty["id"]})["status"] == "deleted"


def test_munshi_cannot_make_or_change_a_deal(fx):
    from auth_session_helper import login_session as again
    try:
        munshi = again("ST7301", "9111107302")
    except Exception:   # noqa: BLE001
        pytest.skip("munshi login not available")
    r = munshi.post(f"{SC}/deals", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "name": f"TEST C2 Munshi {RUN}"}, timeout=60)
    assert r.status_code == 403
