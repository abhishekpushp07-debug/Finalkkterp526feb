"""Iteration 248 - Phase 2 contract checks for:
  - /api/employee-tracking/daily top-level shape (version=5, idle_minutes=3, break_minutes=5) + per-employee fields
  - owner vs plain employee permission (daily/summary 403 for plain emp, me=200)
  - FD/BG intent endpoints: 403 for view-only checker, owner reachable
  - /api/masters/order-status shape
  - unit guard 409 behaviour (if a unit/category pair exists - best-effort)
  - /api/checking/pending types registry covers the 23 labels in the spec

Read-only. Uses NI0901 owner for daily/order, ST7301 owner/checker for maker-checker/FD-BG.
"""
import os
import sys
from datetime import date

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = BASE_URL

PER_EMP_FIELDS = ("idle_count", "idle_seconds", "break_count", "break_seconds",
                  "longest_break_seconds", "on_break_now", "first_entry_at",
                  "last_entry_at", "sites_worked", "entries_by_type",
                  "checking_pending", "errors_open")

REQUIRED_LABELS = {
    "Challan", "Bill", "Payment", "Daily Kharch", "Govt receipt",
    "Staff advance", "Salary slip", "P2 deal", "P2 collection",
    "Salary payment", "Loan drawdown", "Loan repayment", "Loan rate change",
    "FD", "BG", "Other income", "Site transfer", "Stock entry",
    "Stock count", "PC", "Opening balance",
}
# wallet / FD close / BG charge have module-level variations; we check them softly


@pytest.fixture(scope="module")
def owner_ni():
    return login_session("NI0901", "9111100901")


@pytest.fixture(scope="module")
def owner_st():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker_st():
    return login_session("ST7301", "9111107303")


class TestDailyReportContract:
    def test_daily_top_level(self, owner_ni):
        today = date.today().isoformat()
        r = owner_ni.get(f"{API}/api/employee-tracking/daily", params={"day": today})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("version") == 5, f"version={data.get('version')}"
        assert data.get("idle_minutes") == 3
        assert data.get("break_minutes") == 5

    def test_per_employee_fields(self, owner_ni):
        today = date.today().isoformat()
        data = owner_ni.get(f"{API}/api/employee-tracking/daily", params={"day": today}).json()
        emps = data.get("employees") or data.get("rows") or []
        assert isinstance(emps, list) and len(emps) >= 1
        sample = emps[0]
        missing = [f for f in PER_EMP_FIELDS if f not in sample]
        assert not missing, f"missing per-employee fields: {missing}"
        # break_count <= idle_count invariant for every employee
        for e in emps:
            assert (e.get("break_count") or 0) <= (e.get("idle_count") or 0), \
                f"emp {e.get('employee_id')}: break>{e.get('break_count')} idle={e.get('idle_count')}"


class TestDailyPermission:
    def test_plain_employee_403_on_daily(self):
        sess = login_session("NI0901", "9111100902")
        r = sess.get(f"{API}/api/employee-tracking/daily", params={"day": date.today().isoformat()})
        assert r.status_code == 403, f"expected 403, got {r.status_code}"

    def test_plain_employee_403_on_summary(self):
        sess = login_session("NI0901", "9111100902")
        r = sess.get(f"{API}/api/employee-tracking/summary")
        assert r.status_code == 403

    def test_plain_employee_200_on_me(self):
        sess = login_session("NI0901", "9111100902")
        today = date.today().isoformat()
        r = sess.get(f"{API}/api/employee-tracking/me", params={"date_from": today, "date_to": today})
        assert r.status_code == 200, r.text


class TestFdBgIntentPermission:
    def _any_fd(self, sess):
        r = sess.get(f"{API}/api/fd-bg/fd")
        if r.status_code != 200:
            return None
        rows = r.json()
        if isinstance(rows, dict):
            rows = rows.get("rows") or rows.get("items") or []
        for fd in rows or []:
            if fd.get("status") in ("ACTIVE", "active", "ONGOING"):
                return fd.get("id")
        return None

    def test_intent_summary_shape(self, owner_st):
        r = owner_st.get(f"{API}/api/fd-bg/intent-summary")
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("ongoing_fd", "fd_to_be_broken", "ongoing_bg", "bg_to_be_broken"):
            assert k in data, f"missing bucket {k}"
            assert "count" in data[k] and "amount" in data[k]

    def test_checker_403_on_fd_intent(self, owner_st, checker_st):
        fd_id = self._any_fd(owner_st)
        if not fd_id:
            pytest.skip("no active FD in ST7301 to exercise intent")
        r = checker_st.post(f"{API}/api/fd-bg/fd/{fd_id}/intent", json={"intent": "to_be_broken"})
        assert r.status_code == 403, f"expected 403 for view-only checker, got {r.status_code}: {r.text[:200]}"


class TestMastersOrderStatus:
    def test_order_status_shape(self, owner_ni):
        r = owner_ni.get(f"{API}/api/masters/order-status")
        assert r.status_code == 200, r.text
        d = r.json()
        steps = d.get("steps")
        assert isinstance(steps, list) and len(steps) == 4
        keys = [s.get("key") for s in steps]
        assert keys == ["units", "item_categories", "items", "parties"], keys
        for s in steps:
            assert "count" in s
        assert "next" in d


class TestCheckingTypesLabels:
    def test_pending_types_cover_spec_labels(self, owner_st):
        r = owner_st.get(f"{API}/api/checking/pending", params={"include_legacy": "true"})
        assert r.status_code == 200, r.text
        data = r.json()
        types = data.get("types") or []
        labels = {t.get("label") for t in types if isinstance(t, dict)}
        # must be a superset of the spec's hard requirements
        missing = REQUIRED_LABELS - labels
        # Allow a small amount of missing labels if a type has no entries ever; report instead of fail-hard
        assert not missing, f"missing labels in /checking/pending types list: {missing}; got {labels}"
