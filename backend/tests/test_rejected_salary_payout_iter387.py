"""Iter 387: Phase 3 salary payout Rejected rule (ST7301 TEST data on slip 'TEST S1 Plain 29153358'; ~75 s, two 31 s reviews).

P1 bank payout (Rejected through its salary face), P2 cash payout (Rejected through its payments face), P3 payout + its reversal R3
(R3 Rejected). One decision for both faces; the slip is unpaid again by a Rejected payout; cash is back in the wallet; a Rejected
reversal never happened (P3 live again on both faces); Rejected payouts are fixed by Edit, never reversed."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
SLIP = "b51d1ef4-0add-47f9-b113-41ec9b29dc05"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident):
    return _db(lambda db: db[coll].find_one({"id": ident}, {"_id": 0}))


def slip_paid():
    return one("salary_slips", SLIP)["paid_amount"]


def wallet():
    return one("roznamcha_wallets", WALLET)["current_balance"]


def decide(person, picks, words):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for module, eid in picks:
        ok(person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST iter387 {words}"}))


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]

    def pay(amount, mode):
        body = {"slip_id": SLIP, "amount": amount, "payment_date": TODAY, "payment_mode": mode, "remarks": "TEST iter387",
                **({"pay_from_wallet_id": WALLET} if mode == "cash" else {"bank_account_id": bank})}
        return ok(owner.post(f"{API}/salary-v2/payments", json=body))["payment"]

    fx = {"owner": owner, "first": first, "bank": bank}
    fx["P1"], fx["P2"], fx["P3"], fx["P4"] = pay(200, "bank"), pay(50, "cash"), pay(100, "bank"), pay(70, "bank")
    fx["R3"] = ok(owner.post(f"{API}/salary-v2/payments/{fx['P3']['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST iter387 reverse"}))["reversal"]
    fx["R4"] = ok(owner.post(f"{API}/salary-v2/payments/{fx['P4']['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST iter387 reverse"}))["reversal"]
    fx["paid0"], fx["wallet0"] = slip_paid(), wallet()
    picks = [("salary_payments", fx["P1"]["id"]), ("payments", fx["P2"]["source_payment_id"]), ("salary_payments", fx["R3"]["id"])]
    decide(first, picks, "first reject")
    decide(second, picks, "final reject")
    return fx


def test_one_decision_for_both_faces(env):
    for key in ("P1", "P2", "R3"):
        row = one("salary_payments", env[key]["id"])
        line = one("payments", row["source_payment_id"])
        assert row["checked_status"] == line["checked_status"] == "rejected", key


def test_slip_unpaid_again_and_cash_back(env):
    # P1 200 + P2 50 out; R3 (-100) out, so P3 counts again
    assert slip_paid() == round(env["paid0"] - 200 - 50 + 100, 2)
    assert wallet() == env["wallet0"] + 50
    assert _db(lambda db: db.roznamcha_entries.find_one({"source_payment_id": env["P2"]["source_payment_id"]}, {"_id": 0}))["source_rejected"] is True


def test_rejected_reversal_never_happened(env):
    p3 = one("salary_payments", env["P3"]["id"])
    line = one("payments", p3["source_payment_id"])
    assert not p3.get("reversal_id") and p3.get("status") != "reversed"
    assert not line.get("reversal_id") and line.get("status") != "reversed"
    again = env["owner"].post(f"{API}/salary-v2/payments/{env['P3']['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST iter387 again"})
    assert again.status_code == 409 and "Edit" in again.text, again.text


def test_rejected_payout_is_not_reversed_and_reversed_is_not_rejected(env):
    r = env["owner"].post(f"{API}/salary-v2/payments/{env['P1']['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST iter387 no"})
    assert r.status_code == 409 and "Edit" in r.text, r.text
    first = env["first"]
    ok(first.post(f"{API}/checking/salary_payments/{env['P4']['id']}/open", json={"page_session_id": str(uuid.uuid4())}))
    r = first.post(f"{API}/checking/salary_payments/{env['P4']['id']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST iter387"})
    assert r.status_code == 409 and "reverse" in r.text, r.text
    line = env["P4"]["source_payment_id"]
    ok(first.post(f"{API}/checking/payments/{line}/open", json={"page_session_id": str(uuid.uuid4())}))
    r = first.post(f"{API}/checking/payments/{line}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST iter387"})
    assert r.status_code == 409, r.text


def test_edit_rejected_bank_payout_counts_again(env):
    paid = slip_paid()
    r = ok(env["owner"].put(f"{API}/salary-v2/payments/{env['P1']['id']}", json={"amount": 150, "payment_date": TODAY, "payment_mode": "bank",
                                                                               "bank_account_id": env["bank"], "correction_reason": "TEST iter387 fix"}))
    row = one("salary_payments", env["P1"]["id"])
    assert row["checked_status"] == "unchecked" and row["amount"] == 150 and row["revision"] == 2 and r["new_balance"] is not None
    assert one("payments", row["source_payment_id"])["checked_status"] == "unchecked"
    assert slip_paid() == round(paid + 150, 2)


def test_edit_rejected_cash_payout_takes_cash_again(env):
    start = wallet()
    ok(env["owner"].put(f"{API}/salary-v2/payments/{env['P2']['id']}", json={"amount": 40, "payment_date": TODAY, "payment_mode": "cash",
                                                                           "correction_reason": "TEST iter387 cash fix"}))
    leg = _db(lambda db: db.roznamcha_entries.find_one({"source_payment_id": env["P2"]["source_payment_id"]}, {"_id": 0}))
    assert not leg.get("source_rejected") and leg["amount"] == 40
    assert wallet() == start - 40
