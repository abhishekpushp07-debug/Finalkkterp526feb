"""Phase 2.4a (owner 2026-12-07, Kharcha ka Ek Niyam M4a): Kiraya register (istemal) -> Register se bill. ST7301 only, small TEST entries;
the TEST kiraya type stays in the test company (a type in use cannot be switched off; nothing deleted)."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, CID, DB, s

API = f"{BASE_URL}/api/kiraya-register"
DAY = "2026-12-06"
TAG = f"p24{int(time.time()) % 100000}"


def expense():
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": DAY, "to_date": DAY},
                   timeout=250).json()["company_totals"]["total_expense"]


@pytest.fixture(scope="module")
def w():
    made = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p24_kiraya", "label": "TEST p24 Kiraya", "hisaab_model": "kiraya"}, timeout=60)
    assert made.status_code == 200 or "already exists" in made.text, made.text[:200]
    unit = next(u for u in s().get(f"{BASE_URL}/api/masters/units", timeout=60).json()["units"] if u.get("status", "active") == "active")
    cat = s().post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Machine {TAG}", "kind": "service", "unit_ids": [unit["id"]]}, timeout=60).json()["category"]
    item = s().post(f"{BASE_URL}/api/items", json={"name": f"JCB {TAG}", "category_id": cat["id"]}, timeout=60).json()["item"]
    party = s().post(f"{BASE_URL}/api/parties", json={"name": f"TEST Kiraya {TAG}", "party_type": "test_p24_kiraya", "item_category_ids": [cat["id"]],
                                                      "opening_balance": 0, "opening_balance_type": "cr"}, timeout=60).json()["party"]
    sites = {x["name"]: x["id"] for x in DB.sites.find({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1, "name": 1})}
    transporter = DB.parties.find_one({"company_id": CID, "party_type": "test_p23_transporter"}, {"_id": 0, "id": 1})
    return {"unit": unit["symbol"], "item": item, "party": party, "s1": sites["S1 Site"], "s2": sites["TEST P13 Photo Site"],
            "other": (transporter or {}).get("id")}


def entry(w, site=None, **extra):
    body = {"entry_date": DAY, "site_id": site or w["s1"], "party_id": w["party"]["id"], "thing_no": "jcb 3dx 07", "meter_start": 1200.5,
            "meter_end": 1208.5, "lines": [{"item_id": w["item"]["id"], "unit": w["unit"], "quantity": 8, "rate": 900}],
            "cuts": [{"label": "Diesel humne diya", "amount": 1200}], "remarks": "TEST p24", **extra}
    return s().post(f"{API}/entries", json=body, timeout=60)


def test_kiraya_entry_rules(w):
    assert s().put(f"{API}/rates", json={"party_id": w["party"]["id"], "item_id": w["item"]["id"], "rate": 900, "unit": w["unit"]}, timeout=60).status_code == 200
    listed = s().get(f"{API}/parties", timeout=60).json()["parties"]
    mine = next(p for p in listed if p["id"] == w["party"]["id"])
    assert [(x["name"], x["rate"]) for x in mine["services"]] == [(f"JCB {TAG}", 900.0)]
    if w["other"]:
        assert w["other"] not in [p["id"] for p in listed]                          # a Trip party is not a Kiraya party
        assert entry(w, party_id=w["other"]).status_code == 400
    r = entry(w)
    assert r.status_code == 200, r.text[:300]
    e = r.json()["entry"]
    w["k1"] = e
    assert e["entry_no"].startswith("KR") and e["thing_no"] == "JCB 3DX 07" and e["meter_used"] == 8.0
    assert (e["gross_amount"], e["cut_amount"], e["total_amount"], e["checked_status"]) == (7200.0, 1200.0, 6000.0, "unchecked")
    assert entry(w, meter_end=None).status_code == 400                               # both meter readings, or none
    assert entry(w, meter_end=1100).status_code == 400                               # band below shuru
    ok = entry(w, meter_start=None, meter_end=None)
    assert ok.status_code == 200 and ok.json()["entry"]["meter_used"] is None
    w["k2"] = ok.json()["entry"]
    assert entry(w, cuts=[{"label": "Nuksaan", "amount": 9000}]).status_code == 400
    pending = s().get(f"{BASE_URL}/api/checking/pending", params={"module": "kiraya_register"}, timeout=60).json()
    assert e["id"] in [x["id"] for x in pending["entries"]]


def test_kiraya_bill_per_site_dues_not_kharcha(w):
    k3 = entry(w, site=w["s2"]).json()["entry"]
    before = expense()
    r = s().post(f"{API}/bill", json={"party_id": w["party"]["id"], "entry_ids": [w["k1"]["id"], w["k2"]["id"], k3["id"]], "bill_date": DAY,
                                       "party_bill_no": f"KB-{TAG}", "gst_percent": 18}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    bills = {b["site_id"]: b for b in r.json()["bills"]}
    assert set(bills) == {w["s1"], w["s2"]} and bills[w["s1"]]["source"] == "kiraya_register"
    assert bills[w["s1"]]["discount_amount"] == 2400.0 and bills[w["s1"]]["grand_total"] == 14160.0       # (14400 - 2400) + 18%
    assert bills[w["s2"]]["kiraya_refs"][0]["meter"] == "1200.5 → 1208.5"
    assert abs(expense() - before) < 0.01
    assert s().post(f"{API}/entries/{k3['id']}/cancel", json={"reason": "TEST p24 late"}, timeout=60).status_code == 409
    bill = DB.bills.find_one({"id": bills[w["s2"]]["id"]}, {"_id": 0})
    body = {k: bill.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount", "grand_total",
                                     "discount_type", "discount_value", "discount_amount", "gst_percent", "gst_amount", "remarks")}
    moved = s().put(f"{BASE_URL}/api/bills/{bill['id']}", json={**body, "site_id": w["s1"], "correction_reason": "TEST p24 site badlo"}, timeout=60)
    assert moved.status_code == 409 and "Kiraya Register" in moved.json()["detail"], moved.text[:200]


def test_open_kiraya_keeps_its_type(w):
    entry(w)
    tid = DB.party_types.find_one({"company_id": CID, "code": "test_p24_kiraya"}, {"_id": 0, "id": 1})["id"]
    assert s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": "fees"}, timeout=60).status_code == 409
    assert s().put(f"{BASE_URL}/api/party-types/{tid}", json={"hisaab_model": "kiraya"}, timeout=60).status_code == 200
