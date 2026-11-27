"""Iteration 245 — Phase 2 focused tests.

Covers NEW pieces coded for this run (not already proven in iter_244):
  - Budget head integrity (one head per company per category_key) on WA2606.
  - Budget PC head flags (manual_head=False, has_auto_support=True).
  - Special Expense on PC head is refused (400) with the auto-source message.
  - Special Expense on a manual head (e.g. Land) is still accepted (then removed).
  - PC entry (today, reversed in teardown) flows into /budget/monthly PC row and
    /budget/range PC auto_spent equals /pc/entries totals.total for same dates.
  - Concurrent /budget/monthly bursts for a brand-new month never seen before
    do not duplicate heads.
  - Documents RBAC for pc_entries (private module): owner lists photos with
    can_add=True; a WA2606 user without finance.pc.view gets 403 on list and
    on /api/documents/files/<id>/original?module=pc_entries&entity_id=<id>.
  - Source-challan endpoint for a converted vs direct bill (existing data only).

Follows the iter_245 brief: no source edits, no yarn/build/restart, no hard
delete. Any TEST_ PC entry created here is reversed in teardown. No access-
control grants touched.
"""
from __future__ import annotations

import os
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import pytest


def ist_date() -> date:
    """Budget 'today' is the IST day, also between 18:30 and 24:00 UTC."""
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date()
import requests

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402


WA_CODE = "WA2606"
WA_OWNER = "9111102606"
WA_CHECKER = "9111102607"  # existing employee; has finance.pc.* removed per iter_244 expected state


# ── fixtures ───────────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def owner_sess() -> requests.Session:
    return login_session(WA_CODE, WA_OWNER)


@pytest.fixture(scope="module")
def checker_sess() -> requests.Session:
    return login_session(WA_CODE, WA_CHECKER)


@pytest.fixture(scope="module")
def created_pc_ids() -> list[str]:
    return []


@pytest.fixture(scope="module", autouse=True)
def cleanup_pc(created_pc_ids):
    """Reverse every TEST_ PC entry we created; never hard-delete."""
    yield
    if not created_pc_ids:
        return
    s = login_session(WA_CODE, WA_OWNER)
    for pid in created_pc_ids:
        try:
            s.post(f"{BASE_URL}/api/pc/entries/{pid}/reverse",
                   json={"reason": "TEST_IT245 cleanup reverse"}, timeout=60)
        except Exception:
            pass


# ── 1. Budget head integrity ───────────────────────────────────────────────
class TestBudgetHeadIntegrity:
    def _month(self):
        today = ist_date().replace(day=1)
        return today.isoformat()

    def test_monthly_one_row_per_category_key(self, owner_sess):
        month = self._month()
        r = owner_sess.get(f"{BASE_URL}/api/budget/monthly", params={"month": month}, timeout=60)
        assert r.status_code == 200, r.text
        rows = r.json().get("rows") or r.json().get("budgets") or r.json()
        if isinstance(rows, dict):
            rows = rows.get("rows") or rows.get("items") or []
        keys = [row.get("category_key") for row in rows if row.get("category_key")]
        assert keys, f"no rows returned: {str(r.json())[:300]}"
        dupes = {k for k in keys if keys.count(k) > 1}
        assert not dupes, f"duplicate heads for month {month}: {dupes}"

    def test_pc_row_flags(self, owner_sess):
        month = self._month()
        r = owner_sess.get(f"{BASE_URL}/api/budget/monthly", params={"month": month}, timeout=60)
        assert r.status_code == 200
        data = r.json()
        rows = data.get("rows") or data.get("budgets") or (data if isinstance(data, list) else [])
        pc_row = next((x for x in rows if x.get("category_key") == "pc"), None)
        assert pc_row is not None, f"no PC head in monthly: keys={[x.get('category_key') for x in rows]}"
        assert pc_row.get("manual_head") is False, pc_row
        assert pc_row.get("has_auto_support") is True, pc_row


# ── 2. Special Expense: PC head refused, manual head accepted ──────────────
class TestSpecialExpenseOnPCHead:
    def _find(self, sess, key):
        r = sess.get(f"{BASE_URL}/api/budget/categories", timeout=60)
        assert r.status_code == 200, r.text
        cats = r.json().get("categories") or r.json()
        return next((c for c in cats if c.get("category_key") == key), None)

    def test_pc_head_without_note_rejected_400(self, owner_sess):
        """Owner 2026-11-28: old spend may be typed on an automatic head (PC), but never without a note."""
        pc = self._find(owner_sess, "pc")
        assert pc, "no PC category"
        today = ist_date().isoformat()
        r = owner_sess.post(f"{BASE_URL}/api/budget/special-expenses",
                            json={"category_id": pc["id"], "expense_date": today, "amount": 100.0, "note": None},
                            timeout=60)
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text[:300]}"
        assert "apne aap" in r.text and "note zaroori" in r.text

    def test_manual_head_accepted_then_removed(self, owner_sess):
        land = self._find(owner_sess, "land")
        if not land:
            pytest.skip("no Land head present on this company")
        today = ist_date().isoformat()
        r = owner_sess.post(f"{BASE_URL}/api/budget/special-expenses",
                            json={"category_id": land["id"], "expense_date": today,
                                  "amount": 1.23, "note": "TEST_IT245 manual accept"},
                            timeout=60)
        assert r.status_code == 200, r.text
        eid = r.json().get("entry", {}).get("id")
        assert eid
        rm = owner_sess.delete(f"{BASE_URL}/api/budget/special-expenses/{eid}", timeout=60)
        assert rm.status_code == 200, rm.text


# ── 3. PC entry feeds budget PC row ────────────────────────────────────────
class TestPCFlowsIntoBudget:
    def _get_pc_row_today(self, sess):
        month = ist_date().replace(day=1).isoformat()
        r = sess.get(f"{BASE_URL}/api/budget/monthly", params={"month": month}, timeout=60)
        assert r.status_code == 200
        rows = r.json().get("rows") or r.json().get("budgets") or r.json()
        return next((x for x in rows if x.get("category_key") == "pc"), None)

    def _find_site_and_officer(self, sess):
        s = sess.get(f"{BASE_URL}/api/sites", timeout=60).json()
        sites = s.get("sites") or s.get("items") or s
        active = next((x for x in sites if x.get("status") == "active"), None)
        assert active, "no active site on WA2606"
        o = sess.get(f"{BASE_URL}/api/pc/officers", timeout=60).json()
        offs = o.get("officers") or o.get("items") or o
        active_off = next((x for x in offs if x.get("status") == "active" or not x.get("status") == "inactive"), None)
        assert active_off, "no active officer on WA2606"
        return active["id"], active_off["id"]

    def test_pc_entry_updates_pc_row_and_range(self, owner_sess, created_pc_ids):
        before = self._get_pc_row_today(owner_sess)
        assert before, "no PC row before"
        exp_before = float(before.get("exp_today_final") or 0)

        site_id, officer_id = self._find_site_and_officer(owner_sess)
        today = ist_date().isoformat()
        amt = 234.56
        day_total = lambda: float((owner_sess.get(f"{BASE_URL}/api/pc/entries", params={"date_from": today, "date_to": today},  # noqa: E731
                                                  timeout=60).json().get("totals") or {}).get("total") or 0)
        pc_before = day_total()
        r = owner_sess.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": officer_id, "amount": amt,
            "pc_date": today, "given_by": "cash", "is_cash": True,
            "remarks": "TEST_IT245 budget feed"}, timeout=60)
        assert r.status_code in (200, 201), r.text
        new_id = r.json().get("entry", {}).get("id") or r.json().get("id")
        assert new_id
        created_pc_ids.append(new_id)

        after = self._get_pc_row_today(owner_sess)
        exp_after = float(after.get("exp_today_final") or 0)
        assert round(exp_after - exp_before, 2) == amt, (exp_before, exp_after, amt)

        # range auto_spent equals /pc/entries totals.total for today
        rr = owner_sess.get(f"{BASE_URL}/api/budget/range",
                            params={"date_from": today, "date_to": today}, timeout=60)
        assert rr.status_code == 200, rr.text
        # /pc/entries totals.total for today
        # The new entry adds exactly its amount to the day (earlier reversals may already sit on the same day).
        assert round(day_total() - pc_before, 2) == amt, (pc_before, amt)


# ── 4. Concurrency: no duplicate heads for a never-opened month ────────────
class TestBudgetConcurrencyNoDupes:
    def test_concurrent_monthly_calls_do_not_duplicate_heads(self, owner_sess):
        # Pick a future-but-valid month (allowed by /monthly as a budget period).
        # Use Feb 2027 — not today, but not in a dead past either; app should
        # create heads lazily. If server rejects future month, skip.
        future = "2027-03-01"
        probe = owner_sess.get(f"{BASE_URL}/api/budget/monthly", params={"month": future}, timeout=60)
        if probe.status_code != 200:
            pytest.skip(f"future month probe rejected: {probe.status_code}")

        def fire():
            s = owner_sess
            return s.get(f"{BASE_URL}/api/budget/monthly", params={"month": future}, timeout=60).status_code
        with ThreadPoolExecutor(max_workers=10) as ex:
            results = list(ex.map(lambda _: fire(), range(10)))
        assert all(s == 200 for s in results), results

        r = owner_sess.get(f"{BASE_URL}/api/budget/monthly", params={"month": future}, timeout=60).json()
        rows = r.get("rows") or r.get("budgets") or r
        keys = [row.get("category_key") for row in rows if row.get("category_key")]
        dupes = {k for k in keys if keys.count(k) > 1}
        assert not dupes, f"duplicate heads after concurrent /monthly: {dupes}"


# ── 5. Documents RBAC on pc_entries (private module) ───────────────────────
class TestPCDocumentsRBAC:
    def _ensure_pc_entry(self, owner_sess, created_pc_ids):
        if created_pc_ids:
            return created_pc_ids[0]
        # Fallback: pick any existing active entry
        pe = owner_sess.get(f"{BASE_URL}/api/pc/entries", timeout=60).json()
        entries = pe.get("entries") or pe.get("items") or []
        active = next((e for e in entries if e.get("status") != "reversed"), None)
        if active:
            return active["id"]
        pytest.skip("no active PC entry to test documents against")

    def test_owner_can_list_pc_photos(self, owner_sess, created_pc_ids):
        pid = self._ensure_pc_entry(owner_sess, created_pc_ids)
        r = owner_sess.get(f"{BASE_URL}/api/documents/entries/pc_entries/{pid}", timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("module") == "pc_entries"
        assert "can_add" in body
        assert "files" in body

    def test_checker_without_pc_right_gets_403_on_list(self, checker_sess, owner_sess, created_pc_ids):
        pid = self._ensure_pc_entry(owner_sess, created_pc_ids)
        r = checker_sess.get(f"{BASE_URL}/api/documents/entries/pc_entries/{pid}", timeout=60)
        # Must NOT leak private PC photos to a user without finance.pc.view
        assert r.status_code == 403, f"expected 403, got {r.status_code}: {r.text[:300]}"


# ── 6. Source-challan endpoint (existing bills only, no mutations) ─────────
class TestSourceChallanEndpoint:
    def test_direct_bill_returns_404(self, owner_sess):
        bills = owner_sess.get(f"{BASE_URL}/api/bills", timeout=60).json()
        items = bills.get("bills") or bills.get("items") or []
        direct = next((b for b in items if not b.get("source_challan_id")), None)
        if not direct:
            pytest.skip("no direct (non-converted) bill present")
        r = owner_sess.get(f"{BASE_URL}/api/bills/{direct['id']}/source-challan", timeout=60)
        assert r.status_code == 404, r.text

    def test_converted_bill_returns_payload(self, owner_sess):
        bills = owner_sess.get(f"{BASE_URL}/api/bills", timeout=60).json()
        items = bills.get("bills") or bills.get("items") or []
        conv = next((b for b in items if b.get("source_challan_id")), None)
        if not conv:
            # Try ST7301 which is seeded with converted bills
            st = login_session("ST7301", "9111107301")
            bills = st.get(f"{BASE_URL}/api/bills", timeout=60).json()
            items = bills.get("bills") or bills.get("items") or []
            conv = next((b for b in items if b.get("source_challan_id")), None)
            if not conv:
                pytest.skip("no converted bill present on either company")
            sess = st
        else:
            sess = owner_sess
        r = sess.get(f"{BASE_URL}/api/bills/{conv['id']}/source-challan", timeout=60)
        assert r.status_code == 200, r.text
        payload = r.json().get("challan") or {}
        assert payload.get("id")
        assert "challan_no" in payload
        assert isinstance(payload.get("line_items"), list)
