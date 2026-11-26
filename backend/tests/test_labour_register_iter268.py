"""Pockets 3–4 (guideline 2026-11-26): contractor rate list + Labour Register entries. Writes only in ST7301 (run-tagged)."""
import asyncio
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
TAG = f"lr{int(time.time()) % 100000}"
API = f"{BASE_URL}/api/labour-register"
DAY = (date.today() - timedelta(days=1)).isoformat()


@pytest.fixture(scope="module")
def world():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Labour {TAG}", "kind": "service", "unit_ids": [unit["id"]]})
    assert cat.status_code == 200, cat.text
    cat = cat.json()["category"]
    mistri = s.post(f"{BASE_URL}/api/items", json={"name": f"Mistri {TAG}", "category_id": cat["id"]}).json()["item"]
    party = s.post(f"{BASE_URL}/api/parties", json={"name": f"Petidar {TAG}", "party_type": "subcontractor", "item_category_ids": [cat["id"]],
                                                    "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    supplier = s.post(f"{BASE_URL}/api/parties", json={"name": f"Supplier {TAG}", "party_type": "supplier", "item_category_ids": [],
                                                       "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    sites = s.get(f"{BASE_URL}/api/sites").json()["sites"]
    site = next(x for x in sites if x.get("status", "active") == "active")
    return {"s": s, "unit": unit["symbol"], "mistri": mistri, "party": party, "supplier": supplier, "site": site}


def body(w, **extra):
    return {"entry_date": DAY, "site_id": w["site"]["id"], "party_id": w["party"]["id"], "charge_on": "attendance",
            "attendance": [{"item_id": w["mistri"]["id"], "day_type": "full", "count": 5, "rate": 800},
                           {"item_id": w["mistri"]["id"], "day_type": "half", "count": 2, "rate": 800}],
            "work": [{"item_id": w["mistri"]["id"], "unit": w["unit"], "quantity": 0, "rate": 0}],
            "workers": ["Ramu", " ", "Shyam"], "remarks": "test", **extra}


def test_rate_list_feeds_the_form(world):
    s = world["s"]
    r = s.put(f"{API}/rates", json={"party_id": world["party"]["id"], "item_id": world["mistri"]["id"], "rate": 850, "unit": world["unit"]})
    assert r.status_code == 200, r.text
    rows = s.get(f"{API}/contractors").json()
    mine = next(p for p in rows["contractors"] if p["id"] == world["party"]["id"])
    assert [(x["name"], x["rate"]) for x in mine["services"]] == [(f"Mistri {TAG}", 850.0)]
    assert all(p["id"] != world["supplier"]["id"] for p in rows["contractors"])
    assert s.put(f"{API}/rates", json={"party_id": world["party"]["id"], "item_id": world["mistri"]["id"], "rate": -1}).status_code in (400, 422)


def test_entry_amount_number_and_rules(world):
    s = world["s"]
    r = s.post(f"{API}/entries", json=body(world))
    assert r.status_code == 200, r.text
    e = r.json()["entry"]
    world["entry"] = e
    assert e["entry_no"].startswith("LR") and e["total_amount"] == 4800.0
    assert e["workers"] == ["Ramu", "Shyam"] and e["checked_status"] == "unchecked" and e["bill_id"] is None
    assert s.post(f"{API}/entries", json=body(world, entry_date=(date.today() + timedelta(days=2)).isoformat())).status_code == 400
    assert s.post(f"{API}/entries", json=body(world, party_id=world["supplier"]["id"])).status_code == 400
    empty = body(world, attendance=[{"item_id": world["mistri"]["id"], "day_type": "full", "count": 0, "rate": 800}])
    assert s.post(f"{API}/entries", json=empty).status_code == 400


def test_entry_is_not_a_challan(world):
    rows = world["s"].get(f"{BASE_URL}/api/challans", params={"search": world["entry"]["entry_no"], "limit": 50}).json()
    assert world["entry"]["id"] not in [c["id"] for c in rows.get("data") or rows.get("challans") or []]


def test_checking_queue_and_edit_resets_check(world):
    s, e = world["s"], world["entry"]
    pending = s.get(f"{BASE_URL}/api/checking/pending", params={"module": "labour_register"}).json()
    assert e["id"] in [x["id"] for x in pending["entries"]]

    async def mark():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        await db.labour_register.update_one({"id": e["id"]}, {"$set": {"checked_status": "checked", "checked_by": "someone"}})
    asyncio.run(mark())
    r = s.put(f"{API}/entries/{e['id']}", json=body(world, charge_on="work", reason="kaam par",
                                                     work=[{"item_id": world["mistri"]["id"], "unit": world["unit"], "quantity": 10, "rate": 300}]))
    assert r.status_code == 200, r.text
    after = r.json()["entry"]
    assert after["total_amount"] == 3000.0 and after["checked_status"] == "unchecked" and not after.get("checked_by")
    assert after["edits"][-1]["was_status"] == "checked" and "charge_on" in after["edits"][-1]["changes"]


def test_month_table_has_every_day(world):
    month = DAY[:7]
    r = world["s"].get(f"{API}/month", params={"site_id": world["site"]["id"], "month": month, "party_id": world["party"]["id"]})
    assert r.status_code == 200, r.text
    days = r.json()["days"]
    assert days[0]["date"] == f"{month}-01" and len(days) >= 28
    today = next(d for d in days if d["date"] == DAY)
    assert world["entry"]["id"] in [x["id"] for x in today["entries"]]
    assert all(d["amount"] == 0 for d in days if d["date"] != DAY)


def test_cancel_needs_reason_and_locks(world):
    s, e = world["s"], world["entry"]
    assert s.post(f"{API}/entries/{e['id']}/cancel", json={"reason": ""}).status_code == 400
    r = s.post(f"{API}/entries/{e['id']}/cancel", json={"reason": "galat site"})
    assert r.status_code == 200 and r.json()["entry"]["status"] == "cancelled"
    assert s.put(f"{API}/entries/{e['id']}", json=body(world)).status_code == 409
    listed = s.get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "party_id": world["party"]["id"], "status": "all"}).json()
    assert e["id"] in [x["id"] for x in listed["entries"]] and listed["totals"]["cancelled"] >= 1
