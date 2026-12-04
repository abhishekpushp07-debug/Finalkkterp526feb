"""Iter 379: Phase 6 — Edit of a loan repayment (ST7301 LOAN00001, new loan contract; makes a small TEST repayment, edits it,
then reverses it so the loan is where it was; ~10 s)."""
import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
DAY = "2026-12-05"


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    banks = owner.get(f"{API}/bank-accounts").json()
    bank = next(b["id"] for b in banks.get("accounts") or banks.get("bank_accounts") or [] if (b.get("status") or "active") == "active")
    r = owner.post(f"{API}/loans-v2/{LOAN}/payments", json={"date": DAY, "amount_total": 10, "allocation_interest": 10, "allocation_principal": 0,
                                                            "bank_account_id": bank, "remarks": "TEST loan edit"})
    assert r.status_code == 200, r.text
    return {"owner": owner, "bank": bank, "pay": r.json()["payment"]}


def body(env, **change):
    return {"date": DAY, "amount_total": 10, "allocation_interest": 10, "allocation_principal": 0, "bank_account_id": env["bank"], "remarks": "TEST loan edit", **change}


def test_edit_changes_repayment_and_payment_line(env):
    owner, pay = env["owner"], env["pay"]
    r = owner.put(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}", json=body(env, amount_total=12, allocation_interest=12))
    assert r.status_code == 200, r.text
    rows = owner.get(f"{API}/loans-v2/{LOAN}/payments").json()["payments"]
    assert next(p for p in rows if p["id"] == pay["id"])["amount_total"] == 12
    line = owner.get(f"{API}/payments/{pay['source_payment_id']}").json()
    line = line.get("payment", line)
    assert line["amount"] == 12 and line["checked_status"] == "unchecked"


def test_guards(env):
    owner, pay = env["owner"], env["pay"]
    big = owner.put(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}", json=body(env, amount_total=99999999, allocation_interest=0, allocation_principal=99999999))
    assert big.status_code == 409, big.text
    cash = owner.put(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}", json=body(env, bank_account_id=None))
    assert cash.status_code == 409, cash.text


def test_reversed_repayment_not_edited(env):
    owner, pay = env["owner"], env["pay"]
    rev = owner.post(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}/reverse", json={"date": DAY, "reason": "TEST loan edit cleanup"})
    assert rev.status_code == 200, rev.text
    assert owner.put(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}", json=body(env)).status_code == 409
