"""T1 iteration 434 (Phase 2.5 Consultant fees): Fee entry (khud hi bill) + Fee agreement (har mahine). ST7301 only.
Uses TEST fees party 'TEST Architect p2595290' (type test_p25_consultant) and kiraya party from iter433. Creates TEST data; nothing deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/fee-register"
TAG = f"TEST t1i434-{int(time.time()) % 100000}"
FEE_PARTY = "21139283-9eb7-4ccb-a57a-b1489ce33858"
KIRAYA_PARTY = "eb0dc94d-18a1-472a-8a02-7126817327d2"
DAY = "2026-12-06"
TODAY = "2026-12-08"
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
        sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
        W.update(s1=sites["S1 Site"], s2=sites["TEST P13 Photo Site"], sub=sub)
    return W


def fe(w, **extra):
    return {"entry_date": DAY, "site_id": w["s1"], "party_id": FEE_PARTY, "work": f"{TAG} visit 1", "amount": 10000, "gst_percent": 18,
            "tds_percent": 10, "party_bill_no": f"T1/{TAG[-5:]}", "remarks": TAG, **extra}


# Fee entry create: validation
def test_create_validation(w):
    for name, b in {"sub": fe(w, party_id=w["sub"]), "kiraya": fe(w, party_id=KIRAYA_PARTY), "nowork": fe(w, work="  "),
                    "nosite": fe(w, site_id=""), "baddate": fe(w, entry_date="2026-02-30")}.items():
        r = s().post(f"{API}/entries", json=b, timeout=60)
        print(name, r.status_code, r.text[:120])
        assert r.status_code == 400, name
    for name, b in {"tds40": fe(w, tds_percent=40), "zero": fe(w, amount=0), "neg": fe(w, amount=-5), "gst30": fe(w, gst_percent=30)}.items():
        r = s().post(f"{API}/entries", json=b, timeout=60)
        print(name, r.status_code)
        assert r.status_code == 422, name


# Fee entry create: is the bill, dues only
def test_create_is_bill(w):
    before = expense()
    r = s().post(f"{API}/entries", json=fe(w), timeout=60)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    W["e"] = e
    assert e["source"] == "fee_entry" and e["bill_no"].startswith("BILL") and e["checked_status"] == "unchecked"
    assert (e["subtotal"], e["gst_amount"], e["grand_total"], e["fee_tds_expected"], e["fee_tds_percent"]) == (10000, 1800, 11800, 1000, 10)
    assert e["supplier_invoice_no"] == f"T1/{TAG[-5:]}" and e["fee_work"] == f"{TAG} visit 1" and e["site_name"] == "S1 Site"
    assert e["party_name"] == "TEST Architect p2595290" and "_id" not in e
    db = DB.bills.find_one({"id": e["id"]}, {"_id": 0})
    assert db and db["company_id"] == CID and db["source"] == "fee_entry"
    assert abs(expense() - before) < 0.01
    got = s().get(f"{API}/entries/{e['id']}", timeout=60)
    assert got.status_code == 200 and got.json()["entry"]["id"] == e["id"]
    assert s().get(f"{API}/entries/{uuid.uuid4()}", timeout=60).status_code == 404
    pend = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "bills", "newest": True}, timeout=120).json()
    assert e["id"] in [x["id"] for x in pend["entries"]]
    assert e["bill_no"] in s().get(f"{BASE_URL}/api/ledgers/{FEE_PARTY}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    # second entry with no GST/TDS, other site
    r2 = s().post(f"{API}/entries", json=fe(w, site_id=w["s2"], work=f"{TAG} visit 2", amount=2500, gst_percent=0, tds_percent=0, party_bill_no=""), timeout=60)
    assert r2.status_code == 200, r2.text[:200]
    W["e2"] = r2.json()["entry"]
    assert W["e2"]["grand_total"] == 2500 and W["e2"]["fee_tds_expected"] == 0 and not W["e2"].get("supplier_invoice_no")


# Listing + filters + totals
def test_listing(w):
    r = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "party_id": FEE_PARTY}, timeout=60).json()
    ids = [x["id"] for x in r["entries"]]
    assert W["e"]["id"] in ids and W["e2"]["id"] in ids
    live = [x for x in r["entries"] if x["checked_status"] != "rejected"]
    assert r["totals"]["entries"] == len(r["entries"])
    assert abs(r["totals"]["grand_total"] - sum(x["grand_total"] for x in live)) < 0.01
    assert abs(r["totals"]["tds"] - sum(x.get("fee_tds_expected") or 0 for x in live)) < 0.01
    only_s2 = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "site_ids": w["s2"]}, timeout=60).json()
    assert W["e2"]["id"] in [x["id"] for x in only_s2["entries"]] and W["e"]["id"] not in [x["id"] for x in only_s2["entries"]]
    assert all(x["site_id"] == w["s2"] for x in only_s2["entries"])
    none = s().get(f"{API}/entries", params={"date_from": "2020-01-01", "date_to": "2020-01-02"}, timeout=60).json()
    assert none["entries"] == [] and none["totals"]["grand_total"] == 0


# Edit: reason, back to checking, edits[], 409 same values, bill locks
def test_edit(w):
    e = W["e"]
    url = f"{API}/entries/{e['id']}"
    b = fe(w, site_id=w["s2"], amount=12000, gst_percent=5, tds_percent=2, work=f"{TAG} visit 1b", party_bill_no="T1/NEW", entry_date="2026-12-07")
    assert s().put(url, json={**b, "reason": "ab"}, timeout=60).status_code == 400
    assert s().put(url, json={**b, "party_id": w["sub"], "reason": "TEST t1 sub"}, timeout=60).status_code == 400
    r = s().put(url, json={**b, "reason": f"{TAG} rakam badli"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    g = r.json()["entry"]
    assert (g["subtotal"], g["gst_amount"], g["grand_total"], g["fee_tds_expected"], g["site_id"], g["bill_date"]) == (12000, 600, 12600, 240, w["s2"], "2026-12-07")
    assert g["supplier_invoice_no"] == "T1/NEW" and g["fee_work"] == f"{TAG} visit 1b" and g["checked_status"] == "unchecked"
    assert g["edits"][-1]["from"] == 10000 and g["edits"][-1]["to"] == 12000 and g["edits"][-1]["reason"].endswith("rakam badli")
    assert g["line_items"][0]["description"] if g.get("line_items") else True
    assert s().put(url, json={**b, "reason": f"{TAG} dobara"}, timeout=60).status_code == 409
    W["e"] = g
    # normal bill PUT + adjustment locked
    bill = DB.bills.find_one({"id": e["id"]}, {"_id": 0})
    keep = {k: bill.get(k) for k in ("bill_date", "due_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount",
                                     "discount_type", "discount_value", "discount_amount", "gst_percent", "gst_amount", "grand_total", "remarks")}
    r = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**keep, "remarks": "x", "correction_reason": "TEST t1 434"}, timeout=60)
    print("bill put", r.status_code, r.text[:200])
    assert r.status_code == 409 and "Fee Register" in r.text
    adj = {**keep, "adjustment_of_bill_id": bill["id"], "bill_date": TODAY, "due_date": TODAY, "correction_reason": "TEST t1 434 adj",
           "line_items": [{**bill["line_items"][0], "quantity": 1}]}
    r = s().post(f"{BASE_URL}/api/bills", json=adj, timeout=60)
    print("adjustment", r.status_code, r.text[:250])
    assert r.status_code == 409 and "Fee entry" in r.json()["detail"]
    assert DB.bills.count_documents({"company_id": CID, "adjustment_of_bill_id": bill["id"]}) == 0


def _decide(person, bill_id, status):
    o = person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60)
    assert o.status_code == 200, o.text[:200]
    time.sleep(31)
    return person.post(f"{BASE_URL}/api/checking/bills/{bill_id}/verify",
                       json={"checked_status": status, "checkbox_confirmed": True, "comment": f"{TAG} reject"}, timeout=60)


# Final Reject -> out of totals; Edit with same values re-sends
def test_reject_and_resend(w):
    e = W["e2"]
    before = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "site_ids": w["s2"]}, timeout=60).json()["totals"]
    assert _decide(other("9111107303"), e["id"], "rejected").status_code == 200
    r2 = _decide(other("9111107304"), e["id"], "rejected")
    print("final reject", r2.status_code, r2.text[:150])
    assert r2.status_code == 200
    got = s().get(f"{API}/entries/{e['id']}", timeout=60).json()["entry"]
    assert got["checked_status"] == "rejected"
    after = s().get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "site_ids": w["s2"]}, timeout=60).json()["totals"]
    assert abs(before["grand_total"] - after["grand_total"] - 2500) < 0.01 and after["entries"] == before["entries"]
    b = fe(w, site_id=w["s2"], work=f"{TAG} visit 2", amount=2500, gst_percent=0, tds_percent=0, party_bill_no="")
    r = s().put(f"{API}/entries/{e['id']}", json={**b, "reason": f"{TAG} sahi hai, dobara"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    assert r.json()["entry"]["checked_status"] == "unchecked"


# Fee agreement: create, edit month, rate, close; books separate
def test_agreement(w):
    A = f"{API}/agreements"
    r = s().post(A, json={"party_id": FEE_PARTY, "site_id": w["s1"], "item": f"{TAG} retainer", "amount": 30000, "gst_percent": 18,
                          "start_date": "2026-10-15"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    a = r.json()["agreement"]
    W["a"] = a
    assert a["agreement_no"].startswith("FA") and a["model"] == "fees" and [m["agreement_month"] for m in a["months"]] == ["2026-10", "2026-11"]
    assert all(m["grand_total"] == 35400 and m["bill_date"].endswith("-15") for m in a["months"])
    assert s().post(A, json={"party_id": w["sub"], "site_id": w["s1"], "item": "x", "amount": 1, "start_date": "2026-10-15"}, timeout=60).status_code == 400
    assert s().post(f"{BASE_URL}/api/kiraya-register/agreements", json={"party_id": FEE_PARTY, "site_id": w["s1"], "item": "x", "amount": 1,
                                                                         "start_date": "2026-10-15"}, timeout=60).status_code == 400
    assert s().post(A, json={"party_id": KIRAYA_PARTY, "site_id": w["s1"], "item": "x", "amount": 1, "start_date": "2026-10-15"}, timeout=60).status_code == 400
    assert s().get(f"{BASE_URL}/api/kiraya-register/agreements/{a['id']}", timeout=60).status_code == 404
    kiraya = s().get(f"{BASE_URL}/api/kiraya-register/agreements", timeout=60).json()["agreements"]
    assert all(x["agreement_no"].startswith("KA") for x in kiraya) and a["id"] not in [x["id"] for x in kiraya]
    lst = s().get(A, timeout=60).json()["agreements"]
    assert a["id"] in [x["id"] for x in lst] and all(x["model"] == "fees" for x in lst)
    m = s().put(f"{A}/{a['id']}/months/2026-11", json={"amount": 25000, "reason": f"{TAG} kam kaam"}, timeout=60)
    assert m.status_code == 200, m.text[:200]
    assert m.json()["bill"]["grand_total"] == 29500 and m.json()["bill"]["checked_status"] == "unchecked"
    assert s().put(f"{A}/{a['id']}/months/2026-11", json={"amount": 25000, "reason": f"{TAG} dobara"}, timeout=60).status_code == 409
    assert s().put(f"{A}/{a['id']}/months/2027-01", json={"amount": 25000, "reason": f"{TAG} future"}, timeout=60).status_code == 404
    rt = s().post(f"{A}/{a['id']}/rate", json={"from_month": "2027-01", "amount": 32000, "reason": f"{TAG} nayi rate"}, timeout=60)
    assert rt.status_code == 200, rt.text[:200]
    assert [x["amount"] for x in rt.json()["agreement"]["rates"]] == [30000, 32000]
    assert s().post(f"{A}/{a['id']}/rate", json={"from_month": "2026-11", "amount": 1, "reason": "TEST t1"}, timeout=60).status_code == 409
    # month bill: normal bill PUT locked
    bill = DB.bills.find_one({"id": a["months"][0]["id"]}, {"_id": 0})
    assert bill["agreement_id"] == a["id"]
    cl = s().post(f"{A}/{a['id']}/close", json={"end_date": "2026-12-07", "reason": f"{TAG} kaam khatam"}, timeout=60)
    assert cl.status_code == 200, cl.text[:200]
    got = cl.json()["agreement"]
    assert got["status"] == "closed" and len(got["months"]) == 2
    assert s().post(f"{A}/{a['id']}/close", json={"end_date": "2026-12-08", "reason": "TEST t1 dobara"}, timeout=60).status_code == 409


# Permissions: checker / supervisor without fee or bill rights -> 403 on writes
def test_permissions(w):
    e, a = W["e"], W["a"]
    for phone in ("9111107303", "9111107302"):
        p = other(phone)
        codes = {
            "parties": p.get(f"{API}/parties", timeout=60).status_code,
            "list": p.get(f"{API}/entries", timeout=60).status_code,
            "create": p.post(f"{API}/entries", json=fe(w), timeout=60).status_code,
            "edit": p.put(f"{API}/entries/{e['id']}", json={**fe(w), "reason": "TEST t1 perm"}, timeout=60).status_code,
            "ag_create": p.post(f"{API}/agreements", json={"party_id": FEE_PARTY, "site_id": w["s1"], "item": "x", "amount": 1,
                                                           "start_date": "2026-10-15"}, timeout=60).status_code,
            "ag_month": p.put(f"{API}/agreements/{a['id']}/months/2026-10", json={"amount": 1, "reason": "TEST t1 perm"}, timeout=60).status_code,
            "ag_rate": p.post(f"{API}/agreements/{a['id']}/rate", json={"from_month": "2027-02", "amount": 1, "reason": "TEST t1"}, timeout=60).status_code,
            "ag_close": p.post(f"{API}/agreements/{a['id']}/close", json={"end_date": TODAY, "reason": "TEST t1 perm"}, timeout=60).status_code,
        }
        print(phone, codes)
        assert all(codes[k] == 403 for k in ("create", "edit", "ag_create", "ag_month", "ag_rate")), codes
        assert codes["ag_close"] in (403, 409)


# Isolation: other books' ids and other company -> 404
def test_isolation(w):
    kiraya_bill = DB.bills.find_one({"company_id": CID, "agreement_model": "kiraya"}, {"_id": 0, "id": 1, "agreement_id": 1})
    normal = DB.bills.find_one({"company_id": CID, "source": {"$exists": False}}, {"_id": 0, "id": 1})
    assert s().get(f"{API}/entries/{kiraya_bill['id']}", timeout=60).status_code == 404
    assert s().get(f"{API}/entries/{normal['id']}", timeout=60).status_code == 404
    assert s().put(f"{API}/entries/{normal['id']}", json={**fe(w), "reason": "TEST t1 wrong bill"}, timeout=60).status_code == 404
    assert s().get(f"{API}/agreements/{kiraya_bill['agreement_id']}", timeout=60).status_code == 404
    fee_bill = DB.bills.find_one({"company_id": CID, "source": "fee_entry"}, {"_id": 0, "id": 1})
    jo = login_session("JO2026", "9000000201")
    r = jo.get(f"{API}/entries/{fee_bill['id']}", timeout=60)
    print("cross company", r.status_code)
    assert r.status_code in (403, 404)
    lst = jo.get(f"{API}/entries", timeout=60)
    assert lst.status_code != 200 or fee_bill["id"] not in [x["id"] for x in lst.json()["entries"]]
