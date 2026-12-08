"""Phase 2.8 (owner 2026-12-07, Kharcha ka Ek Niyam §8 W): wallet category kharch is checked only on the Checking Dashboard
('Wallet kharch', every waiting one, no 'purani' cut); a party spend is checked as its Payment; the old Expense Review check is closed.
WA2606 only (TEST spends of Rs 1-3 stay as history; nothing deleted)."""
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
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
CID = DB.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1})["id"]
TAG = f"p28{int(time.time()) % 100000}"
W = {}


@pytest.fixture(scope="module")
def p():
    return {"owner": login_session("WA2606", "9111102606"), "checker": login_session("WA2606", "9111102607")}


def spend(p, amount):
    cats = p["owner"].get(f"{API}/roznamcha/kharch-categories", timeout=60).json()["categories"]
    food = next(c for c in cats if c["name"] == "Food")
    r = p["owner"].post(f"{API}/roznamcha/expense", json={"wallet_id": STAFF, "amount": amount, "entry_date": date.today().isoformat(), "site_id": SITE,
                        "spend_type": "category", "kharch_category_id": food["id"], "paid_to_name": f"TEST {TAG}", "payment_mode": "cash",
                        "remarks": f"TEST {TAG}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["expense_id"]


def waiting(p):
    d = p["checker"].get(f"{API}/checking/pending", params={"module": "roznamcha_expenses"}, timeout=120).json()
    return {e["id"]: e for e in d["entries"]}


def test_every_waiting_category_spend_is_in_checking(p):
    W["a"], W["b"] = spend(p, 2), spend(p, 1)
    rows = waiting(p)
    assert {W["a"], W["b"]} <= set(rows)
    a = rows[W["a"]]
    assert a["_label"] == "Wallet kharch" and a["_amount"] == 2 and a["party_name"] == f"TEST {TAG}" and a["category"] == "Food"
    db_waiting = {e["id"] for e in DB.roznamcha_expenses.find({"company_id": CID, "party_id": {"$in": [None, ""]}, "is_deleted": {"$ne": True},
                                                               "checked_status": {"$in": ["unchecked", "flagged", None]}}, {"id": 1})}
    assert set(rows) == db_waiting     # saare pending: old ones too
    party = {e["id"] for e in DB.roznamcha_expenses.find({"company_id": CID, "party_id": {"$nin": [None, ""]}}, {"id": 1})}
    assert not party & set(rows)      # a party spend is checked as its Payment


def test_old_expense_review_check_is_closed(p):
    r = p["checker"].post(f"{API}/roznamcha/expenses/{W['a']}/check", params={"status": "checked"}, timeout=60)
    assert r.status_code == 409 and "Checking Dashboard" in r.json()["detail"]
    assert p["checker"].post(f"{API}/roznamcha/expenses/{uuid.uuid4()}/check", timeout=60).status_code == 404
    assert DB.roznamcha_expenses.find_one({"id": W["a"]})["checked_status"] == "unchecked"


def test_detail_and_maker_rule(p):
    d = p["checker"].get(f"{API}/checking/roznamcha_expenses/{W['a']}/detail", timeout=60)
    assert d.status_code == 200 and d.json()["entry"]["id"] == W["a"]
    mk = p["owner"].post(f"{API}/checking/roznamcha_expenses/{W['a']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert mk.status_code == 403, mk.text[:200]


def test_checker_passes_and_rejects_in_checking(p):
    c = p["checker"]
    for eid in (W["a"], W["b"]):
        assert c.post(f"{API}/checking/roznamcha_expenses/{eid}/open", json={"page_session_id": str(uuid.uuid4())}, timeout=60).status_code == 200
    time.sleep(31)
    ok = c.post(f"{API}/checking/roznamcha_expenses/{W['a']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert ok.status_code == 200 and ok.json()["checked_status"] == "checked", ok.text[:200]
    no = c.post(f"{API}/checking/roznamcha_expenses/{W['b']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
                                                                          "comment": f"TEST {TAG} galat"}, timeout=60)
    assert no.status_code == 200 and no.json()["checked_status"] == "flagged", no.text[:200]     # one person never rejects alone
    for eid, word in ((W["a"], "checked"), (W["b"], "flagged")):
        assert DB.roznamcha_expenses.find_one({"id": eid})["checked_status"] == word
        assert DB.roznamcha_entries.find_one({"expense_id": eid})["checked_status"] == word      # the wallet line carries the same mark
    rows = waiting(p)
    assert W["a"] not in rows and rows[W["b"]]["checked_status"] == "flagged"
    logs = DB.verification_audit.count_documents({"company_id": CID, "module": "roznamcha_expenses", "entity_id": W["a"], "result": "success"})
    assert logs == 1


def test_checking_status_counts_a_checked_spend_once():
    """A spend checked in Checking has its checking log; the report must not count it again from the entry itself."""
    import asyncio
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from checking_reports import checker_rows
    from control_sources import control_rows

    async def run():
        owner = DB.users.find_one({"company_id": CID, "phone": "9111102606"}, {"_id": 0})
        today = date.today().isoformat()
        rows = [r for r in await control_rows(owner, today, today) if r["entry_id"] == W["a"]]
        return rows, (await checker_rows(owner, rows, today, today))[0]
    rows, people = asyncio.run(run())
    assert len(rows) == 1 and rows[0]["checked_status"] == "checked"
    assert [(x["checker"], x["checked"]) for x in people] == [("WK Checker", 1)]
