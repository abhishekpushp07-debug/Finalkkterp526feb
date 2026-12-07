"""S8 (owner 2026-12-03, option B): Labour Register Deals frozen. Old deals / entries / kist bills only to see; nothing new under a deal.
ST7301 only. Uses the kept deal of "TEST Screen Petidar sc74565" (S1 Site) and its unbilled entries; one TEST plain entry is made and cancelled."""
import datetime
from zoneinfo import ZoneInfo

import pytest

pytestmark = pytest.mark.skip(reason="C7: the owner removed the Old Deals (tab, deals, their bills) on 2026-12-07; see test_contractor_c7_old_deals.py")
from auth_session_helper import BASE_URL, login_session
from pymongo import MongoClient

API = f"{BASE_URL}/api/labour-register"
DAY = (datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date() - datetime.timedelta(days=1)).isoformat()
FROZEN = "Deals ab band hain"


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


@pytest.fixture(scope="module")
def w():
    deal = DB.labour_deals.find_one({"party_name": "TEST Screen Petidar sc74565"}, {"_id": 0})
    if not deal:
        pytest.skip("kept deal fixture missing")
    e = DB.labour_register.find_one({"deal_id": deal["id"], "status": "active", "bill_id": {"$in": [None, ""]}}, {"_id": 0})
    if not e:
        pytest.skip("kept deal entry missing")
    return {"s": login_session("ST7301", "9111107301"), "deal": deal, "entry": e}


def _lines(e):
    return ([{"item_id": a["item_id"], "day_type": a["day_type"], "count": a["count"], "rate": a.get("rate") or 0} for a in e.get("attendance") or []],
            [{"item_id": x["item_id"], "unit": x["unit"], "quantity": x["quantity"], "rate": x.get("rate") or 0} for x in e.get("work") or []])


def _body(e, **more):
    att, work = _lines(e)
    return {"entry_date": e["entry_date"], "site_id": e["site_id"], "party_id": e["party_id"], "attendance": att, "work": work,
            "charge_on": e.get("charge_on") if e.get("charge_on") in ("attendance", "work") else None, "remarks": e.get("remarks") or "", **more}


def test_list_says_frozen_and_old_deals_stay_visible(w):
    d = w["s"].get(f"{API}/deals", params={"site_id": w["deal"]["site_id"], "party_id": w["deal"]["party_id"]}, timeout=60).json()
    assert d["frozen"] is True and d["can_manage"] is False and d["sees_money"] is True
    assert [p["id"] for p in d["deals"][0]["parts"]] == [p["id"] for p in w["deal"]["parts"]]
    assert sum(p["entries"] for p in d["deals"][0]["parts"]) >= 1
    assert len(w["s"].get(f"{API}/deals", timeout=60).json()["deals"]) == DB.labour_deals.count_documents({"company_id": w["deal"]["company_id"]})


def test_every_deal_change_and_kist_refused_nothing_moves(w):
    s, deal = w["s"], w["deal"]
    part = deal["parts"][0]
    before = (DB.labour_deals.find_one({"id": deal["id"]}, {"_id": 0}), DB.bills.count_documents({"deal_part_id": {"$nin": [None, ""]}}))
    calls = [s.post(f"{API}/deals", json={"site_id": deal["site_id"], "party_id": deal["party_id"], "parts": [{"name": "TEST S8", "method": "fixed", "fixed_amount": 100, "rates": []}]}, timeout=60),
             s.post(f"{API}/deals/{deal['id']}/parts", json={"name": "TEST S8", "method": "fixed", "fixed_amount": 100, "rates": [], "reason": "TEST S8"}, timeout=60),
             s.put(f"{API}/deals/{deal['id']}/parts/{part['id']}", json={"name": part["name"], "method": part["method"], "fixed_amount": part.get("fixed_amount") or 0,
                                                                       "rates": part.get("rates") or [], "reason": "TEST S8"}, timeout=60),
             s.post(f"{API}/deals/{deal['id']}/parts/{part['id']}/status", json={"status": "closed", "reason": "TEST S8"}, timeout=60),
             s.post(f"{API}/kist-bill", json={"deal_id": deal["id"], "part_id": part["id"], "amount": 1, "bill_date": DAY, "gst_percent": 0}, timeout=60)]
    for r in calls:
        assert r.status_code == 409 and FROZEN in r.json()["detail"], r.text
    assert (DB.labour_deals.find_one({"id": deal["id"]}, {"_id": 0}), DB.bills.count_documents({"deal_part_id": {"$nin": [None, ""]}})) == before


def test_no_new_entry_under_a_part_but_old_entry_keeps_its_part(w):
    s, e = w["s"], w["entry"]
    other = next(p for p in w["deal"]["parts"] if p["id"] != e["deal_part_id"])
    r = s.post(f"{API}/entries", json=_body(e, entry_date=DAY, deal_part_id=e["deal_part_id"], remarks="TEST S8 new under part"), timeout=60)
    assert r.status_code == 409 and FROZEN in r.json()["detail"]
    r = s.put(f"{API}/entries/{e['id']}", json=_body(e, deal_part_id=other["id"], reason="TEST S8 move to another part"), timeout=60)
    assert r.status_code == 409 and FROZEN in r.json()["detail"]
    remarks = "TEST S8 frozen edit B" if e.get("remarks") == "TEST S8 frozen edit A" else "TEST S8 frozen edit A"
    r = s.put(f"{API}/entries/{e['id']}", json=_body(e, deal_part_id=e["deal_part_id"], remarks=remarks, reason="TEST S8 correction in kept part"), timeout=60)
    assert r.status_code == 200, r.text
    after = DB.labour_register.find_one({"id": e["id"]}, {"_id": 0})
    assert (after["deal_part_id"], after["deal_id"], after["remarks"], after["checked_status"]) == (e["deal_part_id"], e["deal_id"], remarks, "unchecked")


def test_plain_entry_works_as_before(w):
    s, e = w["s"], w["entry"]
    r = s.post(f"{API}/entries", json=_body(e, entry_date=DAY, deal_part_id=None, remarks="TEST S8 bina deal"), timeout=60)
    assert r.status_code == 200, r.text
    made = r.json()["entry"]
    try:
        assert not made.get("deal_part_id") and not made.get("deal_id")
    finally:
        assert s.post(f"{API}/entries/{made['id']}/cancel", json={"reason": "TEST S8 cleanup"}, timeout=60).status_code == 200
