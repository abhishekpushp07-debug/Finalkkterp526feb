"""Owner rules 2026-11-27: no cash from the Payment page; a common person can lend in cash (Factory wallet) or into a bank."""
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER = "WA2606", "9111102606"
TODAY = time.strftime("%Y-%m-%d")


@pytest.fixture(scope="module")
def w():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        wallet = await raw_db.roznamcha_wallets.find_one({"company_id": cid, "is_factory_cash": True}, {"_id": 0})
        bank = await raw_db.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
        site = await raw_db.sites.find_one({"company_id": cid, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1})
        return {"cid": cid, "wallet": wallet, "bank": bank["id"], "site": site["id"],
                "h": {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def balance(w):
    async def total():
        rows = await raw_db.roznamcha_entries.aggregate([{"$match": {"company_id": w["cid"], "wallet_id": w["wallet"]["id"]}},
            {"$group": {"_id": None, "n": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}}]).to_list(1)
        return round(rows[0]["n"], 2) if rows else 0
    return w["run"](total())


def new_lender(w, tag):
    r = w["call"]("POST", "/parties", json={"party_type": "lender", "name": f"TEST281 {tag} {time.time_ns()}", "phone": "",
                                             "opening_balance": 0, "opening_balance_type": "cr", "item_category_ids": [], "bank_accounts": []})
    assert r.status_code == 200, r.text
    return r.json()["party"]


def new_loan(w, lender):
    lenders = w["call"]("GET", "/loans-v2/lenders").json()["parties"]
    assert any(p["id"] == lender["id"] for p in lenders), "new lender must be offered in Create Loan"
    r = w["call"]("POST", "/loans-v2", json={"lender_type": "PARTY", "lender_party_id": lender["id"], "start_date": TODAY,
                                             "principal_amount": 100000, "interest_rate": 12, "principal_basis": "drawdowns"})
    assert r.status_code == 200, r.text
    return r.json()["loan"]


def test_payment_page_refuses_cash(w):
    party = w["run"](raw_db.parties.find_one({"company_id": w["cid"], "party_type": "supplier", "status": "active"}, {"_id": 0, "id": 1}))
    body = {"payment_date": TODAY, "payment_type": "supplier_payment", "site_id": w["site"], "party_id": party["id"],
            "party_type": "supplier", "is_cash": True, "amount": 10, "bill_references": []}
    r = w["call"]("POST", "/payments", json=body)
    assert r.status_code == 409 and "Wallet" in r.json()["detail"], r.text
    advance = w["call"]("POST", "/payments", json={**body, "payment_type": "staff_advance", "party_type": "staff"})
    assert advance.status_code == 409, advance.text   # staff advance through the Payment page is refused in cash too
    bank_pay = w["run"](raw_db.payments.find_one({"company_id": w["cid"], "is_cash": {"$ne": True}, "source_module": None,
                                                 "amount": {"$gt": 0}, "bank_account_id": {"$type": "string"}}, {"_id": 0}))
    if not bank_pay:
        pytest.skip("no plain bank payment to try the edit rule on")
    edit = {k: bank_pay.get(k) for k in ("payment_date", "payment_type", "site_id", "party_id", "party_type", "amount", "reference_no", "remarks")}
    r = w["call"]("PUT", f"/payments/{bank_pay['id']}", json={**edit, "is_cash": True, "bank_account_id": None,
                                                             "bill_references": bank_pay.get("bill_references") or [], "correction_reason": "TEST281 try cash"})
    assert r.status_code == 409 and "Wallet" in r.json()["detail"], r.text
    after = w["run"](raw_db.payments.find_one({"company_id": w["cid"], "id": bank_pay["id"]}, {"_id": 0, "is_cash": 1, "updated_at": 1}))
    assert not after.get("is_cash") and after.get("updated_at") == bank_pay.get("updated_at")


def test_cash_loan_goes_into_factory_wallet_and_can_be_reversed(w):
    loan = new_loan(w, new_lender(w, "Cash Lender"))
    start = balance(w)
    both = w["call"]("POST", f"/loans-v2/{loan['id']}/disbursements", json={"date": TODAY, "amount": 1000, "is_cash": True, "bank_account_id": w["bank"]})
    assert both.status_code == 400, both.text
    r = w["call"]("POST", f"/loans-v2/{loan['id']}/disbursements", json={"date": TODAY, "amount": 1000, "is_cash": True, "remarks": "TEST281 cash"})
    assert r.status_code == 200, r.text
    draw = r.json()["disbursement"]
    assert draw["is_cash"] and draw["cash_wallet_id"] == w["wallet"]["id"] and not draw.get("bank_account_id")
    assert balance(w) == round(start + 1000, 2)
    leg = w["run"](raw_db.roznamcha_entries.find_one({"company_id": w["cid"], "id": draw["cash_wallet_entry_id"]}, {"_id": 0}))
    assert leg["entry_type"] == "CREDIT" and leg["sub_type"] == "LOAN_CASH_RECEIPT" and leg["source_loan_disbursement_id"] == draw["id"]
    pos = w["call"]("GET", f"/loans-v2/{loan['id']}/position").json()
    assert pos["stats"]["principal_outstanding"] == 1000
    rev = w["call"]("POST", f"/source-actions/loans_v2/{loan['id']}", json={"action": "reverse_drawdown", "date": TODAY,
                                                                          "reason": "TEST281 galti se", "target_id": draw["id"]})
    assert rev.status_code == 200, rev.text
    assert balance(w) == start
    assert w["call"]("GET", f"/loans-v2/{loan['id']}/position").json()["stats"]["principal_outstanding"] == 0


def test_person_lends_in_cash_and_bank_and_gets_a_ledger(w):
    lender = new_lender(w, "Bank+Cash Lender")
    loan = new_loan(w, lender)
    start = balance(w)
    assert w["call"]("POST", f"/loans-v2/{loan['id']}/disbursements", json={"date": TODAY, "amount": 2000, "bank_account_id": w["bank"]}).status_code == 200
    assert w["call"]("POST", f"/loans-v2/{loan['id']}/disbursements", json={"date": TODAY, "amount": 500, "is_cash": True}).status_code == 200
    pay = w["call"]("POST", f"/loans-v2/{loan['id']}/payments", json={"date": TODAY, "amount_total": 100, "allocation_principal": 100,
                                                                     "allocation_interest": 0, "remarks": "TEST281 cash kisht"})
    assert pay.status_code == 200, pay.text
    assert balance(w) == round(start + 500 - 100, 2)
    led = w["call"]("GET", f"/ledgers/{lender['id']}").json()
    texts = [e.get("description") or e.get("narration") or e.get("text") or "" for e in led["entries"]]
    assert any("cash, Factory wallet" in t for t in texts), texts
    assert led["summary"]["principal_outstanding"] == 2400
    assert led["summary"]["principal_received"] == 2500
