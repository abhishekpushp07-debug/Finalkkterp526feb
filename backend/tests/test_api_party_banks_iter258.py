"""Live API checks for party banks & cross-party guard (iter 258)."""
import pytest
import requests
from tests.auth_session_helper import login_session, BASE_URL


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def checker():
    return login_session("WA2606", "9111102607")


def _find_party(sess, name_substr):
    r = sess.get(f"{BASE_URL}/api/parties")
    assert r.status_code == 200, r.text
    data = r.json()
    items = data if isinstance(data, list) else data.get("data") or data.get("items") or data.get("parties") or []
    for p in items:
        if name_substr.lower() in (p.get("name") or "").lower():
            return p
    return None


def test_get_party_bank_accounts_active_only(owner):
    p = _find_party(owner, "TEST PB Supplier")
    assert p, "TEST PB Supplier not found"
    pid = p.get("id") or p.get("_id")
    r = owner.get(f"{BASE_URL}/api/parties/{pid}/bank-accounts")
    assert r.status_code == 200, r.text
    rows = r.json()
    if isinstance(rows, dict):
        rows = rows.get("accounts") or rows.get("data") or []
    assert isinstance(rows, list)
    for row in rows:
        assert row.get("active", True) is True


def test_checker_cannot_add_bank_account(checker):
    p = _find_party(checker, "TEST PB Supplier")
    assert p, "TEST PB Supplier not found"
    pid = p.get("id") or p.get("_id")
    r = checker.post(f"{BASE_URL}/api/parties/{pid}/bank-accounts", json={
        "banking_name": "TEST Checker Try",
        "bank_name": "HDFC",
        "account_no": "123456789012",
        "ifsc": "HDFC0001234",
        "branch": "Main",
    })
    assert r.status_code == 403, f"expected 403, got {r.status_code}: {r.text}"


def test_payment_rejects_other_partys_bank_account(owner):
    # Find two different parties with bank accounts
    pb = _find_party(owner, "TEST PB Supplier")
    pbid = pb["id"] if "id" in pb else pb["_id"]
    # Get a bank account from TEST PB Supplier
    r = owner.get(f"{BASE_URL}/api/parties/{pbid}/bank-accounts")
    body = r.json()
    accts = body if isinstance(body, list) else (body.get("accounts") or body.get("data") or [])
    assert accts, "TEST PB Supplier has no accounts"
    other_acct_id = accts[0].get("id") or accts[0].get("_id") or accts[0].get("account_id")

    # Find a different party (WK Supplier)
    wk = _find_party(owner, "WK Supplier")
    assert wk, "WK Supplier not found"
    wk_id = wk["id"] if "id" in wk else wk["_id"]
    assert wk_id != pbid

    # Get required master ids
    sites = owner.get(f"{BASE_URL}/api/sites").json()
    site_items = sites if isinstance(sites, list) else sites.get("items") or sites.get("sites") or []
    site = next((s for s in site_items if "WK Site A" in (s.get("name") or "")), None)
    assert site, "WK Site A not found"
    sid = site.get("id") or site.get("_id")

    banks = owner.get(f"{BASE_URL}/api/bank-accounts?limit=200").json()
    bank_items = banks if isinstance(banks, list) else (banks.get("accounts") or banks.get("items") or banks.get("data") or [])
    bank = next((b for b in bank_items if "WK Bank" in (b.get("name") or b.get("bank_name") or b.get("account_name") or "")), None)
    if not bank and bank_items:
        bank = bank_items[0]
    bid = (bank.get("id") or bank.get("_id")) if bank else None

    # Try to create payment for WK Supplier but passing TEST PB Supplier's account id
    payload = {
        "site_id": sid,
        "party_id": wk_id,
        "party_type": "supplier",
        "amount": 1,
        "is_cash": False,
        "bank_account_id": bid,
        "party_bank_account_id": other_acct_id,
        "payment_type": "supplier",
        "payment_date": "2026-11-24",
    }
    r = owner.post(f"{BASE_URL}/api/payments", json=payload)
    assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
    assert "bank account master me nahi mila" in r.text.lower() or "nahi mila" in r.text.lower(), r.text


def test_update_party_without_bank_fields_keeps_accounts(owner):
    pb = _find_party(owner, "TEST PB Supplier")
    pid = pb["id"] if "id" in pb else pb["_id"]
    before = owner.get(f"{BASE_URL}/api/parties/{pid}/bank-accounts").json()
    assert before, "no accounts to preserve"
    # PUT the party without bank_accounts key
    payload = {"name": pb.get("name"), "party_type": pb.get("party_type") or pb.get("type") or "supplier"}
    # Preserve item_categories if present
    if pb.get("item_category_ids"):
        payload["item_category_ids"] = pb["item_category_ids"]
    r = owner.put(f"{BASE_URL}/api/parties/{pid}", json=payload)
    assert r.status_code in (200, 204), r.text
    after = owner.get(f"{BASE_URL}/api/parties/{pid}/bank-accounts").json()
    assert len(after) == len(before), f"account count changed: {len(before)} -> {len(after)}"
