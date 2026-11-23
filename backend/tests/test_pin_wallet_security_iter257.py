"""Iteration 257 security/edge checks around sign-in PIN + wallet access.

Uses the paced auth_session_helper so we don't trip the 10/min auth limit.
"""
from __future__ import annotations
import pytest
from auth_session_helper import login_session, BASE_URL


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def checker():
    return login_session("WA2606", "9111102607")


def _find(obj, target_key: str):
    """Recursively search dict/list for a key."""
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            if target_key in cur:
                return True
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return False


# --- No pin_hash leakage anywhere ---
class TestNoPinHashLeak:
    def test_users_list_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/users", timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert not _find(data, "pin_hash"), "GET /api/users leaks pin_hash!"
        # pin_version integer only on owner's view
        rows = data if isinstance(data, list) else data.get("users") or data.get("items") or []
        for u in rows:
            if "pin_version" in u:
                assert isinstance(u["pin_version"], int)

    def test_pins_overview_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/auth/pins", timeout=60)
        assert r.status_code == 200
        assert not _find(r.json(), "pin_hash")

    def test_me_endpoint_no_hash(self, owner):
        r = owner.get(f"{BASE_URL}/api/auth/me", timeout=60)
        assert r.status_code == 200
        assert not _find(r.json(), "pin_hash")


# --- Non-owner RBAC ---
class TestNonOwnerRBAC:
    def test_checker_pins_overview_403(self, checker):
        r = checker.get(f"{BASE_URL}/api/auth/pins", timeout=60)
        assert r.status_code == 403

    def test_checker_pin_reset_403(self, checker):
        r = checker.post(f"{BASE_URL}/api/auth/pin/reset",
                         json={"user_id": "someid", "owner_pin": "0000"}, timeout=60)
        assert r.status_code == 403

    def test_checker_wallet_access_403(self, checker):
        r = checker.get(f"{BASE_URL}/api/wallet-access", timeout=60)
        assert r.status_code == 403


# --- Checker cannot see Factory wallet by id ---
class TestFactoryWalletHidden:
    def test_factory_wallet_id_blocked(self, owner, checker):
        r = owner.get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60)
        assert r.status_code == 200
        data = r.json()
        wallets = data.get("wallets") if isinstance(data, dict) else data
        factory = next((w for w in wallets if w.get("is_factory_cash")
                        or w.get("wallet_type") == "OFFICE"
                        or "factory" in (w.get("name") or "").lower()), None)
        assert factory is not None, f"Factory wallet not found in {[w.get('name') for w in wallets]}"
        fid = factory.get("id") or factory.get("_id") or factory.get("wallet_id")
        assert fid, f"Factory wallet has no id field: {factory}"

        # Checker: ledger of the factory wallet should 403 (or at minimum NOT reveal balance).
        lr = checker.get(f"{BASE_URL}/api/roznamcha/ledger/{fid}", timeout=60)
        assert lr.status_code in (403, 404), f"Checker got {lr.status_code} on factory ledger: {lr.text[:200]}"
