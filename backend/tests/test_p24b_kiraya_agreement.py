"""Phase 2.4b (owner 2026-12-07, Kharcha ka Ek Niyam M4b): Kiraya agreement — har mahine apne aap 'dena hai', Edit button, itihaas.
ST7301 only (uses the TEST kiraya type of test_p24); nothing deleted."""
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agreements import months_due, next_month
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/kiraya-register/agreements"
TAG = f"p24b{int(time.time()) % 100000}"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def back(months):
    y, m = int(TODAY[:4]), int(TODAY[5:7]) - months
    while m < 1:
        y, m = y - 1, m + 12
    return f"{y}-{m:02d}"


START = f"{back(3)}-31" if back(3)[5:] in ("01", "03", "05", "07", "08", "10", "12") else f"{back(4)}-31"


def expense(day):
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": day, "to_date": TODAY},
                   timeout=250).json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    party = DB.parties.find_one({"company_id": CID, "party_type": "test_p24_kiraya", "status": "active"}, {"_id": 0, "id": 1})
    if not party:
        pytest.skip("run test_p24_kiraya_register.py first (TEST kiraya type)")
    site = DB.sites.find_one({"company_id": CID, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    return {"party": party["id"], "site": site, "sub": sub}


def body(w, **extra):
    return {"party_id": w["party"], "site_id": w["site"], "item": f"Office kiraya {TAG}", "amount": 30000, "gst_percent": 18, "start_date": START, **extra}


def test_agreement_makes_each_due_month_once(w):
    assert s().post(API, json=body(w, party_id=w["sub"]), timeout=60).status_code == 400            # only a Kiraya-model party
    assert s().post(API, json=body(w, end_date="2000-01-01"), timeout=60).status_code == 400
    before = expense(START)
    r = s().post(API, json=body(w), timeout=60)
    assert r.status_code == 200, r.text[:300]
    a = r.json()["agreement"]
    w["a"] = a
    expected = months_due({"start_date": START}, TODAY)
    assert [m["agreement_month"] for m in a["months"]] == [m for m, _ in expected] and len(expected) >= 3
    assert [m["bill_date"] for m in a["months"]] == [d for _, d in expected]                        # 31st, or the month's last day
    assert all(m["grand_total"] == 35400.0 and m["checked_status"] == "unchecked" for m in a["months"])
    assert abs(expense(START) - before) < 0.01                                                      # dues only; kharcha is the payment
    idx = DB.bills.index_information()["agreement_month_once"]
    assert idx["unique"] and idx["partialFilterExpression"] == {"agreement_id": {"$exists": True}}
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "bills"}, timeout=120).json()
    assert a["months"][0]["id"] in [x["id"] for x in pending["entries"]]


def test_month_edit_button_and_bill_lock(w):
    a, first = w["a"], w["a"]["months"][0]
    url = f"{API}/{a['id']}/months/{first['agreement_month']}"
    assert s().put(url, json={"amount": 28000, "reason": ""}, timeout=60).status_code == 400
    r = s().put(url, json={"amount": 28000, "reason": "TEST p24b pehla mahina kam"}, timeout=60)
    assert r.status_code == 200 and r.json()["bill"]["grand_total"] == 33040.0 and r.json()["bill"]["edits"][-1]["from"] == 30000.0
    assert s().put(url, json={"amount": 28000, "reason": "TEST p24b dobara"}, timeout=60).status_code == 409
    bill = DB.bills.find_one({"id": first["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "grand_total",
                                     "gst_percent", "gst_amount", "remarks")}
    moved = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST p24b"}, timeout=60)
    assert moved.status_code == 409 and "Agreement" in moved.json()["detail"]


def test_new_amount_for_later_months_and_close(w):
    a = w["a"]
    last = a["months"][-1]["agreement_month"]
    assert s().post(f"{API}/{a['id']}/rate", json={"from_month": last, "amount": 32000, "reason": "TEST p24b"}, timeout=60).status_code == 409
    r = s().post(f"{API}/{a['id']}/rate", json={"from_month": next_month(last), "amount": 32000, "gst_percent": 18, "reason": "TEST p24b badhi"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    got = r.json()["agreement"]
    assert [x["amount"] for x in got["rates"]] == [30000.0, 32000.0] and len(got["months"]) == len(a["months"])      # nothing made twice
    early = s().post(f"{API}/{a['id']}/close", json={"end_date": START, "reason": "TEST p24b"}, timeout=60)
    assert early.status_code == 409
    done = s().post(f"{API}/{a['id']}/close", json={"end_date": TODAY, "reason": "TEST p24b band"}, timeout=60)
    assert done.status_code == 200 and done.json()["agreement"]["status"] == "closed"
    assert s().post(f"{API}/{a['id']}/rate", json={"from_month": next_month(last), "amount": 1, "reason": "TEST p24b"}, timeout=60).status_code == 409
    listed = s().get(API, params={"party_id": w["party"]}, timeout=60).json()["agreements"]
    mine = next(x for x in listed if x["id"] == a["id"])
    assert mine["months_made"] == len(a["months"]) and mine["status"] == "closed"
    ledger = s().get(f"{BASE_URL}/api/ledgers/{w['party']}", params={"from_date": START, "to_date": TODAY}, timeout=60).text
    assert a["months"][0]["bill_no"] in ledger
