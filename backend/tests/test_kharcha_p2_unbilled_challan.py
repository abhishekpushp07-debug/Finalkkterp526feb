"""Kharcha Pocket 2 (owner 2026-12-07): a Supplier's un-billed challan is part of his baaki (yellow) in the ledger, the Dues &
Advance Book, Total Party Dues and the Current Status comparisons; the part a bill replaced leaves the yellow line; a final Rejected
challan never counts; Total Expense does not move (the challan was already kharcha). One TEST challan per run on its own
supplier 'TEST P2 Challan Supplier' (10 bags x Rs 10), billed 4 then 6, so nothing stays open and no other fixture moves."""
import os
import sys
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
RUN = uuid.uuid4().hex[:6]
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
SUPPLIER = "TEST P2 Challan Supplier"
ITEM_FROM = "TEST P10 TDS Supplier"   # only to borrow a site + item that already take supplier challans


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]
CID = DB.companies.find_one({"code": "ST7301"}, {"id": 1})["id"]


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def s():
    return login_session("ST7301", "9111107301")


def _ledger(s, pid):
    return ok(s.get(f"{API}/ledgers/{pid}", params={"to_date": TODAY, "page_size": 10000}, timeout=120))


def _book(s):
    data = ok(s.get(f"{API}/dues-advance-book", params={"party_types": "supplier"}, timeout=120))
    return {p["id"]: p for t in data["types"] for p in t["parties"]}, data


def _yellow(ledger):
    return round(sum(e["debit"] for e in ledger["entries"] if e["type"] == "challan_unbilled"), 2)


def test_book_ledger_and_status_carry_the_same_unbilled_challan(s):
    book, data = _book(s)
    assert "Supplier ka bina-bill challan (peela)" in data["basis"]["billed"]
    with_challan = [p for p in book.values() if p["challan"] > 0]
    assert with_challan, "ST7301 has open supplier challans"
    compare = ok(s.get(f"{API}/simple-reports/company/supplier-aggregate", params={"date_from": "2000-01-01", "date_to": TODAY}, timeout=180))
    status = {p["supplier_id"]: p["subtotal"] for p in compare["suppliers"]}
    for p in with_challan:
        ledger = _ledger(s, p["id"])
        assert _yellow(ledger) == p["challan"]
        assert round(-ledger["summary"]["closing_balance"], 2) == p["balance"]
        assert status[p["id"]]["bill_parts"].get("challans") == p["challan"] and status[p["id"]]["balance"] == p["balance"]
        assert all(e.get("unbilled_challan") for e in ledger["entries"] if e["type"] == "challan_unbilled")
    assert data["summary"]["challan"] == round(sum(p["challan"] for p in book.values()), 2)


def test_partial_bill_leaves_the_rest_yellow_and_a_full_bill_clears_it(s):
    donor = DB.parties.find_one({"company_id": CID, "name": ITEM_FROM}, {"_id": 0, "id": 1, "item_category_ids": 1})
    old = DB.challans.find_one({"company_id": CID, "party_id": donor["id"], "line_items.0.item_id": {"$exists": True}}, {"_id": 0, "site_id": 1, "line_items": 1})
    body = {"party_type": "supplier", "name": SUPPLIER, "code": "TP2CHL", "opening_balance": 0, "opening_balance_type": "cr",
            "assigned_site_id": old["site_id"], "item_category_ids": donor["item_category_ids"]}
    party = DB.parties.find_one({"company_id": CID, "name": SUPPLIER}, {"_id": 0, "id": 1, "item_category_ids": 1})
    if not party:
        party = ok(s.post(f"{API}/parties", json=body, timeout=60))["party"]
    elif not party.get("item_category_ids"):
        ok(s.put(f"{API}/parties/{party['id']}", json=body, timeout=60))
    item = old["line_items"][0]
    before = _yellow(_ledger(s, party["id"]))
    challan = ok(s.post(f"{API}/challans", json={"challan_date": TODAY, "site_id": old["site_id"], "party_id": party["id"], "party_type": "supplier",
                                                 "company_challan_no": f"TEST-P2-{RUN}", "line_items": [{"item_id": item["item_id"], "item_name": item["item_name"],
                                                 "unit": item["unit"], "quantity": 10, "rate": 10, "amount": 100}]}, timeout=60))["challan"]
    ledger = _ledger(s, party["id"])
    row = next(e for e in ledger["entries"] if e["entity_id"] == challan["id"])
    assert (row["type"], row["debit"], row["checked_status"]) == ("challan_unbilled", 100.0, "unchecked")
    ok(s.post(f"{API}/challans/{challan['id']}/approve", timeout=60))
    ok(s.post(f"{API}/challans/{challan['id']}/convert-to-bill", json={"bill_date": TODAY, "quantities": [{"line_index": 0, "quantity": 4}]}, timeout=60))
    row = next(e for e in _ledger(s, party["id"])["entries"] if e["entity_id"] == challan["id"])
    assert row["debit"] == 60.0                                   # 6 of 10 bags still without a bill
    ok(s.post(f"{API}/challans/{challan['id']}/convert-to-bill", json={"bill_date": TODAY, "quantities": [{"line_index": 0, "quantity": 6}]}, timeout=60))
    after = _ledger(s, party["id"])
    assert not [e for e in after["entries"] if e["entity_id"] == challan["id"]] and _yellow(after) == before
    bills = [e for e in after["entries"] if e["type"] == "bill" and e["date"] == TODAY and e["debit"] in (40.0, 60.0)]
    assert len(bills) >= 2


def test_final_rejected_challan_is_never_baaki(s):
    rejected = DB.challans.find_one({"company_id": CID, "checked_status": "rejected", "status": {"$ne": "converted"}, "party_type": "supplier"}, {"_id": 0, "id": 1, "party_id": 1})
    if not rejected:
        pytest.skip("no final Rejected open challan in ST7301")
    assert not [e for e in _ledger(s, rejected["party_id"])["entries"] if e["entity_id"] == rejected["id"]]


def test_final_rejected_bill_brings_its_challan_back_yellow(s):
    """Fixture BILL00009 (final Rejected, tests/tools/rj_fixture.py) was made from CH00017: a Rejected bill replaces nothing."""
    bill = DB.bills.find_one({"company_id": CID, "bill_no": "BILL00009/2026-27", "checked_status": "rejected"}, {"_id": 0, "id": 1, "party_id": 1, "source_challan_id": 1})
    if not bill or not bill.get("source_challan_id"):
        pytest.skip("Rejected fixture BILL00009 not found")
    counting = DB.bills.count_documents({"source_challan_id": bill["source_challan_id"], "checked_status": {"$ne": "rejected"}, "status": {"$ne": "cancelled"}})
    challan = DB.challans.find_one({"id": bill["source_challan_id"]}, {"_id": 0, "grand_total": 1, "total_amount": 1})
    entries = _ledger(s, bill["party_id"])["entries"]
    if counting == 0:
        rows = [(e["type"], e["debit"]) for e in entries if e["entity_id"] == bill["source_challan_id"]]
        assert rows == [("challan_unbilled", challan.get("grand_total") or challan.get("total_amount"))]
    assert not [e for e in entries if e["entity_id"] == bill["id"]]     # the Rejected bill itself counts nowhere
