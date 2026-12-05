"""Iter 386b (testing agent): extra P2 Edit / Rejected-rule checks on ST7301 TEST data.
Read-only checks on fixtures D1-D4 + fresh TEST deals for write tests (one 31 s Checking round)."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
D1, D2, D3, D4 = ("44378505-3641-4b2d-9026-f0cfcb496c98", "eca4a6a2-905a-4db7-a3bf-3db1336992b6",
                  "ac951a24-a5ec-427f-a7c3-8300e8c44f3f", "047ec4a1-70b8-47d7-840c-5c02a617cd05")
X2 = "cf9cdc19-6dee-409c-b379-e4e5a4efb38f"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def wallet_balance(wid):
    return _db(lambda db: db.roznamcha_wallets.find_one({"id": wid}, {"_id": 0, "current_balance": 1}))["current_balance"]


def rdoc(rid):
    return _db(lambda db: db.p2_receipts.find_one({"id": rid}, {"_id": 0}))


def ddoc(did):
    return _db(lambda db: db.p2_deals.find_one({"id": did}, {"_id": 0}))


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    checker = login_session("ST7301", "9111107303")
    wallet = ok(owner.get(f"{API}/p2/collection-options"))["wallets"][0]["id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    supplier = next(p["id"] for p in ok(owner.get(f"{API}/parties", params={"search": "TEST P9 P2 Supplier", "limit": 50}))["data"]
                    if p["name"] == "TEST P9 P2 Supplier")
    return {"owner": owner, "checker": checker, "wallet": wallet, "bank": bank, "supplier": supplier}


def new_deal(env, tag, bill=1000):
    return ok(env["owner"].post(f"{API}/p2/deals", json={"deal_date": TODAY, "counterparty_party_id": env["supplier"], "bill_amount": bill,
                                                         "commission_type": "PERCENT", "commission_rate_or_amount": 3,
                                                         "notes": f"TEST iter386b {tag}"}))["deal"]["id"]


def collect(env, deal_id, amount, mode="bank"):
    body = {"p2_deal_id": deal_id, "receipt_date": TODAY, "amount_received": amount, "mode": mode, "reference_no": f"TEST386b {uuid.uuid4().hex[:6]}",
            "remarks": "TEST iter386b", **({"cash_wallet_id": env["wallet"]} if mode == "cash" else {"bank_account_id": env["bank"]})}
    return ok(env["owner"].post(f"{API}/p2/receipts", json=body))["receipt"]["id"]


# --- fixtures (read only) ---
def test_fixture_rejected_collection_cannot_be_cancelled(env):
    rows = ok(env["owner"].get(f"{API}/p2/deals/{D1}"))["receipts"]
    c1 = next(r for r in rows if r.get("checked_status") == "rejected" and not r.get("reverses_receipt_id"))
    r = env["owner"].post(f"{API}/p2/receipts/{c1['id']}/cancel", json={"action": "cancel_collection", "date": TODAY, "reason": "TEST iter386b"})
    assert r.status_code == 409 and "Edit" in r.text, r.text


def test_fixture_cancel_rejected_collection_refused(env):
    c2 = rdoc(X2)["reverses_receipt_id"]
    assert not rdoc(c2).get("reversal_id")
    r = env["owner"].post(f"{API}/p2/receipts/{c2}/cancel", json={"action": "cancel_collection", "date": TODAY, "reason": "TEST iter386b"})
    assert r.status_code == 409 and "Edit" in r.text, r.text


def test_fixture_rejected_deal_no_new_collection(env):
    r = env["owner"].post(f"{API}/p2/receipts", json={"p2_deal_id": D4, "receipt_date": TODAY, "amount_received": 1, "mode": "bank",
                                                      "bank_account_id": env["bank"], "reference_no": "TEST386b"})
    assert r.status_code == 409, r.text


def test_fixture_dashboard_rejected_deal(env):
    dash = ok(env["owner"].get(f"{API}/p2/dashboard", params={"date_from": "2026-12-05", "date_to": "2026-12-05"}))
    row = next(d for d in dash["deals"] if d["id"] == D4)
    assert row["net_receivable"] == 0, row
    assert ddoc(D4)["received_total"] == 200
    d3 = ddoc(D3)
    assert d3["status"] != "CANCELLED"


def test_checker_403_on_put(env):
    body = {"deal_date": TODAY, "counterparty_party_id": env["supplier"], "bill_amount": 1000, "commission_type": "PERCENT",
            "commission_rate_or_amount": 3, "correction_reason": "TEST"}
    assert env["checker"].put(f"{API}/p2/deals/{D3}", json=body).status_code == 403
    assert env["checker"].put(f"{API}/p2/receipts/{X2}", json={"receipt_date": TODAY, "mode": "cash"}).status_code == 403


# --- fresh TEST deals (write) ---
def test_deal_edit_flat_and_guards(env):
    deal = new_deal(env, "E")
    collect(env, deal, 100)
    o = env["owner"]
    base = {"deal_date": TODAY, "counterparty_party_id": env["supplier"], "notes": "TEST iter386b E edited"}
    assert o.put(f"{API}/p2/deals/{deal}", json={**base, "bill_amount": 1000, "commission_type": "PERCENT", "commission_rate_or_amount": 101}).status_code == 400
    assert o.put(f"{API}/p2/deals/{deal}", json={**base, "bill_amount": 1000, "commission_type": "FLAT", "commission_rate_or_amount": 1001}).status_code == 400
    assert o.put(f"{API}/p2/deals/{deal}", json={**base, "bill_amount": 120, "commission_type": "FLAT", "commission_rate_or_amount": 30}).status_code == 409
    r = ok(o.put(f"{API}/p2/deals/{deal}", json={**base, "bill_amount": 2000, "commission_type": "FLAT", "commission_rate_or_amount": 50}))
    d = ddoc(deal)
    assert d["revision"] == 2 and d["checked_status"] == "unchecked" and d["net_receivable_amount"] == 1950 and d["commission_amount"] == 50
    post = _db(lambda db: db.p2_expenses.find_one({"p2_deal_id": deal, "source": "p2_commission"}, {"_id": 0}))
    assert post["amount"] == 50
    assert r["deal"]["revision"] == 2


def test_cancelled_deal_edit_409(env):
    deal = new_deal(env, "F")
    ok(env["owner"].post(f"{API}/p2/deals/{deal}/cancel", json={"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST iter386b cancel"}))
    r = env["owner"].put(f"{API}/p2/deals/{deal}", json={"deal_date": TODAY, "counterparty_party_id": env["supplier"], "bill_amount": 1000,
                                                       "commission_type": "PERCENT", "commission_rate_or_amount": 3})
    assert r.status_code == 409, r.text


def test_cash_edit_moves_wallet(env):
    deal = new_deal(env, "G")
    rid = collect(env, deal, 50, "cash")
    start = wallet_balance(env["wallet"])
    ok(env["owner"].put(f"{API}/p2/receipts/{rid}", json={"receipt_date": TODAY, "amount_received": 80, "mode": "cash",
                                                         "cash_wallet_id": env["wallet"], "remarks": "TEST iter386b cash edit"}))
    assert wallet_balance(env["wallet"]) == start + 30
    line = _db(lambda db: db.roznamcha_entries.find_one({"source_receipt_id": rid}, {"_id": 0}))
    assert line["amount"] == 80
    assert ddoc(deal)["received_total"] == 80 and rdoc(rid)["revision"] == 2


def test_cancelled_collection_and_live_cancel_edit_then_checking(env):
    deal = new_deal(env, "H")
    rid = collect(env, deal, 60)
    xid = ok(env["owner"].post(f"{API}/p2/receipts/{rid}/cancel",
                               json={"action": "cancel_collection", "date": TODAY, "reason": "TEST iter386b cancel"}))["receipt"]["id"]
    r = env["owner"].put(f"{API}/p2/receipts/{rid}", json={"receipt_date": TODAY, "amount_received": 60, "mode": "bank", "bank_account_id": env["bank"]})
    assert r.status_code == 409, r.text
    ok(env["owner"].put(f"{API}/p2/receipts/{xid}", json={"receipt_date": TODAY, "mode": "bank", "remarks": "TEST iter386b cancel reason edited"}))
    x = rdoc(xid)
    assert x["amount_received"] == -60 and x["revision"] == 2 and x["remarks"] == "TEST iter386b cancel reason edited"
    assert rdoc(rid)["reversal_id"] == xid and ddoc(deal)["received_total"] == 0
    # maker cannot pass his own edited deal; a cancelled collection cannot be Rejected
    sid_o, sid_c = str(uuid.uuid4()), str(uuid.uuid4())
    mo = env["owner"].post(f"{API}/checking/p2_deals/{deal}/open", json={"page_session_id": sid_o})
    ok(env["checker"].post(f"{API}/checking/p2_receipts/{rid}/open", json={"page_session_id": sid_c}))
    time.sleep(31)
    mv = env["owner"].post(f"{API}/checking/p2_deals/{deal}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST"})
    print("maker open", mo.status_code, mo.text[:200], "maker verify", mv.status_code, mv.text[:200])
    assert mo.status_code >= 400 or mv.status_code >= 400
    assert ddoc(deal)["checked_status"] != "checked"
    rv = env["checker"].post(f"{API}/checking/p2_receipts/{rid}/verify",
                             json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST iter386b reject cancelled"})
    assert rv.status_code == 409, rv.text
    assert rdoc(rid).get("checked_status") not in ("flagged", "rejected")
