"""Iter 395 (tester): independent Phase 3 site transfer Rejected-rule checks (ST7301, NEW TEST data, remarks 'TEST T2T ...').
Faces crossed: partial receipt + return then final Reject (source +dispatched-returned, destination -received; cache == dated ledger),
2nd Opinion (flagged) still counts in transit / KPI / accounting, every journey step refused on a Rejected transfer, dated used-after
check (destination sent the material on yesterday, holds the same qty again today -> Final Reject must wait), two receipts where only
the sum is no longer held (must wait), transit challan approve allowed but reject/flag refused, Edit of a Rejected dispatched transfer
with a different qty then re-dispatch (NEW leg + NEW challan, old stay rejected). Stock is put back as found. ~3-4 min."""
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
TAG = f"T2T{uuid.uuid4().hex[:5].upper()}"
YDAY = (date.fromisoformat(TODAY) - timedelta(days=1)).isoformat()
IN_TYPES = ("grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive")
OUT_TYPES = ("consumption", "transfer_out", "adjustment_minus", "return_out", "issue")
P10, S1C = "ff4dd763-09a7-449a-8008-06961232be1b", "78252ccd-d321-421a-8701-8d05a8c12ca8"   # items the destination does not hold


def call(method, url, **kw):
    for attempt in range(3):
        r = method(url, timeout=120, **kw)
        if (r.status_code < 500 or "Worker" not in r.text) and r.status_code != 423 or attempt == 2:
            return r
        time.sleep(3)


def ok(r):
    assert r.status_code == 200, (r.status_code, r.text[:400])
    return r.json()


def one(collection, eid):
    async def go(db):
        return await db[collection].find_one({"id": eid}, {"_id": 0})
    return _db(go)


def legs_of(tid):
    async def go(db):
        return await db.stock_transactions.find({"transfer_id": tid}, {"_id": 0}).to_list(None)
    return _db(go)


def stock(owner, site, item):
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


def make(fx, item, qty, *, frm, to, day=TODAY):
    line = fx["items"][item]
    body = {"transfer_date": day, "source_site_id": frm, "destination_site_id": to, "remarks": f"TEST T2T {TAG}",
            "line_items": [{"item_id": line["item_id"], "item_name": line["item_name"], "unit": line["unit"], "quantity": qty,
                            "source_wp_stage_id": None}]}
    return ok(call(fx["owner"].post, f"{API}/site-transfers", json=body))["transfer"]["id"]


def step(owner, tid, action, body=None):
    return ok(call(owner.post, f"{API}/site-transfers/{tid}/{action}", json=body or {}))


def move(qty, day=TODAY, reason=None):
    return {"receipt_date": day, "items": [{"line_index": 0, "quantity": qty}], **({"reason": reason} if reason else {})}


def readers(owner, cid):
    """What the transfer readers count right now."""
    kpi = ok(call(owner.get, f"{API}/site-transfer-kpi/1-summary"))
    acc = ok(call(owner.get, f"{API}/site-transfers/accounting/transfer-summary"))

    async def counts(db):
        return (await db.site_transfers_v2.count_documents({"company_id": cid, "checked_status": {"$ne": "rejected"}}),
                await db.site_transfers_v2.count_documents({"company_id": cid}))
    return {"transit": ok(call(owner.get, f"{API}/inventory/dashboard"))["in_transit_value"],
            "kpi_count": sum(s["count"] for s in kpi["by_status"]), "acc_total": round(acc["total_amount"], 2), "db": _db(counts),
            "report": call(owner.get, f"{API}/inventory-reports/transfers").text}


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    src, dst = sites["S1 Site"], sites["S1 Site 230741"]
    rows = ok(call(owner.get, f"{API}/site-transfers/available-stock/{src}"))["items"]
    items = {r["item_id"]: r for r in rows if not r["source_wp_stage_id"] and r["item_id"] in (P10, S1C)}
    assert len(items) == 2 and items[S1C]["available_quantity"] >= 12, items
    fx = {"owner": owner, "first": first, "second": second, "src": src, "dst": dst, "items": items, "log": []}
    fx["start"] = {(s, i): stock(owner, s, i) for s in (src, dst) for i in (P10, S1C)}
    fx["transit0"] = ok(call(owner.get, f"{API}/inventory/dashboard"))["in_transit_value"]
    # --- item P10: dated used-after + two-receipt sum faces ---
    fx["TA"] = make(fx, P10, 2, frm=src, to=dst, day=YDAY)                      # received 2 yesterday
    step(owner, fx["TA"], "approve"); step(owner, fx["TA"], "dispatch"); step(owner, fx["TA"], "receive", move(2, YDAY))
    fx["TX"] = make(fx, P10, 2, frm=dst, to=src, day=YDAY)                      # destination sent 2 on yesterday
    step(owner, fx["TX"], "approve"); step(owner, fx["TX"], "dispatch")
    fx["TB"] = make(fx, P10, 2, frm=src, to=dst)                                # destination gets 2 again today
    step(owner, fx["TB"], "approve"); step(owner, fx["TB"], "dispatch"); step(owner, fx["TB"], "receive", move(2))
    fx["TC"] = make(fx, P10, 3, frm=src, to=dst)                                # two receipts 1 + 2
    step(owner, fx["TC"], "approve"); step(owner, fx["TC"], "dispatch")
    step(owner, fx["TC"], "receive", move(1)); step(owner, fx["TC"], "receive", move(2))
    fx["TY"] = make(fx, P10, 3, frm=dst, to=src)                                # destination sends 3 on: holds 2 (< 3, >= each receipt)
    step(owner, fx["TY"], "approve"); step(owner, fx["TY"], "dispatch")
    # --- item S1C: partial receipt + return, dispatched-only, requested-only ---
    fx["TP"] = make(fx, S1C, 5, frm=src, to=dst)
    step(owner, fx["TP"], "approve"); step(owner, fx["TP"], "dispatch")
    step(owner, fx["TP"], "receive", move(2)); step(owner, fx["TP"], "return", move(1, reason=f"TEST T2T {TAG} back"))
    fx["TD"] = make(fx, S1C, 2, frm=src, to=dst)
    step(owner, fx["TD"], "approve"); step(owner, fx["TD"], "dispatch")
    fx["TR"] = make(fx, S1C, 1, frm=src, to=dst)
    for k in ("TA", "TC", "TP", "TD", "TB"):
        fx[k + "_doc"] = one("site_transfers_v2", fx[k])
    cid = fx["TP_doc"]["company_id"]
    fx["cid"] = cid
    fx["mid"] = {(s, i): stock(owner, s, i) for s in (src, dst) for i in (P10, S1C)}
    fx["r0"] = readers(owner, cid)
    picks = ["TA", "TC", "TP", "TD", "TR"]
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for k in picks:
            ok(call(person.post, f"{API}/checking/site_transfers_v2/{fx[k]}/open", json={"page_session_id": sid}))
        if round_ == 1:
            ok(call(person.post, f"{API}/checking/challans/{fx['TB_doc']['challan_id']}/open", json={"page_session_id": sid}))
            ok(call(person.post, f"{API}/checking/challans/{fx['TD_doc']['challan_id']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        if round_ == 1:
            fx["challan_flag"] = verify(person, "challans", fx["TD_doc"]["challan_id"], "flagged", f"TEST T2T {TAG}")
            fx["challan_reject"] = verify(person, "challans", fx["TD_doc"]["challan_id"], "rejected", f"TEST T2T {TAG}")
            fx["challan_ok"] = verify(person, "challans", fx["TB_doc"]["challan_id"], "checked", f"TEST T2T {TAG} transit ok")
        for k in picks:
            fx["answers"][(round_, k)] = verify(person, "site_transfers_v2", fx[k], "rejected", f"TEST T2T {TAG} round {round_}")
        if round_ == 1:
            fx["r1"] = readers(owner, cid)
            fx["flag_states"] = {k: one("site_transfers_v2", fx[k])["checked_status"] for k in picks}
            fx["td_challan_r1"] = one("challans", fx["TD_doc"]["challan_id"])["checked_status"]
    fx["r2"] = readers(owner, cid)
    fx["end"] = {(s, i): stock(owner, s, i) for s in (src, dst) for i in (P10, S1C)}
    yield fx
    # put stock back as found (also if a test failed): TX / TY come home, TB goes back, open S1C cargo returns
    for tid, action, body in fx["log"]:
        call(owner.post, f"{API}/site-transfers/{tid}/{action}", json=body)


def test_first_rejects_go_to_second_opinion(env):
    for k in ("TA", "TC", "TP", "TD", "TR"):
        assert env["answers"][(1, k)].status_code == 200, (k, env["answers"][(1, k)].text[:300])
    assert set(env["flag_states"].values()) == {"flagged"}, env["flag_states"]


def test_second_opinion_still_counts_everywhere(env):
    r0, r1 = env["r0"], env["r1"]
    assert r1["transit"] == r0["transit"], (r0["transit"], r1["transit"])
    assert r1["acc_total"] == r0["acc_total"]
    assert r1["kpi_count"] == r1["db"][0] and r1["db"] == r0["db"]


def test_transit_challan_decided_only_with_transfer(env):
    for r in (env["challan_flag"], env["challan_reject"]):
        assert r.status_code == 409 and "Site Transfer" in r.text, r.text[:300]
    assert env["td_challan_r1"] == "unchecked"                                  # untouched by the refused challan decisions
    assert one("challans", env["TD_doc"]["challan_id"])["checked_status"] == "rejected"   # then Rejected with its transfer
    assert env["challan_ok"].status_code == 200, env["challan_ok"].text[:300]
    assert one("challans", env["TB_doc"]["challan_id"])["checked_status"] == "checked"


def test_dated_check_waits_even_though_today_holds_the_qty(env):
    r = env["answers"][(2, "TA")]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text, r.text[:300]
    assert one("site_transfers_v2", env["TA"])["checked_status"] == "flagged"
    assert all(leg.get("checked_status") != "rejected" for leg in legs_of(env["TA"]))


def test_two_receipts_only_sum_not_held_waits(env):
    r = env["answers"][(2, "TC")]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text, r.text[:300]
    assert one("site_transfers_v2", env["TC"])["checked_status"] == "flagged"


def test_partial_receipt_reject_gives_stock_back(env):
    r = env["answers"][(2, "TP")]
    assert r.status_code == 200 and r.json()["checked_status"] == "rejected", r.text[:300]
    rows = legs_of(env["TP"])
    assert sorted(x["txn_type"] for x in rows) == ["return_in", "transfer_in", "transfer_out"]
    assert all(x["checked_status"] == "rejected" and x.get("source_rejected") for x in rows), rows
    assert one("challans", env["TP_doc"]["challan_id"])["checked_status"] == "rejected"
    src, dst = env["src"], env["dst"]
    (sc0, sl0), (sc1, sl1) = env["mid"][(src, S1C)], env["end"][(src, S1C)]
    (dc0, dl0), (dc1, dl1) = env["mid"][(dst, S1C)], env["end"][(dst, S1C)]
    # TP: source +5 dispatched -1 returned = +4 ; TD: +2 ; destination -2 received; cache and ledger move together
    assert (round(sc1 - sc0, 4), round(sl1 - sl0, 4)) == (6, 6), (env["mid"], env["end"])
    assert (round(dc1 - dc0, 4), round(dl1 - dl0, 4)) == (-2, -2)
    assert env["end"][(src, P10)] == env["mid"][(src, P10)] and env["end"][(dst, P10)] == env["mid"][(dst, P10)]


def test_rejected_leave_readers_list_keeps_them(env):
    r1, r2 = env["r1"], env["r2"]
    open_value = sum(round((line["quantity"] - (line.get("received_quantity") or 0) - (line.get("returned_quantity") or 0))
                           * line["carrying_rate"], 2) for k in ("TP", "TD") for line in one("site_transfers_v2", env[k])["line_items"])
    assert abs((r1["transit"] - r2["transit"]) - open_value) <= 0.02, (r1["transit"], r2["transit"], open_value)
    assert r2["kpi_count"] == r2["db"][0] and r1["db"][0] - r2["db"][0] == 3 and r2["db"][1] == r1["db"][1]
    assert r2["acc_total"] < r1["acc_total"]
    for k in ("TP", "TD"):
        tno = env[k + "_doc"].get("transfer_no")
        if tno and tno in r1["report"]:
            assert tno not in r2["report"], f"{tno} still in inventory-reports/transfers"
    rows = ok(call(env["owner"].get, f"{API}/site-transfers", params={"limit": 100}))["transfers"]
    by = {r["id"]: r for r in rows}
    for k in ("TP", "TD", "TR"):
        assert by[env[k]]["checked_status"] == "rejected" and len(by[env[k]]["line_items"]) == 1


def test_every_journey_step_refused(env):
    owner = env["owner"]
    bodies = {"approve": {}, "dispatch": {}, "receive": move(1), "return": move(1, reason="TEST T2T try"), "close": {}, "quick-complete": {}}
    for k in ("TP", "TD", "TR"):
        assert env["answers"][(2, k)].status_code == 200, env["answers"][(2, k)].text[:300]
        for action, body in bodies.items():
            r = call(owner.post, f"{API}/site-transfers/{env[k]}/{action}", json=body)
            assert r.status_code == 409 and "Rejected" in r.text and "Edit" in r.text, (k, action, r.status_code, r.text[:200])


def test_edit_rejected_dispatched_with_new_qty_then_redispatch(env):
    owner, tid, src = env["owner"], env["TD"], env["src"]
    old_challan, old_move = env["TD_doc"]["challan_id"], env["TD_doc"]["dispatch_movement_id"]
    ok(call(owner.put, f"{API}/site-transfers/{tid}", json={"transfer_date": TODAY, "lines": [{"quantity": 1}],
                                                          "remarks": f"TEST T2T {TAG} fixed", "vehicle_no": "mh12 t 2t",
                                                          "correction_reason": "TEST qty fixed"}))
    t = one("site_transfers_v2", tid)
    assert t["status"] == "requested" and t["checked_status"] == "unchecked"
    assert not t.get("challan_id") and not t.get("dispatch_movement_id") and t["receipts"] == [] and t["returns"] == []
    assert len(t["rejected_journeys"]) == 1 and t["rejected_journeys"][0]["challan_id"] == old_challan
    assert t["line_items"][0]["quantity"] == 1 and "received_quantity" not in t["line_items"][0] and t["vehicle_no"] == "MH12 T 2T"
    before = stock(owner, src, S1C)
    step(owner, tid, "approve"); step(owner, tid, "dispatch")
    env["log"].append((tid, "return", move(1, reason=f"TEST T2T {TAG} put back")))
    after = stock(owner, src, S1C)
    assert (round(before[0] - after[0], 4), round(before[1] - after[1], 4)) == (1, 1), (before, after)
    new = one("site_transfers_v2", tid)
    assert new["challan_id"] != old_challan and new["dispatch_movement_id"] != old_move
    assert one("challans", old_challan)["checked_status"] == "rejected"
    assert one("stock_transactions", old_move)["checked_status"] == "rejected"
    assert one("stock_transactions", new["dispatch_movement_id"]).get("checked_status") != "rejected"


def test_edit_rejected_partial_then_full_journey(env):
    owner, tid = env["owner"], env["TP"]
    ok(call(owner.put, f"{API}/site-transfers/{tid}", json={"transfer_date": TODAY, "lines": [{"quantity": 3}], "remarks": f"TEST T2T {TAG} fixed"}))
    d0 = stock(owner, env["dst"], S1C)
    step(owner, tid, "approve"); step(owner, tid, "dispatch"); step(owner, tid, "receive", move(3))
    d1 = stock(owner, env["dst"], S1C)
    assert (round(d1[0] - d0[0], 4), round(d1[1] - d0[1], 4)) == (3, 3), (d0, d1)
    t = one("site_transfers_v2", tid)
    assert t["status"] == "received" and len(t["receipts"]) == 1
    live_legs = [x for x in legs_of(tid) if x.get("checked_status") != "rejected"]
    assert sorted(x["txn_type"] for x in live_legs) == ["transfer_in", "transfer_out"]
    back = make(env, S1C, 3, frm=env["dst"], to=env["src"])          # put the 3 back to the source
    step(owner, back, "approve"); step(owner, back, "dispatch")
    env["log"].append((back, "receive", move(3)))


def test_requested_only_reject_then_edit_approve(env):
    t = one("site_transfers_v2", env["TR"])
    assert t["checked_status"] == "rejected" and t["status"] == "requested"
    assert legs_of(env["TR"]) == []


def test_put_back_and_approve_waiting(env):
    owner = env["owner"]
    # P10 goes home: TX / TY receive at the source, TB's 2 go back
    step(owner, env["TX"], "receive", move(2)); step(owner, env["TY"], "receive", move(3))
    back = make(env, P10, 2, frm=env["dst"], to=env["src"])
    step(owner, back, "approve"); step(owner, back, "dispatch"); step(owner, back, "receive", move(2))
    for tid, action, body in env["log"]:
        step(owner, tid, action, body)
    env["log"].clear()
    for k in ("TA", "TC"):
        r = verify(env["second"], "site_transfers_v2", env[k], "checked", f"TEST T2T {TAG} approve after test")
        assert r.status_code == 200, (k, r.text[:300])
    for key, value in env["start"].items():
        assert stock(owner, *key) == value, (key, value)
    assert round(ok(call(owner.get, f"{API}/inventory/dashboard"))["in_transit_value"], 2) == round(env["transit0"], 2)
