"""Contractor deals C3 (owner 2026-12-07): a stage typed by hand becomes a new Site Work; a stage taken from the Work Programme is
copied into Site Works once (or linked) and shows the stage's achieved %; billing stays manual. Kept fixture WP stage
'TEST C3 WP Fixture Stage' (achieved 35%) on TEST P13 Photo Site; every run makes one TEST deal and closes it."""
import os
import sys
import uuid

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
SW, SC, LR, WP = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register", f"{API}/work-programme"
STAGE = "TEST C3 WP Fixture Stage"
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
    stage = DB.wp_stage.find_one({"site_id": site["id"], "stage_name": STAGE}, {"_id": 0})
    if not stage:
        stage = ok(s.post(f"{WP}/stages", params={"site_id": site["id"]}, json={"stage_name": STAGE}, timeout=60))["stage"]
    ok(s.put(f"{WP}/stages/{stage['id']}/achieved-monthly", params={"site_id": site["id"]}, json={"cells": [{"month_no": 1, "achieved_pct": 35}]}, timeout=60))
    deal = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST C3 Building {RUN}"}, timeout=60))["deal"]
    data = {"s": s, "site": site, "party": party, "stage": stage, "deal": deal, "w": party["services"][0]}
    yield data
    for t in DB.subcontracts.find({"deal_id": deal["id"], "status": "active"}, {"_id": 0, "id": 1}):
        s.put(f"{SC}/{t['id']}", json={"status": "closed", "reason": "TEST C3 khatam"}, timeout=60)
    s.put(f"{SC}/deals/{deal['id']}", json={"status": "closed", "reason": "TEST C3 khatam"}, timeout=60)


def _stage(fx, **where):
    return fx["s"].post(SC, json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "deal_id": fx["deal"]["id"], **where}, timeout=60)


def test_stage_typed_by_hand_becomes_a_site_work(fx):
    name = f"TEST C3 Aadhi Chhat {RUN}"
    bad = _stage(fx, new_work_name=name, lines=[{"kind": "work", "item_id": "not-a-service", "unit": "", "rate": 5}])
    assert bad.status_code == 400
    assert DB.site_works.count_documents({"site_id": fx["site"]["id"], "name": name}) == 0      # nothing made when the stage is wrong
    w = fx["w"]
    theka = ok(_stage(fx, new_work_name=name, lines=[{"kind": "work", "item_id": w["item_id"], "unit": w["units"][0], "rate": 25},
                                                       {"kind": "attendance", "item_id": fx["party"]["services"][1]["item_id"], "rate": 700}]))["theka"]
    work = DB.site_works.find_one({"site_id": fx["site"]["id"], "name": name}, {"_id": 0})
    assert work and theka["work_id"] == work["id"] and theka["deal_id"] == fx["deal"]["id"] and len(theka["lines"]) == 2
    again = _stage(fx, new_work_name=name)
    assert again.status_code == 409


def test_stage_from_work_programme_is_copied_once_and_shows_progress(fx):
    theka = ok(_stage(fx, wp_stage_id=fx["stage"]["id"], fixed={"amount": 50000, "milestones": [{"name": "Aadha", "percent": 50}]}))["theka"]
    works = list(DB.site_works.find({"site_id": fx["site"]["id"], "wp_stage_id": fx["stage"]["id"], "status": {"$ne": "deleted"}}, {"_id": 0}))
    assert len(works) == 1 and theka["work_id"] == works[0]["id"] and works[0]["name"] == STAGE
    twice = _stage(fx, wp_stage_id=fx["stage"]["id"])
    assert twice.status_code == 409 and "pehle se" in twice.json()["detail"]
    view = ok(fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60))
    card = next(t for t in view["thekas"] if t["id"] == theka["id"])
    assert card["progress"]["wp"] == {"stage_id": fx["stage"]["id"], "stage_name": STAGE, "achieved_pct": 35.0}
    assert DB.bills.count_documents({"subcontract_ids": theka["id"]}) == 0      # progress never makes a bill


def test_stage_needs_a_work_and_unknown_wp_stage_is_refused(fx):
    assert _stage(fx).status_code == 400
    assert _stage(fx, wp_stage_id="no-such-stage").status_code == 404
