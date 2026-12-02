"""Iter354 extra checks for Subcontract S5 bill + S6 retention + rate re-apply (testing agent). Uses the kept fixture work
'TEST S5 Fixture Work' on TEST P13 Photo Site (Ramesh hz24270). Bills are never deleted: this file adds at most 1 small TEST bill per run
and cancels every TEST entry it leaves unbilled."""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
API = f"{BASE_URL}/api"
SW, SC, LR, SB = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register", f"{API}/labour-register/subcontract-bills"
WORK = "TEST S5 Fixture Work"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def _login(phone):
    r = requests.post(f"{API}/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def fx():
    s = _login("9111107301")
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    work = next(w for w in s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == WORK)
    theka = next(t for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"] and t["party_id"] == party["id"])
    data = {"s": s, "site": site, "party": party, "work": work, "theka": theka, "w": party["services"][0], "a": party["services"][1], "made": []}
    yield data
    for eid in data["made"]:   # cancel only TEST entries this file made and left un-billed
        doc = DB.labour_register.find_one({"id": eid}, {"_id": 0, "bill_id": 1, "status": 1})
        if doc and not doc.get("bill_id") and doc.get("status") == "active":
            s.post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST iter354 cleanup"}, timeout=60)


def _entry(fx, qty=2):
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST iter354", "work_id": fx["work"]["id"],
            "attendance": [{"item_id": fx["a"]["item_id"], "day_type": "half", "count": 1, "rate": 1}],
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": qty, "rate": 1}]}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    assert r.status_code == 200, r.text
    fx["made"].append(r.json()["entry"]["id"])
    return r.json()["entry"]


def _bill(fx, ids, **extra):
    return {"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY, "entry_ids": ids, "remarks": "TEST iter354 bill", **extra}


def _billable(fx, **params):
    r = fx["s"].get(f"{SB}/billable", params={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], **params}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def _room(fx):
    return next(t for t in _billable(fx)["thekas"] if t["id"] == fx["theka"]["id"])["fixed"]


# Billable list: theka with open entries and Fixed room
def test_billable_shape(fx):
    e = _entry(fx)
    data = _billable(fx)
    assert data["site"]["id"] == fx["site"]["id"] and data["party"]["name"] == "Ramesh hz24270"
    t = next(t for t in data["thekas"] if t["id"] == fx["theka"]["id"])
    assert any(x["id"] == e["id"] and x["total_amount"] == 290 for x in t["entries"])
    assert all(not x.get("bill_id") for x in t["entries"])
    m = t["fixed"]["milestones"][0]
    assert m["name"] == "TEST Khudai" and m["amount"] == 5000000 and round(m["amount"] - m["billed"], 2) == m["left"]
    k = t["fixed"]["kist"]
    assert k["total"] == 5000000 and round(k["total"] - k["billed"], 2) == k["left"]
    fx["e1"] = e


# Preview validation and retention on full bill basis
def test_preview_rules(fx):
    s, e = fx["s"], fx["e1"]
    tid = fx["theka"]["id"]
    pen = {"katauti": [{"kind": "penalty", "name": "", "amount": 10, "note": "", "when": "after_gst"}]}
    r = s.post(f"{SB}/preview", json=_bill(fx, [e["id"]], **pen), timeout=60)
    assert r.status_code == 400 and "Penalty" in r.json()["detail"]
    r = s.post(f"{SB}/preview", json=_bill(fx, [e["id"]], retention={"percent": 0, "amount": 1000, "on": "before_gst"}), timeout=60)
    assert r.status_code == 400 and "Retention" in r.json()["detail"]
    assert s.post(f"{SB}/preview", json=_bill(fx, []), timeout=60).status_code == 400
    assert s.post(f"{SB}/preview", json=_bill(fx, [e["id"]], katauti=[{"kind": "xyz", "amount": 1}]), timeout=60).status_code == 400
    # kist part + 18% GST, retention 10% of full bill + Rs 5, after-GST katauti
    body = _bill(fx, [e["id"]], gst_percent=18, parts=[{"theka_id": tid, "amount": 110}],
                 katauti=[{"kind": "other", "name": "Water", "amount": 10, "when": "after_gst"}],
                 retention={"percent": 10, "amount": 5, "on": "after_gst"})
    t = s.post(f"{SB}/preview", json=body, timeout=60).json()
    # 290 + 110 = 400; gst 72; grand 462; retention 46.20 + 5 = 51.20; payable 410.80
    assert (t["subtotal"], t["taxable"], t["gst"], t["grand_total"], t["retention"], t["payable"]) == (400, 400, 72, 462, 51.2, 410.8), t
    # kist above left -> 409
    left = _room(fx)["kist"]["left"]
    assert s.post(f"{SB}/preview", json=_bill(fx, [], parts=[{"theka_id": tid, "amount": round(left + 1, 2)}]), timeout=60).status_code == 409


# Checker cannot reprice; checker edit / create of a subcontract bill is refused
def test_checker_blocked(fx):
    c = _login("9111107303")
    tid = fx["theka"]["id"]
    assert c.post(f"{SC}/{tid}/reprice", json={"entry_ids": [], "reason": "TEST nope"}, timeout=60).status_code == 403
    assert c.post(SB, json=_bill(fx, [fx["e1"]["id"]]), timeout=60).status_code == 403
    assert not DB.labour_register.find_one({"id": fx["e1"]["id"]}).get("bill_id")


# Create with milestone partial + kist, add entry on edit, short reason, site change, fixed guard, adjustment guard
def test_create_edit_and_guards(fx):
    s, tid = fx["s"], fx["theka"]["id"]
    before = _room(fx)
    mid = before["milestones"][0]["id"]
    body = _bill(fx, [fx["e1"]["id"]], parts=[{"theka_id": tid, "milestone_id": mid, "amount": 1.25}, {"theka_id": tid, "amount": 2.5}],
                 retention={"percent": 0, "amount": 3, "on": "before_gst"}, contractor_bill_no="TEST-CB-354")
    r = s.post(SB, json=body, timeout=60)
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    assert bill["grand_total"] == 293.75 and bill["retention_amount"] == 3 and bill["checked_status"] == "unchecked" and bill["supplier_invoice_no"] == "TEST-CB-354"
    after = _room(fx)
    assert after["milestones"][0]["left"] == round(before["milestones"][0]["left"] - 1.25, 2)
    assert after["kist"]["left"] == round(before["kist"]["left"] - 2.5, 2)
    # second partial on same milestone also works (preview)
    assert s.post(f"{SB}/preview", json=_bill(fx, [], parts=[{"theka_id": tid, "milestone_id": mid, "amount": 1}]), timeout=60).status_code == 200
    # edit: short reason
    e2 = _entry(fx, qty=1)
    edit = {**body, "entry_ids": [fx["e1"]["id"], e2["id"]], "reason": "ab"}
    assert s.put(f"{SB}/{bill['id']}", json=edit, timeout=60).status_code == 400
    # edit: site change refused
    other = next((x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["id"] != fx["site"]["id"]), None)
    if other:
        assert s.put(f"{SB}/{bill['id']}", json={**edit, "site_id": other["id"], "reason": "TEST site"}, timeout=60).status_code == 409
    # edit: add entry
    r = s.put(f"{SB}/{bill['id']}", json={**edit, "reason": "TEST entry jodi"}, timeout=60)
    assert r.status_code == 200, r.text
    nb = r.json()["bill"]
    assert nb["revision"] == (bill.get("revision") or 1) + 1 and sorted(nb["register_entry_ids"]) == sorted([fx["e1"]["id"], e2["id"]])
    assert nb["grand_total"] == round(293.75 + 270, 2)
    assert DB.labour_register.find_one({"id": e2["id"]})["bill_no"] == bill["bill_no"]
    # billed entry cannot be cancelled
    assert s.post(f"{LR}/entries/{e2['id']}/cancel", json={"reason": "TEST cancel billed"}, timeout=60).status_code in (400, 409)
    # theka: lowering Fixed below billed refused (keep milestone, amount tiny)
    th = DB.subcontracts.find_one({"id": tid}, {"_id": 0})
    low = {"amount": 1, "milestones": [{"id": m["id"], "name": m["name"], "percent": m["percent"]} for m in th["fixed"]["milestones"]]}
    assert s.put(f"{SC}/{tid}", json={"fixed": low, "reason": "TEST lower fixed"}, timeout=60).status_code == 409
    assert s.put(f"{SC}/{tid}", json={"fixed": {"amount": th["fixed"]["amount"], "milestones": []}, "reason": "TEST drop ms"}, timeout=60).status_code == 409
    assert DB.subcontracts.find_one({"id": tid})["fixed"]["amount"] == th["fixed"]["amount"]
    # linked adjustment refused
    full = DB.bills.find_one({"id": bill["id"]}, {"_id": 0})
    adj = {k: full.get(k) for k in ("bill_type", "site_id", "party_id", "party_type", "subtotal", "discount_type", "discount_value", "discount_amount",
                                     "gst_percent", "gst_amount", "tax_amount", "total_amount", "grand_total", "due_date")}
    adj.update(bill_date=TODAY, line_items=full["line_items"][:1], adjustment_of_bill_id=bill["id"], correction_reason="TEST adj", remarks="TEST adj")
    r = s.post(f"{API}/bills", json=adj, timeout=60)
    assert r.status_code in (400, 409, 422), r.text
    assert not DB.bills.find_one({"adjustment_of_bill_id": bill["id"]})
    # no delete route
    assert s.delete(f"{API}/bills/{bill['id']}", timeout=60).status_code in (404, 405)
    assert DB.bills.find_one({"id": bill["id"]})
    fx["bill"] = nb


# Reprice GET shape and empty-tick apply
def test_reprice_view(fx):
    s, tid = fx["s"], fx["theka"]["id"]
    v = s.get(f"{SC}/{tid}/reprice", timeout=60)
    assert v.status_code == 200
    data = v.json()
    assert {"rows", "count", "old_total", "new_total"} <= set(data)
    billed = set(fx["bill"]["register_entry_ids"])
    assert all(r["id"] not in billed for r in data["rows"])
    r = s.post(f"{SC}/{tid}/reprice", json={"entry_ids": [], "reason": "TEST nothing"}, timeout=60)
    assert r.status_code == 200 and r.json()["updated"] == 0
