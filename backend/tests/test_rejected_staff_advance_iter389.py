"""Iter 389: Phase 3 staff advance Rejected rule (ST7301, TEST staff 'TEST S1 Edit 29114109'; ~140 s, four 31 s reviews).

A1 bank advance (Rejected through its advance face), A2 cash advance (Rejected through its payments face), A3 advance + refund R3
(the advance's final Reject waits; the refund is Rejected: the advance is fully outstanding again), A4 advance + refund R4 + its reversal
RR4 (R4 cannot be Rejected while RR4 stands; RR4 Rejected: the refund stands again). One decision for the faces; cash back in the wallet;
a Rejected advance takes no refund."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
SLIP = "2a9e2889-3dab-454e-aea7-37a6ccc5fe80"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident):
    return _db(lambda db: db[coll].find_one({"id": ident}, {"_id": 0}))


def by(coll, query):
    return _db(lambda db: db[coll].find_one(query, {"_id": 0}))


def wallet():
    return one("roznamcha_wallets", WALLET)["current_balance"]


def look(person, picks):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
    time.sleep(31)


def reject(person, module, eid, words):
    return person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST iter389 {words}"})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    slip = one("salary_slips", SLIP)
    party = one("salary_staff", slip["staff_id"])["masters_party_id"]
    site = slip["site_costs"][0]["site_id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]

    def advance(amount, cash=False):
        body = {"advance_date": TODAY, "staff_party_id": party, "site_id": site, "amount": amount, "is_cash": cash, "purpose": "TEST iter389",
                **({"pay_from_wallet_id": WALLET} if cash else {"bank_account_id": bank})}
        return ok(owner.post(f"{API}/staff-advances", json=body))

    def refund(adv, amount):
        return ok(owner.post(f"{API}/staff-advances/{adv['advance']['id']}/settle", json={"settlement_date": TODAY, "amount": amount,
                  "settlement_type": "bank_refund", "bank_account_id": bank, "remarks": "TEST iter389 refund"}))

    fx = {"owner": owner, "party": party, "bank": bank, "wallet0": wallet()}
    fx["A1"], fx["A2"], fx["A3"], fx["A4"] = advance(300), advance(60, cash=True), advance(500), advance(400)
    fx["wallet1"] = wallet()
    fx["R3"], fx["R4"] = refund(fx["A3"], 200), refund(fx["A4"], 100)
    ok(owner.post(f"{API}/source-actions/staff_advances/{fx['A4']['advance']['id']}", json={"action": "reverse_settlement", "date": TODAY,
                  "reason": "TEST iter389 reverse refund", "target_id": fx["R4"]["settlement"]["id"]}))
    fx["RR4"] = by("payments", {"source_module": "staff_advance_refund_reversal", "reverses_payment_id": fx["R4"]["payment"]["id"]})
    picks = [("staff_advances", fx["A1"]["advance"]["id"]), ("payments", fx["A2"]["payment"]["id"]), ("staff_advances", fx["A3"]["advance"]["id"]),
             ("payments", fx["R3"]["payment"]["id"]), ("payments", fx["RR4"]["id"])]
    look(first, picks)
    fx["r4_first"] = reject(first, "payments", fx["R4"]["payment"]["id"], "refund with a live reversal")
    for module, eid in picks:
        ok(reject(first, module, eid, "first reject"))
    look(second, picks)
    for module, eid in picks:
        r = reject(second, module, eid, "final reject")
        if eid == fx["A3"]["advance"]["id"]:
            fx["a3_final"] = r
        else:
            ok(r)
    return fx


def test_one_decision_for_both_advance_faces(env):
    for key in ("A1", "A2"):
        adv, line = one("staff_advances", env[key]["advance"]["id"]), one("payments", env[key]["payment"]["id"])
        assert adv["checked_status"] == line["checked_status"] == "rejected"
    assert wallet() == env["wallet1"] + 60     # the cash advance is back in the wallet


def test_rejected_advance_counts_nowhere_and_takes_no_refund(env):
    owner = env["owner"]
    data = ok(owner.get(f"{API}/staff-advances", params={"staff_party_id": env["party"], "limit": 100}))
    listed = {a["id"]: a for a in data["advances"]}
    assert listed[env["A1"]["advance"]["id"]]["checked_status"] == "rejected"       # still in its list
    live = [a for a in data["advances"] if a.get("checked_status") != "rejected"]
    assert round(data["summary"]["amount"], 2) == round(sum(a["amount"] for a in live), 2)
    r = owner.post(f"{API}/staff-advances/{env['A1']['advance']['id']}/settle", json={"settlement_date": TODAY, "amount": 10,
                   "settlement_type": "bank_refund", "bank_account_id": env["bank"], "remarks": "TEST iter389"})
    assert r.status_code == 409 and "nayi entry" in r.text


def test_advance_with_a_refund_waits_and_rejected_refund_restores_it(env):
    assert env["a3_final"].status_code == 409 and "refund" in env["a3_final"].text
    a3 = one("staff_advances", env["A3"]["advance"]["id"])
    assert a3["checked_status"] == "flagged"                      # still at 2nd Opinion
    settlement = one("staff_advance_settlements", env["R3"]["settlement"]["id"])
    assert settlement["checked_status"] == "rejected" and one("payments", env["R3"]["payment"]["id"])["checked_status"] == "rejected"
    assert a3["settled_amount"] == 0 and a3["remaining_amount"] == 500 and a3["status"] == "outstanding"


def test_reversed_refund_not_rejected_and_rejected_reversal_brings_it_back(env):
    assert env["r4_first"].status_code == 409 and "reverse" in env["r4_first"].text
    rr4 = by("staff_advance_settlements", {"reverses_settlement_id": env["R4"]["settlement"]["id"]})
    assert rr4["checked_status"] == "rejected"
    a4 = one("staff_advances", env["A4"]["advance"]["id"])
    assert a4["settled_amount"] == 100 and a4["remaining_amount"] == 300
