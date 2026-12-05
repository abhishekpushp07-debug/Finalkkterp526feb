"""Iter 402 (T2T independent): Phase 3 stock counts Rejected rule - edge cases (ST7301, new TEST items on S1 Site; ~4 Checking rounds of 31 s).
Covers: negative-only count reject restores qty+value; approved count with zero adjustments final Rejected; recount after reject where
stock moved; reject -> edit -> approve -> reject cycle (second withdrawal takes only the NEW adjustments); double approve race;
approve vs final-Reject race; site-scoped user; approval-rejected count edit; create validation before numbering."""
import threading
import time
import uuid

import pytest

from test_rejected_openings_iter396 import API, TAG, call, ok, one, opening
from test_rejected_stock_iter370 import TODAY, _db
from test_rejected_stock_counts_iter401 import stock, rows_of, counter, line, make, edit
from auth_session_helper import login_session

R = {}  # results gathered by the module fixture


def review_open(person, ids):
    sid = f"t402 {TAG} {uuid.uuid4()}"
    for i in ids:
        ok(call(person.post, f"{API}/checking/stock_counts/{i}/open", json={"page_session_id": sid}))


def verify(person, i, status):
    return call(person.post, f"{API}/checking/stock_counts/{i}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                             "comment": f"TEST {TAG} {status}"})


def parallel(*fns):
    out = [None] * len(fns)
    def run(k, f):
        out[k] = f()
    ts = [threading.Thread(target=run, args=(k, f)) for k, f in enumerate(fns)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return out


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
    items = [ok(call(owner.post, f"{API}/items", json={"name": f"TEST {TAG} T2T{i}", "unit": "bag", "category_id": category})) for i in range(1, 6)]
    x1, x2, x3, x4, x5 = [i.get("item", i) for i in items]
    for item, value in ((x1, 1000), (x2, 500), (x3, 300), (x4, 200)):
        opening(owner, "stock", item["id"], value, site_id=site, quantity=10, unit="bag")
    R.update(owner=owner, first=first, second=second, site=site, other=other, cid=cid, x1=x1, x2=x2, x3=x3, x4=x4, x5=x5)

    # create validation before numbering: negative qty / empty list
    before = counter(cid)
    R["neg"] = call(owner.post, f"{API}/stock-count/sessions", json={"site_id": site, "count_date": TODAY, "items": [line(x1, -1)]})
    R["empty"] = call(owner.post, f"{API}/stock-count/sessions", json={"site_id": site, "count_date": TODAY, "items": []})
    R["numbered"] = counter(cid) - before

    cA = make(owner, site, [line(x1, 6)])                 # negative only: -4 at 100
    R["A_after_approve"] = stock(cid, site, x1["id"])
    cB = make(owner, site, [line(x2, 10)])                # zero variance, approved: no adjustments
    cE = make(owner, site, [line(x3, 13)], approve=False)  # race: approve vs final reject
    # double approve race
    cD = make(owner, site, [line(x4, 12)], approve=False)
    R["double"] = parallel(*[lambda: call(owner.post, f"{API}/stock-count/sessions/{cD['id']}/approve", json={"approve": True})] * 3)
    R["D_stock"], R["D_rows"] = stock(cid, site, x4["id"]), rows_of(cD["id"])
    # approval-rejected count then edited
    cG = make(owner, site, [line(x2, 11)], approve=False)
    ok(call(owner.post, f"{API}/stock-count/sessions/{cG['id']}/approve", json={"approve": False, "remarks": f"TEST {TAG} no"}))
    R["G_edit"] = edit(owner, cG, [line(x2, 10)])
    # site-scoped supervisor: count on the other site
    cS = make(owner, other, [line(x5, 0)], approve=False)
    sup = login_session("ST7301", "9111107302")
    R["sup_other"] = call(sup.put, f"{API}/stock-count/sessions/{cS['id']}", json={"count_date": TODAY, "items": [line(x5, 0)]})
    R["sup_get_other"] = call(sup.get, f"{API}/stock-count/sessions/{cS['id']}")
    R.update(cA=cA, cB=cB, cE=cE, cD=cD, cG=cG, cS=cS)

    # Round 1: first checker rejects A, B, E (2nd opinion)
    review_open(first, [cA["id"], cB["id"], cE["id"]])
    time.sleep(31)
    R["r1"] = {k: verify(first, c["id"], "rejected") for k, c in (("A", cA), ("B", cB), ("E", cE))}
    # edit while waiting in 2nd Opinion (pending E) is checked after the race; approve of flagged count allowed?
    # Round 2: second checker - race on E first, then A and B
    review_open(second, [cA["id"], cB["id"], cE["id"]])
    time.sleep(31)
    R["race"] = parallel(lambda: call(owner.post, f"{API}/stock-count/sessions/{cE['id']}/approve", json={"approve": True}),
                         lambda: verify(second, cE["id"], "rejected"))
    R["E_doc"], R["E_rows"], R["E_stock"] = one("stock_counts", cE["id"]), rows_of(cE["id"]), stock(cid, site, x3["id"])
    R["r2"] = {k: verify(second, c["id"], "rejected") for k, c in (("A", cA), ("B", cB))}
    R["A_after_reject"], R["A_rows1"] = stock(cid, site, x1["id"]), rows_of(cA["id"])
    R["A_doc1"], R["B_doc"], R["B_rows"] = one("stock_counts", cA["id"]), one("stock_counts", cB["id"]), rows_of(cB["id"])
    R["B_edit"] = edit(owner, cB, [line(x2, 10)])

    # stock moves (2 of x1 leave by transfer), then recount A
    move = ok(call(owner.post, f"{API}/site-transfers", json={"transfer_date": TODAY, "source_site_id": site, "destination_site_id": other,
                                                             "remarks": f"TEST {TAG}", "line_items": [{"item_id": x1["id"], "item_name": x1["name"], "unit": "bag", "quantity": 2}]}))["transfer"]["id"]
    for action in ("approve", "dispatch"):
        ok(call(owner.post, f"{API}/site-transfers/{move}/{action}", json={}))
    R["move"] = move
    R["A_moved"] = stock(cid, site, x1["id"])
    R["A_edit"] = edit(owner, cA, [line(x1, 7)])
    R["A_doc2"] = one("stock_counts", cA["id"])
    R["A_reapprove"] = call(owner.post, f"{API}/stock-count/sessions/{cA['id']}/approve", json={"approve": True})
    R["A_after_reapprove"], R["A_rows2"] = stock(cid, site, x1["id"]), rows_of(cA["id"])

    # Rounds 3 & 4: reject A again (first -> 2nd opinion, second -> final)
    review_open(first, [cA["id"]])
    time.sleep(31)
    R["r3"] = verify(first, cA["id"], "rejected")
    review_open(second, [cA["id"]])
    time.sleep(31)
    R["r4"] = verify(second, cA["id"], "rejected")
    R["A_after_reject2"], R["A_rows3"] = stock(cid, site, x1["id"]), rows_of(cA["id"])
    R["ledger"] = ok(call(owner.get, f"{API}/inventory/stock-ledger/{x1['id']}", params={"site_id": site}))
    # put the moved material back
    R["return"] = call(owner.post, f"{API}/site-transfers/{move}/return", json={"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": 2}],
                                                                          "reason": f"TEST {TAG} back"})
    R["A_final"] = stock(cid, site, x1["id"])
    print("T402 ids", {k: R[k]["id"] for k in ("cA", "cB", "cE", "cD", "cG", "cS")}, "move", move, "items", [x["id"] for x in (x1, x2, x3, x4, x5)])
    yield R


def test_create_validation_before_number(env):
    assert env["neg"].status_code in (400, 422) and env["empty"].status_code in (400, 422), (env["neg"].text[:200], env["empty"].text[:200])
    assert env["numbered"] == 0


def test_negative_only_count_reject_restores_value(env):
    assert env["A_after_approve"] == (6, 600), env["A_after_approve"]
    assert env["r1"]["A"].status_code == 200 and env["r1"]["A"].json()["checked_status"] == "flagged", env["r1"]["A"].text[:300]
    assert env["r2"]["A"].status_code == 200 and env["r2"]["A"].json()["checked_status"] == "rejected", env["r2"]["A"].text[:300]
    assert env["A_after_reject"] == (10, 1000), env["A_after_reject"]
    assert [r["txn_type"] for r in env["A_rows1"]] == ["adjustment_minus"] and env["A_rows1"][0]["source_rejected"] is True
    assert env["A_doc1"]["adjustments_withdrawn"] is True


def test_approved_zero_variance_count_final_reject(env):
    assert env["r2"]["B"].status_code == 200 and env["B_doc"]["checked_status"] == "rejected", env["r2"]["B"].text[:300]
    assert env["B_rows"] == [] and not env["B_doc"].get("adjustments_withdrawn")
    assert env["B_edit"].status_code == 200 and env["B_edit"].json()["session"]["status"] == "pending", env["B_edit"].text[:300]


def test_double_approve_race_posts_once(env):
    codes = sorted(r.status_code for r in env["double"])
    assert codes.count(200) == 1, [(r.status_code, r.text[:150]) for r in env["double"]]
    assert env["D_stock"] == (12, 240) and len(env["D_rows"]) == 1, (env["D_stock"], len(env["D_rows"]))


def test_approve_vs_final_reject_race_consistent(env):
    """Whatever wins, a final Rejected count must not leave its adjustments counting."""
    a, v = env["race"]
    doc, rows = env["E_doc"], env["E_rows"]
    print("race approve", a.status_code, a.text[:200], "verify", v.status_code, v.text[:200], "doc", doc["status"], doc["checked_status"],
          "withdrawn", doc.get("adjustments_withdrawn"), "rows", [(r["txn_type"], r.get("source_rejected")) for r in rows], env["E_stock"])
    live = [r for r in rows if not r.get("source_rejected")]
    assert not (doc["checked_status"] == "rejected" and live), "final Rejected count left live adjustments"


def test_recount_after_reject_where_stock_moved(env):
    assert env["A_moved"] == (8, 800), env["A_moved"]
    assert env["A_edit"].status_code == 200, env["A_edit"].text[:300]
    doc = env["A_doc2"]
    assert doc["status"] == "pending" and doc["checked_status"] == "unchecked" and doc["revision"] == 2 and len(doc["recounts"]) == 1
    assert doc["items"][0]["system_qty"] == 8 and doc["items"][0]["variance_qty"] == -1 and not doc.get("adjustments_withdrawn")
    assert env["A_reapprove"].status_code == 200, env["A_reapprove"].text[:300]
    assert env["A_after_reapprove"] == (7, 700) and len(env["A_rows2"]) == 2


def test_second_cycle_withdraws_only_new_adjustments(env):
    assert env["r3"].status_code == 200 and env["r3"].json()["checked_status"] == "flagged", env["r3"].text[:300]
    assert env["r4"].status_code == 200 and env["r4"].json()["checked_status"] == "rejected", env["r4"].text[:300]
    assert env["A_after_reject2"] == (8, 800), env["A_after_reject2"]
    assert len(env["A_rows3"]) == 2 and all(r["source_rejected"] and r["checked_status"] == "rejected" for r in env["A_rows3"])
    ids = {r["id"] for r in env["A_rows3"]}
    assert not {e["id"] for e in env["ledger"]["ledger"]} & ids and env["ledger"]["closing_qty"] == 8


def test_approval_rejected_count_edit(env):
    assert env["G_edit"].status_code == 200 and env["G_edit"].json()["session"]["status"] == "pending", env["G_edit"].text[:300]


def test_site_scoped_user_cannot_edit_other_site(env):
    assert env["sup_other"].status_code in (403, 404), (env["sup_other"].status_code, env["sup_other"].text[:200])


def test_returned_stock_back_to_opening(env):
    assert env["return"].status_code == 200, env["return"].text[:300]
    assert env["A_final"] == (10, 1000), env["A_final"]
