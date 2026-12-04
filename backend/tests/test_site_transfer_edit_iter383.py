"""Iter 383: Phase 6 — Edit of a site transfer (ST7301: S1 cement from the Phase 2.5 site to another site; ~15 s).

Requested: quantities / date change, approval again. Dispatched, nothing received: the source stock follows the new quantity, the
dispatch movement and transit challan follow. Received: not edited (409)."""
import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import ITEM, SITE, TODAY, _db, qty

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    site_co = _db(lambda db: db.sites.find_one({"id": SITE}, {"_id": 0, "company_id": 1}))["company_id"]
    dest = _db(lambda db: db.sites.find_one({"company_id": site_co, "id": {"$ne": SITE}, "status": {"$in": [None, "active"]}}, {"_id": 0, "id": 1}))
    assert dest
    r = owner.post(f"{API}/site-transfers", json={"transfer_date": TODAY, "source_site_id": SITE, "destination_site_id": dest["id"],
                                                 "line_items": [{**ITEM, "quantity": 1, "source_wp_stage_id": None, "wp_stage_id": None}], "remarks": "TEST transfer edit"})
    assert r.status_code == 200, r.text
    return {"owner": owner, "id": r.json()["transfer"]["id"]}


def edit(owner, tid, quantity):
    return owner.put(f"{API}/site-transfers/{tid}", json={"transfer_date": TODAY, "lines": [{"quantity": quantity}], "remarks": "TEST transfer edit"})


def test_requested_then_dispatched_edit(env):
    owner, tid = env["owner"], env["id"]
    r = edit(owner, tid, 2)
    assert r.status_code == 200, r.text
    assert r.json()["transfer"]["status"] == "requested" and r.json()["transfer"]["line_items"][0]["quantity"] == 2
    assert owner.post(f"{API}/site-transfers/{tid}/approve").status_code == 200
    start = qty()
    assert owner.post(f"{API}/site-transfers/{tid}/dispatch").status_code == 200
    assert qty() == start - 2
    r = edit(owner, tid, 1)
    assert r.status_code == 200, r.text
    assert qty() == start - 1
    t = owner.get(f"{API}/site-transfers/{tid}").json()
    t = t.get("transfer", t)
    challan = _db(lambda db: db.challans.find_one({"id": t["challan_id"]}, {"_id": 0, "line_items": 1, "total_amount": 1}))
    move = _db(lambda db: db.stock_transactions.find_one({"id": t["dispatch_movement_id"]}, {"_id": 0, "items": 1}))
    assert challan["line_items"][0]["quantity"] == 1 and move["items"][0]["quantity"] == 1


def test_received_transfer_not_edited(env):
    owner, tid = env["owner"], env["id"]
    got = owner.post(f"{API}/site-transfers/{tid}/receive")
    assert got.status_code == 200, got.text
    assert edit(owner, tid, 1).status_code == 409
