"""Subcontract S7 report (2026-12-03): GET /api/labour-register/subcontracts/report. Read only; ST7301 TEST P13 Photo Site / Ramesh hz24270.
One test makes a TEST bill shared by two thekas (S5 + S4 fixture works) to check the split; bills are never deleted, entries billed stay."""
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
REP, LR, SC, SB = f"{API}/labour-register/subcontracts/report", f"{API}/labour-register", f"{API}/labour-register/subcontracts", f"{API}/labour-register/subcontract-bills"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
LR_VIEW = "operations.labour_register.view"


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
    site = next(x for x in s.get(f"{API}/masters/site-works/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    thekas = s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]
    pick = lambda name: next(t for t in thekas if t["work_name"] == name and t["party_id"] == party["id"])  # noqa: E731
    return {"s": s, "site": site, "party": party, "s5": pick("TEST S5 Fixture Work"), "s4": pick("TEST S4 Fixture Work")}


def _rep(fx, **params):
    r = fx["s"].get(REP, params=params, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def _theka(data, tid):
    return next(t for c in data["contractors"] for t in c["thekas"] if t["id"] == tid)


def test_shape_and_bill_reconciliation(fx):
    d = _rep(fx, site_ids=fx["site"]["id"])
    assert d["period"] == {"from": None, "to": TODAY}
    assert {o["id"] for o in d["options"]["parties"]} >= {fx["party"]["id"]}
    ids = [t["id"] for c in d["contractors"] for t in c["thekas"]]
    bills = list(DB.bills.find({"subcontract_ids": {"$in": ids}, "status": {"$ne": "cancelled"}, "bill_date": {"$lte": TODAY},
                                "checked_status": {"$ne": "rejected"}}, {"_id": 0, "grand_total": 1, "subcontract_ids": 1}))   # final Rejected counts nowhere
    assert all(set(b["subcontract_ids"]) <= set(ids) for b in bills)
    assert round(sum(b["grand_total"] for b in bills), 2) == d["summary"]["bill_net"]
    for c in d["contractors"]:
        assert c["ledger"] is not None and c["ledger"]["billed"] >= c["totals"]["bill_net"] - 0.01
        assert c["totals"]["retention_held"] <= c["ledger"]["retention_held"] + 0.01
        assert round(sum(t["money"]["bill_net"] for t in c["thekas"]), 2) == c["totals"]["bill_net"]
        for t in c["thekas"]:
            if t["money"]["baaki"] is not None:
                assert t["money"]["baaki"] == round(t["kimat"]["total"] - t["money"]["billed_gross_to_date"], 2)


def test_period_and_filters(fx):
    s5 = fx["s5"]["id"]
    old = _rep(fx, date_to="2026-10-31", work_ids=fx["s5"]["work_id"])
    t = _theka(old, s5)
    assert t["money"]["bill_net"] == 0 and t["money"]["billed_gross_to_date"] == 0 and t["money"]["baaki"] == t["kimat"]["total"] and t["kaam"] == []
    only = _rep(fx, work_ids=fx["s5"]["work_id"])
    assert [x["id"] for c in only["contractors"] for x in c["thekas"]] == [s5]
    later = _rep(fx, date_from=TODAY, date_to=TODAY, work_ids=fx["s5"]["work_id"])
    lt, ot = _theka(later, s5), _theka(only, s5)
    assert lt["money"]["billed_gross_to_date"] == ot["money"]["billed_gross_to_date"] and lt["money"]["retention_held"] == ot["money"]["retention_held"]
    assert lt["money"]["bill_net"] == round(sum(b["bill_net"] for b in lt["bills"] if b["in_period"]), 2)
    closed = _rep(fx, status="closed")
    assert all(x["status"] == "closed" for c in closed["contractors"] for x in c["thekas"])
    for bad in ({"status": "x"}, {"date_to": "2026-13-01"}, {"date_from": "2026-12-05", "date_to": "2026-12-01"}):
        assert fx["s"].get(REP, params=bad, timeout=60).status_code == 400


def _entry(fx, theka, qty, day=TODAY):
    w, a = fx["party"]["services"][0], fx["party"]["services"][1]
    body = {"entry_date": day, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST S7", "work_id": theka["work_id"],
            "attendance": [{"item_id": a["item_id"], "day_type": "full", "count": 1, "rate": 1}] if theka is fx["s5"] else [],
            "work": [{"item_id": w["item_id"], "unit": w["units"][0], "quantity": qty, "rate": 1}]}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["entry"]


def test_shared_bill_split_adds_up(fx):
    e5, e4 = _entry(fx, fx["s5"], 2), _entry(fx, fx["s4"], 1)
    body = {"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY, "entry_ids": [e5["id"], e4["id"]], "gst_percent": 18,
            "katauti": [{"kind": "penalty", "name": "Late", "amount": 33.33, "note": "TEST S7 split", "when": "before_gst"}],
            "retention": {"percent": 7, "on": "after_gst"}, "remarks": "TEST S7 shared bill"}
    r = fx["s"].post(SB, json=body, timeout=60)
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    d = _rep(fx, date_from=TODAY, site_ids=fx["site"]["id"])
    rows = [(t, next(b for b in t["bills"] if b["id"] == bill["id"])) for t in (_theka(d, fx["s5"]["id"]), _theka(d, fx["s4"]["id"]))]
    assert all(b["shared"] for _, b in rows)
    assert round(sum(b["bill_net"] for _, b in rows), 2) == bill["grand_total"]
    assert round(sum(b["retention_held"] for _, b in rows), 2) == bill["retention_amount"]
    assert [b["share"] for _, b in rows] == [e5["total_amount"], e4["total_amount"]]
    big, small = sorted(rows, key=lambda r: -r[1]["share"])
    assert big[1]["bill_net"] >= small[1]["bill_net"] and small[1]["bill_net"] > 0
    unbilled = _theka(d, fx["s4"]["id"])["unbilled"]
    assert unbilled["count"] == 0


def test_unbilled_as_of_to(fx):
    day = (datetime.fromisoformat(TODAY) - timedelta(days=1)).date().isoformat()
    e = _entry(fx, fx["s4"], 1, day)
    r = fx["s"].post(SB, json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY, "entry_ids": [e["id"]], "remarks": "TEST S7 billed after To"}, timeout=60)
    assert r.status_code == 200, r.text
    dates = {b["id"]: b["bill_date"] for b in DB.bills.find({"subcontract_ids": fx["s4"]["id"]}, {"_id": 0, "id": 1, "bill_date": 1})}
    rows = list(DB.labour_register.find({"subcontract_id": fx["s4"]["id"], "status": "active", "entry_date": {"$lte": day}}, {"_id": 0, "bill_id": 1, "total_amount": 1}))
    want = [x for x in rows if not x.get("bill_id") or dates.get(x["bill_id"], "") > day]
    t = _theka(_rep(fx, date_to=day, work_ids=fx["s4"]["work_id"]), fx["s4"]["id"])
    assert t["unbilled"] == {"count": len(want), "amount": round(sum(x["total_amount"] for x in want), 2)} and len(want) >= 1
    now = _theka(_rep(fx, work_ids=fx["s4"]["work_id"]), fx["s4"]["id"])
    assert now["unbilled"]["count"] == DB.labour_register.count_documents({"subcontract_id": fx["s4"]["id"], "status": "active", "entry_date": {"$lte": TODAY},
                                                                         "bill_id": {"$in": [None, ""]}})


def test_money_rights_and_site_scope(fx):
    owner = fx["s"]
    uid = next(u["id"] for u in owner.get(f"{API}/access-control/users", params={"limit": 100}, timeout=60).json()["users"] if u["phone"] == "9111107302")
    now = owner.get(f"{API}/access-control/users/{uid}", timeout=60).json()
    kept = set(now["direct_permission_keys"])
    r = owner.put(f"{API}/access-control/users/{uid}", json={"role_ids": now["role_ids"], "direct_permission_keys": sorted(kept | {LR_VIEW}),
                                                             "expected_revision": now["access_revision"]}, timeout=60)
    assert r.status_code == 200, r.text
    try:
        sup = _login("9111107302")
        r = sup.get(REP, timeout=60)
        assert r.status_code == 403 and "rakam" in r.json()["detail"]
        assert _login("9111107303").get(REP, timeout=60).status_code == 403
    finally:
        now = owner.get(f"{API}/access-control/users/{uid}", timeout=60).json()
        owner.put(f"{API}/access-control/users/{uid}", json={"role_ids": now["role_ids"], "direct_permission_keys": sorted(kept),
                                                             "expected_revision": now["access_revision"]}, timeout=60)
        assert set(owner.get(f"{API}/access-control/users/{uid}", timeout=60).json()["direct_permission_keys"]) == kept


def test_read_only(fx):
    before = [DB[c].count_documents({}) for c in ("bills", "labour_register", "subcontracts", "audit_logs")]
    _rep(fx)
    _rep(fx, date_from=TODAY, status="active")
    after = [DB[c].count_documents({}) for c in ("bills", "labour_register", "subcontracts", "audit_logs")]
    assert before[:3] == after[:3]
