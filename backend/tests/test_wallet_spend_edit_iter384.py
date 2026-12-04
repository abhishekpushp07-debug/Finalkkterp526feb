"""Iter 384: Phase 6 — Edit of a wallet spend (ST7301 TEST P9 Office Cash; spends 50 to a supplier, edits it, then reverses it so the
wallet is where it was; ~10 s). The wallet line and the party's payment follow; a wallet without the cash is refused; a reversed spend
is not edited."""
import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import PARTY, SITE, TODAY
from test_wallet_transfer_edit_iter377 import OFFICE, SPARE, balance

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    start = balance(owner, OFFICE)
    r = owner.post(f"{API}/roznamcha/expense", json={"wallet_id": OFFICE, "amount": 50, "entry_date": TODAY, "site_id": SITE,
                                                    "spend_type": "individual", "linked_party_id": PARTY, "remarks": "TEST spend edit"})
    assert r.status_code == 200, r.text
    return {"owner": owner, "start": start, "id": r.json()["expense_id"], "payment": r.json()["payment_id"]}


def body(**change):
    return {"wallet_id": OFFICE, "amount": 50, "entry_date": TODAY, "site_id": SITE, "remarks": "TEST spend edit", **change}


def test_edit_moves_wallet_line_and_payment(env):
    owner = env["owner"]
    r = owner.put(f"{API}/roznamcha/expenses/{env['id']}", json=body(amount=70))
    assert r.status_code == 200, r.text
    assert balance(owner, OFFICE) == env["start"] - 70
    pay = owner.get(f"{API}/payments/{env['payment']}").json()
    pay = pay.get("payment", pay)
    assert pay["amount"] == 70 and pay["checked_status"] == "unchecked"


def test_wallet_without_cash_refused(env):
    owner = env["owner"]
    short = owner.put(f"{API}/roznamcha/expenses/{env['id']}", json=body(amount=70, wallet_id=SPARE))
    assert short.status_code == 409, short.text
    assert balance(owner, OFFICE) == env["start"] - 70


def test_reversed_spend_not_edited(env):
    owner = env["owner"]
    rev = owner.post(f"{API}/roznamcha/expenses/{env['id']}/reverse", json={"date": TODAY, "reason": "TEST spend edit cleanup"})
    assert rev.status_code == 200, rev.text
    assert balance(owner, OFFICE) == env["start"]
    assert owner.put(f"{API}/roznamcha/expenses/{env['id']}", json=body()).status_code == 409
