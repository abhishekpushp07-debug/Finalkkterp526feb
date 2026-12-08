"""T1 iter437 - Phase 2.8 'Wallet kharch' in Checking: extra edges (reverse row, reversed spend reject 409, final reject with 2nd checker
returns cash, party spend via Payment sync, party spend not checkable as Wallet kharch, old check perms, Expense Review / Checking Status).
WA2606 only; TEST spends Rs 1-3, nothing deleted."""
import json
import os
import sys
import time
import uuid
from datetime import date

import pytest
from pymongo import MongoClient
from dotenv import dotenv_values

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
STATE = json.load(open("/app/backend/tests/wallet_kharch/state.json"))
STAFF, SITE = STATE["wallets"]["staff"]["id"], STATE["site"]["id"]
SUPPLIER = STATE["parties"]["supplier"]["id"]
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
CID = DB.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1})["id"]
TAG = f"t1p28{int(time.time()) % 100000}"
TODAY = date.today().isoformat()
W = {}


@pytest.fixture(scope="module")
def p():
    return {"owner": login_session("WA2606", "9111102606"), "checker": login_session("WA2606", "9111102607"),
            "checker2": login_session("WA2606", "9111102608")}


def bal(s):
    return float(s.get(f"{API}/roznamcha/wallets/{STAFF}", timeout=60).json()["wallet"]["current_balance"])


def cat_spend(p, amount):
    cats = p["owner"].get(f"{API}/roznamcha/kharch-categories", timeout=60).json()["categories"]
    food = next(c for c in cats if c["name"] == "Food")
    r = p["owner"].post(f"{API}/roznamcha/expense", json={"wallet_id": STAFF, "amount": amount, "entry_date": TODAY, "site_id": SITE,
                        "spend_type": "category", "kharch_category_id": food["id"], "paid_to_name": f"TEST {TAG}", "payment_mode": "cash",
                        "remarks": f"TEST {TAG}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["expense_id"]


def party_spend(p, amount):
    pay = next(c for c in p["owner"].get(f"{API}/masters/expense-categories", timeout=60).json()["categories"] if c["name"] == "Payment")
    r = p["owner"].post(f"{API}/roznamcha/expense", json={"wallet_id": STAFF, "amount": amount, "entry_date": TODAY, "site_id": SITE,
                        "spend_type": "individual", "kharch_category_id": pay["id"], "linked_party_id": SUPPLIER, "paid_to_name": "",
                        "payment_mode": "cash", "remarks": f"TEST {TAG} party"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["expense_id"], r.json()["payment_id"]


def opn(s, module, eid):
    r = s.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60)
    assert r.status_code == 200, r.text[:200]


def verify(s, module, eid, status, comment=None):
    body = {"checked_status": status, "checkbox_confirmed": True}
    if comment:
        body["comment"] = comment
    return s.post(f"{API}/checking/{module}/{eid}/verify", json=body, timeout=60)


def test_setup_and_listing(p):
    W["bal0"] = bal(p["owner"])
    W["c1"], W["c2"], W["c3"] = cat_spend(p, 1), cat_spend(p, 2), cat_spend(p, 3)
    W["pe"], W["pay"] = party_spend(p, 1)
    rv = p["owner"].post(f"{API}/roznamcha/expenses/{W['c3']}/reverse", json={"date": TODAY, "reason": f"TEST {TAG} wapas"}, timeout=60)
    assert rv.status_code == 200, rv.text[:300]
    W["rev"] = DB.roznamcha_expenses.find_one({"reverses_expense_id": W["c3"]}, {"_id": 0, "id": 1})["id"]
    allp = p["checker"].get(f"{API}/checking/pending", timeout=180).json()
    rows = {e["id"]: e for e in allp["entries"]}
    assert {W["c1"], W["c2"], W["c3"], W["rev"]} <= set(rows)
    assert rows[W["c1"]].get("_module", rows[W["c1"]].get("module")) in ("roznamcha_expenses", None)
    assert W["pe"] not in rows                # party spend is not Wallet kharch
    assert W["pay"] in rows                   # it is checked as its Payment
    r = rows[W["rev"]]
    print("reverse row", {k: r.get(k) for k in ("_label", "_amount", "category", "party_name", "_ref")})
    assert r["_label"] == "Wallet kharch reverse" and r["_amount"] < 0


def test_party_spend_not_checkable_as_wallet_kharch(p):
    d = p["checker"].get(f"{API}/checking/roznamcha_expenses/{W['pe']}/detail", timeout=60)
    o = p["checker"].post(f"{API}/checking/roznamcha_expenses/{W['pe']}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60)
    print("party spend detail", d.status_code, d.text[:150], "open", o.status_code, o.text[:150])
    W["party_detail"] = d.status_code
    assert d.status_code in (403, 404, 409) or o.status_code in (403, 404, 409), "party spend can be opened as Wallet kharch"


def test_old_check_permission(p):
    ca = login_session("WA2606", "9111102677")
    r = ca.post(f"{API}/roznamcha/expenses/{W['c1']}/check", params={"status": "checked"}, timeout=60)
    print("CA old check", r.status_code, r.text[:150])
    assert r.status_code == 403
    r = p["checker"].post(f"{API}/roznamcha/expenses/{W['c1']}/check", params={"status": "rejected"}, timeout=60)
    assert r.status_code == 409 and "Checking Dashboard" in r.json()["detail"]


def test_decisions(p):
    c, c2 = p["checker"], p["checker2"]
    for eid in (W["c1"], W["c2"], W["c3"], W["rev"]):
        opn(c, "roznamcha_expenses", eid)
    opn(c, "payments", W["pay"])
    time.sleep(31)
    # reversed spend cannot be rejected
    r = verify(c, "roznamcha_expenses", W["c3"], "rejected", f"TEST {TAG} galat")
    print("reversed reject", r.status_code, r.text[:200])
    assert r.status_code == 409 and "reverse ho chuka" in r.text
    assert verify(c, "roznamcha_expenses", W["c3"], "checked").status_code == 200
    assert verify(c, "roznamcha_expenses", W["rev"], "checked").status_code == 200
    assert verify(c, "roznamcha_expenses", W["c1"], "checked").json()["checked_status"] == "checked"
    fr = verify(c, "roznamcha_expenses", W["c2"], "rejected", f"TEST {TAG} galat")
    assert fr.status_code == 200 and fr.json()["checked_status"] == "flagged", fr.text[:200]
    pv = verify(c, "payments", W["pay"], "checked")
    assert pv.status_code == 200, pv.text[:200]
    # wallet line follows
    for eid, word in ((W["c1"], "checked"), (W["c2"], "flagged"), (W["c3"], "checked"), (W["rev"], "checked")):
        assert DB.roznamcha_expenses.find_one({"id": eid})["checked_status"] == word
        assert DB.roznamcha_entries.find_one({"expense_id": eid})["checked_status"] == word, eid
    # party spend synced from its payment
    assert DB.roznamcha_expenses.find_one({"id": W["pe"]})["checked_status"] == "checked"
    bal_before_final = bal(p["owner"])
    # final reject by a 2nd checker -> cash back in wallet
    opn(c2, "roznamcha_expenses", W["c2"])
    time.sleep(31)
    fin = verify(c2, "roznamcha_expenses", W["c2"], "rejected", f"TEST {TAG} final")
    print("final reject", fin.status_code, fin.text[:200])
    assert fin.status_code == 200 and fin.json()["checked_status"] == "rejected"
    assert DB.roznamcha_entries.find_one({"expense_id": W["c2"]})["checked_status"] == "rejected"
    assert round(bal(p["owner"]) - bal_before_final, 2) == 2.0
    assert round(bal(p["owner"]) - W["bal0"], 2) == -2.0      # c1 (1) + party (1) still out; c2 back; c3 reversed


def test_expense_review_and_report(p):
    r = p["owner"].get(f"{API}/roznamcha/expenses", params={"checked_status": "checked", "limit": 200}, timeout=60).json()
    ids = {e["id"] for e in r["expenses"]}
    assert W["c1"] in ids and W["c2"] not in ids
    rep = p["owner"].get(f"{API}/reports/operations/checking-status", params={"period": "custom", "from_date": TODAY, "to_date": TODAY}, timeout=120)
    assert rep.status_code == 200, rep.text[:200]
    print("checking-status keys", list(rep.json().keys())[:10])
