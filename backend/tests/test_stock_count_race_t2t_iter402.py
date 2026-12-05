"""Iter 402 race probe: owner Approve vs 2nd checker final Reject on the same 2nd-Opinion stock count (ST7301, TEST items).
Whatever wins, a final Rejected count must not keep live adjustments in site stock. Run: PYTHONPATH=/app/backend python -m pytest this -s"""
import threading
import time
import uuid

from test_rejected_openings_iter396 import API, TAG, call, ok, one, opening
from test_rejected_stock_iter370 import TODAY
from test_rejected_stock_counts_iter401 import stock, rows_of, line, make
from auth_session_helper import login_session

OFFSETS = (0.0, 0.03, 0.08, 0.15)


def test_approve_vs_final_reject_race():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    site = sites["S1 Site"]
    cid = one("sites", site)["company_id"]
    stock_row = next(r for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"] if not r["source_wp_stage_id"])
    category = one("items", stock_row["item_id"]).get("category_id")
    items = [ok(call(owner.post, f"{API}/items", json={"name": f"TEST {TAG} Race{i}", "unit": "bag", "category_id": category})) for i in range(len(OFFSETS))]
    items = [i.get("item", i) for i in items]
    for it in items:
        opening(owner, "stock", it["id"], 100, site_id=site, quantity=10, unit="bag")
    counts = [make(owner, site, [line(it, 13)], approve=False) for it in items]
    sid = f"t402r {uuid.uuid4()}"
    for c in counts:
        ok(call(first.post, f"{API}/checking/stock_counts/{c['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for c in counts:
        assert ok(call(first.post, f"{API}/checking/stock_counts/{c['id']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
                                                                                         "comment": "TEST t402 race 1st"}))["checked_status"] == "flagged"
    for c in counts:
        ok(call(second.post, f"{API}/checking/stock_counts/{c['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    bad = []
    for c, it, off in zip(counts, items, OFFSETS):
        out = {}
        def ap():
            out["a"] = call(owner.post, f"{API}/stock-count/sessions/{c['id']}/approve", json={"approve": True})
        def ve():
            time.sleep(off)
            out["v"] = call(second.post, f"{API}/checking/stock_counts/{c['id']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
                                                                                               "comment": "TEST t402 race final"})
        ts = [threading.Thread(target=ap), threading.Thread(target=ve)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        doc, rows, st = one("stock_counts", c["id"]), rows_of(c["id"]), stock(cid, site, it["id"])
        live = [r for r in rows if not r.get("source_rejected")]
        print(f"offset {off}: approve {out['a'].status_code} {out['a'].text[:120]} | verify {out['v'].status_code} {out['v'].text[:160]} | "
              f"count {doc['status']}/{doc['checked_status']} withdrawn={doc.get('adjustments_withdrawn')} live_rows={len(live)} stock={st} id={c['id']}")
        if doc["checked_status"] == "rejected" and live:
            bad.append((c["count_no"], off, st))
        if doc["checked_status"] == "flagged":   # leave none waiting in 2nd Opinion
            r = call(second.post, f"{API}/checking/stock_counts/{c['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True,
                                                                                        "comment": "TEST t402 race tidy"})
            print("   tidy checked", r.status_code, r.text[:120])
    assert not bad, f"final Rejected counts with live adjustments: {bad}"
