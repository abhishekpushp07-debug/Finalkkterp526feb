"""Iter 390 (T1 independent): Phase 3 salary family Rejected rule with NEW TEST data in ST7301 (~80 s, two 31 s reviews).

Salary payouts on slip G 'TEST S1 Plain 29153358': PC cash (Rejected via its payments face, then Edited), PB bank + reversal RB (RB Rejected
via its payments face -> PB live again, PB cannot be Rejected while reversed / reversed again).
Slip S 'TEST S2 OtherAdd 29114643' (unpaid): Rejected -> out of dues / CTC / register / staff ledger, no payout, Correct slip brings it back.
Staff advances: AC cash (Rejected via its advance face: cash back, out of summary, no settle); AB bank + refund RF (AB final Reject waits
while RF lives; RF Rejected -> AB outstanding again -> AB can now be final Rejected).
Pending / 2nd Opinion entries still count."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
G = "b51d1ef4-0add-47f9-b113-41ec9b29dc05"
S = "59bf7f71-0aa7-448f-abfd-bb377289629a"
X = "2a9e2889-3dab-454e-aea7-37a6ccc5fe80"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"
MONTH = "2026-10"
R = {}


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident):
    return _db(lambda db: db[coll].find_one({"id": ident}, {"_id": 0}))


def wallet():
    return one("roznamcha_wallets", WALLET)["current_balance"]


def verify(person, module, eid, status="rejected", words="TEST T1 iter390"):
    return person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True, "comment": words})


def look(person, picks):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
    time.sleep(31)


def kpis(owner, staff_id):
    return ok(owner.get(f"{API}/salary-v2/home-kpis", params={"staff_id": staff_id}))


def register_ids(owner, staff_id):
    rows = ok(owner.get(f"{API}/salary-v2/reports/salary-register", params={"month": MONTH, "staff_id": staff_id}))["sections"]["salary_slips"]
    return {r.get("source_id") for r in rows}


def ledger_due(owner, staff_id):
    return ok(owner.get(f"{API}/salary-v2/ledger/{staff_id}"))["summary"]["total_salary_due"]


def adv_list(owner, party):
    return ok(owner.get(f"{API}/staff-advances", params={"staff_party_id": party, "limit": 100}))


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    s = one("salary_slips", S)
    assert s.get("checked_status") not in ("rejected", "flagged") and not s.get("paid_amount"), "slip S must start live and unpaid"
    xs = one("salary_slips", X)
    party = one("salary_staff", xs["staff_id"])["masters_party_id"]
    site = xs["site_costs"][0]["site_id"]
    fx = {"owner": owner, "first": first, "second": second, "bank": bank, "s": s, "party": party}
    k = kpis(owner, s["staff_id"])
    fx.update(dues0=k["total_dues"], ctc0=k["cost_to_company"], reg0=register_ids(owner, s["staff_id"]), led0=ledger_due(owner, s["staff_id"]),
              adv0=adv_list(owner, party)["summary"])

    def pay(amount, mode):
        body = {"slip_id": G, "amount": amount, "payment_date": TODAY, "payment_mode": mode, "remarks": "TEST T1 iter390",
                **({"pay_from_wallet_id": WALLET} if mode == "cash" else {"bank_account_id": bank})}
        return ok(owner.post(f"{API}/salary-v2/payments", json=body))["payment"]

    def advance(amount, cash=False):
        body = {"advance_date": TODAY, "staff_party_id": party, "site_id": site, "amount": amount, "is_cash": cash, "purpose": "TEST T1 iter390",
                **({"pay_from_wallet_id": WALLET} if cash else {"bank_account_id": bank})}
        return ok(owner.post(f"{API}/staff-advances", json=body))

    if wallet() < 200:   # other ST7301 tests spend this TEST wallet: top it up with the admin's normal adjustment first
        ok(owner.post(f"{API}/roznamcha/adjustment", json={"wallet_id": WALLET, "entry_type": "CREDIT", "amount": 500, "entry_date": TODAY, "reason": "TEST T1 iter390 top-up"}))
    fx["w0"] = wallet()
    fx["PC"], fx["PB"] = pay(30, "cash"), pay(25, "bank")
    fx["RB"] = ok(owner.post(f"{API}/salary-v2/payments/{fx['PB']['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST T1 reverse"}))["reversal"]
    fx["AC"], fx["AB"] = advance(45, cash=True), advance(80)
    fx["RF"] = ok(owner.post(f"{API}/staff-advances/{fx['AB']['advance']['id']}/settle", json={"settlement_date": TODAY, "amount": 30,
                  "settlement_type": "bank_refund", "bank_account_id": bank, "remarks": "TEST T1 refund"}))
    fx["w1"], fx["paid1"] = wallet(), one("salary_slips", G)["paid_amount"]
    fx["adv1"] = adv_list(owner, party)["summary"]
    picks = [("payments", fx["PC"]["source_payment_id"]), ("payments", fx["RB"]["source_payment_id"]), ("salary_slips", S),
             ("staff_advances", fx["AC"]["advance"]["id"]), ("staff_advances", fx["AB"]["advance"]["id"]), ("payments", fx["RF"]["payment"]["id"]),
             ("salary_payments", fx["PB"]["id"])]
    look(first, picks)
    fx["pb_first"] = verify(first, "salary_payments", fx["PB"]["id"])
    for module, eid in picks[:-1]:
        ok(verify(first, module, eid, words="TEST T1 iter390 first reject"))
    # 2nd Opinion state snapshot (still counts)
    k = kpis(owner, s["staff_id"])
    fx.update(dues_mid=k["total_dues"], paid_mid=one("salary_slips", G)["paid_amount"], w_mid=wallet(),
              pc_mid=(one("salary_payments", fx["PC"]["id"])["checked_status"], one("payments", fx["PC"]["source_payment_id"])["checked_status"]))
    look(second, picks[:-1])
    fx["ab_wait"] = verify(second, "staff_advances", fx["AB"]["advance"]["id"])
    for module, eid in picks[:4] + [picks[5]]:
        ok(verify(second, module, eid, words="TEST T1 iter390 final reject"))
    fx["ab_final"] = verify(second, "staff_advances", fx["AB"]["advance"]["id"])
    R.update(PC=fx["PC"]["id"], PB=fx["PB"]["id"], RB=fx["RB"]["id"], AC=fx["AC"]["advance"]["id"], AB=fx["AB"]["advance"]["id"], S=S)
    print("T1 ids:", R)
    return fx


# Second opinion: first reject flags both faces, entries still count
def test_second_opinion_still_counts(env):
    assert env["pc_mid"][0] == env["pc_mid"][1] and env["pc_mid"][0] not in ("rejected", "unchecked", "checked"), env["pc_mid"]
    assert env["dues_mid"] == env["dues0"]
    assert env["paid_mid"] == env["paid1"] and env["w_mid"] == env["w1"]


# Payout faces: one decision, slip recount, wallet back, PB reversed cannot be rejected
def test_payout_faces_and_recount(env):
    assert env["pb_first"].status_code == 409 and "reverse" in env["pb_first"].text
    for key in ("PC", "RB"):
        row = one("salary_payments", env[key]["id"])
        assert row["checked_status"] == one("payments", row["source_payment_id"])["checked_status"] == "rejected", key
    assert one("salary_slips", G)["paid_amount"] == round(env["paid1"] - 30 + 25, 2)
    assert wallet() == round(env["w1"] + 30 + 45, 2)
    pb = one("salary_payments", env["PB"]["id"])
    assert not pb.get("reversal_id") and pb.get("status") != "reversed"
    assert not one("payments", pb["source_payment_id"]).get("reversal_id")


def test_rejected_payouts_not_reversible(env):
    for key in ("PC", "PB"):
        r = env["owner"].post(f"{API}/salary-v2/payments/{env[key]['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST T1 no"})
        assert r.status_code == 409 and "Edit" in r.text, (key, r.text)


# Slip rejected: counts nowhere, no payout
def test_rejected_slip_counts_nowhere(env):
    owner, s = env["owner"], env["s"]
    listed = {x["id"]: x for x in ok(owner.get(f"{API}/salary-v2/slips", params={"month": MONTH, "staff_id": s["staff_id"], "limit": 200}))["slips"]}
    assert listed[S]["checked_status"] == "rejected"
    k = kpis(owner, s["staff_id"])
    assert round(env["dues0"] - k["total_dues"], 2) == round(s["net_salary"], 2)
    assert k["cost_to_company"] < env["ctc0"], (k["cost_to_company"], env["ctc0"])
    assert S in env["reg0"] and S not in register_ids(owner, s["staff_id"])
    assert round(env["led0"] - ledger_due(owner, s["staff_id"]), 2) == round(s["net_salary"], 2)
    r = owner.post(f"{API}/salary-v2/payments", json={"slip_id": S, "amount": 10, "payment_date": TODAY, "payment_mode": "bank",
                                                     "bank_account_id": env["bank"], "remarks": "TEST T1"})
    assert r.status_code == 409 and "Correct" in r.text, r.text


# Advances
def test_rejected_cash_advance(env):
    owner, ac = env["owner"], env["AC"]["advance"]["id"]
    assert one("staff_advances", ac)["checked_status"] == one("payments", env["AC"]["advance"]["source_payment_id"])["checked_status"] == "rejected"
    data = adv_list(owner, env["party"])
    assert ac in {a["id"] for a in data["advances"]}
    r = owner.post(f"{API}/staff-advances/{ac}/settle", json={"settlement_date": TODAY, "amount": 5, "settlement_type": "bank_refund",
                                                              "bank_account_id": env["bank"], "remarks": "TEST T1 no"})
    assert r.status_code == 409, r.text


def test_advance_waits_for_refund_then_rejects(env):
    assert env["ab_wait"].status_code == 409, env["ab_wait"].text
    st = one("staff_advance_settlements", env["RF"]["settlement"]["id"])
    assert st["checked_status"] == "rejected"
    ab = one("staff_advances", env["AB"]["advance"]["id"])
    assert ab["settled_amount"] == 0 and ab["remaining_amount"] == 80
    assert env["ab_final"].status_code == 200, env["ab_final"].text
    summary = adv_list(env["owner"], env["party"])["summary"]
    assert summary["amount"] == env["adv0"]["amount"] and summary["remaining"] == env["adv0"]["remaining"], (summary, env["adv0"])


# Edit / Correct bring entries back
def test_edit_rejected_cash_payout(env):
    owner = env["owner"]
    paid, w = one("salary_slips", G)["paid_amount"], wallet()
    ok(owner.put(f"{API}/salary-v2/payments/{env['PC']['id']}", json={"amount": 35, "payment_date": TODAY, "payment_mode": "cash",
                                                                    "correction_reason": "TEST T1 edit"}))
    row = one("salary_payments", env["PC"]["id"])
    assert row["checked_status"] == one("payments", row["source_payment_id"])["checked_status"] == "unchecked"
    assert one("salary_slips", G)["paid_amount"] == round(paid + 35, 2)
    assert wallet() == round(w - 35, 2)


def test_correct_slip_back(env):
    owner, s = env["owner"], env["s"]
    ok(owner.put(f"{API}/salary-v2/slips/{S}", json={"remarks": "TEST T1 correct", "correction_reason": "TEST T1 correct"}))
    assert one("salary_slips", S)["checked_status"] == "unchecked"
    k = kpis(owner, s["staff_id"])
    assert k["total_dues"] == env["dues0"] and k["cost_to_company"] == env["ctc0"]
    assert S in register_ids(owner, s["staff_id"]) and ledger_due(owner, s["staff_id"]) == env["led0"]
