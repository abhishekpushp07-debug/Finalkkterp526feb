"""Phase 2.6 (owner 2026-12-07, Kharcha ka Ek Niyam M6): Govt demand (khud hi bill) with the receipt katauti reminder.
ST7301 only; the TEST govt type stays (a type in use cannot be switched off; nothing deleted)."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/govt-demand"
DAY = "2026-12-04"
TAG = f"p26{int(time.time()) % 100000}"


def expense():
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": DAY, "to_date": DAY},
                   timeout=250).json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    made = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p26_govt", "label": "TEST p26 Govt", "hisaab_model": "govt"}, timeout=60)
    assert made.status_code == 200 or "already exists" in made.text, made.text[:200]
    party = s().post(f"{BASE_URL}/api/parties", json={"name": f"TEST Khanij Vibhag {TAG}", "party_type": "test_p26_govt",
                                                      "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60)
    assert party.status_code == 200, party.text[:200]
    receipt = DB.govt_receipts.find_one({"company_id": CID, "seigniorage_fee": {"$gt": 0}, "record_type": "original", "checked_status": {"$ne": "rejected"}},
                                        {"_id": 0, "site_id": 1, "seigniorage_fee": 1, "receipt_no": 1})
    rejected = DB.govt_receipts.find_one({"company_id": CID, "seigniorage_fee": {"$gt": 0}, "checked_status": "rejected"}, {"_id": 0, "receipt_no": 1})
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    return {"party": party.json()["party"]["id"], "s1": sites["S1 Site"], "receipt": receipt, "rejected": rejected, "sub": sub}


def demand(w, **extra):
    body = {"entry_date": DAY, "site_id": w["s1"], "party_id": w["party"], "kind": "penalty", "demand_no": f"DN/{TAG}", "amount": 2500,
            "due_date": "2026-12-20", "remarks": "TEST p26", **extra}
    return s().post(f"{API}/entries", json=body, timeout=60)


def test_demand_is_the_bill(w):
    assert demand(w, party_id=w["sub"]).status_code == 400                   # only a Govt-model party
    assert demand(w, kind="bribe").status_code == 400
    assert demand(w, kind="other").status_code == 400                        # Doosra needs a detail
    assert demand(w, due_date="2026-12-01").status_code == 400               # aakhri tareekh before the demand
    before = expense()
    r = demand(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    w["e"] = e
    assert e["source"] == "govt_demand" and e["bill_no"].startswith("BILL") and e["checked_status"] == "unchecked"
    assert (e["grand_total"], e["gst_amount"], e["due_date"], e["govt_kind"], e["govt_demand_no"]) == (2500.0, 0.0, "2026-12-20", "penalty", f"DN/{TAG}")
    assert e["warnings"] == []
    assert abs(expense() - before) < 0.01                                       # dues only; kharcha is the payment
    listed = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "party_id": w["party"]}, timeout=60).json()
    assert [x["id"] for x in listed["entries"]] == [e["id"]] and listed["totals"]["by_kind"] == {"penalty": 2500.0}
    ledger = s().get(f"{BASE_URL}/api/ledgers/{w['party']}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert e["bill_no"] in ledger


def test_receipt_reminder_and_edit(w):
    rec = w["receipt"]
    if not rec:
        pytest.skip("ST7301 has no live receipt with seigniorage")
    check = s().get(f"{API}/receipt-check", params={"site_id": rec["site_id"], "kind": "royalty", "amount": rec["seigniorage_fee"], "entry_date": DAY}, timeout=60).json()
    assert any(rec["receipt_no"] in x and x.startswith("Wahi rakam") for x in check["warnings"])
    assert not w["rejected"] or not any(w["rejected"]["receipt_no"] in x for x in check["warnings"])          # a Rejected receipt counts nowhere
    assert s().get(f"{API}/receipt-check", params={"site_id": rec["site_id"], "kind": "penalty"}, timeout=60).json()["warnings"] == []
    e = w["e"]
    body = {"entry_date": DAY, "site_id": rec["site_id"], "party_id": w["party"], "kind": "royalty", "demand_no": f"DN/{TAG}", "amount": rec["seigniorage_fee"],
            "due_date": "2026-12-20", "remarks": "TEST p26"}
    assert s().put(f"{API}/entries/{e['id']}", json={**body, "reason": ""}, timeout=60).status_code == 400
    r = s().put(f"{API}/entries/{e['id']}", json={**body, "reason": "TEST p26 royalty thi"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    got = r.json()["entry"]
    assert got["govt_kind"] == "royalty" and got["checked_status"] == "unchecked" and got["edits"][-1]["from"] == 2500.0 and got["warnings"]
    bill = DB.bills.find_one({"id": e["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "grand_total",
                                     "gst_percent", "gst_amount", "remarks")}
    moved = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST p26"}, timeout=60)
    assert moved.status_code == 409 and "Govt Demand" in moved.json()["detail"]
    assert s().get(f"{BASE_URL}/api/fee-register/entries/{e['id']}", timeout=60).status_code == 404     # each book only its own
