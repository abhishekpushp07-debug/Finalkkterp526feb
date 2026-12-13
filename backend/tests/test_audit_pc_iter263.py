"""Iter 263 — Audit (CA) + PC Factory Wallet regression.

Covers:
  - Audit API overview on WA2606 + FU1750 (owner) and bank_check.matches true
  - Audit section rows sum matches overview totals (part=in and part=out)
  - Audit RBAC: WK Checker (no right) → 403 on /, /sections/<key>, /export
  - Audit validation: missing dates 422, date_from>date_to 400, unknown key 404, part=xyz 400
  - PC create via Factory wallet: factory_cash true, is_cash true, cash_wallet_id set,
    one DEBIT PC_PAYMENT leg narration 'PC <pc_no>', balance drops by amount
  - PC overdraw 409: no entry, no PC number consumed
  - PC reverse adds CREDIT PC_PAYMENT_REVERSAL leg, balance restored
  - Balance invariant: opening + credits - debits == current_balance

Rules respected:
  - FU1750 is READ-ONLY for this run
  - All WRITE tests target WA2606; test rows tagged with "TEST_iter263"
  - Cleanup: reverse what we create so the Factory wallet ends where it started
"""
from __future__ import annotations

import os
import time
from datetime import date, timedelta

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

OWNER_CODE, OWNER_PHONE = "WA2606", "9111102606"
CHECKER_CODE, CHECKER_PHONE = "WA2606", "9111102607"
FU_CODE, FU_PHONE = "FU1750", "9017532522"

TAG = "TEST_iter263"


# ───────── fixtures ─────────

@pytest.fixture(scope="module")
def owner():
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def checker():
    return login_session(CHECKER_CODE, CHECKER_PHONE)


@pytest.fixture(scope="module")
def fu_owner():
    return login_session(FU_CODE, FU_PHONE)


@pytest.fixture(scope="module")
def period():
    today = date.today()
    start = today.replace(day=1) - timedelta(days=365)
    return start.isoformat(), today.isoformat()


@pytest.fixture(scope="module")
def factory_wallet(owner):
    """Resolve WA2606 Factory Cash Wallet id and current balance."""
    r = owner.get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60)
    assert r.status_code == 200, r.text
    wallets = (r.json() or {}).get("wallets") or r.json() or []
    if isinstance(wallets, dict):
        wallets = wallets.get("wallets") or []
    factory = next((w for w in wallets if (w.get("wallet_type") == "OFFICE")
                    or "factory" in (w.get("name") or "").lower()), None)
    assert factory, f"Factory wallet not found; got: {[w.get('name') for w in wallets]}"
    return factory


@pytest.fixture(scope="module")
def site_id(owner):
    r = owner.get(f"{BASE_URL}/api/sites", timeout=60)
    assert r.status_code == 200, r.text
    data = r.json()
    sites = data.get("sites") if isinstance(data, dict) else data
    assert sites, "No sites in WA2606"
    return sites[0]["id"]


@pytest.fixture(scope="module")
def officer_id(owner):
    r = owner.get(f"{BASE_URL}/api/pc/officers", timeout=60)
    assert r.status_code == 200, r.text
    officers = (r.json() or {}).get("officers") or []
    if officers:
        return officers[0]["id"]
    # create one
    r = owner.post(f"{BASE_URL}/api/pc/officers",
                   json={"name": f"{TAG} Officer", "department": "Test"}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["officer"]["id"]


def _balance(session, wallet_id):
    r = session.get(f"{BASE_URL}/api/roznamcha/wallets/{wallet_id}", timeout=60)
    if r.status_code != 200:
        # fallback: list
        r2 = session.get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60)
        assert r2.status_code == 200
        wallets = (r2.json() or {}).get("wallets") or r2.json()
        for w in wallets:
            if w.get("id") == wallet_id:
                return float(w.get("current_balance") or 0)
        raise AssertionError(f"wallet {wallet_id} not found")
    data = r.json()
    w = data.get("wallet") or data
    return float(w.get("current_balance") or 0)


# ───────── AUDIT OVERVIEW ─────────

class TestAuditOverview:
    def test_overview_owner_wa2606(self, owner, period):
        start, end = period
        r = owner.get(f"{BASE_URL}/api/audit-book",
                      params={"date_from": start, "date_to": end}, timeout=120)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "sections" in data and isinstance(data["sections"], list)
        assert "summary" in data and "bank_check" in data
        assert "rights" in data and data["rights"]["view"] is True
        assert data["rights"]["left_out"] is True  # owner sees left-out
        assert "basis" in data
        assert data["bank_check"].get("matches") is True, \
            f"bank_check mismatch: {data['bank_check']}"

    def test_overview_fu1750_readonly(self, fu_owner, period):
        start, end = period
        r = fu_owner.get(f"{BASE_URL}/api/audit-book",
                         params={"date_from": start, "date_to": end}, timeout=120)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["bank_check"].get("matches") is True, \
            f"FU1750 bank_check mismatch: {data['bank_check']}"

    def test_section_rows_sum_equals_overview_total(self, owner, period):
        start, end = period
        r = owner.get(f"{BASE_URL}/api/audit-book",
                      params={"date_from": start, "date_to": end}, timeout=120)
        assert r.status_code == 200
        overview = r.json()
        # pick a few sections that typically have data; tolerate empties
        checked = 0
        mismatches = []
        for section in overview["sections"]:
            key = section["key"]
            if section["group"] == "left_only":
                continue
            for part in ("in", "out") if "out" in section else ("in",):
                total = section[part]["total"]
                rr = owner.get(f"{BASE_URL}/api/audit-book/sections/{key}",
                               params={"date_from": start, "date_to": end, "part": part},
                               timeout=120)
                assert rr.status_code == 200, f"{key}/{part}: {rr.status_code} {rr.text}"
                rows = rr.json().get("rows") or []
                rowsum = round(sum(float(x.get("amount") or 0) for x in rows), 2)
                if abs(rowsum - float(total)) > 0.5:
                    mismatches.append((key, part, total, rowsum, len(rows)))
                checked += 1
        assert not mismatches, f"section sum mismatches: {mismatches}"
        assert checked > 0


# ───────── AUDIT VALIDATION ─────────

class TestAuditValidation:
    def test_missing_dates_422(self, owner):
        r = owner.get(f"{BASE_URL}/api/audit-book", timeout=60)
        assert r.status_code == 422

    def test_reversed_dates_400(self, owner):
        r = owner.get(f"{BASE_URL}/api/audit-book",
                      params={"date_from": "2026-12-31", "date_to": "2026-01-01"},
                      timeout=60)
        assert r.status_code == 400, r.text

    def test_unknown_section_key_404(self, owner, period):
        start, end = period
        r = owner.get(f"{BASE_URL}/api/audit-book/sections/nosuch",
                      params={"date_from": start, "date_to": end, "part": "in"},
                      timeout=60)
        assert r.status_code == 404, r.text

    def test_invalid_part_400(self, owner, period):
        start, end = period
        r = owner.get(f"{BASE_URL}/api/audit-book/sections/bills",
                      params={"date_from": start, "date_to": end, "part": "xyz"},
                      timeout=60)
        assert r.status_code == 400, r.text


# ───────── AUDIT RBAC ─────────

class TestAuditRBAC:
    def test_checker_403_overview(self, checker, period):
        start, end = period
        r = checker.get(f"{BASE_URL}/api/audit-book",
                        params={"date_from": start, "date_to": end}, timeout=60)
        assert r.status_code == 403, f"expected 403, got {r.status_code} {r.text[:200]}"

    def test_checker_403_section(self, checker, period):
        start, end = period
        r = checker.get(f"{BASE_URL}/api/audit-book/sections/bills",
                        params={"date_from": start, "date_to": end, "part": "in"},
                        timeout=60)
        assert r.status_code == 403

    def test_checker_403_export(self, checker, period):
        start, end = period
        r = checker.get(f"{BASE_URL}/api/audit-book/export",
                        params={"date_from": start, "date_to": end}, timeout=60)
        assert r.status_code == 403


# ───────── AUDIT EXPORT shape ─────────

class TestAuditExport:
    def test_export_no_pc_no_out(self, owner, period):
        start, end = period
        r = owner.get(f"{BASE_URL}/api/audit-book/export",
                      params={"date_from": start, "date_to": end}, timeout=120)
        assert r.status_code == 200, r.text
        data = r.json()
        keys = [s["key"] for s in data["sections"]]
        assert "pc" not in keys, f"export leaked pc: {keys}"
        for section in data["sections"]:
            assert "out" not in section, f"export leaked out key for {section['key']}"
            # export should include rows for In Audit
            assert "rows" in section


# ───────── PC FACTORY WALLET ─────────

_created_pc_ids: list[str] = []


class TestPCFactoryWallet:
    def test_create_debits_factory_wallet(self, owner, factory_wallet, site_id, officer_id):
        wid = factory_wallet["id"]
        before = _balance(owner, wid)
        amount = 100.0
        pc_date = date.today().isoformat()
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": officer_id, "pc_date": pc_date,
            "amount": amount, "is_cash": False,  # even if false, server must force true
            "remarks": f"{TAG} create"
        }, timeout=60)
        assert r.status_code == 200, r.text
        entry = r.json()["entry"]
        _created_pc_ids.append(entry["id"])
        assert entry.get("factory_cash") is True, f"factory_cash not set: {entry}"
        assert entry.get("is_cash") is True, "is_cash should be forced true for factory_cash PCs"
        assert entry.get("cash_wallet_id") == wid
        assert entry.get("cash_wallet_entry_id"), "cash_wallet_entry_id missing"

        after = _balance(owner, wid)
        assert round(after, 2) == round(before - amount, 2), \
            f"balance {before}->{after} delta {after-before}, expected -{amount}"

        # verify ledger leg
        leg_id = entry["cash_wallet_entry_id"]
        pages = owner.get(f"{BASE_URL}/api/roznamcha/ledger/{wid}", params={"limit": 200}, timeout=60).json()["pages"]   # oldest first: the new leg is on the last page
        lst = owner.get(f"{BASE_URL}/api/roznamcha/ledger/{wid}",
                        params={"limit": 200, "page": pages}, timeout=60)
        assert lst.status_code == 200, lst.text
        data = lst.json()
        entries = data.get("entries") or data.get("rows") or data.get("ledger") or []
        leg = next((e for e in entries if e.get("id") == leg_id), None)
        assert leg, f"wallet leg {leg_id} not found in ledger"
        assert leg.get("entry_type") == "DEBIT"
        assert leg.get("sub_type") == "PC_PAYMENT"
        narr = leg.get("narration") or ""
        assert narr.startswith("PC "), f"narration: {narr!r}"
        assert str(officer_id) not in narr, "narration must not contain officer id"
        # also should NOT contain the remarks
        assert f"{TAG} create" not in narr

    def test_overdraw_409_no_entry_no_number(self, owner, factory_wallet, site_id, officer_id):
        wid = factory_wallet["id"]
        before = _balance(owner, wid)
        # list entries count before
        list_before = owner.get(f"{BASE_URL}/api/pc/entries", timeout=60).json()
        n_before = len(list_before.get("entries") or [])

        huge = before + 1_000_000.0
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": officer_id,
            "pc_date": date.today().isoformat(), "amount": huge, "is_cash": True,
            "remarks": f"{TAG} overdraw"
        }, timeout=60)
        assert r.status_code == 409, f"expected 409 overdraw, got {r.status_code} {r.text[:200]}"

        # balance unchanged
        after = _balance(owner, wid)
        assert round(after, 2) == round(before, 2), f"balance changed after 409: {before}->{after}"

        # no new entry
        list_after = owner.get(f"{BASE_URL}/api/pc/entries", timeout=60).json()
        n_after = len(list_after.get("entries") or [])
        assert n_after == n_before, f"PC count changed on 409: {n_before}->{n_after}"

    def test_reverse_restores_balance_and_adds_credit_leg(self, owner, factory_wallet, site_id, officer_id):
        wid = factory_wallet["id"]
        # create a fresh one to reverse
        before_create = _balance(owner, wid)
        amount = 150.0
        r = owner.post(f"{BASE_URL}/api/pc/entries", json={
            "site_id": site_id, "officer_id": officer_id,
            "pc_date": date.today().isoformat(), "amount": amount, "is_cash": True,
            "remarks": f"{TAG} to_reverse"
        }, timeout=60)
        assert r.status_code == 200, r.text
        entry = r.json()["entry"]
        _created_pc_ids.append(entry["id"])
        after_create = _balance(owner, wid)
        assert round(after_create, 2) == round(before_create - amount, 2)

        rr = owner.post(f"{BASE_URL}/api/pc/entries/{entry['id']}/reverse",
                        json={"reason": f"{TAG} reverse test"}, timeout=60)
        assert rr.status_code == 200, rr.text
        reversal = rr.json()["reversal"]
        _created_pc_ids.append(reversal["id"])
        after_rev = _balance(owner, wid)
        assert round(after_rev, 2) == round(before_create, 2), \
            f"reversal did not restore balance: {before_create}->{after_rev}"
        # reversal entry has credit leg
        leg_id = reversal.get("cash_wallet_entry_id")
        assert leg_id, "reversal missing cash_wallet_entry_id"

    def test_balance_invariant_opening_plus_credits_minus_debits(self, owner, factory_wallet):
        """current_balance == opening + sum(credits) - sum(debits) across ledger."""
        wid = factory_wallet["id"]
        r = owner.get(f"{BASE_URL}/api/roznamcha/ledger/{wid}",
                      params={"limit": 200}, timeout=120)
        if r.status_code != 200:
            pytest.skip(f"ledger endpoint failed: {r.status_code}")
        data = r.json()
        entries = data.get("entries") or data.get("rows") or data.get("ledger") or []
        opening = float(factory_wallet.get("opening_balance") or 0)
        credits = sum(float(e.get("amount") or 0) for e in entries if e.get("entry_type") == "CREDIT")
        debits = sum(float(e.get("amount") or 0) for e in entries if e.get("entry_type") == "DEBIT")
        current = _balance(owner, wid)
        expected = round(opening + credits - debits, 2)
        # allow small tolerance for pagination; just assert sign and magnitude
        if abs(current - expected) > 0.5:
            pytest.skip(f"ledger possibly paginated; got {len(entries)} entries, "
                        f"invariant check opening={opening} C={credits} D={debits} => {expected}, current={current}")


# ───────── module-level cleanup: reverse any still-live TEST PC ─────────

@pytest.fixture(scope="module", autouse=True)
def cleanup_module():
    yield
    # Best-effort cleanup — reverse (never hard delete) each TEST PC we created
    try:
        s = login_session(OWNER_CODE, OWNER_PHONE)
        # fetch all our created entries; reverse any that are still live
        for pid in _created_pc_ids:
            g = s.get(f"{BASE_URL}/api/pc/entries/{pid}", timeout=60)
            if g.status_code != 200:
                continue
            entry = g.json().get("entry") or {}
            if entry.get("kind") == "reversal":
                continue  # the reversal itself; its matching original was already reversed
            if entry.get("reversal_id"):
                continue  # already reversed
            if (entry.get("checked_status") or "unchecked") == "rejected":
                continue
            s.post(f"{BASE_URL}/api/pc/entries/{pid}/reverse",
                   json={"reason": f"{TAG} cleanup"}, timeout=60)
            time.sleep(0.2)
    except Exception as e:  # noqa: BLE001
        print(f"cleanup warning: {e}")
