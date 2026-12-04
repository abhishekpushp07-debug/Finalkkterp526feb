"""Iter 382: Phase 6 — Edit of a Stock entry of its own (ST7301 S1 cement at the Phase 2.5 site; ends where it started; ~15 s).

An issue's quantity change moves site stock by the difference; a plus adjustment's quantity / rate change re-values it; a Rejected
issue (its bag already back) goes out again when corrected and returns to Checking; a bill / challan stock row is not edited here."""
import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import ITEM, SITE, TODAY, _db, qty

API = f"{BASE_URL}/api"


def edit(owner, entry_id, quantity, rate=None, **extra):
    line = {"quantity": quantity, **({"rate": rate} if rate is not None else {})}
    return owner.put(f"{API}/inventory/transactions/{entry_id}", json={"txn_date": TODAY, "lines": [line], "remarks": "TEST stock edit", **extra})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    start = qty()
    c = owner.post(f"{API}/inventory/consumption", json={"consumption_date": TODAY, "site_id": SITE,
                   "items": [{**ITEM, "quantity": 1, "wp_stage_id": None}], "remarks": "TEST stock edit issue"})
    d = owner.post(f"{API}/inventory/adjustment", json={"adjustment_date": TODAY, "site_id": SITE, "adjustment_type": "increase",
                   "items": [{**ITEM, "quantity": 1, "rate": 1, "wp_stage_id": None}], "remarks": "TEST stock edit plus"})
    assert c.status_code == 200 and d.status_code == 200, (c.text, d.text)
    return {"owner": owner, "start": start, "c": c.json()["consumption"]["id"], "d": d.json()["adjustment"]["id"]}


def test_issue_and_plus_edits_move_stock_by_the_difference(env):
    owner, start = env["owner"], env["start"]
    assert qty() == start
    r = edit(owner, env["c"], 2)
    assert r.status_code == 200, r.text
    assert qty() == start - 1 and r.json()["entry"]["checked_status"] == "unchecked"
    r = edit(owner, env["d"], 3, rate=2)
    assert r.status_code == 200, r.text
    assert qty() == start + 1 and r.json()["entry"]["total_amount"] == 6
    assert edit(owner, env["c"], qty() + 500).status_code in (400, 409)
    assert qty() == start + 1
    assert edit(owner, env["d"], 2, rate=2).status_code == 200
    assert qty() == start


def test_rejected_issue_goes_out_again_when_corrected(env):
    owner = env["owner"]
    row = _db(lambda db: db.stock_transactions.find_one({"site_id": SITE, "txn_type": "consumption", "checked_status": "rejected",
                                                       "remarks": "TEST RJ stock: issue C to reject"}, {"_id": 0, "id": 1}, sort=[("created_at", -1)]))
    if not row:
        pytest.skip("no Rejected TEST issue left")
    before = qty()
    r = edit(owner, row["id"], 1)
    assert r.status_code == 200, r.text
    assert qty() == before - 1 and r.json()["entry"]["checked_status"] == "unchecked"


def test_bill_or_challan_stock_row_not_edited_here(env):
    row = _db(lambda db: db.stock_transactions.find_one({"site_id": SITE, "source_challan_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1}))
    assert edit(env["owner"], row["id"], 1).status_code == 409
