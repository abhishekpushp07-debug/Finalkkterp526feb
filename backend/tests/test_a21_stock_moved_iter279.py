"""Audit A21: when stock moved between a physical count and its approval, approval stops and shows what moved; the
approver either recounts or explicitly accepts the counted difference. Throwaway preview company ST7301 (fictional);
the count is made with physical = system (no difference), so approving it changes no stock."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402


@pytest.fixture(scope="module")
def w():
    from tests.inprocess_loop import LOOP

    async def setup():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        stock = await raw_db.inventory_stock.find_one({"company_id": cid, "quantity": {"$gt": 0}, "wp_stage_id": None}, {"_id": 0})
        return {"cid": cid, "stock": stock, "h": {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(setup())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["run"] = lambda make: LOOP.run_until_complete(make())
    yield data
    LOOP.run_until_complete(client.aclose())


def test_moved_stock_stops_the_approval_until_the_approver_decides(w):
    s = w["stock"]
    made = w["call"]("POST", "/stock-count/sessions", json={"site_id": s["site_id"], "count_date": "2026-11-27", "remarks": "TEST279 A21",
                                                            "items": [{"item_id": s["item_id"], "item_name": s["item_name"], "unit": s["unit"],
                                                                       "physical_qty": s["quantity"], "remarks": "TEST279"}]})
    assert made.status_code == 200, made.text
    session = made.json()["session"]
    assert session["items"][0]["variance_qty"] == 0
    # Stock "moved" after the count: the count-time system quantity no longer matches today's.
    w["run"](lambda: raw_db.stock_counts.update_one({"id": session["id"]}, {"$set": {"items.0.system_qty": s["quantity"] - 1}}))
    stop = w["call"]("POST", f"/stock-count/sessions/{session['id']}/approve", json={"approve": True, "remarks": "TEST279"})
    assert stop.status_code == 409, stop.text
    detail = stop.json()["detail"]
    assert detail["code"] == "STOCK_MOVED_SINCE_COUNT" and detail["items"][0]["now"] == s["quantity"]
    assert w["run"](lambda: raw_db.stock_counts.find_one({"id": session["id"]}))["status"] == "pending"   # nothing posted, still open
    ok = w["call"]("POST", f"/stock-count/sessions/{session['id']}/approve", json={"approve": True, "remarks": "TEST279", "accept_moved": True})
    assert ok.status_code == 200, ok.text
    done = w["run"](lambda: raw_db.stock_counts.find_one({"id": session["id"]}))
    assert done["status"] == "approved" and done["moved_since_count"][0]["at_count"] == s["quantity"] - 1
    after = w["run"](lambda: raw_db.inventory_stock.find_one({"company_id": w["cid"], "site_id": s["site_id"], "item_id": s["item_id"], "unit": s["unit"], "wp_stage_id": None}))
    assert after["quantity"] == s["quantity"]                                         # zero difference: stock unchanged
