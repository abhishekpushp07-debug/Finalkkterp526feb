"""T1 iteration 433 (Phase 2.4b Kiraya agreement - har mahine apne aap): independent API checks in ST7301 only.
Uses TEST kiraya party 'TEST Kiraya p2492212' (type test_p24_kiraya). Creates TEST agreements; nothing deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DB, s

from agreements import months_due

API = f"{BASE_URL}/api/kiraya-register/agreements"
TAG = f"TEST t1i433-{int(time.time()) % 100000}"
PARTY = "eb0dc94d-18a1-472a-8a02-7126817327d2"
START = "2026-07-31"
TODAY = "2026-12-08"
_C, W = {}, {}


def other(phone):
    if phone not in _C:
        _C[phone] = login_session("ST7301", phone)
    return _C[phone]


def expense():
    r = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": START, "to_date": TODAY}, timeout=250)
    return r.json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    if W:
        return W
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    W.update(s1=sites["S1 Site"], s2=sites["TEST P13 Photo Site"], sub=sub)
    return W


def body(w, **extra):
    return {"party_id": PARTY, "site_id": w["s1"], "item": f"{TAG} JCB mahina", "amount": 20000, "gst_percent": 18, "start_date": START,
            "remarks": TAG, **extra}


# Create: validation
def test_create_validation(w):
    cases = {"subcontractor": body(w, party_id=w["sub"]), "end_before": body(w, end_date="2026-07-01"), "no_site": body(w, site_id=""),
             "no_item": body(w, item="  "), "bad_start": body(w, start_date="2026-02-30")}
    for name, b in cases.items():
        r = s().post(API, json=b, timeout=60)
        print(name, r.status_code, r.text[:120])
        assert r.status_code == 400, name
    for name, b in {"zero": body(w, amount=0), "gst30": body(w, gst_percent=30)}.items():
        assert s().post(API, json=b, timeout=60).status_code == 422, name


# Create: every due month made once, day-of-month rule, dues only
def test_create_makes_due_months(w):
    before = expense()
    r = s().post(API, json=body(w), timeout=90)
    assert r.status_code == 200, r.text[:300]
    a = r.json()["agreement"]
    W["a"] = a
    assert a["agreement_no"].startswith("KA")
    exp = months_due({"start_date": START}, TODAY)
    assert [m for m, _ in exp] == ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
    assert [x["agreement_month"] for x in a["months"]] == [m for m, _ in exp]
    assert [x["bill_date"] for x in a["months"]] == ["2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30"]
    assert all(x["grand_total"] == 23600.0 and x["checked_status"] == "unchecked" for x in a["months"])
    assert a["months_total"] == 23600.0 * 5
    bill = DB.bills.find_one({"id": a["months"][0]["id"]}, {"_id": 0})
    assert bill["source"] == "agreement" and bill["agreement_id"] == a["id"] and bill["created_by"] == "system"
    assert abs(expense() - before) < 0.01
    idx = DB.bills.index_information()["agreement_month_once"]
    assert idx["unique"]


# Future start: no months until due
def test_future_start(w):
    r = s().post(API, json=body(w, start_date="2027-01-15", amount=5000, gst_percent=0), timeout=60)
    assert r.status_code == 200, r.text[:200]
    f = r.json()["agreement"]
    W["future"] = f
    assert f["months"] == [] and f["months_total"] == 0 and f["amount_now"] == 5000
    listed = s().get(API, params={"party_id": PARTY}, timeout=60).json()["agreements"]
    mine = next(x for x in listed if x["id"] == f["id"])
    assert mine["months_made"] == 0 and mine["last_month"] is None


# Edit month button
def test_edit_month(w):
    a = W["a"]
    url = f"{API}/{a['id']}/months/2026-08"
    assert s().put(url, json={"amount": 18000, "reason": "ab"}, timeout=60).status_code == 400
    assert s().put(f"{API}/{a['id']}/months/2026-12", json={"amount": 18000, "reason": "TEST abhi"}, timeout=60).status_code == 404
    assert s().put(f"{API}/{a['id']}/months/xyz", json={"amount": 18000, "reason": "TEST abhi"}, timeout=60).status_code == 404
    r = s().put(url, json={"amount": 18000, "reason": f"{TAG} kam din"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    b = r.json()["bill"]
    assert b["subtotal"] == 18000 and b["gst_amount"] == 3240 and b["grand_total"] == 21240 and b["checked_status"] == "unchecked"
    assert b["edits"][-1]["from"] == 20000 and b["edits"][-1]["to"] == 18000 and b["edits"][-1]["reason"].endswith("kam din")
    assert s().put(url, json={"amount": 18000, "reason": f"{TAG} dobara"}, timeout=60).status_code == 409
    got = s().get(f"{API}/{a['id']}", timeout=60).json()["agreement"]
    assert got["months_total"] == 23600 * 4 + 21240


# Normal bill edit and adjustment are locked on a month bill
def test_bill_lock(w):
    bill = DB.bills.find_one({"id": W["a"]["months"][0]["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "due_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount",
                                     "discount_type", "discount_value", "discount_amount", "gst_percent", "gst_amount", "grand_total", "remarks")}
    r = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST t1 433"}, timeout=60)
    print("bill put", r.status_code, r.text[:200])
    assert r.status_code == 409 and "Agreement" in r.text
    adj = {**keep, "adjustment_of_bill_id": bill["id"], "bill_date": TODAY, "due_date": TODAY, "correction_reason": "TEST t1 433 adj",
           "line_items": [{**bill["line_items"][0], "quantity": 1}]}
    r = s().post(f"{BASE_URL}/api/bills", json=adj, timeout=60)
    print("adjustment", r.status_code, r.text[:250])
    assert "Agreement" in r.json()["detail"]                              # its own message (fix iter433)
    assert r.status_code in (400, 409, 422)
    assert DB.bills.count_documents({"company_id": CID, "adjustment_of_bill_id": bill["id"]}) == 0


# Rate change: made months refuse, later month ok, nothing doubled
def test_rate_change(w):
    a = W["a"]
    url = f"{API}/{a['id']}/rate"
    assert s().post(url, json={"from_month": "2026-11", "amount": 25000, "reason": "TEST t1"}, timeout=60).status_code == 409
    assert s().post(url, json={"from_month": "2026-08", "amount": 25000, "reason": "TEST t1"}, timeout=60).status_code == 409
    assert s().post(url, json={"from_month": "2026/12", "amount": 25000, "reason": "TEST t1"}, timeout=60).status_code == 400
    assert s().post(url, json={"from_month": "2026-12", "amount": 25000, "reason": "ab"}, timeout=60).status_code == 400
    r = s().post(url, json={"from_month": "2026-12", "amount": 25000, "gst_percent": 12, "reason": f"{TAG} badhi"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    again = s().post(url, json={"from_month": "2026-12", "amount": 25000, "gst_percent": 12, "reason": f"{TAG} badhi"}, timeout=60)
    assert again.status_code == 409                                     # same amount again: nothing to change (main fix iter433)
    got = r.json()["agreement"]
    assert [x["amount"] for x in got["rates"]] == [20000.0, 25000.0] and len(got["months"]) == 5
    assert got["amount_now"] == 25000
    assert all(DB.bills.count_documents({"company_id": CID, "agreement_id": a["id"], "agreement_month": m}) == 1
               for m in ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11"))


# Future agreement: rate change for its first month (no months made) - history kept?
def test_future_rate_history(w):
    f = W["future"]
    r = s().post(f"{API}/{f['id']}/rate", json={"from_month": "2027-01", "amount": 6000, "reason": f"{TAG} shuru se pehle badla"}, timeout=60)
    print("future rate", r.status_code, r.text[:300])
    assert r.status_code == 200
    rates = r.json()["agreement"]["rates"]
    print("rates after", [(x["from_month"], x["amount"], x["reason"]) for x in rates])
    assert [x["amount"] for x in rates] == [f["rates"][0]["amount"], 6000.0] and rates[0]["reason"] == "Agreement bana"   # itihaas rehta hai (fix iter433)
    W["future_rates"] = rates


# Checking: final Reject removes the month from dues, Edit re-sends it
def _decide(person, bill_id, status):
    sid = str(uuid.uuid4())
    o = person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/open", json={"page_session_id": sid}, timeout=60)
    assert o.status_code == 200, o.text[:200]
    time.sleep(31)
    return person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/verify",
                       json={"checked_status": status, "checkbox_confirmed": True, "comment": f"{TAG} reject"}, timeout=60)


def test_reject_and_resend(w):
    a = W["a"]
    m = a["months"][2]          # 2026-09
    pend = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "bills", "newest": True}, timeout=120).json()
    assert m["id"] in [x["id"] for x in pend["entries"]]
    r1 = _decide(other("9111107303"), m["id"], "rejected")
    print("first reject", r1.status_code, r1.text[:150])
    assert r1.status_code == 200
    r2 = _decide(other("9111107304"), m["id"], "rejected")
    print("final reject", r2.status_code, r2.text[:150])
    assert r2.status_code == 200
    got = s().get(f"{API}/{a['id']}", timeout=60).json()["agreement"]
    row = next(x for x in got["months"] if x["agreement_month"] == "2026-09")
    assert row["checked_status"] == "rejected"
    assert got["months_total"] == 23600 * 3 + 21240
    r = s().put(f"{API}/{a['id']}/months/2026-09", json={"amount": 20000, "reason": f"{TAG} sahi hai, dobara bhejo"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    assert r.json()["bill"]["checked_status"] == "unchecked"
    got = s().get(f"{API}/{a['id']}", timeout=60).json()["agreement"]
    assert got["months_total"] == 23600 * 4 + 21240


# Close: before last made month 409, ok, twice 409, rate after close 409
def test_close(w):
    a = W["a"]
    url = f"{API}/{a['id']}/close"
    assert s().post(url, json={"end_date": "2026-11-29", "reason": "TEST t1"}, timeout=60).status_code == 409
    assert s().post(url, json={"end_date": "2026-06-01", "reason": "TEST t1"}, timeout=60).status_code == 400
    assert s().post(url, json={"end_date": "2026-12-05", "reason": "ab"}, timeout=60).status_code == 400
    r = s().post(url, json={"end_date": "2026-12-05", "reason": f"{TAG} machine wapas"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    got = r.json()["agreement"]
    assert got["status"] == "closed" and got["end_date"] == "2026-12-05" and got["close_reason"].endswith("machine wapas") and len(got["months"]) == 5
    last = got["months"][-1]["agreement_month"]
    assert got["amount_now"] == [r for r in got["rates"] if r["from_month"] <= last][-1]["amount"]     # closed: last made month's rate (fix iter433)
    assert s().post(url, json={"end_date": "2026-12-06", "reason": "TEST t1 dobara"}, timeout=60).status_code == 409
    assert s().post(f"{API}/{a['id']}/rate", json={"from_month": "2027-01", "amount": 1, "reason": "TEST t1"}, timeout=60).status_code == 409


# Listing filters + ledger
def test_listing_and_ledger(w):
    a = W["a"]
    closed = s().get(API, params={"status": "closed"}, timeout=60).json()["agreements"]
    active = s().get(API, params={"status": "active"}, timeout=60).json()["agreements"]
    assert a["id"] in [x["id"] for x in closed] and a["id"] not in [x["id"] for x in active]
    assert all(x["status"] == "closed" for x in closed) and all(x["status"] == "active" for x in active)
    mine = next(x for x in closed if x["id"] == a["id"])
    assert mine["months_made"] == 5 and mine["last_month"] == "2026-11"
    other_party = s().get(API, params={"party_id": w["sub"]}, timeout=60).json()["agreements"]
    assert other_party == []
    ledger = s().get(f"{BASE_URL}/api/ledgers/{PARTY}", params={"from_date": START, "to_date": TODAY}, timeout=60).text
    assert a["months"][0]["bill_no"] in ledger


# Permissions: users without kiraya or bill rights get 403; site scope
def test_permissions(w):
    a = W["a"]
    for phone in ("9111107303", "9111107302"):
        p = other(phone)
        lst = p.get(API, timeout=60)
        cr = p.post(API, json=body(w), timeout=60)
        ed = p.put(f"{API}/{a['id']}/months/2026-10", json={"amount": 1, "reason": "TEST t1 perm"}, timeout=60)
        cl = p.post(f"{API}/{a['id']}/close", json={"end_date": TODAY, "reason": "TEST t1 perm"}, timeout=60)
        print(phone, "list", lst.status_code, "create", cr.status_code, "edit", ed.status_code, "close", cl.status_code)
        assert cr.status_code == 403 and ed.status_code == 403 and cl.status_code in (403, 409)
        if lst.status_code == 200 and phone == "9111107302":
            sup_sites = {x["site_id"] for x in lst.json()["agreements"]}
            print("supervisor sees sites", sup_sites)
            assert sup_sites <= {w["s1"]}
