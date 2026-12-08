"""T1 iteration 435 (Phase 2.6 Govt Demand): demand is the bill + receipt katauti reminder + regression of direct_bills refactor. ST7301 only.
Creates TEST data on a system 'government' party and on the TEST p26 custom govt type; nothing deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/govt-demand"
TAG = f"TEST t1i435-{int(time.time()) % 100000}"
DAY = "2026-12-05"
TODAY = "2026-12-08"
FEE_PARTY = "21139283-9eb7-4ccb-a57a-b1489ce33858"
KIRAYA_PARTY = "eb0dc94d-18a1-472a-8a02-7126817327d2"
_C, W = {}, {}


def other(phone):
    if phone not in _C:
        _C[phone] = login_session("ST7301", phone)
    return _C[phone]


def expense():
    r = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": DAY, "to_date": TODAY}, timeout=250)
    return r.json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    if not W:
        sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
        listed = s().get(f"{API}/parties", timeout=60).json()["parties"]
        print("govt parties", [(x.get("name"), x.get("party_type")) for x in listed][:8])
        gov = next((x["id"] for x in listed if x.get("party_type") == "government" and x["name"].startswith("TEST t1i435")), None)
        if not gov:   # all system-type government parties in ST7301 are inactive: make one TEST party
            made = s().post(f"{BASE_URL}/api/parties", json={"name": f"{TAG} Nagar Nigam", "party_type": "government", "opening_balance": 0,
                                                              "opening_balance_type": "cr"}, timeout=60)
            assert made.status_code == 200, made.text[:200]
            gov = made.json()["party"]["id"]
        custom = DB.parties.find_one({"company_id": CID, "party_type": "test_p26_govt"}, {"_id": 0, "id": 1})["id"]
        sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
        W.update(s1=sites["S1 Site"], s2=sites["TEST P13 Photo Site"], gov=gov, custom=custom, sub=sub)
    return W


def gd(w, **extra):
    return {"entry_date": DAY, "site_id": w["s1"], "party_id": w["gov"], "kind": "labour_cess", "detail": "", "demand_no": f"LC/{TAG[-5:]}",
            "amount": 5, "due_date": "2026-12-31", "remarks": TAG, **extra}


# create validation
def test_validation(w):
    cases = {"sub": gd(w, party_id=w["sub"]), "fee": gd(w, party_id=FEE_PARTY), "kiraya": gd(w, party_id=KIRAYA_PARTY), "kind": gd(w, kind="bribe"),
             "other_nodetail": gd(w, kind="other", detail="  "), "due_before": gd(w, due_date="2026-12-04"), "future": gd(w, entry_date="2027-01-05", due_date="2027-01-06"),
             "nosite": gd(w, site_id=""), "baddue": gd(w, due_date="2026-02-30"), "baddate": gd(w, entry_date="2026-13-01")}
    codes = {k: s().post(f"{API}/entries", json=b, timeout=60).status_code for k, b in cases.items()}
    print(codes)
    assert all(v == 400 for v in codes.values()), codes
    for k, b in {"zero": gd(w, amount=0), "neg": gd(w, amount=-1)}.items():
        assert s().post(f"{API}/entries", json=b, timeout=60).status_code == 422, k


# create = bill, warnings for labour cess (same amount), dues only
def test_create(w):
    before = expense()
    r = s().post(f"{API}/entries", json=gd(w), timeout=60)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    W["e"] = e
    assert e["source"] == "govt_demand" and e["bill_no"].startswith("BILL") and e["checked_status"] == "unchecked" and "_id" not in e
    assert (e["grand_total"], e["gst_amount"], e["due_date"], e["govt_kind"], e["govt_kind_label"], e["govt_demand_no"]) == (5.0, 0.0, "2026-12-31", "labour_cess", "Labour cess", f"LC/{TAG[-5:]}")
    assert any("REC00027" in x and x.startswith("Wahi rakam") for x in e["warnings"]), e["warnings"]
    assert not any("REC00026" in x for x in e["warnings"])
    assert abs(expense() - before) < 0.01
    # default due = date; future due allowed; custom govt type; other with detail
    r2 = s().post(f"{API}/entries", json=gd(w, party_id=w["custom"], kind="other", detail="TEST tree cutting", due_date=None, site_id=w["s2"], amount=777), timeout=60)
    assert r2.status_code == 200, r2.text[:200]
    e2 = r2.json()["entry"]
    W["e2"] = e2
    assert e2["due_date"] == DAY and e2["govt_detail"] == "TEST tree cutting" and e2["warnings"] == [] and e2["govt_kind_label"] == "Doosra"
    r3 = s().post(f"{API}/entries", json=gd(w, kind="emd_security", due_date="2027-06-30", amount=1000, demand_no=""), timeout=60)
    assert r3.status_code == 200, r3.text[:200]
    W["e3"] = r3.json()["entry"]
    assert W["e3"]["due_date"] == "2027-06-30" and W["e3"]["govt_demand_no"] is None
    pend = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "bills", "newest": True}, timeout=120).json()
    assert e["id"] in [x["id"] for x in pend["entries"]]
    assert e["bill_no"] in s().get(f"{BASE_URL}/api/ledgers/{w['gov']}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text


# receipt-check
def test_receipt_check(w):
    q = lambda **p: s().get(f"{API}/receipt-check", params={"site_id": w["s1"], "entry_date": DAY, **p}, timeout=60)
    roy = q(kind="royalty", amount=20).json()["warnings"]
    assert any("REC00027" in x and x.startswith("Wahi rakam") for x in roy) and not any("REC00026" in x for x in roy)
    roy2 = q(kind="royalty", amount=21).json()["warnings"]
    assert any("REC00027" in x for x in roy2) and not any(x.startswith("Wahi") for x in roy2)
    lc = q(kind="labour_cess").json()["warnings"]
    assert any("REC00027" in x and "Labour cess" in x for x in lc)
    for k in ("penalty", "fees_license", "stamp_duty", "emd_security", "other", "junk"):
        assert q(kind=k).json()["warnings"] == [], k
    assert q(kind="royalty", entry_date="2028-06-01").json()["warnings"] == []          # older than ~400 days
    assert s().get(f"{API}/receipt-check", params={"site_id": w["s2"], "kind": "royalty"}, timeout=60).json()["warnings"] == []


# listing + filters + totals
def test_listing(w):
    r = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY}, timeout=60).json()
    ids = [x["id"] for x in r["entries"]]
    assert all(W[k]["id"] in ids for k in ("e", "e2", "e3")) and set(r["kinds"]) == {"royalty", "labour_cess", "fees_license", "penalty", "stamp_duty", "emd_security", "other"}
    live = [x for x in r["entries"] if x["checked_status"] != "rejected"]
    assert r["totals"]["entries"] == len(r["entries"]) and abs(r["totals"]["amount"] - sum(x["grand_total"] for x in live)) < 0.01
    assert abs(sum(r["totals"]["by_kind"].values()) - r["totals"]["amount"]) < 0.01
    k = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "kind": "other"}, timeout=60).json()
    assert W["e2"]["id"] in [x["id"] for x in k["entries"]] and all(x["govt_kind"] == "other" for x in k["entries"])
    p = s().get(f"{API}/entries", params={"party_id": w["custom"], "site_ids": w["s2"]}, timeout=60).json()
    assert W["e2"]["id"] in [x["id"] for x in p["entries"]] and W["e"]["id"] not in [x["id"] for x in p["entries"]]
    assert s().get(f"{API}/entries/{W['e']['id']}", timeout=60).json()["entry"]["party_name"]
    assert s().get(f"{API}/entries/{uuid.uuid4()}", timeout=60).status_code == 404


# edit + locks + isolation
def test_edit_and_locks(w):
    e = W["e"]
    url = f"{API}/entries/{e['id']}"
    b = gd(w, kind="royalty", amount=20, due_date="2027-01-15", demand_no="ROY/1")
    assert s().put(url, json={**b, "reason": "ab"}, timeout=60).status_code == 400
    r = s().put(url, json={**b, "reason": f"{TAG} royalty thi"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    g = r.json()["entry"]
    assert (g["govt_kind"], g["grand_total"], g["due_date"], g["govt_demand_no"], g["checked_status"]) == ("royalty", 20.0, "2027-01-15", "ROY/1", "unchecked")
    assert g["edits"][-1]["from"] == 5.0 and g["edits"][-1]["to"] == 20.0 and any(x.startswith("Wahi rakam") for x in g["warnings"])
    assert s().put(url, json={**b, "reason": f"{TAG} dobara"}, timeout=60).status_code == 409
    assert s().get(url, timeout=60).json()["entry"]["grand_total"] == 20.0
    bill = DB.bills.find_one({"id": e["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "due_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount",
                                     "gst_percent", "gst_amount", "grand_total", "remarks")}
    r = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST t1 435"}, timeout=60)
    assert r.status_code == 409 and "Govt Demand" in r.json()["detail"]
    adj = {**keep, "adjustment_of_bill_id": bill["id"], "bill_date": TODAY, "due_date": TODAY, "correction_reason": "TEST t1 435 adj"}
    r = s().post(f"{BASE_URL}/api/bills", json=adj, timeout=60)
    print("adj", r.status_code, r.text[:200])
    assert r.status_code == 409 and DB.bills.count_documents({"company_id": CID, "adjustment_of_bill_id": bill["id"]}) == 0
    assert s().get(f"{BASE_URL}/api/fee-register/entries/{e['id']}", timeout=60).status_code == 404
    assert s().put(f"{BASE_URL}/api/fee-register/entries/{e['id']}", json={"entry_date": DAY, "site_id": w["s1"], "party_id": FEE_PARTY, "work": "x",
                                                                             "amount": 1, "reason": "TEST t1 wrong"}, timeout=60).status_code == 404
    fee = DB.bills.find_one({"company_id": CID, "source": "fee_entry"}, {"_id": 0, "id": 1})
    normal = DB.bills.find_one({"company_id": CID, "source": {"$exists": False}}, {"_id": 0, "id": 1})
    assert s().get(f"{API}/entries/{fee['id']}", timeout=60).status_code == 404
    assert s().put(f"{API}/entries/{normal['id']}", json={**b, "reason": "TEST t1 wrong"}, timeout=60).status_code == 404
    fl = s().get(f"{BASE_URL}/api/fee-register/entries", timeout=60).json()["entries"]
    assert e["id"] not in [x["id"] for x in fl]


# permissions
def test_permissions(w):
    e = W["e"]
    for phone in ("9111107303", "9111107302"):
        p = other(phone)
        codes = {"parties": p.get(f"{API}/parties", timeout=60).status_code, "list": p.get(f"{API}/entries", timeout=60).status_code,
                 "check": p.get(f"{API}/receipt-check", params={"site_id": w["s1"], "kind": "royalty"}, timeout=60).status_code,
                 "create": p.post(f"{API}/entries", json=gd(w), timeout=60).status_code,
                 "edit": p.put(f"{API}/entries/{e['id']}", json={**gd(w), "reason": "TEST t1 perm"}, timeout=60).status_code}
        print(phone, codes)
        assert codes["create"] == 403 and codes["edit"] == 403, codes
    jo = login_session("JO2026", "9000000201")
    assert jo.get(f"{API}/entries/{e['id']}", timeout=60).status_code in (403, 404)


def _decide(person, bill_id, status):
    o = person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60)
    assert o.status_code == 200, o.text[:200]
    time.sleep(31)
    return person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/verify", json={"checked_status": status, "checkbox_confirmed": True, "comment": f"{TAG} reject"}, timeout=60)


# final reject -> out of totals; edit re-sends
def test_reject(w):
    e = W["e2"]
    q = {"date_from": DAY, "date_to": DAY, "site_ids": w["s2"]}
    before = s().get(f"{API}/entries", params=q, timeout=60).json()["totals"]
    assert _decide(other("9111107303"), e["id"], "rejected").status_code == 200
    r2 = _decide(other("9111107304"), e["id"], "rejected")
    print("final", r2.status_code, r2.text[:150])
    assert r2.status_code == 200
    after = s().get(f"{API}/entries", params=q, timeout=60).json()["totals"]
    print(before, after)
    assert abs(before["amount"] - after["amount"] - 777) < 0.01 and after["entries"] == before["entries"]
    assert after["by_kind"].get("other", 0) == before["by_kind"].get("other", 0) - 777 or "other" not in after["by_kind"]
    body = gd(w, party_id=w["custom"], kind="other", detail="TEST tree cutting", due_date=None, site_id=w["s2"], amount=777)
    r = s().put(f"{API}/entries/{e['id']}", json={**body, "reason": f"{TAG} sahi hai"}, timeout=60)
    assert r.status_code == 200 and r.json()["entry"]["checked_status"] == "unchecked", r.text[:200]
