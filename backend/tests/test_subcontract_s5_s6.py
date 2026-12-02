"""Subcontract S5 bill + S6 retention + rate re-apply (2026-12-03). Kept fixture work 'TEST S5 Fixture Work' on TEST P13 Photo Site
(Ramesh hz24270's theka, Fixed Rs 1 crore: milestone 'TEST Khudai' 50% + kist). Bills are never deleted, so every run adds small TEST bills."""
import os
from datetime import datetime, timedelta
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
    work_svc, att_svc = party["services"][0], party["services"][1]
    unit = next(u for u in s.get(f"{API}/masters/units", timeout=60).json()["units"] if u["symbol"] == work_svc["units"][0])
    work = next((w for w in s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == WORK), None)
    if not work:
        work = s.post(SW, json={"site_id": site["id"], "name": WORK, "planned_qty": 100000, "unit_id": unit["id"]}, timeout=60).json()["work"]
    theka = next((t for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"] and t["party_id"] == party["id"]), None)
    if not theka:
        theka = s.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": party["id"], "start_date": "2026-11-01",
                                 "fixed": {"amount": 10000000, "milestones": [{"name": "TEST Khudai", "percent": 50}]},
                                 "lines": [{"kind": "work", "item_id": work_svc["item_id"], "unit": work_svc["units"][0], "rate": 20},
                                           {"kind": "attendance", "item_id": att_svc["item_id"], "rate": 500}]}, timeout=60).json()["theka"]
    yield {"s": s, "site": site, "party": party, "work": work, "theka": theka, "w": work_svc, "a": att_svc}


def _entry(fx, qty=3):
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST S5", "work_id": fx["work"]["id"],
            "attendance": [{"item_id": fx["a"]["item_id"], "day_type": "half", "count": 2, "rate": 1}],
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": qty, "rate": 1}]}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["entry"]


def _milestone(fx):
    view = fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60).json()["thekas"]
    return next(t for t in view if t["id"] == fx["theka"]["id"])["billing"]["fixed"]["milestones"][0]


def _bill(fx, ids, **extra):
    return {"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY, "entry_ids": ids, "remarks": "TEST S5 bill", **extra}


FULL = lambda fx, m: {"parts": [{"theka_id": fx["theka"]["id"], "milestone_id": m["id"], "amount": 1000.50}], "gst_percent": 18,  # noqa: E731
                      "katauti": [{"kind": "material", "name": "Cement", "quantity": 2, "unit": "bag", "rate": 100, "when": "before_gst"},
                                  {"kind": "penalty", "name": "Late", "amount": 50, "note": "TEST late kaam", "when": "after_gst"}],
                      "retention": {"percent": 5, "amount": 100, "on": "before_gst"}}


def test_preview_math_and_future_date(fx):
    e1, e2 = _entry(fx), _entry(fx)
    m = _milestone(fx)
    t = fx["s"].post(f"{SB}/preview", json=_bill(fx, [e1["id"], e2["id"]], **FULL(fx, m)), timeout=60).json()
    assert (t["entries"], t["fixed"], t["subtotal"], t["katauti_before"], t["taxable"]) == (1120, 1000.5, 2120.5, 200, 1920.5)
    assert (t["gst"], t["katauti_after"], t["grand_total"], t["retention"], t["payable"]) == (345.69, 50, 2216.19, 196.03, 2020.16)
    tomorrow = (datetime.fromisoformat(TODAY) + timedelta(days=1)).date().isoformat()
    r = fx["s"].post(SB, json=_bill(fx, [e1["id"]], bill_date=tomorrow), timeout=60)
    assert r.status_code == 400 and "Aage" in r.json()["detail"]
    fx["pair"] = (e1, e2)


def test_create_claims_entries_and_reads_back(fx):
    e1, e2 = fx["pair"]
    m = _milestone(fx)
    r = fx["s"].post(SB, json=_bill(fx, [e1["id"], e2["id"]], **FULL(fx, m)), timeout=60)
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    assert bill["subcontract_bill"] and bill["grand_total"] == 2216.19 and bill["retention_amount"] == 196.03 and bill["checked_status"] == "unchecked"
    assert sorted(bill["register_entry_ids"]) == sorted([e1["id"], e2["id"]]) and bill["sc_parts"][0]["amount"] == 1000.5
    for e in (e1, e2):
        assert DB.labour_register.find_one({"id": e["id"]})["bill_no"] == bill["bill_no"]
    assert fx["s"].post(SB, json=_bill(fx, [e1["id"]]), timeout=60).status_code == 409
    assert _milestone(fx)["billed"] == round(m["billed"] + 1000.5, 2)
    fx["bill"] = bill


def test_milestone_room_and_fixed_guard(fx):
    m = _milestone(fx)
    over = {"parts": [{"theka_id": fx["theka"]["id"], "milestone_id": m["id"], "amount": round(m["left"] + 1, 2)}]}
    assert fx["s"].post(f"{SB}/preview", json=_bill(fx, [], **over), timeout=60).status_code == 409
    r = fx["s"].put(f"{SC}/{fx['theka']['id']}", json={"fixed": {"amount": 0, "milestones": []}, "reason": "TEST remove fixed"}, timeout=60)
    assert r.status_code == 409


def test_generic_edit_and_adjustment_blocked(fx):
    bill = fx["bill"]
    before = DB.bills.find_one({"id": bill["id"]}, {"_id": 0})
    body = {k: before.get(k) for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "discount_type", "discount_value",
                                       "discount_amount", "gst_percent", "gst_amount", "tax_amount", "total_amount", "grand_total", "due_date", "retention_amount")}
    body["remarks"], body["correction_reason"] = "TEST generic", "TEST generic edit"
    assert fx["s"].put(f"{API}/bills/{bill['id']}", json=body, timeout=60).status_code in (400, 409)
    assert DB.bills.find_one({"id": bill["id"]})["remarks"] == before["remarks"]


def test_edit_reason_no_change_and_recheck(fx):
    bill, (e1, e2) = fx["bill"], fx["pair"]
    DB.bills.update_one({"id": bill["id"]}, {"$set": {"checked_status": "checked"}})
    m = _milestone(fx)
    same = _bill(fx, [e1["id"], e2["id"]], **FULL(fx, m), remarks=None)
    assert fx["s"].put(f"{SB}/{bill['id']}", json=same, timeout=60).status_code == 400
    assert fx["s"].put(f"{SB}/{bill['id']}", json={**same, "reason": "TEST same"}, timeout=60).json()["detail"] == "Kuch nahi badla"
    changed = {**same, "entry_ids": [e1["id"]], "gst_percent": 0, "reason": "TEST ek entry hatayi"}
    r = fx["s"].put(f"{SB}/{bill['id']}", json=changed, timeout=60)
    assert r.status_code == 200, r.text
    after = r.json()["bill"]
    assert after["checked_status"] == "unchecked" and after["revision"] == (bill.get("revision") or 1) + 1 and after["register_entry_ids"] == [e1["id"]]
    assert not DB.labour_register.find_one({"id": e2["id"]}).get("bill_id")
    assert DB.labour_register.find_one({"id": e1["id"]})["bill_id"] == bill["id"]
    fx["bill"] = after


def test_retention_release_and_dues(fx):
    bill = fx["bill"]
    held = bill["retention_amount"]
    assert held > 0
    r = fx["s"].post(f"{API}/supplier-settlements/bills/{bill['id']}/retention", json={"effective_date": TODAY, "amount": 10, "reason": "TEST release before check"}, timeout=60)
    assert r.status_code == 409
    DB.bills.update_one({"id": bill["id"]}, {"$set": {"checked_status": "checked"}})
    r = fx["s"].post(f"{API}/supplier-settlements/bills/{bill['id']}/retention", json={"effective_date": TODAY, "amount": 10, "reason": "TEST retention chhodo"}, timeout=60)
    assert r.status_code == 200, r.text
    pos = fx["s"].get(f"{API}/supplier-settlements/bills/{bill['id']}/position", timeout=60).json()["position"]
    assert pos["retention_held"] == round(held - 10, 2)
    dues = fx["s"].get(f"{API}/supplier-settlements/{fx['party']['id']}", params={"site_id": fx["site"]["id"], "limit": 100}, timeout=60).json()["bills"]
    assert next(b for b in dues if b["id"] == bill["id"])["retention_held"] == round(held - 10, 2)
    card = next(t for t in fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60).json()["thekas"] if t["id"] == fx["theka"]["id"])
    assert next(b for b in card["billing"]["bills"] if b["id"] == bill["id"])["retention_held"] == round(held - 10, 2)
    edit = _bill(fx, [fx["pair"][0]["id"]], parts=bill["sc_parts"], katauti=bill["sc_katauti"], retention={"percent": 0, "amount": 0}, reason="TEST drop retention")
    assert fx["s"].put(f"{SB}/{bill['id']}", json=edit, timeout=60).status_code == 409


def test_rate_reapply_unbilled_only(fx):
    e = _entry(fx, qty=4)
    stale = [{**e["work"][0], "rate": 7, "amount": 28}]
    DB.labour_register.update_one({"id": e["id"]}, {"$set": {"work": stale, "total_amount": 528, "checked_status": "checked"}})
    billed = fx["pair"][0]["id"]
    DB.labour_register.update_one({"id": billed}, {"$set": {"work.0.rate": 7}})
    try:
        view = fx["s"].get(f"{SC}/{fx['theka']['id']}/reprice", timeout=60).json()
        row = next(r for r in view["rows"] if r["id"] == e["id"])
        assert row["old_total"] == 528 and row["new_total"] == 580 and row["lines"][0]["old_rate"] == 7 and row["lines"][0]["new_rate"] == 20
        assert all(r["id"] != billed for r in view["rows"])
        checker = _login("9111107303")
        assert checker.get(f"{SC}/{fx['theka']['id']}/reprice", timeout=60).status_code == 403
        assert fx["s"].post(f"{SC}/{fx['theka']['id']}/reprice", json={"entry_ids": [e["id"]], "reason": ""}, timeout=60).status_code == 400
        r = fx["s"].post(f"{SC}/{fx['theka']['id']}/reprice", json={"entry_ids": [e["id"], billed], "reason": "TEST rate badla"}, timeout=60).json()
        assert r["updated"] == 1 and r["skipped"] == 1
        after = DB.labour_register.find_one({"id": e["id"]})
        assert after["total_amount"] == 580 and after["checked_status"] == "unchecked" and after["edits"][-1]["reason"].startswith("Rate dobara lagaya")
    finally:
        DB.labour_register.update_one({"id": billed}, {"$set": {"work.0.rate": 20}})
        fx["s"].post(f"{LR}/entries/{e['id']}/cancel", json={"reason": "TEST S5 cleanup"}, timeout=60)
        fx["s"].post(f"{LR}/entries/{fx['pair'][1]['id']}/cancel", json={"reason": "TEST S5 cleanup"}, timeout=60)
