"""T1 iteration 432 (Phase 2.4a Kiraya Register -> Register se bill): independent API checks in ST7301 only.
Reuses TEST kiraya party 'TEST Kiraya p2492212' (type test_p24_kiraya). Small TEST entries; nothing deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/kiraya-register"
DAY = "2026-12-05"
TAG = f"t1i432-{int(time.time()) % 100000}"
PARTY = "eb0dc94d-18a1-472a-8a02-7126817327d2"
_C, W = {}, {}


def other(phone):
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
    listed = s().get(f"{API}/parties", timeout=60).json()
    mine = next(t for t in listed["parties"] if t["id"] == PARTY)
    svc = mine["services"][0]
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    trp = DB.parties.find_one({"company_id": CID, "party_type": "test_p23_transporter"}, {"_id": 0, "id": 1})["id"]
    W.update(listed=listed, svc=svc, s1=sites["S1 Site"], s2=sites["TEST P13 Photo Site"], sub=sub, trp=trp,
             unit=svc.get("rate_unit") or (svc.get("units") or [""])[0])
    return W


def body(w, site=None, **extra):
    b = {"entry_date": DAY, "site_id": site or w["s1"], "party_id": PARTY, "thing_no": "rj14 jcb 432", "meter_start": 100, "meter_end": 105,
         "lines": [{"item_id": w["svc"]["item_id"], "unit": w["unit"], "quantity": 5, "rate": 1000}],
         "cuts": [{"label": "Diesel humne diya", "amount": 500}], "remarks": f"TEST {TAG}"}
    b.update(extra)
    return b


def entry(w, **extra):
    return s().post(f"{API}/entries", json=body(w, **extra), timeout=60)


# Kiraya party list: only kiraya-model types
def test_parties_only_kiraya_model(w):
    types = {t["code"]: t for t in DB.party_types.find({"company_id": CID}, {"_id": 0})}
    ids = [p["id"] for p in w["listed"]["parties"]]
    for p in w["listed"]["parties"]:
        assert types[p["party_type"]].get("hisaab_model") == "kiraya"
    assert w["sub"] not in ids and w["trp"] not in ids
    assert w["listed"]["rights"]["create"] and w["listed"]["rights"]["bill"]


# Create + validation rules
def test_create_and_validation(w):
    r = entry(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    W["k1"] = e
    assert e["entry_no"].startswith("KR") and e["thing_no"] == "RJ14 JCB 432" and e["meter_used"] == 5.0
    assert (e["gross_amount"], e["cut_amount"], e["total_amount"], e["checked_status"], e["bill_id"]) == (5000.0, 500.0, 4500.0, "unchecked", None)
    got = s().get(f"{API}/entries/{e['id']}", timeout=60).json()["entry"]
    assert got["entry_no"] == e["entry_no"] and got["total_amount"] == 4500.0
    no_thing = entry(w, thing_no="", meter_start=None, meter_end=None)
    assert no_thing.status_code == 200 and no_thing.json()["entry"]["thing_no"] == "" and no_thing.json()["entry"]["meter_used"] is None
    W["k2"] = no_thing.json()["entry"]
    bad = {"future": entry(w, entry_date="2099-01-01"), "one_meter": entry(w, meter_end=None), "only_end": entry(w, meter_start=None),
           "band_lt": entry(w, meter_end=50), "cut_gt": entry(w, cuts=[{"label": "Nuksaan", "amount": 6000}]),
           "cut_nolabel": entry(w, cuts=[{"label": " ", "amount": 10}]), "subcontractor": entry(w, party_id=w["sub"]),
           "transporter": entry(w, party_id=w["trp"]), "no_qty": entry(w, lines=[]),
           "zero_qty": entry(w, lines=[{"item_id": w["svc"]["item_id"], "unit": w["unit"], "quantity": 0, "rate": 1000}]), "no_site": entry(w, site_id="")}
    codes = {k: v.status_code for k, v in bad.items()}
    print(codes)
    assert all(c == 400 for c in codes.values()), codes
    neg = entry(w, meter_start=-1, meter_end=5)
    assert neg.status_code in (400, 422)


# Edit with reason -> Unchecked + history; unchanged 409; cancel with reason
def test_edit_and_cancel(w):
    kid = W["k2"]["id"]
    nb = body(w, thing_no="", meter_start=None, meter_end=None, lines=[{"item_id": w["svc"]["item_id"], "unit": w["unit"], "quantity": 6, "rate": 1000}])
    assert s().put(f"{API}/entries/{kid}", json=nb, timeout=60).status_code == 400
    assert s().put(f"{API}/entries/{kid}", json={**nb, "reason": "ab"}, timeout=60).status_code == 400
    r = s().put(f"{API}/entries/{kid}", json={**nb, "reason": f"TEST {TAG} matra"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    assert e["total_amount"] == 5500.0 and e["checked_status"] == "unchecked" and e["edits"][-1]["reason"] == f"TEST {TAG} matra"
    assert "lines" in e["edits"][-1]["changes"]
    assert s().put(f"{API}/entries/{kid}", json={**nb, "reason": f"TEST {TAG} same"}, timeout=60).status_code == 409
    gone = entry(w).json()["entry"]
    assert s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": "no"}, timeout=60).status_code == 400
    c = s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": f"TEST {TAG} galat"}, timeout=60)
    assert c.status_code == 200 and c.json()["entry"]["status"] == "cancelled"
    assert s().put(f"{API}/entries/{gone['id']}", json={**nb, "reason": f"TEST {TAG} x"}, timeout=60).status_code == 409
    assert s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [gone["id"]], "bill_date": DAY}, timeout=60).status_code == 409
    left = s().get(f"{API}/entries", params={"party_id": PARTY, "billed": False, "status": "active"}, timeout=60).json()
    assert gone["id"] not in [x["id"] for x in left["entries"]]
    assert {"entries", "amount", "cuts", "billed", "unbilled"} <= set(left["totals"])


# Checking list shows kiraya with label Kiraya
def test_checking_pending():
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "kiraya_register"}, timeout=60).json()
    row = next((x for x in pending["entries"] if x["id"] == W["k1"]["id"]), None)
    assert row is not None
    print({k: v for k, v in row.items() if "label" in k or k in ("module", "type", "edit_link", "link")})
    assert "Kiraya" in str(row)


# Register se bill: two sites + GST, locks, re-bill 409, due date 400, dues not kharcha, ledger
def test_kiraya_bill(w):
    k3 = entry(w, site=w["s2"]).json()["entry"]
    W["k3"] = k3
    pick = [W["k1"]["id"], W["k2"]["id"], k3["id"]]
    bad_due = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": pick, "bill_date": DAY, "due_date": "kal"}, timeout=60)
    assert bad_due.status_code == 400, bad_due.text[:200]
    assert s().post(f"{API}/bill", json={"party_id": w["trp"], "entry_ids": pick, "bill_date": DAY}, timeout=60).status_code == 400
    before = expense()
    r = s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": pick, "bill_date": DAY, "gst_percent": 18,
                                       "party_bill_no": f"KB-{TAG}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    bills = {b["site_id"]: b for b in r.json()["bills"]}
    W["bills"] = bills
    assert set(bills) == {w["s1"], w["s2"]}
    b1, b2 = bills[w["s1"]], bills[w["s2"]]
    # s1: 5000 + 6000 gross, cut 500+500 = 1000 -> 10000 + 18% = 11800
    assert b1["subtotal"] == 11000.0 and b1["discount_amount"] == 1000.0 and b1["gst_amount"] == 1800.0 and b1["grand_total"] == 11800.0, b1
    assert b2["subtotal"] == 5000.0 and b2["discount_amount"] == 500.0 and b2["grand_total"] == 5310.0
    assert all(b["supplier_invoice_no"] == f"KB-{TAG}" and b["source"] == "kiraya_register" for b in (b1, b2))
    assert sorted(b1["kiraya_entry_ids"]) == sorted([W["k1"]["id"], W["k2"]["id"]])
    refs = {x["entry_id"]: x for x in b1["kiraya_refs"]}
    assert refs[W["k1"]["id"]]["thing_no"] == "RJ14 JCB 432" and refs[W["k1"]["id"]]["meter"] == "100 → 105"
    assert refs[W["k2"]["id"]]["meter"] is None
    assert abs(expense() - before) < 0.01
    k1 = s().get(f"{API}/entries/{W['k1']['id']}", timeout=60).json()["entry"]
    assert k1["bill_id"] == b1["id"] and k1["bill_no"] == b1["bill_no"]
    assert s().put(f"{API}/entries/{k1['id']}", json={**body(w), "reason": f"TEST {TAG} late"}, timeout=60).status_code == 409
    assert s().post(f"{API}/entries/{k1['id']}/cancel", json={"reason": f"TEST {TAG} late"}, timeout=60).status_code == 409
    assert s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [k3["id"]], "bill_date": DAY}, timeout=60).status_code == 409
    ledger = s().get(f"{BASE_URL}/api/ledgers/{PARTY}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert b1["bill_no"] in ledger and b2["bill_no"] in ledger


# Bill edit that changes site / amount / discount is refused
@pytest.mark.parametrize("change", ["site", "discount", "lines"])
def test_bill_edit_refused(w, change):
    b = W["bills"][w["s1"]]
    full = s().get(f"{BASE_URL}/api/bills/{b['id']}", timeout=60).json()
    bill = full.get("bill", full)
    keep = ("bill_date", "due_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "discount_type",
            "discount_value", "discount_amount", "transport_charge", "labour_charge", "other_charge", "gst_percent", "gst_amount", "grand_total",
            "supplier_invoice_no", "remarks")
    req = {k: bill.get(k) for k in keep}
    if change == "site":
        req["site_id"] = w["s2"]
    elif change == "discount":
        req["discount_value"] = req["discount_amount"] = 10
        req["gst_amount"] = round((req["subtotal"] - 10) * 0.18, 2)
        req["grand_total"] = round(req["subtotal"] - 10 + req["gst_amount"], 2)
    else:
        req["line_items"] = [{**req["line_items"][0], "quantity": 1, "amount": 1000, "total_amount": 1000}]
        req["subtotal"] = req["total_amount"] = 1000
        req["discount_value"] = req["discount_amount"] = 0
        req["gst_amount"], req["grand_total"] = 180, 1180
    req["correction_reason"] = f"TEST {TAG} try"
    r = s().put(f"{BASE_URL}/api/bills/{b['id']}", json=req, timeout=60)
    print("bill edit", change, r.status_code, r.text[:200])
    assert r.status_code == 409 and "Kiraya Register" in r.text


# Payment to the kiraya party is kharcha
def test_kiraya_payment_is_kharcha(w):
    bank = DB.bank_accounts.find_one({"company_id": CID}, {"_id": 0, "id": 1})["id"]
    before = expense()
    r = s().post(f"{BASE_URL}/api/payments", json={"payment_date": DAY, "payment_type": "supplier", "site_id": w["s1"], "party_id": PARTY,
                                                   "party_type": "test_p24_kiraya", "bank_account_id": bank, "amount": 17,
                                                   "remarks": f"TEST {TAG} kiraya payment"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    assert abs(expense() - before - 17) < 0.01


def _decide(person, picks, status):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        o = person.post(f"{BASE_URL}/api/checking/{module}/{eid}/open", json={"page_session_id": sid}, timeout=60)
        assert o.status_code == 200, o.text[:200]
    time.sleep(31)
    return {eid: person.post(f"{BASE_URL}/api/checking/{module}/{eid}/verify",
                             json={"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST {TAG}"}, timeout=60) for module, eid in picks}


# Checking: maker can't verify own; final Rejected unbilled leaves billing; billed entry final reject waits 409
def test_checking_reject_rules(w):
    k4 = entry(w).json()["entry"]
    sid = str(uuid.uuid4())
    s().post(f"{BASE_URL}/api/checking/kiraya_register/{k4['id']}/open", json={"page_session_id": sid}, timeout=60)
    own = s().post(f"{BASE_URL}/api/checking/kiraya_register/{k4['id']}/verify",
                   json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST own"}, timeout=60)
    print("maker own verify", own.status_code, own.text[:150])
    assert own.status_code in (400, 403, 409)
    first = _decide(other("9111107303"), [("kiraya_register", k4["id"]), ("kiraya_register", W["k1"]["id"])], "rejected")
    print("first", {k: (v.status_code, v.text[:120]) for k, v in first.items()})
    assert all(v.status_code == 200 for v in first.values())
    final = _decide(other("9111107304"), [("kiraya_register", k4["id"]), ("kiraya_register", W["k1"]["id"])], "rejected")
    print("final", {k: (v.status_code, v.text[:160]) for k, v in final.items()})
    assert final[k4["id"]].status_code == 200
    assert final[W["k1"]["id"]].status_code == 409
    assert DB.kiraya_register.find_one({"id": k4["id"]}, {"_id": 0, "checked_status": 1})["checked_status"] == "rejected"
    res = s().get(f"{API}/entries", params={"party_id": PARTY, "billed": False, "status": "active"}, timeout=60).json()
    assert k4["id"] not in [x["id"] for x in res["entries"]]
    assert s().post(f"{API}/bill", json={"party_id": PARTY, "entry_ids": [k4["id"]], "bill_date": DAY}, timeout=60).status_code == 409


# Party type guard with open entries
def test_party_type_guard():
    entry(W)   # make sure an open entry exists
    tid = DB.party_types.find_one({"company_id": CID, "code": "test_p24_kiraya"}, {"_id": 0, "id": 1})["id"]
    for model in ("fees", "trip", "kaam"):
        r = s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": model}, timeout=60)
        assert r.status_code == 409, (model, r.status_code, r.text[:150])
    assert s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": "kiraya"}, timeout=60).status_code == 200
    trip_t = DB.party_types.find_one({"company_id": CID, "code": "test_p23_transporter"}, {"_id": 0, "id": 1})["id"]
    if DB.trip_register.count_documents({"company_id": CID, "party_type": "test_p23_transporter", "status": "active", "bill_id": None}):
        assert s().put(f"{BASE_URL}/api/party-types/{trip_t}", json={"hisaab_model": "kiraya"}, timeout=60).status_code == 409
        assert s().put(f"{BASE_URL}/api/party-types/{trip_t}", json={"hisaab_model": "trip"}, timeout=60).status_code == 200


# Permissions: site supervisor without kiraya keys gets 403
def test_permissions_403():
    sup = other("9111107302")
    me = sup.get(f"{BASE_URL}/api/auth/me", timeout=60).json()
    keys = (me.get("user") or me).get("permission_keys") or []
    has = [k for k in keys if "kiraya" in k]
    print("supervisor kiraya keys", has)
    if has:
        pytest.skip("supervisor has kiraya rights")
    assert sup.get(f"{API}/entries", timeout=60).status_code == 403
    assert sup.post(f"{API}/entries", json=body(W), timeout=60).status_code == 403
