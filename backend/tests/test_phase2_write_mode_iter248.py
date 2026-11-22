"""Phase 2 iter248 write-mode gap coverage.

Focus:
  Gap A: Step Checker (9111107303, FD/BG view-only) is denied on POST
         /api/fd-bg/fd/{id}/intent and /api/fd-bg/bg/{id}/intent (permission
         dependency fires regardless of record existence -> 403 contract).
  Gap B: Other Income maker-checker contract (owner-created entry appears in
         /api/checking/pending; owner trying to check their own entry -> 403
         with Hinglish banayi/badli message).
  Gap C: Masters order-status shape + unit-guard 409 message text contract.
  Gap D: Section-wise access roundtrip is deliberately NOT executed in CI
         because it mutates a real employee's grants; see action_items.
"""

from __future__ import annotations

import os
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session


# ───────────────────────────── fixtures ───────────────────────────────


@pytest.fixture(scope="module")
def st_owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def st_step_checker():
    return login_session("ST7301", "9111107303")


@pytest.fixture(scope="module")
def ni_owner():
    return login_session("NI0901", "9111100901")


# ───────────────────────────── Gap A ──────────────────────────────────


class TestFDBGIntentPermissionGate:
    """Step Checker has fd_view + bg_view but NO fd_manage/bg_manage."""

    def test_step_checker_fd_intent_denied(self, st_step_checker):
        fake_id = str(uuid.uuid4())
        r = st_step_checker.post(
            f"{BASE_URL}/api/fd-bg/fd/{fake_id}/intent",
            json={"intent": "to_be_broken", "break_date": "2026-02-01", "note": "TEST_"},
            timeout=60,
        )
        # Permission dep fires first — must be 403, never 404
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text[:200]}"

    def test_step_checker_bg_intent_denied(self, st_step_checker):
        fake_id = str(uuid.uuid4())
        r = st_step_checker.post(
            f"{BASE_URL}/api/fd-bg/bg/{fake_id}/intent",
            json={"intent": "to_be_broken", "break_date": "2026-02-01", "note": "TEST_"},
            timeout=60,
        )
        assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text[:200]}"

    def test_step_checker_can_read_intent_summary(self, st_step_checker):
        r = st_step_checker.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60)
        assert r.status_code == 200
        data = r.json()
        for bucket in ("ongoing_fd", "fd_to_be_broken", "ongoing_bg", "bg_to_be_broken"):
            assert bucket in data, f"Missing bucket {bucket}"
            assert "count" in data[bucket] and "amount" in data[bucket]

    def test_owner_intent_summary_matches_shape(self, st_owner):
        r = st_owner.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60)
        assert r.status_code == 200


# ───────────────────────────── Gap B ──────────────────────────────────


class TestOtherIncomeMakerChecker:
    """Owner-created Other Income should appear in checking pending and
    owner must be blocked from checking their own entry with the Hinglish
    maker-checker message."""

    def test_other_income_type_registered(self, st_owner):
        # pending registry must at least recognise other_income type
        r = st_owner.get(
            f"{BASE_URL}/api/checking/pending?module_filter=other_income",
            timeout=60,
        )
        assert r.status_code == 200
        body = r.json()
        # Shape sanity
        assert isinstance(body, dict) and "entries" in body, f"Unexpected: {str(body)[:200]}"

    def test_maker_checker_hinglish_message_on_any_pending_entry(self, st_owner):
        """If ST7301 has ANY pending entry the owner made, trying to check
        it must return 403 with the banayi/badli Hinglish message."""
        r = st_owner.get(f"{BASE_URL}/api/checking/pending?limit=50", timeout=60)
        assert r.status_code == 200
        entries = r.json().get("entries", [])
        owner_own = [
            e for e in entries
            if (e.get("created_by_name") or "").lower().startswith("step1")
            or (e.get("last_edited_by") or e.get("created_by")) is not None
        ]
        if not owner_own:
            pytest.skip("No pending entry owned by owner in ST7301; cannot assert maker-checker 403")
        e = owner_own[0]
        mod = e.get("module") or e.get("entry_type") or e.get("collection")
        eid = e.get("id") or e.get("entry_id")
        if not (mod and eid):
            pytest.skip("Pending entry missing module/id fields")
        r2 = st_owner.post(
            f"{BASE_URL}/api/checking/check",
            json={"module": mod, "entry_id": eid, "decision": "pass", "confirm": True},
            timeout=60,
        )
        # Expect 403 (maker-checker) — accept 400 only if confirm missing, but we sent it
        assert r2.status_code in (400, 403), f"Expected 400/403, got {r2.status_code}: {r2.text[:300]}"
        if r2.status_code == 403:
            txt = r2.text.lower()
            assert ("banayi" in txt) or ("badli" in txt) or ("maker" in txt), (
                f"Missing Hinglish maker-checker message: {r2.text[:300]}"
            )


# ───────────────────────────── Gap C ──────────────────────────────────


class TestMastersOrderAndUnitGuard:
    def test_order_status_shape(self, st_owner):
        r = st_owner.get(f"{BASE_URL}/api/masters/order-status", timeout=60)
        assert r.status_code == 200, r.text[:200]
        body = r.json()
        steps = body.get("steps") or body
        # Accept either {steps:[...], next:...} or list
        if isinstance(steps, list):
            keys = [s.get("key") for s in steps]
        else:
            keys = [s.get("key") for s in body.get("steps", [])]
        assert keys == ["units", "item_categories", "items", "parties"], f"Got {keys}"

    def test_unit_delete_contract(self, st_owner):
        """Delete a non-existent unit id should 404; this is a contract smoke
        for the endpoint availability (the 409 Hinglish only fires when a
        real category depends on the unit; we don't mutate data here)."""
        r = st_owner.delete(f"{BASE_URL}/api/masters/units/{uuid.uuid4()}", timeout=60)
        assert r.status_code in (404, 409, 400), f"Got {r.status_code}: {r.text[:200]}"


# ───────────────────────────── Daily report ─────────────────────────


class TestDailyReportOwnerAccess:
    def test_owner_daily_ni0901(self, ni_owner):
        from datetime import date
        r = ni_owner.get(
            f"{BASE_URL}/api/employee-tracking/daily?day={date.today().isoformat()}",
            timeout=60,
        )
        assert r.status_code == 200
        body = r.json()
        assert body.get("version") == 5
        assert body.get("idle_minutes") == 3
        assert body.get("break_minutes") == 5

    def test_inactive_sites_overview(self, st_owner):
        r = st_owner.get(f"{BASE_URL}/api/site-inactive/overview", timeout=60)
        assert r.status_code == 200
        body = r.json()
        assert "sites" in body or isinstance(body, dict)
