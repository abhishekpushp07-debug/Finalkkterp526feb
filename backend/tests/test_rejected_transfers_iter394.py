"""Iter 394: Phase 3 site transfer Rejected rule (ST7301, TEST data; ~100 s, two 31 s Checking rounds). A final Rejected transfer counts
nowhere: its legs leave site stock (cache and dated ledger) and transfer readers, its transit challan is Rejected with it, the list keeps it.
Final Reject waits while the destination already used the received material; a transit challan is decided only with its transfer;
a Rejected transfer takes no journey step and Edit makes it a fresh request. Stock is put back as found (everything returned)."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
TAG = f"T394{uuid.uuid4().hex[:5].upper()}"
IN_TYPES = ("grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive")      # = stock_periods
OUT_TYPES = ("consumption", "transfer_out", "adjustment_minus", "return_out", "issue")


def call(method, url, **kw):
    for attempt in range(2):
        r = method(url, timeout=120, **kw)
        if r.status_code < 500 or "Worker" not in r.text or attempt:
            return r
        time.sleep(3)


def ok(r):
    assert r.status_code == 200, (r.status_code, r.text[:400])
    return r.json()


def one(collection, eid):
    async def go(db):
        return await db[collection].find_one({"id": eid}, {"_id": 0})
    return _db(go)


def stock(owner, site, item):
    """(cache quantity, dated ledger quantity) of one item at one site."""
    rows = ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"]
    cache = sum(r["available_quantity"] for r in rows if r["item_id"] == item)

    async def ledger(db):
        total = 0.0
        async for row in db.stock_transactions.find({"site_id": site, "items.item_id": item, "checked_status": {"$ne": "rejected"}}, {"_id": 0}):
            sign = 1 if row["txn_type"] in IN_TYPES else -1 if row["txn_type"] in OUT_TYPES else 0
            total += sign * sum(abs(line.get("quantity") or 0) for line in row["items"] if line.get("item_id") == item)
        return round(total, 4)
    return round(cache, 4), _db(ledger)


def verify(person, module, eid, status, comment):
    return call(person.post, f"{API}/checking/{module}/{eid}/verify",
                json={"checked_status": status, "checkbox_confirmed": True, "comment": comment})


def transfer(owner, fx, qty, *, to=None, frm=None, item=None):
    line = item or fx["item"]
    body = {"transfer_date": TODAY, "source_site_id": frm or fx["src"], "destination_site_id": to or fx["dst"], "remarks": f"TEST {TAG}",
            "line_items": [{"item_id": line["item_id"], "item_name": line["item_name"], "unit": line["unit"], "quantity": qty,
                            "source_wp_stage_id": line.get("source_wp_stage_id")}]}
    return ok(call(owner.post, f"{API}/site-transfers", json=body))["transfer"]["id"]


def step(owner, tid, action, body=None):
    return ok(call(owner.post, f"{API}/site-transfers/{tid}/{action}", json=body or {}))


def move(qty, reason=None):
    return {"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": qty}], **({"reason": reason} if reason else {})}


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    src, dst = sites["S1 Site"], sites["S1 Site 230741"]
    have = {r["item_id"] for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{dst}"))["items"]}
    item = max((r for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{src}"))["items"]
                if r["item_id"] not in have and not r["source_wp_stage_id"] and r["available_quantity"] >= 8), key=lambda r: r["available_quantity"])
    fx = {"owner": owner, "first": first, "second": second, "src": src, "dst": dst, "item": item}
    fx["start"] = {"src": stock(owner, src, item["item_id"]), "dst": stock(owner, dst, item["item_id"])}
    fx["transit0"] = ok(call(owner.get, f"{API}/inventory/dashboard"))["in_transit_value"]
    # T1: dispatched 3, received 2, returned 1 (a whole journey)
    fx["T1"] = transfer(owner, fx, 3)
    step(owner, fx["T1"], "approve"); step(owner, fx["T1"], "dispatch")
    step(owner, fx["T1"], "receive", move(2)); step(owner, fx["T1"], "return", move(1, f"TEST {TAG} back"))
    # T2: dispatched 2, received 2, then the destination sends it on (T3): the received material is used
    fx["T2"] = transfer(owner, fx, 2)
    step(owner, fx["T2"], "approve"); step(owner, fx["T2"], "dispatch"); step(owner, fx["T2"], "receive", move(2))
    fx["T3"] = transfer(owner, fx, 2, frm=dst, to=src)
    step(owner, fx["T3"], "approve"); step(owner, fx["T3"], "dispatch")
    # T4: only requested (nothing moved)
    fx["T4"] = transfer(owner, fx, 1)
    fx["mid"] = {"src": stock(owner, src, item["item_id"]), "dst": stock(owner, dst, item["item_id"])}
    fx["t1_challan"] = one("site_transfers_v2", fx["T1"])["challan_id"]
    fx["t3_challan"] = one("site_transfers_v2", fx["T3"])["challan_id"]
    picks = [fx["T1"], fx["T2"], fx["T4"]]
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for eid in picks:
            ok(call(person.post, f"{API}/checking/site_transfers_v2/{eid}/open", json={"page_session_id": sid}))
        ok(call(person.post, f"{API}/checking/challans/{fx['t3_challan']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        if round_ == 1:
            fx["challan_reject"] = verify(person, "challans", fx["t3_challan"], "rejected", f"TEST {TAG} challan alone")
            fx["challan_flag"] = verify(person, "challans", fx["t3_challan"], "flagged", f"TEST {TAG} challan alone")
        for eid in picks:
            fx["answers"][(round_, eid)] = verify(person, "site_transfers_v2", eid, "rejected", f"TEST {TAG} reject round {round_}")
    fx["end"] = {"src": stock(owner, src, item["item_id"]), "dst": stock(owner, dst, item["item_id"])}
    return fx


def test_first_rejects_are_second_opinion(env):
    for eid in (env["T1"], env["T2"], env["T4"]):
        assert env["answers"][(1, eid)].status_code == 200, env["answers"][(1, eid)].text[:300]


def test_transit_challan_is_decided_with_its_transfer(env):
    for r in (env["challan_reject"], env["challan_flag"]):
        assert r.status_code == 409 and "Site Transfer" in r.text, r.text[:300]
    assert one("challans", env["t3_challan"])["checked_status"] == "unchecked"


def test_final_reject_waits_when_destination_used_the_material(env):
    r = env["answers"][(2, env["T2"])]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text, r.text[:300]
    assert one("site_transfers_v2", env["T2"])["checked_status"] == "flagged"


def test_rejected_transfer_leaves_stock_and_takes_its_legs_and_challan(env):
    assert env["answers"][(2, env["T1"])].status_code == 200, env["answers"][(2, env["T1"])].text[:300]
    t1 = one("site_transfers_v2", env["T1"])
    assert t1["checked_status"] == "rejected" and t1["status"] == "received"
    async def legs(db):
        return await db.stock_transactions.find({"transfer_id": env["T1"]}, {"_id": 0, "txn_type": 1, "checked_status": 1, "source_rejected": 1}).to_list(None)
    rows = _db(legs)
    assert sorted(r["txn_type"] for r in rows) == ["return_in", "transfer_in", "transfer_out"]
    assert all(r["checked_status"] == "rejected" and r["source_rejected"] for r in rows), rows
    assert one("challans", env["t1_challan"])["checked_status"] == "rejected"
    # T1 moved source -2 / destination +2 net; the Reject gives both back (cache and dated ledger alike)
    (sc0, sl0), (dc0, dl0) = env["mid"]["src"], env["mid"]["dst"]
    (sc1, sl1), (dc1, dl1) = env["end"]["src"], env["end"]["dst"]
    assert (sc1 - sc0, sl1 - sl0, dc1 - dc0, dl1 - dl0) == (2, 2, -2, -2), (env["mid"], env["end"])


def test_requested_transfer_rejected_without_stock(env):
    assert env["answers"][(2, env["T4"])].status_code == 200
    assert one("site_transfers_v2", env["T4"])["checked_status"] == "rejected"
    r = call(env["owner"].post, f"{API}/site-transfers/{env['T4']}/approve", json={})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]


def test_rejected_transfer_takes_no_journey_step(env):
    owner = env["owner"]
    for action in ("close", "quick-complete"):
        r = call(owner.post, f"{API}/site-transfers/{env['T1']}/{action}", json={})
        assert r.status_code == 409 and "Rejected" in r.text, (action, r.text[:300])


def test_readers_leave_rejected_transfer_out_and_list_keeps_it(env):
    owner = env["owner"]
    rows = ok(call(owner.get, f"{API}/site-transfers", params={"limit": 100}))["transfers"]
    assert {env["T1"], env["T4"]} <= {r["id"] for r in rows}
    cid = one("site_transfers_v2", env["T1"])["company_id"]
    kpi = ok(call(owner.get, f"{API}/site-transfer-kpi/1-summary"))
    async def counted(db):
        return await db.site_transfers_v2.count_documents({"company_id": cid, "checked_status": {"$ne": "rejected"}})
    assert sum(s["count"] for s in kpi["by_status"]) == _db(counted)
    summary = ok(call(owner.get, f"{API}/site-transfers/accounting/transfer-summary"))
    async def standing(db):
        total = 0.0
        async for row in db.stock_transactions.find({"company_id": cid, "transfer_id": {"$exists": True},
                                                     "checked_status": {"$ne": "rejected"}}, {"_id": 0, "total_amount": 1}):
            total += row.get("total_amount") or 0
        return round(total, 2)
    assert round(summary["total_amount"], 2) == _db(standing)


def test_edit_makes_rejected_transfer_a_fresh_request(env):
    owner, tid = env["owner"], env["T1"]
    before = stock(owner, env["src"], env["item"]["item_id"])
    ok(call(owner.put, f"{API}/site-transfers/{tid}", json={"transfer_date": TODAY, "lines": [{"quantity": 1}], "remarks": f"TEST {TAG} fixed"}))
    t1 = one("site_transfers_v2", tid)
    assert t1["status"] == "requested" and t1["checked_status"] == "unchecked" and not t1.get("challan_id")
    assert t1["receipts"] == [] and t1["returns"] == [] and len(t1["rejected_journeys"]) == 1
    assert "received_quantity" not in t1["line_items"][0] and t1["line_items"][0]["quantity"] == 1
    step(owner, tid, "approve"); step(owner, tid, "dispatch")
    after = stock(owner, env["src"], env["item"]["item_id"])
    assert (round(before[0] - after[0], 4), round(before[1] - after[1], 4)) == (1, 1), (before, after)
    new = one("site_transfers_v2", tid)
    assert new["challan_id"] != env["t1_challan"] and one("challans", env["t1_challan"])["checked_status"] == "rejected"
    step(owner, tid, "return", move(1, f"TEST {TAG} put back"))   # stock as found


def test_put_back_and_approve_the_waiting_one(env):
    owner = env["owner"]
    step(owner, env["T3"], "receive", move(2))                     # T2's 2 come home to the source
    r = verify(env["second"], "site_transfers_v2", env["T2"], "checked", f"TEST {TAG} approve after test")
    assert r.status_code == 200, r.text[:300]
    assert stock(owner, env["src"], env["item"]["item_id"]) == env["start"]["src"]
    assert stock(owner, env["dst"], env["item"]["item_id"]) == env["start"]["dst"]
    assert ok(call(owner.get, f"{API}/inventory/dashboard"))["in_transit_value"] == env["transit0"]
