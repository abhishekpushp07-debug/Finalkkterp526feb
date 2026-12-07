"""Phase 2.1b (owner 2026-12-07, Kharcha ka Ek Niyam §3): a Jama coming back is its own entry on the day it comes — minus kharcha that
day, money into the bank, baaki goes down; the jama itself never changes. Writes small TEST entries in ST7301 only."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, DAY, DB, card_nsc, ids, pay, s

BACK = "2026-12-07"


def card_on(site, day):
    t = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": day, "to_date": day}, timeout=200).json()
    return next(r["non_supplier_cost"] for r in t["site_table"] if r["site_id"] == site)


def refund(pid, bank, amount, day=BACK):
    return s().post(f"{BASE_URL}/api/payments/{pid}/deposit-refund",
                    json={"refund_date": day, "amount": amount, "bank_account_id": bank, "remarks": "TEST p21b wapsi"}, timeout=60)


def test_jama_comes_back_in_parts_and_never_more_than_given():
    sub, _, site, bank = ids()
    jama = pay(sub, "subcontractor", site, bank, amount=100, payment_purpose="deposit", deposit_kind="rent_deposit").json()["payment"]
    given_day, back_day = card_nsc(site), card_on(site, BACK)
    r = refund(jama["id"], bank, 40)
    assert r.status_code == 200, r.text[:300]
    back = r.json()["refund"]
    assert (back["amount"], back["source_module"], back["source_payment_id"], back["payment_date"]) == (-40, "deposit_refund", jama["id"], BACK)
    assert r.json()["position"]["left"] == 60
    assert abs(card_on(site, BACK) - back_day + 40) < 0.01        # minus kharcha on the day it comes back
    assert abs(card_nsc(site) - given_day) < 0.01                 # the day it was given does not change
    assert DB.payments.find_one({"id": jama["id"]}, {"_id": 0, "amount": 1, "refund_busy": 1}) == {"amount": 100}
    assert refund(jama["id"], bank, 61).status_code == 409        # more than baaki
    assert refund(jama["id"], bank, 10, day="2026-12-05").status_code == 400   # before the jama
    assert refund(jama["id"], bank, 60).status_code == 200
    assert refund(jama["id"], bank, 1).status_code == 409         # nothing left
    pos = s().get(f"{BASE_URL}/api/payments/{jama['id']}/deposit-position", timeout=60).json()
    assert (pos["amount"], pos["returned"], pos["left"], len(pos["refunds"])) == (100, 100, 0, 2)
    ledger = s().get(f"{BASE_URL}/api/ledgers/{sub}", params={"from_date": BACK, "to_date": BACK}, timeout=60).text
    assert "Jama wapas aaya" in ledger and "Kiraye ka jama" in ledger


def test_jama_with_money_back_stays_in_place():
    sub, _, site, bank = ids()
    jama = pay(sub, "subcontractor", site, bank, amount=30, payment_purpose="deposit", deposit_kind="emd").json()["payment"]
    assert refund(jama["id"], bank, 20).status_code == 200
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": sub, "party_type": "subcontractor",
            "bank_account_id": bank, "remarks": "TEST p21b edit", "correction_reason": "TEST p21b edit"}
    assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "amount": 15}, timeout=60).status_code == 409   # below money back
    assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "amount": 30, "payment_purpose": "advance"}, timeout=60).status_code == 409
    assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "amount": 25}, timeout=60).status_code == 200    # still covers it
    rev = s().post(f"{BASE_URL}/api/payments/{jama['id']}/reverse", json={"reversal_date": BACK, "reason": "TEST p21b reverse"}, timeout=60)
    assert rev.status_code == 409 and "wapas" in rev.json()["detail"]
    refunds = list(DB.payments.find({"source_payment_id": jama["id"], "source_module": "deposit_refund"}, {"_id": 0, "id": 1}))
    edit = s().put(f"{BASE_URL}/api/payments/{refunds[0]['id']}", json={**body, "amount": 5}, timeout=60)
    assert edit.status_code == 409                                     # a wapsi is corrected by Reject, not by edit


def test_only_a_jama_comes_back():
    sub, _, site, bank = ids()
    adv = pay(sub, "subcontractor", site, bank, amount=9, payment_purpose="advance").json()["payment"]
    assert refund(adv["id"], bank, 5).status_code == 409
    assert s().get(f"{BASE_URL}/api/payments/{adv['id']}/deposit-position", timeout=60).status_code == 409


def test_wallet_jama_comes_back_to_the_bank_and_then_stays():
    import pytest
    sub, _, site, bank = ids()
    wallets = s().get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60).json()["wallets"]
    wallet = next((w for w in wallets if w.get("active", True) and (w.get("balance") or w.get("current_balance") or 0) >= 20), None)
    if not wallet:
        pytest.skip("no ST7301 wallet with ₹20")
    body = {"wallet_id": wallet["id"], "site_id": site, "amount": 8, "entry_date": DAY, "payment_mode": "cash", "spend_type": "individual",
            "linked_party_id": sub, "remarks": "TEST p21b wallet jama", "payment_purpose": "deposit", "deposit_kind": "security"}
    r = s().post(f"{BASE_URL}/api/roznamcha/expense", json=body, timeout=60)
    assert r.status_code == 200, r.text[:300]
    payment = DB.payments.find_one({"source_wallet_expense_id": r.json()["expense_id"]}, {"_id": 0, "id": 1})
    assert refund(payment["id"], bank, 3).status_code == 200
    rev = s().post(f"{BASE_URL}/api/roznamcha/expenses/{r.json()['expense_id']}/reverse", json={"date": BACK, "reason": "TEST p21b"}, timeout=60)
    assert rev.status_code == 409 and "wapas" in rev.json()["detail"]
