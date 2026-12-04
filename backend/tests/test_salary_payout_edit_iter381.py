"""Iter 381: Phase 6 — Edit of a salary payout (ST7301 TEST slip; pays 100, edits it, then reverses it so the slip is where it was; ~10 s)."""
import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
SLIP = "b51d1ef4-0add-47f9-b113-41ec9b29dc05"
DAY = "2026-12-05"


def slip_balance(owner):
    return owner.get(f"{API}/salary-v2/slips/{SLIP}").json().get("slip", {}).get("balance")


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    banks = owner.get(f"{API}/bank-accounts").json()
    bank = next(b["id"] for b in banks.get("accounts") or banks.get("bank_accounts") or [] if (b.get("status") or "active") == "active")
    start = slip_balance(owner)
    r = owner.post(f"{API}/salary-v2/payments", json={"slip_id": SLIP, "amount": 100, "payment_date": DAY, "payment_mode": "bank",
                                                      "bank_account_id": bank, "remarks": "TEST payout edit"})
    assert r.status_code == 200, r.text
    return {"owner": owner, "bank": bank, "start": start, "pay": r.json()["payment"]}


def body(env, **change):
    return {"amount": 100, "payment_date": DAY, "payment_mode": "bank", "bank_account_id": env["bank"], "remarks": "TEST payout edit", **change}


def test_edit_moves_slip_and_payment_line(env):
    owner, pay = env["owner"], env["pay"]
    r = owner.put(f"{API}/salary-v2/payments/{pay['id']}", json=body(env, amount=150))
    assert r.status_code == 200, r.text
    assert r.json()["new_balance"] == round(env["start"] - 150, 2)
    line = owner.get(f"{API}/payments/{pay['source_payment_id']}").json()
    line = line.get("payment", line)
    assert line["amount"] == 150 and line["checked_status"] == "unchecked"


def test_guards(env):
    owner, pay = env["owner"], env["pay"]
    assert owner.put(f"{API}/salary-v2/payments/{pay['id']}", json=body(env, amount=env["start"] + 1000)).status_code == 400
    assert owner.put(f"{API}/salary-v2/payments/{pay['id']}", json=body(env, payment_mode="cash", bank_account_id=None)).status_code == 409
    assert owner.put(f"{API}/salary-v2/payments/{pay['id']}", json=body(env, payment_date="2026-09-01")).status_code == 400


def test_reversed_payout_not_edited(env):
    owner, pay = env["owner"], env["pay"]
    rev = owner.post(f"{API}/salary-v2/payments/{pay['id']}/reverse", json={"reversal_date": DAY, "reason": "TEST payout edit cleanup"})
    assert rev.status_code == 200, rev.text
    assert slip_balance(owner) == env["start"]
    assert owner.put(f"{API}/salary-v2/payments/{pay['id']}", json=body(env)).status_code == 409
