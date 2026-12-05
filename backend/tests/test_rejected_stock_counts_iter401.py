"""Iter 401: Phase 3 stock counts Rejected rule (ST7301, new TEST items on S1 Site; ~2.5 min, two 31 s Checking rounds).
A final Rejected count counts nowhere: the adjustments its approval posted leave site stock at their own value (an addition leaves,
a cut comes back) and leave the stock ledger. The final Reject waits while the added material is already used. A Rejected count is
not approved and leaves the approval queue; Edit (recount) sends it back to pending approval and Checking. The adjustment rows of a
count are decided with their count (not listed or decided alone in Checking)."""
import time
import uuid

import pytest

from test_rejected_openings_iter396 import API, TAG, call, ok, one, opening, party
from test_rejected_stock_iter370 import TODAY, _db
from auth_session_helper import login_session


def stock(cid, site, item):
    async def go(db):
        rows = await db.inventory_stock.find({"company_id": cid, "site_id": site, "item_id": item, "wp_stage_id": None}, {"_id": 0}).to_list(None)
        return round(sum(r.get("quantity") or 0 for r in rows), 4), round(sum(r.get("value") or 0 for r in rows), 2)
    return _db(go)


def rows_of(count_id):
    async def go(db):
        return await db.stock_transactions.find({"source_stock_count_id": count_id}, {"_id": 0}).to_list(None)
    return _db(go)


def counter(cid):
    async def go(db):
        doc = await db.number_series.find_one({"company_id": cid, "series_type": "stock_count"}, {"_id": 0, "current_number": 1},
                                              sort=[("financial_year", -1)])
        return (doc or {}).get("current_number", 0)
    return _db(go)


def rows_in(value):
    if isinstance(value, dict):
        return ([value] if "stage" in value and "ref" in value else []) + [r for v in value.values() for r in rows_in(v)]
    return [r for v in value for r in rows_in(v)] if isinstance(value, list) else []


def line(item, qty):
    return {"item_id": item["id"], "item_name": item["name"], "unit": "bag", "physical_qty": qty}


def make(owner, site, lines, approve=True):
    session = ok(call(owner.post, f"{API}/stock-count/sessions", json={"site_id": site, "count_date": TODAY, "items": lines,
                                                                      "remarks": f"TEST {TAG} count"}))["session"]
    if approve:
        ok(call(owner.post, f"{API}/stock-count/sessions/{session['id']}/approve", json={"approve": True, "remarks": f"TEST {TAG}"}))
    return session


def edit(owner, session, lines, reason=""):
    return call(owner.put, f"{API}/stock-count/sessions/{session['id']}", json={"count_date": TODAY, "items": lines, "remarks": f"TEST {TAG} recount",
                                                                               "correction_reason": reason})


def review(person, ids, status):
    sid = f"t401 {TAG} {uuid.uuid4()}"
    for i in ids:
        ok(call(person.post, f"{API}/checking/stock_counts/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: call(person.post, f"{API}/checking/stock_counts/{i}/verify", json={"checked_status": s, "checkbox_confirmed": True,
                                                                               "comment": f"TEST {TAG} {s}"}) for i, s in zip(ids, status)}


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    site, other = sites["S1 Site"], sites["S1 Site 230741"]
    cid = one("sites", site)["company_id"]
    stock_row = next(r for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"] if not r["source_wp_stage_id"])
    category = one("items", stock_row["item_id"]).get("category_id")
    items = [ok(call(owner.post, f"{API}/items", json={"name": f"TEST {TAG} Count{i}", "unit": "bag", "category_id": category})) for i in (1, 2, 3, 4)]
    i1, i2, i3, i4 = [i.get("item", i) for i in items]
    for item, value in ((i1, 1000), (i2, 500), (i3, 300), (i4, 200)):
        opening(owner, "stock", item["id"], value, site_id=site, quantity=10, unit="bag")
    c1 = make(owner, site, [line(i1, 13), line(i2, 8)])                     # +3 at 100, -2 at 50: rejected, then edited
    before = counter(cid)
    bad = call(owner.post, f"{API}/stock-count/sessions", json={"site_id": site, "count_date": TODAY, "items": [line(i1, 1), line(i1, 2)]})
    numbered = counter(cid) - before
    c2 = make(owner, site, [line(i3, 14)])                                  # +4: used by a transfer, the final Reject waits
    c3 = make(owner, site, [line(i1, 20)], approve=False)                   # pending, rejected before approval
    c4 = make(owner, site, [line(i2, 8)], approve=False)                    # pending, Checked
    c5 = make(owner, site, [line(i4, 12)])                                  # +2: left final Rejected (snapshot twin)
    move_line = {"item_id": i3["id"], "item_name": i3["name"], "unit": "bag", "quantity": 12}
    move = ok(call(owner.post, f"{API}/site-transfers", json={"transfer_date": TODAY, "source_site_id": site, "destination_site_id": other,
                                                             "remarks": f"TEST {TAG}", "line_items": [move_line]}))["transfer"]["id"]
    for action in ("approve", "dispatch"):
        ok(call(owner.post, f"{API}/site-transfers/{move}/{action}", json={}))
    after_approve = {"i1": stock(cid, site, i1["id"]), "i2": stock(cid, site, i2["id"]), "i3": stock(cid, site, i3["id"])}
    first_round = review(first, [c1["id"], c2["id"], c3["id"], c4["id"], c5["id"]], ["rejected", "rejected", "rejected", "checked", "rejected"])
    derived = call(first.post, f"{API}/checking/stock_transactions/{rows_of(c1['id'])[0]['id']}/verify",
                   json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST {TAG} row alone"})
    second_round = review(second, [c1["id"], c2["id"], c3["id"], c5["id"]], ["rejected"] * 4)
    yield dict(owner=owner, first=first, second=second, site=site, cid=cid, i1=i1, i2=i2, i3=i3, i4=i4, c1=c1, c2=c2, c3=c3, c4=c4, c5=c5, move=move,
               bad=bad, numbered=numbered, after_approve=after_approve, first_round=first_round, derived=derived, second_round=second_round)


def test_create_checks_lines_before_taking_a_number(env):
    assert env["bad"].status_code == 400 and "once" in env["bad"].text and env["numbered"] == 0, (env["bad"].text[:200], env["numbered"])
    assert int(env["c2"]["count_no"][2:7]) == int(env["c1"]["count_no"][2:7]) + 1


def test_approval_posted_valued_adjustments_outside_checking(env):
    got = env["after_approve"]
    assert got["i1"] == (13, 1300) and got["i2"] == (8, 400) and got["i3"][0] == 2, got
    kinds = sorted(r["txn_type"] for r in rows_of(env["c1"]["id"]))
    assert kinds == ["adjustment_minus", "adjustment_plus"]
    listed = {e["id"] for e in ok(call(env["first"].get, f"{API}/checking/pending", params={"module": "stock_transactions"}))["entries"]}
    assert not listed & {r["id"] for r in rows_of(env["c1"]["id"]) + rows_of(env["c2"]["id"])}
    assert env["derived"].status_code == 404, env["derived"].text[:300]                   # not a Checking entry of its own
    row = rows_of(env["c2"]["id"])[0]
    got = ok(call(env["owner"].get, f"{API}/inventory/transactions/{row['id']}"))
    assert "Stock count" in got["edit_blocked"], got.get("edit_blocked")
    r = call(env["owner"].put, f"{API}/inventory/transactions/{row['id']}", json={"txn_date": TODAY, "lines": [{"quantity": 1}]})
    assert r.status_code == 409 and "Stock count" in r.text, r.text[:300]              # corrected through its count


def test_first_reject_is_second_opinion(env):
    for key in ("c1", "c2", "c3", "c5"):
        r = env["first_round"][env[key]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "flagged", (key, r.text[:300])
    assert env["first_round"][env["c4"]["id"]].status_code == 200 and one("stock_counts", env["c4"]["id"])["checked_status"] == "checked"


def test_final_reject_takes_the_difference_out_of_stock(env):
    cid, site = env["cid"], env["site"]
    for key in ("c1", "c3", "c5"):
        r = env["second_round"][env[key]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "rejected", (key, r.text[:300])
    assert stock(cid, site, env["i1"]["id"]) == (10, 1000) and stock(cid, site, env["i2"]["id"]) == (10, 500)
    assert stock(cid, site, env["i4"]["id"]) == (10, 200)
    c1 = one("stock_counts", env["c1"]["id"])
    assert c1["status"] == "approved" and c1["checked_status"] == "rejected" and c1["adjustments_withdrawn"] is True
    assert all(r["checked_status"] == "rejected" and r["source_rejected"] is True for r in rows_of(env["c1"]["id"]))
    assert not rows_of(env["c3"]["id"]) and one("stock_counts", env["c3"]["id"])["status"] == "pending"
    ledger = ok(call(env["owner"].get, f"{API}/inventory/stock-ledger/{env['i1']['id']}", params={"site_id": site}))
    assert ledger["closing_qty"] == 10 and ledger["item"]["total_stock"] == 10
    assert not {e["id"] for e in ledger["ledger"]} & {r["id"] for r in rows_of(env["c1"]["id"])}


def test_final_reject_waits_while_the_added_material_is_used(env):
    r = env["second_round"][env["c2"]["id"]]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text, r.text[:300]
    assert one("stock_counts", env["c2"]["id"])["checked_status"] == "flagged"
    assert all(row["checked_status"] != "rejected" and not row.get("source_rejected") for row in rows_of(env["c2"]["id"]))
    assert stock(env["cid"], env["site"], env["i3"]["id"])[0] == 2


def test_rejected_count_is_not_approved_and_leaves_the_queue(env):
    owner = env["owner"]
    r = call(owner.post, f"{API}/stock-count/sessions/{env['c3']['id']}/approve", json={"approve": True})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]
    assert one("stock_counts", env["c3"]["id"])["status"] == "pending"
    queue = ok(call(owner.get, f"{API}/reports/operations/approval-workflow", params={"site_id": env["site"]}))
    stages = {key: {r["stage"] for r in rows_in(queue) if env[key]["count_no"] in (r.get("ref") or "")} for key in ("c3", "c4")}
    assert stages["c3"] == {"correction"} and "stock count" in stages["c4"], stages   # waits for correction, not for approval
    ok(call(owner.post, f"{API}/stock-count/sessions/{env['c3']['id']}/approve", json={"approve": False, "remarks": f"TEST {TAG} closed"}))
    assert one("stock_counts", env["c3"]["id"])["status"] == "rejected"                 # an approval-Reject may still close it


def test_edit_refusals_and_rights(env):
    owner, i1, i2, i3 = env["owner"], env["i1"], env["i2"], env["i3"]
    r = edit(owner, env["c2"], [line(i3, 15)])
    assert r.status_code == 409 and "Approved" in r.text, r.text[:300]                    # approved, stock still posted
    r = edit(owner, env["c4"], [line(i2, 9)])
    assert r.status_code == 400 and "reason" in r.text, r.text[:300]                      # checked: needs a reason
    r = call(env["first"].put, f"{API}/stock-count/sessions/{env['c3']['id']}", json={"count_date": TODAY, "items": [line(i1, 11)]})
    assert r.status_code == 403, r.text[:300]
    outsider = login_session("JO2026", "9000000201")
    r = call(outsider.put, f"{API}/stock-count/sessions/{env['c3']['id']}", json={"count_date": TODAY, "items": [line(i1, 11)]})
    assert r.status_code == 404, r.text[:300]
    r = edit(owner, env["c3"], [line(i1, 11), line(i1, 12)])
    assert r.status_code == 400 and one("stock_counts", env["c3"]["id"])["checked_status"] == "rejected"
    got = ok(edit(owner, env["c4"], [line(i2, 9)], reason="TEST recounted bag"))["session"]
    assert got["checked_status"] == "unchecked" and got["correction_reason"] == "TEST recounted bag" and got["items"][0]["variance_qty"] == -1


def test_edit_of_rejected_pending_count_goes_back_to_approval_and_checking(env):
    owner, cid, site = env["owner"], env["cid"], env["site"]
    got = ok(edit(owner, env["c3"], [line(env["i1"], 11)]))["session"]
    assert got["status"] == "pending" and got["checked_status"] == "unchecked" and got["revision"] == 2
    doc = one("stock_counts", env["c3"]["id"])
    assert not doc.get("flagged_by") and not doc.get("checked_by") and len(doc["recounts"]) == 1
    assert doc["items"][0]["system_qty"] == 10 and doc["items"][0]["variance_qty"] == 1
    listed = {e["id"] for e in ok(call(env["first"].get, f"{API}/checking/pending", params={"module": "stock_counts"}))["entries"]}
    assert env["c3"]["id"] in listed
    ok(call(owner.post, f"{API}/stock-count/sessions/{env['c3']['id']}/approve", json={"approve": True}))
    assert stock(cid, site, env["i1"]["id"]) == (11, 1100)


def test_edit_of_rejected_approved_count_posts_the_recount(env):
    owner, cid, site, c1 = env["owner"], env["cid"], env["site"], env["c1"]
    old = {r["id"] for r in rows_of(c1["id"])}
    got = ok(edit(owner, c1, [line(env["i1"], 12), line(env["i2"], 9)]))["session"]
    assert got["status"] == "pending" and got["checked_status"] == "unchecked"
    assert not one("stock_counts", c1["id"]).get("adjustments_withdrawn")
    ok(call(owner.post, f"{API}/stock-count/sessions/{c1['id']}/approve", json={"approve": True}))
    assert stock(cid, site, env["i1"]["id"]) == (12, 1200) and stock(cid, site, env["i2"]["id"]) == (9, 450)
    rows = rows_of(c1["id"])
    assert all(r["source_rejected"] for r in rows if r["id"] in old) and len([r for r in rows if r["id"] not in old]) == 2
    r = edit(owner, c1, [line(env["i1"], 13), line(env["i2"], 9)])
    assert r.status_code == 409, r.text[:300]                                              # approved again: stock posted


def test_put_back_and_check_the_waiting_one(env):
    owner = env["owner"]
    ok(call(owner.post, f"{API}/site-transfers/{env['move']}/return", json={"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": 12}],
                                                                            "reason": f"TEST {TAG} back"}))
    assert stock(env["cid"], env["site"], env["i3"]["id"])[0] == 14
    r = call(env["second"].post, f"{API}/checking/stock_counts/{env['c2']['id']}/verify",
             json={"checked_status": "checked", "checkbox_confirmed": True, "comment": f"TEST {TAG} approve after test"})
    assert r.status_code == 200, r.text[:300]
