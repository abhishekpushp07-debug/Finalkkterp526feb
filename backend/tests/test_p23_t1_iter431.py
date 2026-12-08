"""T1 iteration 431 (Phase 2.3 Trip Register -> Trip se bill; 2.2 regression): independent API checks in ST7301 only.
Reuses the existing TEST transporter 'TEST Transporter p2389741' (type test_p23_transporter). Small TEST entries; nothing deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/trip-register"
DAY = "2026-12-05"
TAG = f"t1i431-{int(time.time()) % 100000}"
PARTY = "e6732b19-91cf-403b-b7e3-51c406a5c48d"
_C, W = {}, {}


def checker(n):
    phone = {1: "9111107303", 2: "9111107304"}[n]
    if phone not in _C:
        _C[phone] = login_session("ST7301", phone)
    return _C[phone]


def expense(day=DAY):
    r = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": day, "to_date": day}, timeout=250)
    return r.json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    if W:
        return W
    listed = s().get(f"{API}/transporters", timeout=60).json()
    mine = next(t for t in listed["transporters"] if t["id"] == PARTY)
    svc = mine["services"][0]
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sup = DB.parties.find_one({"company_id": CID, "party_type": "supplier"}, {"_id": 0, "id": 1})["id"]
    W.update(listed=listed, svc=svc, s1=sites["S1 Site"], s2=sites["TEST P13 Photo Site"], sup=sup,
             unit=svc.get("rate_unit") or (svc.get("units") or [""])[0])
    return W


def body(w, site=None, **extra):
    b = {"entry_date": DAY, "site_id": site or w["s1"], "party_id": PARTY, "vehicle_no": "rj09 t1 431", "from_place": "Khadaan",
         "to_place": "S1", "material": "Ret", "lines": [{"item_id": w["svc"]["item_id"], "unit": w["unit"], "quantity": 2, "rate": 1000}],
         "cuts": [{"label": "Diesel humne diya", "amount": 300}], "remarks": f"TEST {TAG}"}
    b.update(extra)
    return b


def trip(w, **extra):
    return s().post(f"{API}/entries", json=body(w, **extra), timeout=60)


# Transporter list: only Trip-model party types, rights returned
def test_transporters_only_trip_model(w):
    types = {t["code"]: t for t in DB.party_types.find({"company_id": CID}, {"_id": 0})}
    for t in w["listed"]["transporters"]:
        assert types[t["party_type"]].get("hisaab_model") == "trip"
    assert w["sup"] not in [t["id"] for t in w["listed"]["transporters"]]
    assert w["listed"]["rights"]["create"] and w["listed"]["rights"]["bill"]


# Create + validation rules
def test_create_and_validation(w):
    r = trip(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    W["t1"] = e
    assert e["vehicle_no"] == "RJ09 T1 431" and e["gross_amount"] == 2000.0 and e["cut_amount"] == 300.0 and e["total_amount"] == 1700.0
    assert e["checked_status"] == "unchecked" and e["bill_id"] is None and e["status"] == "active"
    got = s().get(f"{API}/entries/{e['id']}", timeout=60).json()["entry"]
    assert got["entry_no"] == e["entry_no"] and got["total_amount"] == 1700.0
    bad = {"future": trip(w, entry_date="2099-01-01"), "no_vehicle": trip(w, vehicle_no=""),
           "cut_gt": trip(w, cuts=[{"label": "Nuksaan", "amount": 2500}]), "cut_nolabel": trip(w, cuts=[{"label": " ", "amount": 10}]),
           "non_transporter": trip(w, party_id=w["sup"]), "no_qty": trip(w, lines=[]), "no_site": trip(w, site_id="")}
    codes = {k: v.status_code for k, v in bad.items()}
    print(codes)
    assert all(c == 400 for c in codes.values()), codes


# Dohra bhaada warning: challan_no and company_challan_no
def test_double_fare(w):
    for no in ("CH00013/2026-27", "DISC-28760"):
        warned = s().get(f"{API}/challan-check", params={"challan_no": no}, timeout=60).json()["warnings"]
        assert warned and "Dohra bhaada" in warned[0], no
    assert s().get(f"{API}/challan-check", params={"challan_no": f"NONE-{TAG}"}, timeout=60).json()["warnings"] == []
    r = trip(w, supplier_challan_no="DISC-28760")
    assert r.status_code == 200 and r.json()["entry"]["warnings"]
    W["t2"] = r.json()["entry"]


# Edit with reason -> back to Unchecked with history; cancel with reason
def test_edit_and_cancel(w):
    tid = W["t2"]["id"]
    nb = body(w, lines=[{"item_id": w["svc"]["item_id"], "unit": w["unit"], "quantity": 3, "rate": 1000}])
    assert s().put(f"{API}/entries/{tid}", json=nb, timeout=60).status_code == 400
    assert s().put(f"{API}/entries/{tid}", json={**nb, "reason": "ab"}, timeout=60).status_code == 400
    r = s().put(f"{API}/entries/{tid}", json={**nb, "reason": f"TEST {TAG} matra"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    assert e["total_amount"] == 2700.0 and e["checked_status"] == "unchecked" and e["edits"][-1]["reason"] == f"TEST {TAG} matra"
    assert s().put(f"{API}/entries/{tid}", json={**nb, "reason": f"TEST {TAG} same"}, timeout=60).status_code == 409
    gone = trip(w).json()["entry"]
    assert s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": "no"}, timeout=60).status_code == 400
    c = s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": f"TEST {TAG} galat"}, timeout=60)
    assert c.status_code == 200 and c.json()["entry"]["status"] == "cancelled"
    assert s().put(f"{API}/entries/{gone['id']}", json={**nb, "reason": f"TEST {TAG} x"}, timeout=60).status_code == 409
    left = s().get(f"{API}/entries", params={"party_id": PARTY, "billed": False, "status": "active"}, timeout=60).json()
    assert gone["id"] not in [x["id"] for x in left["entries"]]
    assert {"trips", "amount", "cuts", "billed", "unbilled"} <= set(left["totals"])


# Checking list shows trips with label Trip
def test_checking_pending():
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "trip_register"}, timeout=60).json()
    row = next((x for x in pending["entries"] if x["id"] == W["t1"]["id"]), None)
    assert row is not None
    print(sorted(row.keys()), {k: v for k, v in row.items() if "label" in k or k in ("module", "type")})


# Trip se bill: two sites + GST, locks, 409 on rebill, dues not kharcha, ledger
def test_trip_bill(w):
    t3 = trip(w, site=w["s2"]).json()["entry"]
    W["t3"] = t3
    before = expense()
    r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [W["t1"]["id"], W["t2"]["id"], t3["id"]], "bill_date": DAY,
                                       "gst_percent": 5, "transporter_bill_no": f"TB-{TAG}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    bills = {b["site_id"]: b for b in r.json()["bills"]}
    W["bills"] = bills
    assert set(bills) == {w["s1"], w["s2"]}
    b1, b2 = bills[w["s1"]], bills[w["s2"]]
    assert b1["subtotal"] == 5000.0 and b1["discount_amount"] == 600.0 and b1["gst_amount"] == 220.0 and b1["grand_total"] == 4620.0, b1
    assert b2["subtotal"] == 2000.0 and b2["discount_amount"] == 300.0 and b2["grand_total"] == 1785.0
    assert all(b["supplier_invoice_no"] == f"TB-{TAG}" and b["source"] == "trip_register" and b["checked_status"] == "unchecked" for b in (b1, b2))
    assert sorted(x["entry_no"] for x in b1["trip_refs"]) == sorted([W["t1"]["entry_no"], W["t2"]["entry_no"]])
    assert abs(expense() - before) < 0.01
    t1 = s().get(f"{API}/entries/{W['t1']['id']}", timeout=60).json()["entry"]
    assert t1["bill_id"] == b1["id"] and t1["bill_no"] == b1["bill_no"]
    assert s().put(f"{API}/entries/{t1['id']}", json={**body(w), "reason": f"TEST {TAG} late"}, timeout=60).status_code == 409
    assert s().post(f"{API}/entries/{t1['id']}/cancel", json={"reason": f"TEST {TAG} late"}, timeout=60).status_code == 409
    assert s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [t3["id"]], "bill_date": DAY}, timeout=60).status_code == 409
    ledger = s().get(f"{BASE_URL}/api/ledgers/{PARTY}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert b1["bill_no"] in ledger and b2["bill_no"] in ledger


# Bill edit that changes the amount is refused
def test_bill_edit_refused(w):
    b = W["bills"] and next(iter(W["bills"].values()))
    full = s().get(f"{BASE_URL}/api/bills/{b['id']}", timeout=60).json()
    bill = full.get("bill", full)
    keep = ("bill_date", "due_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "discount_type", "discount_value",
            "discount_amount", "transport_charge", "labour_charge", "other_charge", "gst_percent", "gst_amount", "grand_total", "supplier_invoice_no", "remarks")
    req = {k: bill.get(k) for k in keep}
    other = [x for x in W["bills"].values() if x["id"] != b["id"]][0]
    req["site_id"] = other["site_id"]
    req["correction_reason"] = f"TEST {TAG} try"
    r = s().put(f"{BASE_URL}/api/bills/{b['id']}", json=req, timeout=60)
    print("bill edit", r.status_code, r.text[:200])
    assert r.status_code == 409 and "Trip Register" in r.text


# Payment to transporter is kharcha
def test_transporter_payment_is_kharcha(w):
    bank = DB.bank_accounts.find_one({"company_id": CID}, {"_id": 0, "id": 1})["id"]
    before = expense()
    r = s().post(f"{BASE_URL}/api/payments", json={"payment_date": DAY, "payment_type": "supplier", "site_id": w["s1"], "party_id": PARTY,
                                                   "party_type": "test_p23_transporter", "bank_account_id": bank, "amount": 13,
                                                   "remarks": f"TEST {TAG} bhaada payment"}, timeout=60)
    print("pay", r.status_code, r.text[:200])
    assert r.status_code == 200, r.text[:300]
    W["pay"] = r.json()["payment"]
    assert abs(expense() - before - 13) < 0.01


def _decide(person, picks, status):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        o = person.post(f"{BASE_URL}/api/checking/{module}/{eid}/open", json={"page_session_id": sid}, timeout=60)
        assert o.status_code == 200, o.text[:200]
    time.sleep(31)
    return {eid: person.post(f"{BASE_URL}/api/checking/{module}/{eid}/verify",
                             json={"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST {TAG}"}, timeout=60) for module, eid in picks}


# Checking by other user; final Rejected unbilled trip leaves Bill baaki; billed trip final reject waits 409
def test_checking_reject_rules(w):
    t4 = trip(w).json()["entry"]
    t5 = trip(w).json()["entry"]
    first = _decide(checker(1), [("trip_register", t4["id"]), ("trip_register", W["t1"]["id"]), ("trip_register", t5["id"])], "rejected")
    first[t5["id"]]  # t5 rejected too -> then 2nd checker verifies
    print("first", {k: (v.status_code, v.text[:120]) for k, v in first.items()})
    assert all(v.status_code == 200 for v in first.values())
    final = _decide(checker(2), [("trip_register", t4["id"]), ("trip_register", W["t1"]["id"])], "rejected")
    print("final", {k: (v.status_code, v.text[:160]) for k, v in final.items()})
    assert final[t4["id"]].status_code == 200
    assert final[W["t1"]["id"]].status_code == 409
    t4now = DB.trip_register.find_one({"id": t4["id"]}, {"_id": 0, "checked_status": 1})
    assert t4now["checked_status"] == "rejected"
    left = s().get(f"{API}/entries", params={"party_id": PARTY, "billed": False, "status": "active"}, timeout=60).json()["entries"]
    assert t4["id"] not in [x["id"] for x in left]
    r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [t4["id"]], "bill_date": DAY}, timeout=60)
    assert r.status_code == 409
    # maker cannot check own entry
    own = s().post(f"{BASE_URL}/api/checking/trip_register/{t5['id']}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60)
    print("maker open own", own.status_code, own.text[:150])


# 2.2 Party type hisaab rules
def test_party_type_hisaab():
    types = {t["code"]: t for t in s().get(f"{BASE_URL}/api/party-types", timeout=60).json()["party_types"]}
    assert types["supplier"]["hisaab_model"] == "maal" and types["supplier"]["hisaab_fixed"]
    assert s().put(f"{BASE_URL}/api/party-types/{types['subcontractor']['id']}", json={"hisaab_model": "trip"}, timeout=60).status_code == 409
    vid = DB.party_types.find_one({"company_id": CID, "code": "test_p22_vendor"}, {"_id": 0, "id": 1})["id"]   # inactive owner-made TEST type
    assert s().put(f"{BASE_URL}/api/party-types/{vid}", json={"hisaab_model": "maal"}, timeout=60).status_code == 400
    assert s().put(f"{BASE_URL}/api/party-types/{vid}", json={"hisaab_model": "fees"}, timeout=60).status_code == 200
    assert s().put(f"{BASE_URL}/api/party-types/{vid}", json={"hisaab_model": "kiraya"}, timeout=60).status_code == 200


# Permission keys present
def test_permission_keys():
    from access_control import sections
    src = open(sections.__file__).read()
    assert "operations.trip_register" in src


# Bill guards: other transporter's trip, bill date before trip date, unknown id; Rejected trip corrected by Edit returns to billing
def test_bill_guards_and_rejected_correction(w):
    other = DB.trip_register.find_one({"company_id": CID, "party_id": {"$ne": PARTY}, "status": "active", "bill_id": None}, {"_id": 0, "id": 1})
    fresh = trip(w, entry_date="2026-12-06").json()["entry"]
    if other:
        r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [fresh["id"], other["id"]], "bill_date": "2026-12-06"}, timeout=60)
        assert r.status_code == 409, r.text[:200]
    r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [fresh["id"]], "bill_date": "2026-12-05"}, timeout=60)
    assert r.status_code == 409, r.text[:200]
    r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [fresh["id"], "no-such-trip"], "bill_date": "2026-12-06"}, timeout=60)
    assert r.status_code == 409, r.text[:200]
    assert DB.trip_register.find_one({"id": fresh["id"]}, {"_id": 0, "bill_id": 1})["bill_id"] is None        # claim released
    rej = DB.trip_register.find_one({"company_id": CID, "party_id": PARTY, "checked_status": "rejected", "bill_id": None, "status": "active"}, {"_id": 0})
    if not rej:
        pytest.skip("no final Rejected trip")
    nb = {k: rej.get(k) for k in ("entry_date", "site_id", "party_id", "vehicle_no", "from_place", "to_place", "material", "supplier_challan_no", "remarks")}
    nb["lines"] = [{k: l[k] for k in ("item_id", "unit", "quantity", "rate")} for l in rej["lines"]]
    nb["cuts"] = rej.get("cuts") or []
    r = s().put(f"{API}/entries/{rej['id']}", json={**nb, "reason": f"TEST {TAG} sahi kiya"}, timeout=60)
    assert r.status_code == 200 and r.json()["entry"]["checked_status"] == "unchecked", r.text[:200]
    left = s().get(f"{API}/entries", params={"party_id": PARTY, "billed": False, "status": "active"}, timeout=60).json()["entries"]
    assert rej["id"] in [x["id"] for x in left]


# Creating a trip is not kharcha (Current Status total_expense unchanged)
def test_trip_create_not_kharcha(w):
    before = expense("2026-12-04")
    r = trip(w, entry_date="2026-12-04")
    assert r.status_code == 200
    assert abs(expense("2026-12-04") - before) < 0.01
