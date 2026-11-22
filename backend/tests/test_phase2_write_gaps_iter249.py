"""Phase 2 iter249 — close write-mode gaps B/C with real seeded TEST_ records.

Gap B1: Other Income maker-checker roundtrip (owner creates → pending → owner
        check 403 Hinglish → Step Checker open-then-wait → 429 too-fast → 400
        without confirm → 200 after 30s + confirm → owner edit → back to
        pending → Step Checker checks again → 200).
Gap B2: FD create as owner → appears in Checking for owner & Step Checker →
        owner check 403 → owner intent ongoing→to_be_broken→ongoing drives
        /fd-bg/intent-summary exactly; Step Checker intent POST → 403.
Gap C:  Unit guard — TEST_ unit + TEST_ category (only that unit) → DELETE
        unit returns 409 Hinglish naming the category; PUT inactive same.

All actors from /app/memory/test_credentials.md. Residue is named TEST_ and
left in ST7301 (preview throwaway company); no MongoDB touched directly.
"""

from __future__ import annotations

import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"TEST_IT249_{int(time.time()) % 100000}"
TODAY = time.strftime("%Y-%m-%d")
MATURITY = time.strftime("%Y-%m-%d", time.localtime(time.time() + 400 * 86400))


# ───────────────────────────── fixtures ───────────────────────────────


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    return login_session("ST7301", "9111107303")


@pytest.fixture(scope="module")
def site_id(owner):
    r = owner.get(f"{BASE_URL}/api/sites", timeout=60)
    assert r.status_code == 200, r.text[:200]
    sites = [s for s in (r.json().get("sites") or []) if s.get("status", "active") == "active"]
    assert sites, "ST7301 has no active sites"
    for s in sites:
        if s.get("name") != "OFFICE":
            return s["id"]
    return sites[0]["id"]


@pytest.fixture(scope="module")
def bank_id(owner):
    r = owner.get(f"{BASE_URL}/api/bank-accounts", timeout=60)
    assert r.status_code == 200
    accts = r.json().get("accounts") or []
    if accts:
        return accts[0]["id"]
    payload = {
        "bank_name": f"{TAG} Bank",
        "account_name": f"{TAG} Acct",
        "account_no": f"999{int(time.time()) % 10000000:07d}",
        "ifsc_code": "HDFC0000001",
        "branch": "Main",
        "opening_balance": 0,
        "opening_balance_date": TODAY,
    }
    r = owner.post(f"{BASE_URL}/api/bank-accounts", json=payload, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["account"]["id"]


# ───────────────────────────── Gap B1 — Other Income ──────────────────


class TestOtherIncomeMakerCheckerRoundtrip:
    @pytest.fixture(scope="class")
    def created(self, owner, site_id, bank_id):
        payload = {
            "site_id": site_id,
            "income_source": "Service Income",
            "received_from": f"{TAG} Payer",
            "income_date": TODAY,
            "payment_mode": "bank",
            "cash_amount": 0,
            "bank_amount": 1234.0,
            "bank_account_id": bank_id,
            "reference_no": f"{TAG}-REF",
            "remarks": f"{TAG} maker-checker test",
        }
        r = owner.post(f"{BASE_URL}/api/other-income/entries", json=payload, timeout=60)
        assert r.status_code == 200, f"create failed: {r.status_code} {r.text[:300]}"
        entry = r.json()["entry"]
        assert entry["checked_status"] == "unchecked"
        return entry

    def test_01_appears_in_pending_for_owner(self, owner, created):
        r = owner.get(f"{BASE_URL}/api/checking/pending?module=other_income", timeout=60)
        assert r.status_code == 200
        ids = [e.get("id") for e in r.json().get("entries", [])]
        assert created["id"] in ids, f"Created entry {created['id']} not in owner pending"

    def test_02_appears_in_pending_for_checker(self, checker, created):
        r = checker.get(f"{BASE_URL}/api/checking/pending?module=other_income", timeout=60)
        assert r.status_code == 200
        entries = r.json().get("entries", [])
        row = next((e for e in entries if e.get("id") == created["id"]), None)
        assert row, f"Step Checker cannot see TEST_ Other Income entry {created['id']}"
        assert row.get("_label") == "Other income"

    def test_03_owner_check_blocked_403_hinglish(self, owner, created):
        # owner must /open first too (same popup contract)
        o = owner.post(f"{BASE_URL}/api/checking/other_income/{created['id']}/open",
                       json={"page_session_id": "owner-sess"}, timeout=60)
        assert o.status_code == 200
        r = owner.post(
            f"{BASE_URL}/api/checking/other_income/{created['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": True,
                  "comment": "owner trying", "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text[:300]}"
        text = r.text.lower()
        assert ("banayi" in text) or ("badli" in text), f"Missing Hinglish maker-checker msg: {r.text[:300]}"

    def test_04_checker_too_fast_429(self, checker, created):
        o = checker.post(f"{BASE_URL}/api/checking/other_income/{created['id']}/open",
                         json={"page_session_id": "checker-sess-1"}, timeout=60)
        assert o.status_code == 200, o.text[:200]
        body = o.json()
        assert body.get("min_review_seconds") == 30
        # immediate verify → 429
        r = checker.post(
            f"{BASE_URL}/api/checking/other_income/{created['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": True,
                  "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 429, f"Expected 429 too-fast, got {r.status_code}: {r.text[:300]}"

    def test_05_checker_missing_confirm_400(self, checker, created):
        # Wait past 30s window then try WITHOUT checkbox_confirmed
        time.sleep(32)
        r = checker.post(
            f"{BASE_URL}/api/checking/other_income/{created['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": False,
                  "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 400, f"Expected 400 no-confirm, got {r.status_code}: {r.text[:300]}"

    def test_06_checker_pass_200(self, checker, created):
        r = checker.post(
            f"{BASE_URL}/api/checking/other_income/{created['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": True,
                  "comment": f"{TAG} checker pass", "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 200, f"Expected 200 check, got {r.status_code}: {r.text[:300]}"
        # Verify persisted + no longer pending
        g = checker.get(f"{BASE_URL}/api/other-income/entries/{created['id']}", timeout=60)
        assert g.status_code == 200
        assert g.json()["entry"]["checked_status"] == "checked"
        p = checker.get(f"{BASE_URL}/api/checking/pending?module=other_income", timeout=60)
        ids = [e.get("id") for e in p.json().get("entries", [])]
        assert created["id"] not in ids, "Entry still in pending after check"

    def test_07_owner_edit_resets_to_unchecked(self, owner, created):
        r = owner.put(
            f"{BASE_URL}/api/other-income/entries/{created['id']}",
            json={"bank_amount": 2345.0, "remarks": f"{TAG} edited"},
            timeout=60,
        )
        assert r.status_code == 200, r.text[:300]
        g = owner.get(f"{BASE_URL}/api/other-income/entries/{created['id']}", timeout=60)
        assert g.json()["entry"]["checked_status"] == "unchecked"
        p = owner.get(f"{BASE_URL}/api/checking/pending?module=other_income", timeout=60)
        ids = [e.get("id") for e in p.json().get("entries", [])]
        assert created["id"] in ids, "Edited entry did not re-enter pending"

    def test_08_checker_passes_again(self, checker, created):
        o = checker.post(f"{BASE_URL}/api/checking/other_income/{created['id']}/open",
                         json={"page_session_id": "checker-sess-2"}, timeout=60)
        assert o.status_code == 200
        time.sleep(32)
        r = checker.post(
            f"{BASE_URL}/api/checking/other_income/{created['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": True,
                  "comment": f"{TAG} checker pass#2", "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 200, r.text[:300]


# ───────────────────────────── Gap B2 — FD create + intent ─────────────


class TestFDMakerCheckerAndIntent:
    @pytest.fixture(scope="class")
    def fd(self, owner, site_id, bank_id):
        payload = {
            "site_id": site_id, "bank_account_id": bank_id,
            "fd_number": f"{TAG}-FD",
            "principal_amount": 50000.0,
            "start_date": TODAY, "maturity_date": MATURITY,
            "interest_rate": 7.25, "funding_basis": "record_only",
            "notes": f"{TAG} FD",
        }
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd", json=payload, timeout=60)
        assert r.status_code == 200, f"FD create failed: {r.status_code} {r.text[:300]}"
        return r.json()["fd"]

    def test_01_fd_in_pending(self, owner, fd):
        r = owner.get(f"{BASE_URL}/api/checking/pending?module=fd_master", timeout=60)
        assert r.status_code == 200
        ids = [e.get("id") for e in r.json().get("entries", [])]
        assert fd["id"] in ids, f"FD {fd['id']} not in owner pending"

    def test_02_owner_verify_blocked_403(self, owner, fd):
        o = owner.post(f"{BASE_URL}/api/checking/fd_master/{fd['id']}/open",
                       json={"page_session_id": "o-fd"}, timeout=60)
        assert o.status_code == 200
        r = owner.post(
            f"{BASE_URL}/api/checking/fd_master/{fd['id']}/verify",
            json={"checked_status": "checked", "checkbox_confirmed": True,
                  "request_id": str(uuid.uuid4())},
            timeout=60,
        )
        assert r.status_code == 403, f"Expected 403 maker-checker, got {r.status_code}: {r.text[:300]}"
        assert ("banayi" in r.text.lower()) or ("badli" in r.text.lower())

    def test_03_checker_intent_403(self, checker, fd):
        r = checker.post(
            f"{BASE_URL}/api/fd-bg/fd/{fd['id']}/intent",
            json={"intent": "to_be_broken", "break_date": TODAY, "note": f"{TAG}"},
            timeout=60,
        )
        assert r.status_code == 403, f"Step Checker FD intent must be 403, got {r.status_code}"

    def test_04_intent_summary_roundtrip(self, owner, fd):
        base = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60).json()
        # mark to_be_broken
        r = owner.post(
            f"{BASE_URL}/api/fd-bg/fd/{fd['id']}/intent",
            json={"intent": "to_be_broken", "break_date": TODAY, "note": f"{TAG} plan"},
            timeout=60,
        )
        assert r.status_code == 200, r.text[:200]
        mid = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60).json()
        assert mid["fd_to_be_broken"]["count"] == base["fd_to_be_broken"]["count"] + 1
        assert mid["ongoing_fd"]["count"] == base["ongoing_fd"]["count"] - 1
        # back to ongoing
        r2 = owner.post(
            f"{BASE_URL}/api/fd-bg/fd/{fd['id']}/intent",
            json={"intent": "ongoing", "note": f"{TAG} revert"},
            timeout=60,
        )
        assert r2.status_code == 200
        end = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60).json()
        assert end["fd_to_be_broken"]["count"] == base["fd_to_be_broken"]["count"]
        assert end["ongoing_fd"]["count"] == base["ongoing_fd"]["count"]


# ───────────────────────────── Gap C — unit / category guard ───────────


class TestUnitGuardAgainstActiveCategory:
    @pytest.fixture(scope="class")
    def seeded(self, owner):
        """Create TEST_ unit U1, then a TEST_ category using only U1."""
        now = int(time.time())
        u1 = owner.post(f"{BASE_URL}/api/masters/units", json={
            "name": f"{TAG} UnitA_{now}", "symbol": f"{TAG[-4:]}A", "unit_type": "count",
            "conversion_factor": 1.0,
        }, timeout=60)
        assert u1.status_code == 200, f"unit create: {u1.status_code} {u1.text[:200]}"
        unit1 = u1.json()["unit"]
        cat = owner.post(f"{BASE_URL}/api/masters/item-categories", json={
            "name": f"{TAG} Cat_{now}", "kind": "material",
            "unit_ids": [unit1["id"]],
        }, timeout=60)
        assert cat.status_code == 200, f"category create: {cat.status_code} {cat.text[:200]}"
        category = cat.json()["category"]
        return {"unit1": unit1, "category": category}

    def test_01_delete_only_unit_blocked_409(self, owner, seeded):
        r = owner.delete(f"{BASE_URL}/api/masters/units/{seeded['unit1']['id']}", timeout=60)
        assert r.status_code == 409, f"Expected 409 unit guard, got {r.status_code}: {r.text[:300]}"
        txt = r.text.lower()
        cat_name = seeded["category"]["name"].lower()
        assert cat_name in txt or "akeli" in txt, f"Hinglish category-name msg missing: {r.text[:300]}"

    def test_02_put_inactive_only_unit_blocked_409(self, owner, seeded):
        u = seeded["unit1"]
        r = owner.put(
            f"{BASE_URL}/api/masters/units/{u['id']}",
            json={"name": u["name"], "symbol": u["symbol"], "unit_type": u.get("unit_type", "count"),
                  "conversion_factor": u.get("conversion_factor", 1.0),
                  "item_category_ids": u.get("item_category_ids", []),
                  "status": "inactive"},
            timeout=60,
        )
        assert r.status_code == 409, f"Expected 409 on inactivate, got {r.status_code}: {r.text[:300]}"
        assert "akeli" in r.text.lower() or seeded["category"]["name"].lower() in r.text.lower()

    def test_03_add_second_unit_then_inactivate_first_passes(self, owner, seeded):
        now = int(time.time())
        u2 = owner.post(f"{BASE_URL}/api/masters/units", json={
            "name": f"{TAG} UnitB_{now}", "symbol": f"{TAG[-4:]}B", "unit_type": "count",
            "conversion_factor": 1.0,
            "item_category_ids": [seeded["category"]["id"]],
        }, timeout=60)
        assert u2.status_code == 200, u2.text[:200]
        # now the first unit should be free to inactivate
        u = seeded["unit1"]
        r = owner.put(
            f"{BASE_URL}/api/masters/units/{u['id']}",
            json={"name": u["name"], "symbol": u["symbol"], "unit_type": u.get("unit_type", "count"),
                  "conversion_factor": u.get("conversion_factor", 1.0),
                  "item_category_ids": u.get("item_category_ids", []),
                  "status": "inactive"},
            timeout=60,
        )
        assert r.status_code == 200, f"Expected 200 after 2nd unit, got {r.status_code}: {r.text[:300]}"

    def test_04_order_status_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/masters/order-status", timeout=60)
        assert r.status_code == 200
        body = r.json()
        keys = [s["key"] for s in body["steps"]]
        assert keys == ["units", "item_categories", "items", "parties"]
        for s in body["steps"]:
            assert "count" in s
        assert "next" in body
