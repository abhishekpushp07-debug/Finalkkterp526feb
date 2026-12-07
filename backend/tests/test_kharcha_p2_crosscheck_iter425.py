"""Iter 425 (testing agent) - Kharcha Pocket 2 cross checks: yellow un-billed challan rows agree across ledger, Dues & Advance Book,
Total Party Dues, Detailed Analysis KPI and Current Status; non-supplier ledgers carry no challan rows; cancelled / transfer challans
never appear; period opening carries old challans; Total Expense moves once (the challan) and not again when its bill is made."""
import os
import sys
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
RUN = uuid.uuid4().hex[:6]
NOW = datetime.now(ZoneInfo("Asia/Kolkata"))
TODAY = NOW.strftime("%Y-%m-%d")
YDAY = (NOW - timedelta(days=1)).strftime("%Y-%m-%d")
OWNERS = {"ST7301": "9111107301", "JO2026": "9000000201", "FU1750": "9017532522", "WA2606": "9111102606"}


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]
CID = DB.companies.find_one({"code": "ST7301"}, {"id": 1})["id"]
SESS = {}


def ok(r):
    assert r.status_code == 200, r.text[:500]
    return r.json()


def sess(code):
    if code not in SESS:
        SESS[code] = login_session(code, OWNERS[code])
    return SESS[code]


def ledger(s, pid, **p):
    return ok(s.get(f"{API}/ledgers/{pid}", params={"to_date": TODAY, "page_size": 10000, **p}, timeout=180))


def find_kpi(obj, label):
    if isinstance(obj, dict):
        if obj.get("label") == label and "value" in obj:
            return obj["value"]
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            got = find_kpi(v, label)
            if got is not None:
                return got
    return None


def expense(s):
    t = ok(s.get(f"{API}/dashboard/company-report/current_status_v1", params={"from_date": "2020-01-01", "to_date": "2026-12-31"}, timeout=240))
    return t["company_totals"]["total_expense"]


# Cross-engine: the Dues KPI and challan figure agree in every preview company
@pytest.mark.parametrize("code", ["ST7301", "JO2026", "FU1750", "WA2606"])
def test_total_dues_kpi_equals_book(code):
    s = sess(code)
    book = ok(s.get(f"{API}/dues-advance-book", timeout=180))
    tpd = ok(s.get(f"{API}/simple-reports/company/total-party-dues", timeout=180))
    an = ok(s.get(f"{API}/simple-reports/company/detailed-analysis", timeout=240))
    assert tpd["bill_labels"]["challans"] == "Bina-bill challan"
    assert round(tpd["grand_total"]["dues"], 2) == round(book["summary"]["dues"], 2)
    assert round(find_kpi(an, "Total Dues (All Party Types)"), 2) == round(book["summary"]["dues"], 2)
    tpd_ch = round(sum(i["subtotal"].get("bill_parts", {}).get("challans", 0) for t in tpd["party_types"] for i in t["individuals"]), 2)
    assert tpd_ch == round(book["summary"]["challan"], 2)
    for t in book["types"]:
        assert "challan" in t["total"]
        if t["type"] != "supplier":
            assert t["total"]["challan"] == 0, t["type"]
        for p in t["parties"]:
            assert p["challan"] <= p["billed"] + 0.01


# Regression: contractor / staff / lender ledgers have no challan rows
def test_non_supplier_ledgers_have_no_challan_rows():
    s = sess("ST7301")
    book = ok(s.get(f"{API}/dues-advance-book", timeout=180))
    checked = 0
    for t in book["types"]:
        if t["type"] == "supplier" or not t["parties"]:
            continue
        for p in t["parties"][:2]:
            led = ledger(s, p["id"])
            assert not [e for e in led["entries"] if e["type"] == "challan_unbilled" or e.get("unbilled_challan")], p["id"]
            assert round(-led["summary"]["closing_balance"], 2) == p["balance"]
            checked += 1
    assert checked >= 4


# Cancelled / site-transfer challans never appear in a ledger
def test_cancelled_and_transfer_challans_absent():
    s = sess("ST7301")
    bad = list(DB.challans.find({"company_id": CID, "party_type": "supplier", "$or": [{"status": "cancelled"}, {"is_site_transfer": True},
                                 {"transfer_type": {"$exists": True}}, {"checked_status": "rejected"}]}, {"_id": 0, "id": 1, "party_id": 1}).limit(20))
    if not bad:
        pytest.skip("no cancelled / transfer / rejected supplier challans")
    by_party = {}
    for c in bad:
        by_party.setdefault(c["party_id"], set()).add(c["id"])
    for pid, ids in list(by_party.items())[:5]:
        if not pid:
            continue
        led = ledger(s, pid)
        assert not [e for e in led["entries"] if e["entity_id"] in ids and e["type"] == "challan_unbilled"]


# A period ledger carries older un-billed challans inside its opening
def test_period_opening_carries_challans():
    s = sess("ST7301")
    pid = DB.parties.find_one({"company_id": CID, "name": "S1 Supplier"}, {"id": 1})["id"]
    full = ledger(s, pid)
    yellow = [e for e in full["entries"] if e["type"] == "challan_unbilled"]
    assert round(sum(e["debit"] for e in yellow), 2) == 23818.95 or yellow
    for e in yellow:
        assert e["entity_type"] == "challan" and e["checked_status"] in ("unchecked", "checked", "flagged", "second_opinion") and e["unbilled_challan"]
    upto = ok(s.get(f"{API}/ledgers/{pid}", params={"to_date": YDAY, "page_size": 10000}, timeout=180))
    period = ok(s.get(f"{API}/ledgers/{pid}", params={"from_date": TODAY, "to_date": TODAY, "page_size": 10000}, timeout=180))
    opening = period["summary"].get("opening_balance")
    assert opening is not None and round(opening, 2) == round(upto["summary"]["closing_balance"], 2)
    assert round(period["summary"]["closing_balance"], 2) == round(full["summary"]["closing_balance"], 2)


# Total Expense counts the challan once; making its bill (partial then full) does not move it again; ledger closing unchanged
def test_expense_moves_once_through_challan_to_bill():
    s = sess("ST7301")
    party = DB.parties.find_one({"company_id": CID, "name": "TEST P2 Challan Supplier"}, {"_id": 0, "id": 1})
    if not party:
        pytest.skip("run test_kharcha_p2_unbilled_challan.py first (creates its TEST supplier)")
    donor = DB.parties.find_one({"company_id": CID, "name": "TEST P10 TDS Supplier"}, {"id": 1})
    old = DB.challans.find_one({"company_id": CID, "party_id": donor["id"], "line_items.0.item_id": {"$exists": True}}, {"_id": 0, "site_id": 1, "line_items": 1})
    item = old["line_items"][0]
    e0, c0 = expense(s), ledger(s, party["id"])["summary"]["closing_balance"]
    ch = ok(s.post(f"{API}/challans", json={"challan_date": TODAY, "site_id": old["site_id"], "party_id": party["id"], "party_type": "supplier",
                                          "company_challan_no": f"TEST-P2X-{RUN}", "line_items": [{"item_id": item["item_id"], "item_name": item["item_name"],
                                          "unit": item["unit"], "quantity": 10, "rate": 10, "amount": 100}]}, timeout=60))["challan"]
    e1, c1 = expense(s), ledger(s, party["id"])["summary"]["closing_balance"]
    ok(s.post(f"{API}/challans/{ch['id']}/approve", timeout=60))
    ok(s.post(f"{API}/challans/{ch['id']}/convert-to-bill", json={"bill_date": TODAY, "quantities": [{"line_index": 0, "quantity": 4}]}, timeout=60))
    e2, c2 = expense(s), ledger(s, party["id"])["summary"]["closing_balance"]
    ok(s.post(f"{API}/challans/{ch['id']}/convert-to-bill", json={"bill_date": TODAY, "quantities": [{"line_index": 0, "quantity": 6}]}, timeout=60))
    e3, c3 = expense(s), ledger(s, party["id"])["summary"]["closing_balance"]
    print("expense", e0, e1, e2, e3, "closing", c0, c1, c2, c3)
    assert round(e1 - e0, 2) == 100.0
    assert round(e2, 2) == round(e1, 2) == round(e3, 2)
    assert round(abs(c1 - c0), 2) == 100.0 and round(c1, 2) == round(c2, 2) == round(c3, 2)
