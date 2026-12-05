"""T1 iter392: independent Phase 3 loans Rejected-rule tests (ST7301 LOAN00001, new TEST data, remarks 'TEST T2'; two 31 s reviews).

Faces are crossed between rounds (first reject on one face, final reject on the other) to prove ONE decision per repayment.
A bank repayment, B cash repayment, C repayment + reversal RC, D bank drawdown, E drawdown funding later principal repayment F."""
import json
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"
TAG = "TEST T2 iter392"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident):
    return _db(lambda db: db[coll].find_one({"id": ident}, {"_id": 0}))


def snapshot(owner, bank, lender):
    """Every place a loan entry can count: loan stats, lender ledger, bank book, cash book, wallet."""
    return {"stats": ok(owner.get(f"{API}/loans-v2/{LOAN}"))["stats"],
            "ledger": json.dumps(ok(owner.get(f"{API}/ledgers/{lender}", params={"from_date": TODAY, "to_date": TODAY}))),
            "bank": ok(owner.get(f"{API}/source-reports/bank-book", params={"bank_account_id": bank, "from_date": TODAY, "to_date": TODAY})),
            "cash": owner.get(f"{API}/detailed-reports/roznamcha", params={"date_from": TODAY, "date_to": TODAY}),
            "wallet": one("roznamcha_wallets", WALLET)["current_balance"]}


def verify(person, module, eid, words):
    return person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"{TAG} {words}"})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    lender = ok(owner.get(f"{API}/loans-v2/{LOAN}"))["lender_party_id"] if "lender_party_id" in owner.get(f"{API}/loans-v2/{LOAN}").json() else None
    lender = lender or (owner.get(f"{API}/loans-v2/{LOAN}").json().get("loan") or {}).get("lender_party_id")

    def pay(amount, cash=False, principal=0):
        return ok(owner.post(f"{API}/loans-v2/{LOAN}/payments", json={"date": TODAY, "amount_total": amount, "allocation_interest": amount - principal,
                  "allocation_principal": principal, **({"pay_from_wallet_id": WALLET} if cash else {"bank_account_id": bank}), "remarks": TAG}))["payment"]

    def draw(amount):
        return ok(owner.post(f"{API}/loans-v2/{LOAN}/disbursements", json={"date": TODAY, "amount": amount, "bank_account_id": bank, "remarks": TAG}))["disbursement"]

    fx = {"owner": owner, "bank": bank, "lender": lender, "wallet_start": one("roznamcha_wallets", WALLET)["current_balance"]}
    fx["before"] = snapshot(owner, bank, lender)
    fx["A"], fx["B"], fx["C"] = pay(17), pay(13, cash=True), pay(19)
    fx["RC"] = ok(owner.post(f"{API}/loans-v2/{LOAN}/payments/{fx['C']['id']}/reverse", json={"date": TODAY, "reason": f"{TAG} reverse"}))["payment"]
    fx["D"] = draw(40)
    fx["E"] = draw(60)
    out = fx["before"]["stats"]["principal_outstanding"]
    fx["F"] = pay(60 + out, principal=60 + out)
    fx["made"] = snapshot(owner, bank, lender)
    a_line, b_line = fx["A"]["source_payment_id"], fx["B"]["source_payment_id"]
    rounds = {first: [("payments", a_line), ("loan_payments_v2", fx["B"]["id"]), ("loan_payments_v2", fx["RC"]["id"]),
                      ("loan_disbursements_v2", fx["D"]["id"]), ("loan_disbursements_v2", fx["E"]["id"])],
              second: [("loan_payments_v2", fx["A"]["id"]), ("payments", b_line), ("payments", fx["RC"]["source_payment_id"]) if fx["RC"].get("source_payment_id") else ("loan_payments_v2", fx["RC"]["id"]),
                       ("loan_disbursements_v2", fx["D"]["id"]), ("loan_disbursements_v2", fx["E"]["id"])]}
    fx["results"] = {}
    for person, words in ((first, "first reject"), (second, "final reject")):
        sid = str(uuid.uuid4())
        extra = [("loan_payments_v2", fx["C"]["id"]), ("payments", fx["C"]["source_payment_id"])] if person is first else []
        for module, eid in rounds[person] + extra:
            ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
        time.sleep(31)
        if person is first:
            fx["c_reject_loan"] = verify(person, "loan_payments_v2", fx["C"]["id"], "reversed repayment loan face")
            fx["c_reject_line"] = verify(person, "payments", fx["C"]["source_payment_id"], "reversed repayment line face")
        for module, eid in rounds[person]:
            fx["results"][(words, eid)] = verify(person, module, eid, words)
        if person is first:
            fx["flagged"] = snapshot(owner, bank, lender)
    fx["after"] = snapshot(owner, bank, lender)
    return fx


def test_round_results(env):
    bad = {k: (r.status_code, r.text[:200]) for k, r in env["results"].items() if r.status_code != 200 and k != ("final reject", env["E"]["id"])}
    assert not bad, bad


def test_second_opinion_still_counts(env):
    made, fl = env["made"], env["flagged"]
    assert fl["stats"]["interest_paid_total"] == made["stats"]["interest_paid_total"]
    assert fl["stats"]["principal_disbursed"] == made["stats"]["principal_disbursed"]
    for key in ("A", "B", "D"):
        ev = one("loan_payments_v2" if key != "D" else "loan_disbursements_v2", env[key]["id"])
        assert ev["checked_status"] == "rejected"


def test_one_decision_across_faces(env):
    for key in ("A", "B"):
        event, line = one("loan_payments_v2", env[key]["id"]), one("payments", env[key]["source_payment_id"])
        assert event["checked_status"] == line["checked_status"] == "rejected", (key, event["checked_status"], line["checked_status"])


def test_rejected_repayments_out_of_loan_stats_and_drawdown_out(env):
    made, now = env["made"]["stats"], env["after"]["stats"]
    # A 17 + B 13 out; C 19 back (RC rejected) -> interest net change = -30 + 19 = -11 vs made (made had C reversed)
    assert round(made["interest_paid_total"] - now["interest_paid_total"], 2) == 11, (made["interest_paid_total"], now["interest_paid_total"])
    assert round(made["principal_disbursed"] - now["principal_disbursed"], 2) == 40


def test_rejected_out_of_lender_ledger_and_bank_book(env):
    made, now = env["made"], env["after"]
    for ident in (env["A"]["id"], env["B"]["id"], env["D"]["id"]):
        assert ident in made["ledger"], f"{ident} not in ledger before reject"
        assert ident not in now["ledger"], f"{ident} still in lender ledger after reject"
    bank_made, bank_now = json.dumps(made["bank"]), json.dumps(now["bank"])
    for ident in (env["A"]["id"], env["D"]["id"]):
        assert ident in bank_made or env["A"]["source_payment_id"] in bank_made
    assert env["D"]["id"] not in bank_now and env["A"]["source_payment_id"] not in bank_now and env["A"]["id"] not in bank_now
    # bank: A 17 back (+17), D 40 out (-40), C 19 now stands again (-19) => -42
    assert round(now["bank"]["total_balance"] - made["bank"]["total_balance"], 2) == -42


def test_rejected_cash_repayment_back_in_wallet_and_cash_book(env):
    assert round(env["made"]["wallet"] - env["wallet_start"], 2) == -13
    assert env["after"]["wallet"] == env["wallet_start"]
    if env["made"]["cash"].status_code == 200 and env["B"]["source_payment_id"] in env["made"]["cash"].text:
        assert env["B"]["source_payment_id"] not in env["after"]["cash"].text


def test_reversed_repayment_cannot_be_rejected(env):
    for r in (env["c_reject_loan"], env["c_reject_line"]):
        assert r.status_code == 409 and "reverse" in r.text.lower(), r.text[:200]
    assert one("loan_payments_v2", env["C"]["id"]).get("checked_status", "unchecked") != "rejected"


def test_rejected_reversal_original_stands_and_no_new_reverse(env):
    assert one("loan_payments_v2", env["RC"]["id"])["checked_status"] == "rejected"
    r = env["owner"].post(f"{API}/loans-v2/{LOAN}/payments/{env['C']['id']}/reverse", json={"date": TODAY, "reason": f"{TAG} again"})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:200]


def test_rejected_repayment_cannot_be_reversed(env):
    r = env["owner"].post(f"{API}/loans-v2/{LOAN}/payments/{env['B']['id']}/reverse", json={"date": TODAY, "reason": f"{TAG} rejected"})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:200]


def test_timeline_drawdown_final_reject_refused(env):
    r = env["results"][("final reject", env["E"]["id"])]
    assert r.status_code == 409 and "rukta" in r.text, r.text[:200]
    assert one("loan_disbursements_v2", env["E"]["id"])["checked_status"] == "flagged"


def test_edit_rejected_repayment_brings_it_back(env):
    owner, a = env["owner"], env["A"]
    base = ok(owner.get(f"{API}/loans-v2/{LOAN}"))["stats"]["interest_paid_total"]
    r = owner.put(f"{API}/loans-v2/{LOAN}/payments/{a['id']}", json={"date": TODAY, "amount_total": 23, "allocation_interest": 23, "allocation_principal": 0,
                  "bank_account_id": env["bank"], "remarks": f"{TAG} edit", "correction_reason": f"{TAG} fix"})
    assert r.status_code == 200, r.text[:300]
    assert one("loan_payments_v2", a["id"])["checked_status"] == "unchecked"
    assert one("payments", a["source_payment_id"])["checked_status"] == "unchecked"
    assert round(ok(owner.get(f"{API}/loans-v2/{LOAN}"))["stats"]["interest_paid_total"] - base, 2) == 23
    print("KEEP_IDS", {k: env[k]["id"] for k in ("A", "B", "C", "RC", "D", "E", "F")})
