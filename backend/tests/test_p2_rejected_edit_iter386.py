"""Iter 386: Phase 7 — P2 Rejected rule, Rejected cancel recovery and Edit of P2 deals / collections (ST7301 TEST data; ~75 s, two 31 s reviews).

A: deal with cash collection CA (to be Rejected) + bank collection BA. B: deal with cash collection CB cancelled by XB (XB to be Rejected).
C: deal (to be Rejected) with bank collection CC. After the final Rejects: CA's cash leaves the wallet, CB is live again, C's commission
is out while CC (money received) stays. Edit brings each back to Checking and its money follows."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def wallet_balance(wallet_id):
    return _db(lambda db: db.roznamcha_wallets.find_one({"id": wallet_id}, {"_id": 0, "current_balance": 1}))["current_balance"]


def deal_doc(deal_id):
    return _db(lambda db: db.p2_deals.find_one({"id": deal_id}, {"_id": 0}))


def receipt_doc(receipt_id):
    return _db(lambda db: db.p2_receipts.find_one({"id": receipt_id}, {"_id": 0}))


def leg(receipt_id):
    return _db(lambda db: db.roznamcha_entries.find_one({"source_receipt_id": receipt_id}, {"_id": 0}))


def decide(person, picks, words):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for module, eid in picks:
        r = ok(person.post(f"{API}/checking/{module}/{eid}/verify",
                           json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST iter386 {words}"}))
        assert r.get("checked_status") in ("flagged", "rejected"), r


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    wallet = ok(owner.get(f"{API}/p2/collection-options"))["wallets"][0]["id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    supplier = next(p["id"] for p in ok(owner.get(f"{API}/parties", params={"search": "TEST P9 P2 Supplier", "limit": 50}))["data"]
                    if p["name"] == "TEST P9 P2 Supplier")

    def deal(tag):
        return ok(owner.post(f"{API}/p2/deals", json={"deal_date": TODAY, "counterparty_party_id": supplier, "bill_amount": 1000,
                                                      "commission_type": "PERCENT", "commission_rate_or_amount": 3, "notes": f"TEST iter386 {tag}"}))["deal"]["id"]

    def collect(deal_id, amount, mode):
        body = {"p2_deal_id": deal_id, "receipt_date": TODAY, "amount_received": amount, "mode": mode, "reference_no": f"TEST386 {uuid.uuid4().hex[:6]}",
                "remarks": "TEST iter386", **({"cash_wallet_id": wallet} if mode == "cash" else {"bank_account_id": bank})}
        return ok(owner.post(f"{API}/p2/receipts", json=body))["receipt"]["id"]

    fx = {"owner": owner, "first": first, "wallet": wallet, "bank": bank, "supplier": supplier}
    fx["A"], fx["B"], fx["C"] = deal("A"), deal("B"), deal("C")
    fx["CA"], fx["BA"] = collect(fx["A"], 300, "cash"), collect(fx["A"], 200, "bank")
    fx["CB"] = collect(fx["B"], 100, "cash")
    fx["XB"] = ok(owner.post(f"{API}/p2/receipts/{fx['CB']}/cancel",
                             json={"action": "cancel_collection", "date": TODAY, "reason": "TEST iter386 cancel"}))["receipt"]["id"]
    fx["CC"] = collect(fx["C"], 100, "bank")
    fx["before_reject"] = wallet_balance(wallet)
    picks = [("p2_receipts", fx["CA"]), ("p2_receipts", fx["XB"]), ("p2_deals", fx["C"])]
    decide(first, picks, "first reject")
    decide(second, picks, "final reject")
    return fx


def test_rejected_cash_collection_leaves_wallet_and_deal(env):
    assert receipt_doc(env["CA"])["checked_status"] == "rejected"
    assert leg(env["CA"])["source_rejected"] is True
    assert wallet_balance(env["wallet"]) == env["before_reject"] - 300 + 100   # CA out, XB's debit out (CB live again)
    assert deal_doc(env["A"])["received_total"] == 200
    r = env["owner"].post(f"{API}/p2/receipts/{env['CA']}/cancel", json={"action": "cancel_collection", "date": TODAY, "reason": "TEST"})
    assert r.status_code == 409, r.text


def test_rejected_cancel_makes_collection_live(env):
    cb = receipt_doc(env["CB"])
    assert not cb.get("reversal_id") and deal_doc(env["B"])["received_total"] == 100
    assert leg(env["XB"])["source_rejected"] is True
    r = env["owner"].post(f"{API}/p2/receipts/{env['CB']}/cancel", json={"action": "cancel_collection", "date": TODAY, "reason": "TEST"})
    assert r.status_code == 409 and "Edit" in r.text, r.text


def test_rejected_deal_commission_out_collection_stays(env):
    posts = _db(lambda db: db.p2_expenses.find({"p2_deal_id": env["C"]}, {"_id": 0}).to_list(None))
    assert posts and all(p["checked_status"] == "rejected" for p in posts)
    assert deal_doc(env["C"])["received_total"] == 100
    dash = ok(env["owner"].get(f"{API}/p2/dashboard", params={"date_from": TODAY, "date_to": TODAY}))
    row = next(d for d in dash["deals"] if d["id"] == env["C"])
    assert row["net_receivable"] == 0


def test_edit_guards(env):
    owner = env["owner"]
    base = {"receipt_date": TODAY, "reference_no": "TEST386 g", "correction_reason": "TEST iter386 guard"}
    r = owner.put(f"{API}/p2/receipts/{env['BA']}", json={**base, "amount_received": 200, "mode": "cash", "cash_wallet_id": env["wallet"]})
    assert r.status_code == 409, r.text
    r = owner.put(f"{API}/p2/receipts/{env['BA']}", json={**base, "amount_received": 5000, "mode": "bank", "bank_account_id": env["bank"]})
    assert r.status_code == 400 and "Over-receipt" in r.text, r.text
    r = owner.put(f"{API}/p2/deals/{env['A']}", json={"deal_date": TODAY, "counterparty_party_id": env["supplier"], "bill_amount": 100,
                                                     "commission_type": "PERCENT", "commission_rate_or_amount": 3})
    assert r.status_code == 409, r.text
    checked = _db(lambda db: db.p2_receipts.find_one({"checked_status": "checked", "reversal_id": {"$in": [None, ""]},
                                                      "reverses_receipt_id": {"$in": [None, ""]}, "mode": {"$ne": "cash"}}, {"_id": 0}))
    if checked:
        co = _db(lambda db: db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        if checked["company_id"] == co:
            r = owner.put(f"{API}/p2/receipts/{checked['id']}", json={"receipt_date": checked["receipt_date"], "amount_received": checked["amount_received"],
                                                                     "mode": checked["mode"], "bank_account_id": checked.get("bank_account_id")})
            assert r.status_code == 400 and "reason" in r.text, r.text
    r = env["first"].put(f"{API}/p2/receipts/{env['BA']}", json={**base, "amount_received": 150, "mode": "bank", "bank_account_id": env["bank"]})
    assert r.status_code == 403, r.text


def test_edit_bank_collection(env):
    r = ok(env["owner"].put(f"{API}/p2/receipts/{env['BA']}", json={"receipt_date": TODAY, "amount_received": 150, "mode": "bank",
                                                                   "bank_account_id": env["bank"], "reference_no": "TEST386 edited"}))
    assert r["receipt"]["amount_received"] == 150 and r["receipt"]["revision"] == 2
    assert deal_doc(env["A"])["received_total"] == 150


def test_edit_rejected_cash_collection_brings_cash_back(env):
    start = wallet_balance(env["wallet"])
    r = ok(env["owner"].put(f"{API}/p2/receipts/{env['CA']}", json={"receipt_date": TODAY, "amount_received": 250, "mode": "cash",
                                                                   "cash_wallet_id": env["wallet"], "correction_reason": "TEST iter386 fix"}))
    doc = receipt_doc(env["CA"])
    assert doc["checked_status"] == "unchecked" and not doc.get("checked_by") and doc["amount_received"] == 250
    line = leg(env["CA"])
    assert not line.get("source_rejected") and line["amount"] == 250
    assert wallet_balance(env["wallet"]) == start + 250
    assert deal_doc(env["A"])["received_total"] == 400 and r["deal_status"]


def test_edit_rejected_cancel_cancels_again(env):
    start = wallet_balance(env["wallet"])
    ok(env["owner"].put(f"{API}/p2/receipts/{env['XB']}", json={"receipt_date": TODAY, "mode": "cash", "remarks": "TEST iter386 cancel was right",
                                                               "correction_reason": "TEST iter386 cancel again"}))
    assert receipt_doc(env["CB"])["reversal_id"] == env["XB"]
    xb = receipt_doc(env["XB"])
    assert xb["checked_status"] == "unchecked" and xb["amount_received"] == -100
    assert not leg(env["XB"]).get("source_rejected")
    assert wallet_balance(env["wallet"]) == start - 100
    assert deal_doc(env["B"])["received_total"] == 0


def test_edit_rejected_deal_brings_commission_back(env):
    r = ok(env["owner"].put(f"{API}/p2/deals/{env['C']}", json={"deal_date": TODAY, "counterparty_party_id": env["supplier"], "bill_amount": 2000,
                                                               "commission_type": "PERCENT", "commission_rate_or_amount": 3, "notes": "TEST iter386 C edited",
                                                               "correction_reason": "TEST iter386 deal fix"}))
    deal = deal_doc(env["C"])
    assert deal["checked_status"] == "unchecked" and deal["net_receivable_amount"] == 1940 and deal["revision"] == 2
    post = _db(lambda db: db.p2_expenses.find_one({"p2_deal_id": env["C"], "source": "p2_commission"}, {"_id": 0}))
    assert post["checked_status"] == "unchecked" and post["amount"] == 60 and not post.get("deal_rejected")
    assert deal["received_total"] == 100 and r["deal"]["commission_amount"] == 60
    history = _db(lambda db: db.audit_logs.find_one({"entity_id": env["C"], "action": "update"}, {"_id": 0}))
    assert history
