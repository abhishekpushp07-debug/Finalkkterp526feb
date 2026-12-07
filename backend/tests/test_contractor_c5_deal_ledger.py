"""Contractor deals C5 (owner 2026-12-07): ledger system, never bill settlement. A bank Payment or a wallet spend may name one
deal of the contractor at that site; it counts in that deal's ledger (more than the bills = advance). Every deal ledger +
Common = the combined contractor ledger. TEST payments / spends are reversed after (both stay in History, net 0)."""
import os
import sys
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
SW, SC, LR = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register"
RUN = uuid.uuid4().hex[:6]
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def fx():
    s = login_session("ST7301", "9111107301")
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    other = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "S1 Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    cid = DB.parties.find_one({"id": party["id"]}, {"company_id": 1})["company_id"]
    bank = DB.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1})
    wallet = DB.roznamcha_wallets.find_one({"company_id": cid, "name": "TEST P9 Office Cash"}, {"_id": 0, "id": 1})
    deal = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST C5 Ledger {RUN}"}, timeout=60))["deal"]
    data = {"s": s, "site": site, "other": other, "party": party, "bank": bank, "wallet": wallet, "deal": deal, "payments": [], "spends": []}
    yield data
    for pid in data["payments"]:
        s.post(f"{API}/payments/{pid}/reverse", json={"reversal_date": TODAY, "reason": "TEST C5 khatam"}, timeout=60)
    for eid in data["spends"]:
        s.post(f"{API}/roznamcha/expenses/{eid}/reverse", json={"date": TODAY, "reason": "TEST C5 khatam"}, timeout=60)
    s.put(f"{SC}/deals/{deal['id']}", json={"status": "closed", "reason": "TEST C5 khatam"}, timeout=60)


def _pay(fx, amount, **extra):
    body = {"payment_date": TODAY, "payment_type": "supplier", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "party_type": "labour_contractor",
            "bank_account_id": fx["bank"]["id"], "amount": amount, "remarks": f"TEST C5 {RUN}", **extra}
    return fx["s"].post(f"{API}/payments", json=body, timeout=60)


def _ledgers(fx):
    return ok(fx["s"].get(f"{SC}/deal-ledgers", params={"party_id": fx["party"]["id"], "site_id": fx["site"]["id"]}, timeout=60))


def _adds_up(view):
    return round(sum(d["balance"] for d in view["deals"]) + view["common"]["balance"], 2) == round(view["combined"]["closing_balance"], 2)


def test_payment_names_a_deal_and_counts_only_there(fx):
    before = _ledgers(fx)
    assert _adds_up(before)
    pay = ok(_pay(fx, 11, sc_deal_id=fx["deal"]["id"]))["payment"]
    fx["payments"].append(pay["id"])
    assert (pay["sc_deal_id"], pay["sc_deal_name"]) == (fx["deal"]["id"], fx["deal"]["name"]) and pay["allocations"] == []
    after = _ledgers(fx)
    mine = next(d for d in after["deals"] if d["id"] == fx["deal"]["id"])
    assert (mine["billed"], mine["paid"], mine["balance"]) == (0, 11, -11)       # more than its bills = advance, allowed
    assert mine["rows"][-1]["ref_no"] == pay["payment_no"]
    assert after["common"]["balance"] == before["common"]["balance"] and _adds_up(after)


def test_deal_of_another_site_or_contractor_is_refused(fx):
    assert _pay(fx, 5, site_id=fx["other"]["id"], sc_deal_id=fx["deal"]["id"]).status_code == 409
    assert _pay(fx, 5, sc_deal_id="no-such-deal").status_code == 404


def test_edit_moves_the_payment_to_common(fx):
    pid = fx["payments"][0]
    doc = DB.payments.find_one({"id": pid}, {"_id": 0})
    body = {"payment_date": TODAY, "payment_type": "supplier", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "party_type": "labour_contractor",
            "bank_account_id": fx["bank"]["id"], "amount": 11, "remarks": doc["remarks"], "sc_deal_id": None, "correction_reason": "TEST C5 common"}
    ok(fx["s"].put(f"{API}/payments/{pid}", json=body, timeout=60))
    assert DB.payments.find_one({"id": pid}, {"_id": 0, "sc_deal_id": 1})["sc_deal_id"] is None
    view = _ledgers(fx)
    assert next(d for d in view["deals"] if d["id"] == fx["deal"]["id"])["paid"] == 0 and _adds_up(view)


def test_wallet_spend_names_the_deal_too(fx):
    base = {"wallet_id": fx["wallet"]["id"], "amount": 7, "entry_date": TODAY, "site_id": fx["site"]["id"], "spend_type": "individual",
            "linked_party_id": fx["party"]["id"], "payment_mode": "cash", "remarks": f"TEST C5 wallet {RUN}"}
    bad = fx["s"].post(f"{API}/roznamcha/expense", json={**base, "spend_type": "category", "linked_party_id": None, "paid_to_name": "TEST",
                                                          "sc_deal_id": fx["deal"]["id"]}, timeout=60)
    assert bad.status_code == 400
    res = ok(fx["s"].post(f"{API}/roznamcha/expense", json={**base, "sc_deal_id": fx["deal"]["id"]}, timeout=60))
    fx["spends"].append(res["expense_id"])
    assert DB.roznamcha_expenses.find_one({"id": res["expense_id"]}, {"_id": 0, "sc_deal_id": 1})["sc_deal_id"] == fx["deal"]["id"]
    assert DB.payments.find_one({"id": res["payment_id"]}, {"_id": 0, "sc_deal_id": 1})["sc_deal_id"] == fx["deal"]["id"]
    view = _ledgers(fx)
    assert next(d for d in view["deals"] if d["id"] == fx["deal"]["id"])["paid"] == 7 and _adds_up(view)


def test_munshi_cannot_read_deal_ledgers(fx):
    munshi = login_session("ST7301", "9111107302")
    r = munshi.get(f"{SC}/deal-ledgers", params={"party_id": fx["party"]["id"], "site_id": fx["site"]["id"]}, timeout=60)
    assert r.status_code == 403


def test_deal_with_ledger_rows_is_never_deleted(fx):
    r = fx["s"].post(f"{SC}/deals/{fx['deal']['id']}/delete", json={"reason": "TEST C5 delete"}, timeout=60)
    assert r.status_code == 409 and "ledger" in r.json()["detail"]
