"""Iter282 public-URL checks: Payment page refuses cash (create + edit), cash/bank loan drawdown guards."""
import time

import pytest

from tests.auth_session_helper import BASE_URL, login_session

TODAY = time.strftime("%Y-%m-%d")
WA_LOAN = "250335eb-6a23-4ced-800d-3adc56ab4dbb"     # TEST282 Ramesh Kumar loan made in the UI run
ST_LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"     # TEST282 no-wallet cash loan (ST7301)
WA_BANK = "093ea29a-2af4-4c81-a631-f38c9c2f2ae9"


@pytest.fixture(scope="module")
def wa():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def st():
    return login_session("ST7301", "9111107301")


def _ids(s):
    site = s.get(f"{BASE_URL}/api/sites").json()
    sites = site.get("sites", site) if isinstance(site, dict) else site
    rows = s.get(f"{BASE_URL}/api/payments", params={"limit": 100}).json()
    rows = rows.get("payments", rows) if isinstance(rows, dict) else rows
    sup = next(p for p in rows if p.get("party_type") == "supplier")
    return sup["site_id"] or sites[0]["id"], sup["party_id"]


# Payment page: create with cash refused
def test_create_cash_payment_refused(wa):
    site, party = _ids(wa)
    body = {"payment_date": TODAY, "payment_type": "supplier_payment", "site_id": site, "party_id": party,
            "party_type": "supplier", "is_cash": True, "amount": 10, "bill_references": [], "remarks": "TEST282"}
    r = wa.post(f"{BASE_URL}/api/payments", json=body)
    assert r.status_code == 409 and "Wallet" in r.json()["detail"], r.text
    r2 = wa.post(f"{BASE_URL}/api/payments", json={**body, "payment_type": "staff_advance", "party_type": "staff"})
    assert r2.status_code == 409 and "Wallet" in r2.json()["detail"], r2.text


# Payment page: a bank payment cannot be edited to cash
def test_edit_bank_payment_to_cash_refused(wa):
    rows = wa.get(f"{BASE_URL}/api/payments", params={"limit": 100}).json()
    rows = rows.get("payments", rows) if isinstance(rows, dict) else rows
    bank = next((p for p in rows if not p.get("is_cash") and p.get("bank_account_id") and not p.get("source_module")), None)
    if not bank:
        pytest.skip("no plain bank payment")
    full = wa.get(f"{BASE_URL}/api/payments/{bank['id']}").json()
    full = full.get("payment", full)
    edit = {k: full.get(k) for k in ("payment_date", "payment_type", "site_id", "party_id", "party_type", "amount", "reference_no", "remarks")}
    r = wa.put(f"{BASE_URL}/api/payments/{bank['id']}", json={**edit, "is_cash": True, "bank_account_id": None,
               "bill_references": full.get("bill_references") or [], "correction_reason": "TEST282 try cash"})
    assert r.status_code == 409 and "Wallet" in r.json()["detail"], r.text
    after = wa.get(f"{BASE_URL}/api/payments/{bank['id']}").json()
    after = after.get("payment", after)
    assert not after.get("is_cash") and after.get("bank_account_id") == full.get("bank_account_id")
    assert after.get("updated_at") == full.get("updated_at")


# Loan drawdown: both cash and bank -> 400; neither -> 400
def test_drawdown_cash_and_bank_both_refused(wa):
    r = wa.post(f"{BASE_URL}/api/loans-v2/{WA_LOAN}/disbursements",
                json={"date": TODAY, "amount": 10, "is_cash": True, "bank_account_id": WA_BANK, "remarks": "TEST282 both"})
    assert r.status_code == 400, r.text
    r = wa.post(f"{BASE_URL}/api/loans-v2/{WA_LOAN}/disbursements",
                json={"date": TODAY, "amount": 10, "is_cash": False, "bank_account_id": None, "remarks": "TEST282 none"})
    assert r.status_code == 400, r.text


# Loan drawdown in cash without a Factory wallet -> 409 clear message
def test_cash_drawdown_without_factory_wallet(st):
    r = st.post(f"{BASE_URL}/api/loans-v2/{ST_LOAN}/disbursements",
                json={"date": TODAY, "amount": 100, "is_cash": True, "bank_account_id": None, "remarks": "TEST282 api"})
    assert r.status_code == 409 and "Factory Cash Wallet" in r.json()["detail"], r.text


# Lender list offered in Create Loan contains the inline-created lender
def test_inline_lender_listed(wa):
    parties = wa.get(f"{BASE_URL}/api/loans-v2/lenders").json()["parties"]
    assert any(p["name"] == "TEST282 Ramesh Kumar" for p in parties)
