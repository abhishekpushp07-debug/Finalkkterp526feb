"""Iter276 edge cases: supplier invoice group (ek invoice, kai challan) + A39 bank fence live + A11 no-lock-left.
Synthetic ST7301 only; every challan made here ends billed."""
import concurrent.futures as cf
import time
from datetime import datetime, timedelta, timezone

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from auth_session_helper import BASE_URL, login_session

TAG = f"se{int(time.time()) % 100000}"
IG = f"{BASE_URL}/api/bills/invoice-group"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
TOMORROW = (datetime.fromisoformat(TODAY) + timedelta(days=1)).date().isoformat()
SITE_A, SITE_B = "19d839b6-160b-4059-a39b-fbf5d0488528", "4784f552-7518-428b-9b16-f7ef423f3cf7"
CS = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def ok(r, what):
    assert r.status_code == 200, f"{what}: {r.status_code} {r.text[:400]}"
    return r.json()


def site_figures(s):
    data = ok(s.get(CS, params={"from_date": "2026-04-01", "to_date": TODAY}, timeout=120), "status")
    rows = data.get("site_table") or data.get("sites") or []
    return {r["site_id"]: r["total_expense"] for r in rows if r.get("site_id") in (SITE_A, SITE_B)}


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    cid = DB.sites.find_one({"id": SITE_A}, {"_id": 0, "company_id": 1})["company_id"]  # ST7301 company id
    unit = next(u for u in ok(s.get(f"{BASE_URL}/api/masters/units"), "units")["units"] if u.get("status", "active") == "active")
    cat = ok(s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Sand {TAG}", "unit_ids": [unit["id"]]}), "cat")["category"]
    item = ok(s.post(f"{BASE_URL}/api/items", json={"name": f"River sand {TAG}", "category_id": cat["id"]}), "item")
    item = item.get("item", item)

    def party(name):
        return ok(s.post(f"{BASE_URL}/api/parties", json={"name": name, "party_type": "supplier", "item_category_ids": [cat["id"]],
                                                          "opening_balance": 0, "opening_balance_type": "cr"}), "party")["party"]
    pa, pb = party(f"TEST_SupA {TAG}"), party(f"TEST_SupB {TAG}")
    before = site_figures(s)

    def challan(site, p, no, qty, rate):
        body = {"challan_date": TODAY, "site_id": site, "party_id": p["id"], "party_type": "supplier", "company_challan_no": f"{no}-{TAG}",
                "vehicle_no": "GJ01 AB 1234", "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"],
                                                              "quantity": qty, "rate": rate, "amount": qty * rate}], "grand_total": qty * rate}
        c = ok(s.post(f"{BASE_URL}/api/challans", json=body), "challan")["challan"]
        ok(s.post(f"{BASE_URL}/api/challans/{c['id']}/approve"), "approve")
        return c
    ca = challan(SITE_A, pa, "EA1", 2, 500)
    cb = challan(SITE_B, pb, "EB1", 3, 200)
    return {"s": s, "cid": cid, "pa": pa, "pb": pb, "ca": ca, "cb": cb, "before": before}


# Validation edges: nothing may be billed by any of these
def test_validation_edges(w):
    s, pa = w["s"], w["pa"]
    base = {"party_id": pa["id"], "challan_ids": [w["ca"]["id"]], "bill_date": TODAY, "supplier_invoice_no": f"E-{TAG}"}
    r = s.post(f"{IG}/create", json={**base, "challan_ids": [f"x{i}" for i in range(51)]})
    assert r.status_code == 422, r.text[:200]
    assert s.post(f"{IG}/create", json={**base, "challan_ids": []}).status_code == 422
    r = s.post(f"{IG}/create", json={**base, "bill_date": TOMORROW})
    assert r.status_code in (400, 409, 422), f"future bill date: {r.status_code} {r.text[:200]}"
    r = s.post(f"{IG}/create", json={**base, "challan_ids": [w["ca"]["id"], w["cb"]["id"]]})
    assert r.status_code == 409, f"other supplier challan: {r.status_code} {r.text[:200]}"
    assert s.post(f"{IG}/create", json={**base, "challan_ids": ["no-such-id"]}).status_code == 404
    assert s.post(f"{IG}/create", json={**base, "party_id": "no-such-party"}).status_code == 404
    assert s.post(f"{IG}/create", json={**base, "supplier_invoice_no": "X" * 61}).status_code == 422
    r = s.post(f"{IG}/create", json={**base, "bill_date": "2026-13-45"})
    assert r.status_code in (400, 422)
    rows = ok(s.get(f"{IG}/open-challans", params={"party_id": pa["id"]}), "rows")["challans"]
    assert [x["id"] for x in rows] == [w["ca"]["id"]]
    assert DB.bills.count_documents({"company_id": w["cid"], "source_challan_id": {"$in": [w["ca"]["id"], w["cb"]["id"]]}}) == 0


# Site-scoped supervisor never sees another site's challans through open-challans
def test_scoped_supervisor_open_challans(w):
    sup = login_session("ST7301", "9111107302")
    r = sup.get(f"{IG}/open-challans")
    if r.status_code == 403:
        return
    data = ok(r, "sup open")
    for p, c in ((w["pa"], w["ca"]), (w["pb"], w["cb"])):
        rows = ok(sup.get(f"{IG}/open-challans", params={"party_id": p["id"]}), "sup rows")["challans"]
        assert all(x["site_id"] != SITE_A or c["site_id"] == SITE_A for x in rows)
    w["sup_suppliers"] = data["suppliers"]


# Concurrency: same challan in two parallel groups -> exactly one bill
def test_parallel_same_challan_billed_once(w):
    s, pa = w["s"], w["pa"]

    def go(n):
        return s.post(f"{IG}/create", json={"party_id": pa["id"], "challan_ids": [w["ca"]["id"]], "bill_date": TODAY,
                                            "supplier_invoice_no": f"P{n}-{TAG}"}, timeout=60)
    with cf.ThreadPoolExecutor(2) as ex:
        res = list(ex.map(go, [1, 2]))
    codes = sorted(r.status_code for r in res)
    assert codes.count(200) == 1, f"codes={codes} {[r.text[:150] for r in res]}"
    assert all(c in (200, 409, 423) for c in codes)
    assert DB.bills.count_documents({"company_id": w["cid"], "source_challan_id": w["ca"]["id"], "status": {"$ne": "cancelled"}}) == 1


# A39 live fence: a write bumps the company revision by 2, leaves no fence; login never touches it; A11 no lock left
def test_bank_fence_and_no_lock_left(w):
    s, cid = w["s"], w["cid"]
    fid = f"bank-book:{cid}"
    rev = lambda: (DB.report_versions.find_one({"_id": fid}) or {}).get("revision", 0)
    g0 = (DB.report_versions.find_one({"_id": "bank-book"}) or {}).get("revision", 0)
    r0 = rev()
    d = ok(s.post(f"{IG}/create", json={"party_id": w["pb"]["id"], "challan_ids": [w["cb"]["id"]], "bill_date": TODAY,
                                        "supplier_invoice_no": f"B-{TAG}"}), "bill B")
    assert d["group"]["bills"] == 1
    assert rev() - r0 == 2
    assert DB.bank_write_fences.count_documents({"scope": fid}) == 0
    assert DB.business_locks.count_documents({"_id": cid}) == 0
    r1 = rev()
    login_session("ST7301", "9111107301")
    assert rev() == r1
    assert (DB.report_versions.find_one({"_id": "bank-book"}) or {}).get("revision", 0) == g0
    a = ok(s.get(f"{BASE_URL}/api/reports/bank-book"), "bank book 1")
    b = ok(s.get(f"{BASE_URL}/api/reports/bank-book"), "bank book 2")
    assert a == b


# Every challan ended billed; kharcha per site moved by the challans only
def test_all_billed_and_kharcha_site_wise(w):
    s = w["s"]
    for c in (w["ca"], w["cb"]):
        assert ok(s.get(f"{BASE_URL}/api/challans/{c['id']}"), "challan")["challan"]["status"] == "converted"
    after = site_figures(s)
    assert round(after[SITE_A] - w["before"].get(SITE_A, 0), 2) == 1000
    assert round(after[SITE_B] - w["before"].get(SITE_B, 0), 2) == 600
