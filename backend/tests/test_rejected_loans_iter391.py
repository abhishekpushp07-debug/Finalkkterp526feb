"""Iter 391: Phase 3 loans Rejected rule (ST7301 LOAN00001, new loan contract, TEST data; ~75 s, two 31 s reviews).

P1 bank repayment (Rejected through its loan face), P2 cash repayment (Rejected through its payments face), P3 repayment + its reversal R3
(P3 cannot be Rejected while R3 stands; R3 Rejected: P3 stands again and is fixed by Edit, not a new reverse), D2 bank drawdown (Rejected:
principal out), D3 drawdown funding a later principal repayment (its final Reject waits: the timeline would break)."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident):
    return _db(lambda db: db[coll].find_one({"id": ident}, {"_id": 0}))


def stats(owner):
    return ok(owner.get(f"{API}/loans-v2/{LOAN}"))["stats"]


def verify(person, module, eid, words):
    return person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST iter391 {words}"})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]

    def pay(amount, cash=False, principal=0):
        return ok(owner.post(f"{API}/loans-v2/{LOAN}/payments", json={"date": TODAY, "amount_total": amount, "allocation_interest": amount - principal,
                  "allocation_principal": principal, **({"pay_from_wallet_id": WALLET} if cash else {"bank_account_id": bank}), "remarks": "TEST iter391"}))["payment"]

    def draw(amount):
        return ok(owner.post(f"{API}/loans-v2/{LOAN}/disbursements", json={"date": TODAY, "amount": amount, "bank_account_id": bank, "remarks": "TEST iter391"}))["disbursement"]

    fx = {"owner": owner, "bank": bank, "before": stats(owner)}
    fx["P1"], fx["P2"], fx["P3"] = pay(20), pay(15, cash=True), pay(25)
    fx["R3"] = ok(owner.post(f"{API}/loans-v2/{LOAN}/payments/{fx['P3']['id']}/reverse", json={"date": TODAY, "reason": "TEST iter391 reverse"}))["payment"]
    fx["D2"] = draw(30)
    fx["D3"] = draw(100)
    fx["P4"] = pay(100 + fx["before"]["principal_outstanding"], principal=100 + fx["before"]["principal_outstanding"])   # repays D3 (D2 stays owed)
    fx["mid"], fx["wallet0"] = stats(owner), one("roznamcha_wallets", WALLET)["current_balance"]
    picks = [("loan_payments_v2", fx["P1"]["id"]), ("payments", fx["P2"]["source_payment_id"]), ("loan_payments_v2", fx["R3"]["id"]),
             ("loan_disbursements_v2", fx["D2"]["id"]), ("loan_disbursements_v2", fx["D3"]["id"])]
    for person, words in ((first, "first reject"), (second, "final reject")):
        sid = str(uuid.uuid4())
        for module, eid in picks + [("loan_payments_v2", fx["P3"]["id"])]:
            ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
        time.sleep(31)
        if person is first:
            fx["p3_reject"] = verify(person, "loan_payments_v2", fx["P3"]["id"], "reversed repayment")
        for module, eid in picks:
            r = verify(person, module, eid, words)
            if eid == fx["D3"]["id"] and person is second:
                fx["d3_final"] = r
            else:
                ok(r)
    return fx


def test_one_decision_for_both_repayment_faces(env):
    for key in ("P1", "P2"):
        event, line = one("loan_payments_v2", env[key]["id"]), one("payments", env[key]["source_payment_id"])
        assert event["checked_status"] == line["checked_status"] == "rejected"
    assert one("roznamcha_wallets", WALLET)["current_balance"] == round(env["wallet0"] + 15, 2)   # cash repayment back in the wallet


def test_rejected_entries_count_nowhere_in_the_loan(env):
    now, mid = stats(env["owner"]), env["mid"]
    assert round(mid["interest_paid_total"] - now["interest_paid_total"], 2) == 10       # P1 20 + P2 15 out; P3 25 stands again (R3 Rejected)
    assert round(mid["principal_disbursed"] - now["principal_disbursed"], 2) == 30        # D2 out


def test_reversed_repayment_not_rejected_and_rejected_reversal_brings_it_back(env):
    owner = env["owner"]
    assert env["p3_reject"].status_code == 409 and "reverse" in env["p3_reject"].text
    again = owner.post(f"{API}/loans-v2/{LOAN}/payments/{env['P3']['id']}/reverse", json={"date": TODAY, "reason": "TEST iter391 again"})
    assert again.status_code == 409 and "Edit" in again.text
    rejected = owner.post(f"{API}/loans-v2/{LOAN}/payments/{env['P1']['id']}/reverse", json={"date": TODAY, "reason": "TEST iter391 rejected"})
    assert rejected.status_code == 409 and "Edit" in rejected.text


def test_drawdown_that_funds_a_later_repayment_waits(env):
    assert env["d3_final"].status_code == 409 and "rukta" in env["d3_final"].text
    assert one("loan_disbursements_v2", env["D3"]["id"])["checked_status"] == "flagged"


def test_edit_of_a_rejected_repayment_brings_it_back(env):
    owner, p1 = env["owner"], env["P1"]
    r = owner.put(f"{API}/loans-v2/{LOAN}/payments/{p1['id']}", json={"date": TODAY, "amount_total": 22, "allocation_interest": 22, "allocation_principal": 0,
                                                                      "bank_account_id": env["bank"], "remarks": "TEST iter391 edit", "correction_reason": "TEST iter391 fix"})
    assert r.status_code == 200, r.text
    assert one("loan_payments_v2", p1["id"])["checked_status"] == "unchecked" and one("payments", p1["source_payment_id"])["checked_status"] == "unchecked"
    before = env["mid"]["interest_paid_total"] - 10
    assert round(stats(owner)["interest_paid_total"] - before, 2) == 22
