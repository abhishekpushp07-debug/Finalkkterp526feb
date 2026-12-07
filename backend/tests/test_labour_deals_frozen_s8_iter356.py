"""Iter356 (T1): extra checks for S8 Deals freeze. ST7301 only; read-mostly. Any TEST entry made is cancelled."""
import datetime
from zoneinfo import ZoneInfo

import pytest

pytestmark = pytest.mark.skip(reason="C7: the owner removed the Old Deals (tab, deals, their bills) on 2026-12-07; see test_contractor_c7_old_deals.py")
from auth_session_helper import BASE_URL, login_session
from pymongo import MongoClient

API = f"{BASE_URL}/api/labour-register"
FROZEN = "Deals ab band hain"
DAY = (datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date() - datetime.timedelta(days=1)).isoformat()


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


@pytest.fixture(scope="module")
def ctx():
    deal = DB.labour_deals.find_one({"party_name": "TEST Screen Petidar sc74565"}, {"_id": 0})
    if not deal:
        pytest.skip("kept deal missing")
    return {"owner": login_session("ST7301", "9111107301"), "checker": login_session("ST7301", "9111107303"),
            "sup": login_session("ST7301", "9111107302"), "deal": deal}


# List: frozen for every role; checker/supervisor never can_manage
def test_list_frozen_for_other_roles(ctx):
    for who in ("checker", "sup"):
        r = ctx[who].get(f"{API}/deals", timeout=60)
        if r.status_code == 403:
            continue
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["frozen"] is True and d["can_manage"] is False


# Owner list shows all 10 deals with money keys
def test_owner_list_money_fields(ctx):
    d = ctx["owner"].get(f"{API}/deals", timeout=60).json()
    assert len(d["deals"]) == DB.labour_deals.count_documents({"company_id": ctx["deal"]["company_id"]}) >= 1
    parts = [p for x in d["deals"] for p in x["parts"]]
    assert parts and all("entries" in p for p in parts)
    fixed = [p for p in parts if p["method"] == "fixed"]
    if fixed:
        assert all(k in fixed[0] for k in ("fixed_amount",)), fixed[0]
        print("fixed part keys", sorted(fixed[0].keys()))


# Non-owner also refused with 409 frozen (before 403) for deal create and kist
def test_non_owner_refused(ctx):
    deal = ctx["deal"]
    part = deal["parts"][0]
    r = ctx["checker"].post(f"{API}/deals", json={"site_id": deal["site_id"], "party_id": deal["party_id"], "parts": [{"name": "TEST x", "method": "fixed", "fixed_amount": 1, "rates": []}]}, timeout=60)
    assert r.status_code in (403, 409), r.text
    r = ctx["checker"].post(f"{API}/kist-bill", json={"deal_id": deal["id"], "part_id": part["id"], "amount": 1, "bill_date": DAY, "gst_percent": 0}, timeout=60)
    assert r.status_code in (403, 409), r.text


# Open closed part (Chalu) is also refused
def test_reopen_refused(ctx):
    deal = ctx["deal"]
    for p in deal["parts"]:
        r = ctx["owner"].post(f"{API}/deals/{deal['id']}/parts/{p['id']}/status", json={"status": "open", "reason": "TEST S8 reopen"}, timeout=60)
        assert r.status_code == 409 and FROZEN in r.json()["detail"], r.text
    assert DB.labour_deals.find_one({"id": deal["id"]}, {"_id": 0}) == deal


# Entries list still shows deal part names on old entries
def test_entries_show_part(ctx):
    deal = ctx["deal"]
    r = ctx["owner"].get(f"{API}/entries", params={"site_id": deal["site_id"], "party_id": deal["party_id"]}, timeout=60)
    assert r.status_code == 200, r.text
    body = r.json()
    rows = body.get("entries") if isinstance(body, dict) else body
    assert any(e.get("deal_part_id") and e.get("deal_part_name") for e in rows)


# P2 Deals module untouched
def test_p2_deals_still_load(ctx):
    r = ctx["owner"].get(f"{BASE_URL}/api/p2/deals", timeout=60)
    assert r.status_code == 200, r.text


# Subcontract list + report still load
def test_subcontract_regression(ctx):
    site = ctx["deal"]["site_id"]
    assert ctx["owner"].get(f"{API}/subcontracts/site/{site}", timeout=60).status_code == 200
    assert ctx["owner"].get(f"{API}/subcontracts/report", timeout=60).status_code == 200
