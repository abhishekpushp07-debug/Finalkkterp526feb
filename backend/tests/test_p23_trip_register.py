"""Phase 2.3 (owner 2026-12-07, Kharcha ka Ek Niyam M3): Trip register -> Trip se bill. ST7301 only, small TEST entries; the TEST
transporter type stays in the test company (a type in use cannot be switched off; nothing deleted)."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/trip-register"
DAY = "2026-12-06"
TAG = f"p23{int(time.time()) % 100000}"
CARD = {"from_date": DAY, "to_date": DAY}


def expense():
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params=CARD, timeout=250).json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    made = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p23_transporter", "label": "TEST p23 Transporter", "hisaab_model": "trip"}, timeout=60)
    assert made.status_code == 200 or "already exists" in made.text, made.text[:200]
    unit = next(u for u in s().get(f"{BASE_URL}/api/masters/units", timeout=60).json()["units"] if u.get("status", "active") == "active")
    cat = s().post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Bhaada {TAG}", "kind": "service", "unit_ids": [unit["id"]]}, timeout=60).json()["category"]
    item = s().post(f"{BASE_URL}/api/items", json={"name": f"Dumper trip {TAG}", "category_id": cat["id"]}, timeout=60).json()["item"]
    party = s().post(f"{BASE_URL}/api/parties", json={"name": f"TEST Transporter {TAG}", "party_type": "test_p23_transporter", "item_category_ids": [cat["id"]],
                                                      "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60).json()["party"]
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    sub = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor"}, {"_id": 0, "id": 1})["id"]
    return {"unit": unit["symbol"], "item": item, "party": party, "s1": sites["S1 Site"], "s2": sites["TEST P13 Photo Site"], "sub": sub}


def trip(w, site=None, **extra):
    body = {"entry_date": DAY, "site_id": site or w["s1"], "party_id": w["party"]["id"], "vehicle_no": "rj14 ga 1234", "from_place": "Khadaan",
            "to_place": "S1", "material": "Gitti", "lines": [{"item_id": w["item"]["id"], "unit": w["unit"], "quantity": 3, "rate": 1200}],
            "cuts": [{"label": "Diesel humne diya", "amount": 500}], "remarks": "TEST p23", **extra}
    return s().post(f"{API}/entries", json=body, timeout=60)


def test_transporter_list_rate_and_amount_rules(w):
    assert s().put(f"{API}/rates", json={"party_id": w["party"]["id"], "item_id": w["item"]["id"], "rate": 1200, "unit": w["unit"]}, timeout=60).status_code == 200
    listed = s().get(f"{API}/transporters", timeout=60).json()["transporters"]
    mine = next(t for t in listed if t["id"] == w["party"]["id"])
    assert [(x["name"], x["rate"]) for x in mine["services"]] == [(f"Dumper trip {TAG}", 1200.0)]
    assert w["sub"] not in [t["id"] for t in listed]                                    # only Trip-model types
    r = trip(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    w["t1"] = e
    assert e["entry_no"].startswith("TR") and e["vehicle_no"] == "RJ14 GA 1234"
    assert (e["gross_amount"], e["cut_amount"], e["total_amount"], e["checked_status"], e["bill_id"]) == (3600.0, 500.0, 3100.0, "unchecked", None)
    assert trip(w, entry_date="2099-01-01").status_code == 400
    assert trip(w, vehicle_no=" ").status_code == 400
    assert trip(w, cuts=[{"label": "Nuksaan", "amount": 5000}]).status_code == 400
    assert trip(w, cuts=[{"label": "", "amount": 50}]).status_code == 400
    assert trip(w, party_id=w["sub"]).status_code == 400


def test_double_fare_warning(w):
    ch = DB.challans.find_one({"company_id": CID, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}},
                              {"_id": 0, "challan_no": 1, "company_challan_no": 1})
    warned = s().get(f"{API}/challan-check", params={"challan_no": ch["company_challan_no"]}, timeout=60).json()["warnings"]
    assert warned and "Dohra bhaada" in warned[0]
    assert s().get(f"{API}/challan-check", params={"challan_no": f"NONE-{TAG}"}, timeout=60).json()["warnings"] == []
    r = trip(w, supplier_challan_no=ch["challan_no"])
    assert r.status_code == 200 and r.json()["entry"]["warnings"]
    w["t2"] = r.json()["entry"]


def test_checking_edit_reason_and_cancel(w):
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "trip_register"}, timeout=60).json()
    assert w["t1"]["id"] in [x["id"] for x in pending["entries"]]
    body = {"entry_date": DAY, "site_id": w["s1"], "party_id": w["party"]["id"], "vehicle_no": "RJ14 GA 1234", "lines": [{"item_id": w["item"]["id"], "unit": w["unit"], "quantity": 2, "rate": 1200}], "cuts": []}
    assert s().put(f"{API}/entries/{w['t2']['id']}", json=body, timeout=60).status_code == 400           # an edit needs its reason
    r = s().put(f"{API}/entries/{w['t2']['id']}", json={**body, "reason": "TEST p23 matra galat"}, timeout=60)
    assert r.status_code == 200 and r.json()["entry"]["total_amount"] == 2400.0 and r.json()["entry"]["edits"][-1]["reason"] == "TEST p23 matra galat"
    gone = trip(w).json()["entry"]
    assert s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": "x"}, timeout=60).status_code == 400
    assert s().post(f"{API}/entries/{gone['id']}/cancel", json={"reason": "TEST p23 dobara bhari"}, timeout=60).json()["entry"]["status"] == "cancelled"
    left = s().get(f"{API}/entries", params={"party_id": w["party"]["id"], "billed": False, "status": "active"}, timeout=60).json()["entries"]
    assert gone["id"] not in [x["id"] for x in left]


def test_trip_se_bill_one_per_site_dues_not_kharcha(w):
    t3 = trip(w, site=w["s2"]).json()["entry"]
    before = expense()
    r = s().post(f"{API}/bill", json={"party_id": w["party"]["id"], "entry_ids": [w["t1"]["id"], w["t2"]["id"], t3["id"]], "bill_date": DAY,
                                       "transporter_bill_no": f"TB-{TAG}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    bills = {b["site_id"]: b for b in r.json()["bills"]}
    assert set(bills) == {w["s1"], w["s2"]} and {b["supplier_invoice_no"] for b in bills.values()} == {f"TB-{TAG}"}
    assert bills[w["s1"]]["grand_total"] == 5500.0 and bills[w["s1"]]["discount_amount"] == 500.0 and bills[w["s2"]]["grand_total"] == 3100.0
    assert abs(expense() - before) < 0.01                                                # a bill is dues, not kharcha (kharcha = payment)
    locked = DB.trip_register.find_one({"id": w["t1"]["id"]}, {"_id": 0, "bill_id": 1, "bill_no": 1})
    assert locked["bill_id"] == bills[w["s1"]]["id"] and locked["bill_no"] == bills[w["s1"]]["bill_no"]
    assert s().post(f"{API}/entries/{w['t1']['id']}/cancel", json={"reason": "TEST p23 late"}, timeout=60).status_code == 409
    again = s().post(f"{API}/bill", json={"party_id": w["party"]["id"], "entry_ids": [t3["id"]], "bill_date": DAY}, timeout=60)
    assert again.status_code == 409
    ledger = s().get(f"{BASE_URL}/api/ledgers/{w['party']['id']}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert bills[w["s1"]]["bill_no"] in ledger and bills[w["s2"]]["bill_no"] in ledger


def test_iter431_guards(w):
    open_trip = trip(w).json()["entry"]
    bad = s().post(f"{API}/bill", json={"party_id": w["party"]["id"], "entry_ids": [open_trip["id"]], "bill_date": DAY, "due_date": "2026-13-45"}, timeout=60)
    assert bad.status_code == 400
    assert DB.trip_register.find_one({"id": open_trip["id"]}, {"_id": 0, "bill_id": 1})["bill_id"] is None     # nothing claimed
    tid = DB.party_types.find_one({"company_id": CID, "code": "test_p23_transporter"}, {"_id": 0, "id": 1})["id"]
    assert s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": "kaam"}, timeout=60).status_code == 409   # open trips are never stranded
    assert s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": "trip"}, timeout=60).status_code == 200
    ch = DB.challans.find_one({"company_id": CID, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}},
                              {"_id": 0, "company_challan_no": 1})
    assert s().get(f"{API}/challan-check", params={"challan_no": f" {ch['company_challan_no'].lower()} "}, timeout=60).json()["warnings"]
    made = s().post(f"{API}/bill", json={"party_id": w["party"]["id"], "entry_ids": [open_trip["id"]], "bill_date": DAY, "due_date": "2027-01-31"}, timeout=60)
    assert made.status_code == 200 and made.json()["bills"][0]["due_date"] == "2027-01-31"
    bill = DB.bills.find_one({"id": made.json()["bills"][0]["id"]}, {"_id": 0})
    body = {k: bill.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "grand_total",
                                     "gst_percent", "gst_amount", "transport_charge", "labour_charge", "remarks")}
    moved = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**body, "discount_type": "flat", "discount_value": bill["discount_amount"] + 500,
                                                                  "discount_amount": bill["discount_amount"] + 500, "other_charge": 500,
                                                                  "correction_reason": "TEST p23 katauti badlo"}, timeout=60)
    assert moved.status_code == 409 and "Trip Register" in moved.json()["detail"], moved.text[:300]
