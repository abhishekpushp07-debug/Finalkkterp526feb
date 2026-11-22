"""Iteration 244: PC module + KPI 'ek rupaya sirf ek tab me' + Wallet Low Alert + Bill source challan.

Test companies used (per /app/memory/test_credentials.md):
 - WA2606 (Wallet/Kharch/PC): owner 9111102606, checker 9111102607
 - NI0901 (Step9 w/ converted bills): owner 9111100901, emp 9111100908 (for bill-only grant)

Never writes to FU1750/JO2026/live. All created test data is reversed/rejected (nothing hard-deleted).
"""
from __future__ import annotations

import os
import sys
import uuid
import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = f"IT244_{uuid.uuid4().hex[:6]}"


# ---------- fixtures ----------
@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def checker():
    return login_session("WA2606", "9111102607")


@pytest.fixture(scope="module")
def ni_owner():
    return login_session("NI0901", "9111100901")


@pytest.fixture(scope="module")
def site_id(owner):
    r = owner.get(f"{BASE_URL}/api/sites", timeout=60)
    assert r.status_code == 200, r.text
    sites = r.json().get("sites") or r.json().get("data", {}).get("sites") or []
    assert sites, "no sites in WA2606"
    # prefer WK Site A
    for s in sites:
        if "WK Site" in (s.get("name") or ""):
            return s["id"]
    return sites[0]["id"]


@pytest.fixture(scope="module", autouse=True)
def tracker():
    state = {"officers": [], "entries": [], "reversals": [], "common_limit_before": "unset"}
    yield state
    # Best-effort cleanup via Reverse / inactive (never hard delete)
    s = login_session("WA2606", "9111102606")
    for eid in state["entries"]:
        try:
            # Attempt reverse (if still live)
            s.post(f"{BASE_URL}/api/pc/entries/{eid}/reverse",
                   json={"reason": f"{TAG} cleanup"}, timeout=30)
        except Exception:
            pass
    for oid in state["officers"]:
        try:
            s.put(f"{BASE_URL}/api/pc/officers/{oid}",
                  json={"name": f"TEST_{TAG}_off_inact", "status": "inactive"}, timeout=30)
        except Exception:
            pass
    # restore common wallet limit to original (clear what we set)
    try:
        if state["common_limit_before"] != "unset":
            s.put(f"{BASE_URL}/api/roznamcha/low-limit",
                  json={"limit": state["common_limit_before"]}, timeout=30)
    except Exception:
        pass


# ---------- PC OFFICERS ----------
class TestPCOfficers:
    def test_create_officer(self, owner, tracker):
        name = f"TEST_{TAG}_Off_A"
        r = owner.post(f"{BASE_URL}/api/pc/officers",
                       json={"name": name, "department": f"{TAG}_Dept", "designation": "Clerk"}, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()["officer"]
        assert data["name"] == name
        assert data["status"] == "active"
        tracker["officers"].append(data["id"])
        tracker["officer_id"] = data["id"]
        tracker["officer_name"] = name

    def test_duplicate_officer_409(self, owner, tracker):
        name = tracker["officer_name"]
        r = owner.post(f"{BASE_URL}/api/pc/officers",
                       json={"name": name, "department": f"{TAG}_Dept"}, timeout=30)
        assert r.status_code == 409, r.text

    def test_rename_propagates(self, owner, tracker, site_id):
        # Create an entry then rename the officer → officer_name updates on existing entries
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 100.00, "given_by": "TEST_GB", "is_cash": True, "remarks": f"{TAG} rename"
        }, timeout=30)
        assert ent.status_code == 200, ent.text
        eid = ent.json()["entry"]["id"]
        tracker["entries"].append(eid)

        new_name = f"TEST_{TAG}_Off_A_v2"
        r = owner.put(f"{BASE_URL}/api/pc/officers/{tracker['officer_id']}",
                      json={"name": new_name, "department": f"{TAG}_Dept"}, timeout=30)
        assert r.status_code == 200, r.text
        # fetch entry and check officer_name is renamed
        g = owner.get(f"{BASE_URL}/api/pc/entries/{eid}", timeout=30)
        assert g.status_code == 200
        assert g.json()["entry"]["officer_name"] == new_name
        tracker["officer_name"] = new_name

    def test_inactive_blocks_new_entry(self, owner, tracker, site_id):
        r = owner.put(f"{BASE_URL}/api/pc/officers/{tracker['officer_id']}",
                      json={"name": tracker["officer_name"], "department": f"{TAG}_Dept",
                            "status": "inactive"}, timeout=30)
        assert r.status_code == 200
        bad = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 10, "given_by": "x", "is_cash": True, "remarks": f"{TAG}"
        }, timeout=30)
        assert bad.status_code == 409, bad.text
        # reactivate
        owner.put(f"{BASE_URL}/api/pc/officers/{tracker['officer_id']}",
                  json={"name": tracker["officer_name"], "department": f"{TAG}_Dept", "status": "active"}, timeout=30)


def _today(sess):
    # Pull 'today' from the server by creating no data — use any API that echoes a date; fall back to local date from entries list filter.
    # Simplest safe: use /api/pc/entries endpoint date math via a probe: /api/health? Just use local date tz IST.
    from datetime import datetime, timezone, timedelta
    # server clock is in Nov 2026; use UTC-ish IST today
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()


# ---------- PC ENTRY VALIDATION ----------
class TestPCEntryValidation:
    def test_future_date_400(self, owner, tracker, site_id):
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": "2099-01-01",
            "amount": 50, "is_cash": True
        }, timeout=30)
        assert r.status_code == 400, r.text

    def test_amount_three_decimals_400(self, owner, tracker, site_id):
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 10.123, "is_cash": True
        }, timeout=30)
        assert r.status_code == 400

    def test_amount_zero_rejected(self, owner, tracker, site_id):
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 0, "is_cash": True
        }, timeout=30)
        assert r.status_code in (400, 422)

    def test_missing_officer_400(self, owner, site_id):
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": "nonexistent", "pc_date": _today(owner),
            "amount": 10, "is_cash": True
        }, timeout=30)
        assert r.status_code == 400

    def test_list_totals_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/pc/entries", timeout=60)
        assert r.status_code == 200, r.text
        j = r.json()
        for k in ("total", "cash", "non_cash", "entries", "rejected"):
            assert k in j["totals"], j
        assert "rights" in j


# ---------- PC EDIT + REVERSE ----------
class TestPCEditReverse:
    def test_edit_requires_reason(self, owner, tracker, site_id):
        # create fresh entry
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 55, "is_cash": True, "remarks": f"{TAG} edit"
        }, timeout=30).json()["entry"]
        tracker["entries"].append(ent["id"])
        tracker["edit_entry_id"] = ent["id"]
        bad = owner.put(f"{BASE_URL}/api/pc/entries/{ent['id']}", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": ent["pc_date"],
            "amount": 66, "is_cash": True, "reason": "ab"  # <3 chars
        }, timeout=30)
        assert bad.status_code == 400, bad.text

    def test_edit_no_change_409(self, owner, tracker, site_id):
        eid = tracker["edit_entry_id"]
        g = owner.get(f"{BASE_URL}/api/pc/entries/{eid}", timeout=30).json()["entry"]
        r = owner.put(f"{BASE_URL}/api/pc/entries/{eid}", json={
            "site_id": g["site_id"], "officer_id": g["officer_id"], "pc_date": g["pc_date"],
            "amount": g["amount"], "is_cash": g["is_cash"], "given_by": g.get("given_by", ""),
            "remarks": g.get("remarks", ""), "reason": "no change test"
        }, timeout=30)
        assert r.status_code == 409

    def test_edit_valid_resets_unchecked(self, owner, tracker, site_id):
        eid = tracker["edit_entry_id"]
        r = owner.put(f"{BASE_URL}/api/pc/entries/{eid}", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 77, "is_cash": True, "remarks": f"{TAG} edited", "reason": "typo in amount"
        }, timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["entry"]["checked_status"] == "unchecked"
        assert r.json()["entry"]["amount"] == 77

    def test_reverse_creates_minus_entry(self, owner, tracker, site_id):
        # Fresh entry to reverse
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 42, "is_cash": True, "remarks": f"{TAG} rev"
        }, timeout=30).json()["entry"]
        tracker["entries"].append(ent["id"])
        r = owner.post(f"{BASE_URL}/api/pc/entries/{ent['id']}/reverse",
                       json={"reason": "wrong amount"}, timeout=30)
        assert r.status_code == 200, r.text
        rev = r.json()["reversal"]
        assert rev["amount"] == -42
        assert rev["pc_no"].startswith("PCR")
        tracker["reversals"].append(rev["id"])
        # second reverse → 409
        r2 = owner.post(f"{BASE_URL}/api/pc/entries/{ent['id']}/reverse",
                        json={"reason": "wrong amount again"}, timeout=30)
        assert r2.status_code == 409


# ---------- PC MAKER-CHECKER ----------
class TestPCMakerChecker:
    def test_owner_cannot_check_own(self, owner, tracker, site_id):
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 11, "is_cash": True, "remarks": f"{TAG} maker"
        }, timeout=30).json()["entry"]
        tracker["entries"].append(ent["id"])
        tracker["maker_entry_id"] = ent["id"]
        r = owner.post(f"{BASE_URL}/api/pc/entries/{ent['id']}/check",
                       json={"status": "checked"}, timeout=30)
        assert r.status_code == 403, r.text

    def test_checker_without_pc_right_403(self, checker, tracker):
        eid = tracker["maker_entry_id"]
        r = checker.post(f"{BASE_URL}/api/pc/entries/{eid}/check",
                         json={"status": "checked"}, timeout=30)
        # Checker currently has no finance.pc.* right → 403 on every /api/pc/*
        assert r.status_code == 403, r.text


# ---------- PC PRIVACY ----------
class TestPCPrivacy:
    def test_list_entries_403_without_right(self, checker):
        r = checker.get(f"{BASE_URL}/api/pc/entries", timeout=30)
        assert r.status_code == 403, r.text

    def test_officers_list_403(self, checker):
        r = checker.get(f"{BASE_URL}/api/pc/officers", timeout=30)
        assert r.status_code == 403, r.text

    def test_checking_pending_hides_pc(self, checker):
        # user without finance.pc.view sees no pc rows under /api/checking/pending
        r = checker.get(f"{BASE_URL}/api/checking/pending", timeout=60)
        assert r.status_code == 200, r.text
        rows = r.json().get("entries") or r.json().get("items") or r.json().get("data") or []
        if isinstance(rows, dict):
            rows = rows.get("entries") or []
        pc_rows = [e for e in rows if (e.get("_module") or e.get("module")) == "pc_entries"]
        assert pc_rows == [], f"PC rows leaked to no-right user: {len(pc_rows)}"


# ---------- KPI: 'ek rupaya sirf ek tab me' ----------
class TestKPIMath:
    @staticmethod
    def _summary(sess, site_id):
        r = sess.get(f"{BASE_URL}/api/dashboard/company-report/summary_v1", timeout=120)
        assert r.status_code == 200, r.text
        payload = r.json()
        # locate site row
        rows = (payload.get("site_table") or payload.get("sites")
                or payload.get("data", {}).get("site_table")
                or payload.get("data", {}).get("sites") or [])
        row = next((s for s in rows if s.get("site_id") == site_id), None)
        assert row, f"site {site_id} not found in summary_v1"
        return row

    def test_tabs_sum_equals_total_cost(self, owner, site_id):
        row = self._summary(owner, site_id)
        total_cost = row["total_cost"]
        parts = round(row["non_supplier_cost"] + row["other_cost"] + row["pc_cost"], 2)
        assert abs(total_cost - parts) < 0.01, (total_cost, parts, row)
        total_expense = row["total_expense"]
        assert abs(total_expense - round(row["total_bill_value"] + total_cost, 2)) < 0.01

    def test_pc_creates_moves_only_pc_and_totals(self, owner, tracker, site_id):
        before = self._summary(owner, site_id)
        X = 123.45
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": X, "is_cash": True, "remarks": f"{TAG} KPI-X"
        }, timeout=30).json()["entry"]
        tracker["entries"].append(ent["id"])
        tracker["kpi_entry_id"] = ent["id"]
        tracker["kpi_amount"] = X
        after = self._summary(owner, site_id)

        def d(k):
            return round(after[k] - before[k], 2)

        assert d("pc_cost") == X, d("pc_cost")
        assert d("total_cost") == X
        assert d("total_expense") == X
        assert d("non_supplier_cost") == 0
        assert d("other_cost") == 0
        assert d("total_bill_value") == 0
        # Supplier tabs unchanged (info-only)
        assert d("supplier_payment") == 0
        assert d("advance_to_supplier") == 0

    def test_reverse_nets_to_zero(self, owner, tracker, site_id):
        before = self._summary(owner, site_id)
        # create + reverse
        ent = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": tracker["officer_id"], "pc_date": _today(owner),
            "amount": 50, "is_cash": True, "remarks": f"{TAG} rev-net"
        }, timeout=30).json()["entry"]
        tracker["entries"].append(ent["id"])
        rev = owner.post(f"{BASE_URL}/api/pc/entries/{ent['id']}/reverse",
                         json={"reason": "net-zero test"}, timeout=30)
        assert rev.status_code == 200
        tracker["reversals"].append(rev.json()["reversal"]["id"])
        after = self._summary(owner, site_id)
        assert abs(after["pc_cost"] - before["pc_cost"]) < 0.01
        assert abs(after["total_expense"] - before["total_expense"]) < 0.01


# ---------- WALLET LOW ALERT ----------
class TestWalletLowAlert:
    def test_get_low_limit_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/roznamcha/low-limit", timeout=30)
        assert r.status_code == 200, r.text
        j = r.json()
        for k in ("common_low_limit", "low_count", "low_wallets"):
            assert k in j

    def test_negative_limit_rejected(self, owner, tracker):
        # snapshot current common
        cur = owner.get(f"{BASE_URL}/api/roznamcha/low-limit", timeout=30).json()
        tracker["common_limit_before"] = cur.get("common_low_limit")
        r = owner.put(f"{BASE_URL}/api/roznamcha/low-limit", json={"limit": -10}, timeout=30)
        assert r.status_code in (400, 422), r.text

    def test_set_and_clear_common(self, owner, tracker):
        r = owner.put(f"{BASE_URL}/api/roznamcha/low-limit", json={"limit": 999999}, timeout=30)
        assert r.status_code == 200
        assert r.json()["common_low_limit"] == 999999
        # low_count should now be > 0 for staff wallets under ₹999999
        got = owner.get(f"{BASE_URL}/api/roznamcha/low-limit", timeout=30).json()
        assert got["low_count"] >= 1, got
        # clear
        c = owner.put(f"{BASE_URL}/api/roznamcha/low-limit", json={"limit": None}, timeout=30)
        assert c.status_code == 200
        assert c.json()["common_low_limit"] is None

    def test_factory_cash_never_low_without_own_limit(self, owner):
        owner.put(f"{BASE_URL}/api/roznamcha/low-limit", json={"limit": 999999999}, timeout=30)
        try:
            g = owner.get(f"{BASE_URL}/api/roznamcha/low-limit", timeout=30).json()
            # No Factory Cash wallet in low list under common-only rule
            for w in g["low_wallets"]:
                assert not w.get("is_factory_cash"), f"Factory Cash flagged low by common: {w}"
        finally:
            owner.put(f"{BASE_URL}/api/roznamcha/low-limit", json={"limit": None}, timeout=30)


# ---------- BILL SOURCE CHALLAN ----------
class TestBillSourceChallan:
    def test_404_for_direct_bill(self, ni_owner):
        # Find a bill without source_challan_id; GET /api/bills, filter
        r = ni_owner.get(f"{BASE_URL}/api/bills", params={"limit": 100}, timeout=60)
        assert r.status_code == 200, r.text
        bills = r.json().get("bills") or r.json().get("data", {}).get("bills") or []
        direct = next((b for b in bills if not b.get("source_challan_id")), None)
        if not direct:
            pytest.skip("No direct (non-converted) bills in NI0901 to test 404")
        resp = ni_owner.get(f"{BASE_URL}/api/bills/{direct['id']}/source-challan", timeout=30)
        assert resp.status_code == 404, resp.text

    def test_200_for_converted_bill(self, ni_owner):
        r = ni_owner.get(f"{BASE_URL}/api/bills", params={"limit": 100}, timeout=60)
        bills = r.json().get("bills") or r.json().get("data", {}).get("bills") or []
        conv = next((b for b in bills if b.get("source_challan_id")), None)
        if not conv:
            pytest.skip("No converted bills in NI0901")
        resp = ni_owner.get(f"{BASE_URL}/api/bills/{conv['id']}/source-challan", timeout=30)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "challan" in data or "id" in data or "challan_no" in data, data
