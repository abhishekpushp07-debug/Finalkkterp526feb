"""Owner 2026-11-27: cash salary / staff advance / loan kisht can be paid from a chosen wallet (default Factory Cash)."""
import time

import pytest

from tests import test_cash_rules_lender_iter281 as base
from deps import raw_db

w = base.w   # shared module fixture (company WA2606 owner)
new_lender, new_loan, TODAY = base.new_lender, base.new_loan, base.TODAY


def wallet(w, name):
    return w["run"](raw_db.roznamcha_wallets.find_one({"company_id": w["cid"], "name": name}, {"_id": 0}))


def bal(w, wallet_id):
    async def total():
        rows = await raw_db.roznamcha_entries.aggregate([{"$match": {"company_id": w["cid"], "wallet_id": wallet_id}},
            {"$group": {"_id": None, "n": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}}]).to_list(1)
        return round(rows[0]["n"], 2) if rows else 0
    return w["run"](total())


@pytest.fixture(scope="module")
def ids(w):
    staff = w["run"](raw_db.parties.find_one({"company_id": w["cid"], "party_type": "staff", "name": "WK Staff"}, {"_id": 0, "id": 1}))
    return {"staff": staff["id"], "factory": w["wallet"]["id"], "staff_wallet": wallet(w, "WK Staff Wallet")["id"],
            "site_wallet": wallet(w, "WK Site Wallet")["id"]}


def leg_of(w, payment_id):
    return w["run"](raw_db.roznamcha_entries.find_one({"company_id": w["cid"], "source_payment_id": payment_id, "sub_type": "CASH_PAYMENT"}, {"_id": 0}))


def test_cash_advance_from_chosen_wallet(w, ids):
    f0, s0 = bal(w, ids["factory"]), bal(w, ids["staff_wallet"])
    r = w["call"]("POST", "/staff-advances", json={"advance_date": TODAY, "staff_party_id": ids["staff"], "site_id": w["site"], "amount": 10,
                                                   "is_cash": True, "pay_from_wallet_id": ids["staff_wallet"], "remarks": "TEST283 advance from staff wallet"})
    assert r.status_code == 200, r.text
    pid = r.json()["advance"]["source_payment_id"]
    assert leg_of(w, pid)["wallet_id"] == ids["staff_wallet"]
    assert bal(w, ids["staff_wallet"]) == round(s0 - 10, 2) and bal(w, ids["factory"]) == f0
    d = w["call"]("POST", "/staff-advances", json={"advance_date": TODAY, "staff_party_id": ids["staff"], "site_id": w["site"], "amount": 10,
                                                   "is_cash": True, "remarks": "TEST283 advance default factory"})
    assert d.status_code == 200, d.text
    assert leg_of(w, d.json()["advance"]["source_payment_id"])["wallet_id"] == ids["factory"]   # empty choice = Factory Cash, as before


def test_too_much_from_a_wallet_is_refused_before_saving(w, ids):
    before = w["run"](raw_db.staff_advances.count_documents({"company_id": w["cid"]}))
    r = w["call"]("POST", "/staff-advances", json={"advance_date": TODAY, "staff_party_id": ids["staff"], "site_id": w["site"], "amount": 9999999,
                                                   "is_cash": True, "pay_from_wallet_id": ids["site_wallet"], "remarks": "TEST283 too much"})
    assert r.status_code == 409 and "itna paisa nahi" in r.json()["detail"], r.text
    assert w["run"](raw_db.staff_advances.count_documents({"company_id": w["cid"]})) == before


def test_cash_loan_kisht_from_chosen_wallet(w, ids):
    loan = new_loan(w, new_lender(w, "Kisht Wallet"))
    assert w["call"]("POST", f"/loans-v2/{loan['id']}/disbursements", json={"date": TODAY, "amount": 500, "is_cash": True}).status_code == 200
    s0 = bal(w, ids["site_wallet"])
    r = w["call"]("POST", f"/loans-v2/{loan['id']}/payments", json={"date": TODAY, "amount_total": 50, "allocation_principal": 50,
                                                                   "allocation_interest": 0, "pay_from_wallet_id": ids["site_wallet"], "remarks": "TEST283 kisht"})
    assert r.status_code == 200, r.text
    assert leg_of(w, r.json()["payment"]["source_payment_id"])["wallet_id"] == ids["site_wallet"]
    assert bal(w, ids["site_wallet"]) == round(s0 - 50, 2)


def test_cash_salary_from_chosen_wallet(w, ids):
    s0 = bal(w, ids["staff_wallet"])
    used = set(w["run"](raw_db.salary_entries.distinct("salary_month", {"company_id": w["cid"], "staff_party_id": ids["staff"]})))
    month = next(f"{y}-{m:02d}" for y in range(2026, 2015, -1) for m in range(12, 0, -1) if f"{y}-{m:02d}" not in used)
    r = w["call"]("POST", "/salary/entries", json={"staff_party_id": ids["staff"], "amount": 10, "salary_month": month, "payment_date": TODAY,
                                                    "payment_mode": "cash", "is_cash": True, "pay_from_wallet_id": ids["staff_wallet"],
                                                    "remarks": f"TEST283 salary {time.time_ns()}"})
    if r.status_code == 404:
        pytest.skip("old salary entry route is off")
    assert r.status_code == 200, r.text
    assert bal(w, ids["staff_wallet"]) == round(s0 - 10, 2)
