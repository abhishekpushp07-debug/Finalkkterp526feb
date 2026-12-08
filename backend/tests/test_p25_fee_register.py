"""Phase 2.5 (owner 2026-12-07, Kharcha ka Ek Niyam M5): Fee entry (khud hi bill) and Fee agreement (har mahine apne aap).
ST7301 only; the TEST fees type stays (a type in use cannot be switched off; nothing deleted)."""
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/fee-register"
DAY = "2026-12-05"
TAG = f"p25{int(time.time()) % 100000}"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def expense(day=DAY):
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": day, "to_date": TODAY},
                   timeout=250).json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    made = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p25_consultant", "label": "TEST p25 Consultant", "hisaab_model": "fees"}, timeout=60)
    assert made.status_code == 200 or "already exists" in made.text, made.text[:200]
    party = s().post(f"{BASE_URL}/api/parties", json={"name": f"TEST Architect {TAG}", "party_type": "test_p25_consultant",
                                                      "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60)
    assert party.status_code == 200, party.text[:200]
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    return {"party": party.json()["party"]["id"], "s1": sites["S1 Site"], "s2": sites["TEST P13 Photo Site"], "sub": sub}


def fee(w, **extra):
    body = {"entry_date": DAY, "site_id": w["s1"], "party_id": w["party"], "work": "Structure drawing stage 2", "amount": 50000, "gst_percent": 18,
            "tds_percent": 10, "party_bill_no": f"AR/{TAG}", "remarks": "TEST p25", **extra}
    return s().post(f"{API}/entries", json=body, timeout=60)


def test_fee_entry_is_the_bill(w):
    assert fee(w, party_id=w["sub"]).status_code == 400                     # only a Fees-model party
    assert fee(w, work="  ").status_code == 400
    assert fee(w, tds_percent=40).status_code == 422
    before = expense()
    r = fee(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    w["e"] = e
    assert e["source"] == "fee_entry" and e["bill_no"].startswith("BILL") and e["checked_status"] == "unchecked"
    assert (e["subtotal"], e["gst_amount"], e["grand_total"], e["fee_tds_expected"]) == (50000.0, 9000.0, 59000.0, 5000.0)
    assert e["supplier_invoice_no"] == f"AR/{TAG}" and e["site_name"] == "S1 Site" and e["fee_work"] == "Structure drawing stage 2"
    assert abs(expense() - before) < 0.01                                       # dues only; kharcha is the payment
    listed = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "party_id": w["party"]}, timeout=60).json()
    assert [x["id"] for x in listed["entries"]] == [e["id"]] and listed["totals"]["grand_total"] == 59000.0 and listed["totals"]["tds"] == 5000.0
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "bills"}, timeout=120).json()
    assert e["id"] in [x["id"] for x in pending["entries"]]
    ledger = s().get(f"{BASE_URL}/api/ledgers/{w['party']}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert e["bill_no"] in ledger


def test_fee_edit_here_only(w):
    e = w["e"]
    url = f"{API}/entries/{e['id']}"
    body = {"entry_date": DAY, "site_id": w["s2"], "party_id": w["party"], "work": "Structure drawing stage 2", "amount": 45000, "gst_percent": 18,
            "tds_percent": 10, "party_bill_no": f"AR/{TAG}", "remarks": "TEST p25"}
    assert s().put(url, json={**body, "reason": ""}, timeout=60).status_code == 400
    r = s().put(url, json={**body, "reason": "TEST p25 rakam kam, site 2"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    got = r.json()["entry"]
    assert (got["grand_total"], got["site_id"], got["fee_tds_expected"], got["edits"][-1]["from"]) == (53100.0, w["s2"], 4500.0, 50000.0)
    assert s().put(url, json={**body, "reason": "TEST p25 dobara"}, timeout=60).status_code == 409
    bill = DB.bills.find_one({"id": e["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "grand_total",
                                     "gst_percent", "gst_amount", "remarks")}
    moved = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST p25"}, timeout=60)
    assert moved.status_code == 409 and "Fee Register" in moved.json()["detail"]


def test_fee_agreement_months(w):
    start = f"{TODAY[:5]}{int(TODAY[5:7]) - 2:02d}-01" if int(TODAY[5:7]) > 2 else f"{int(TODAY[:4]) - 1}-11-01"
    r = s().post(f"{API}/agreements", json={"party_id": w["party"], "site_id": w["s1"], "item": f"Site engineer retainer {TAG}", "amount": 20000,
                                            "gst_percent": 0, "start_date": start}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    a = r.json()["agreement"]
    assert a["agreement_no"].startswith("FA") and a["model"] == "fees" and len(a["months"]) == 3
    assert all(m["grand_total"] == 20000.0 for m in a["months"])
    month = a["months"][-1]["agreement_month"]
    edited = s().put(f"{API}/agreements/{a['id']}/months/{month}", json={"amount": 15000, "reason": "TEST p25 aadha mahina kaam"}, timeout=60)
    assert edited.status_code == 200 and edited.json()["bill"]["grand_total"] == 15000.0
    kiraya = s().get(f"{BASE_URL}/api/kiraya-register/agreements/{a['id']}", timeout=60)
    assert kiraya.status_code == 404                                            # each book sees only its own agreements
    assert s().post(f"{BASE_URL}/api/kiraya-register/agreements", json={"party_id": w["party"], "site_id": w["s1"], "item": "x", "amount": 1,
                                                                         "start_date": start}, timeout=60).status_code == 400
