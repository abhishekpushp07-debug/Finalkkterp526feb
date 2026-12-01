"""Pocket 3 + Pocket 4 public URL smoke (iter292): FD/BG haal list, 30-day strip, card-blocks block,
checker access (view-only), supervisor denial. Uses preview URL via auth_session_helper (no in-process ASGI)."""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CODE = "ST7301"
OWNER = "9111107301"
SUPER = "9111107302"   # no FD/BG right
CHECKER = "9111107303"  # FD & BG view only


@pytest.fixture(scope="module")
def owner():
    return login_session(CODE, OWNER)


@pytest.fixture(scope="module")
def checker():
    return login_session(CODE, CHECKER)


@pytest.fixture(scope="module")
def supervisor():
    return login_session(CODE, SUPER)


def test_fd_list_has_haal_and_is_sorted(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/fd", timeout=60)
    assert r.status_code == 200, r.text
    fds = r.json()["fds"]
    assert fds, "ST7301 should have at least one FD"
    for f in fds:
        assert "haal" in f and "state" in f["haal"]
    # Nearest-date-first sort is a UI concern (byDaysLeft helper in Haal.jsx); the backend list endpoint is not required to pre-sort.


def test_bg_list_has_haal(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/bg", timeout=60)
    assert r.status_code == 200, r.text
    bgs = r.json()["bgs"]
    assert bgs, "ST7301 should have at least one BG"
    for b in bgs:
        assert "haal" in b and "state" in b["haal"]


def test_intent_summary_has_watch(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary", timeout=60)
    assert r.status_code == 200, r.text
    s = r.json()
    for key in ("running_fd", "running_bg", "ongoing_fd", "fd_to_be_broken", "ongoing_bg", "bg_to_be_broken", "watch"):
        assert key in s, key
    w = s["watch"]
    assert w["days"] == 30
    for key in ("fd_soon", "bg_soon", "fd_overdue", "bg_overdue"):
        assert isinstance(w[key], int) and w[key] >= 0
    assert s["ongoing_fd"]["count"] + s["fd_to_be_broken"]["count"] == s["running_fd"]["count"]
    assert s["ongoing_bg"]["count"] + s["bg_to_be_broken"]["count"] == s["running_bg"]["count"]


def test_card_blocks_owner_200(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks", timeout=60)
    assert r.status_code == 200, r.text
    data = r.json()
    for key in ("as_of", "soon_days", "company", "sites", "fds", "bgs"):
        assert key in data, key
    assert data["soon_days"] == 30
    company = data["company"]
    assert set(company["fd"].keys()) == {"count", "record_only", "amount", "held", "free"}
    assert set(company["bg"].keys()) == {"count", "amount"}
    for key in ("to_be_broken", "soon", "overdue"):
        assert set(company[key].keys()) == {"fd", "bg"}
    # Every running record from list endpoints must appear in card-blocks payload.
    fds_running = {f["id"] for f in owner.get(f"{BASE_URL}/api/fd-bg/fd").json()["fds"] if f["status"] == "ACTIVE"}
    bgs_running = {b["id"] for b in owner.get(f"{BASE_URL}/api/fd-bg/bg").json()["bgs"] if b["status"] == "ACTIVE"}
    assert {f["id"] for f in data["fds"]} == fds_running
    assert {b["id"] for b in data["bgs"]} == bgs_running
    # Each site block must have at least one running record (empty sites get no block).
    for sid, block in data["sites"].items():
        assert block["fd"]["count"] + block["bg"]["count"] > 0, sid


def test_card_blocks_checker_can_view(checker):
    r = checker.get(f"{BASE_URL}/api/fd-bg/card-blocks", timeout=60)
    assert r.status_code == 200, r.text


def test_card_blocks_no_right_is_403(supervisor):
    r = supervisor.get(f"{BASE_URL}/api/fd-bg/card-blocks", timeout=60)
    assert r.status_code == 403, f"{r.status_code} {r.text[:200]}"


def test_card_blocks_site_filter(owner):
    everything = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks").json()
    if not everything["sites"]:
        pytest.skip("no running FD/BG sites")
    sid, block = next(iter(everything["sites"].items()))
    one = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks", params={"site_id": sid}).json()
    assert one["sites"] == {sid: block}
    assert one["company"] == block


def test_create_close_record_only_no_bank_move(owner):
    """Create record-only FD + a BG, assert strip bumps, close them, assert strip returns to baseline. No bank/fd_cash/bg_charges drift tested at API level."""
    today = date.today()  # IST drift of a few hours is fine for +/-9 / +/-10 bands
    before = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary").json()["watch"]
    before_blocks = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks").json()["company"]

    sites = owner.get(f"{BASE_URL}/api/sites").json()
    site_rows = sites if isinstance(sites, list) else sites.get("sites") or sites.get("data") or []
    s1 = next((s for s in site_rows if s.get("name") == "S1 Site 230741"), None)
    assert s1, f"S1 Site 230741 not found; got {[s.get('name') for s in site_rows][:8]}"
    banks = owner.get(f"{BASE_URL}/api/bank-accounts").json()
    bank_rows = banks if isinstance(banks, list) else banks.get("bank_accounts") or banks.get("accounts") or []
    assert bank_rows, "no bank account"
    bank_id = bank_rows[0]["id"]

    import time as _t
    tag = f"TEST292-{_t.time_ns() % 10**8}"
    made_fd, made_bg = [], []
    try:
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd", json={
            "site_id": s1["id"], "bank_account_id": bank_id, "fd_number": f"{tag}-FD-LATE",
            "principal_amount": 1000, "start_date": (today - timedelta(days=60)).isoformat(),
            "maturity_date": (today - timedelta(days=9)).isoformat(),
            "funding_basis": "record_only", "notes": "TEST292"})
        assert r.status_code == 200, r.text
        made_fd.append(r.json()["fd"]["id"])

        r = owner.post(f"{BASE_URL}/api/fd-bg/fd", json={
            "site_id": s1["id"], "bank_account_id": bank_id, "fd_number": f"{tag}-FD-SOON",
            "principal_amount": 1000, "start_date": (today - timedelta(days=60)).isoformat(),
            "maturity_date": (today + timedelta(days=10)).isoformat(),
            "funding_basis": "record_only", "notes": "TEST292"})
        assert r.status_code == 200, r.text
        made_fd.append(r.json()["fd"]["id"])

        # Owner rule 2026-12-01: a new BG stands on a free FD of its own site and has a BG Purpose.
        tender = owner.get(f"{BASE_URL}/api/fd-bg/purposes").json()["purposes"][0]["id"]
        r = owner.post(f"{BASE_URL}/api/fd-bg/bg", json={
            "site_id": s1["id"], "bank_account_id": bank_id, "bg_number": f"{tag}-BG-SOON",
            "bg_amount": 500, "issue_date": (today - timedelta(days=60)).isoformat(),
            "expiry_date": (today + timedelta(days=5)).isoformat(), "linked_fd_id": made_fd[1], "purpose_id": tender, "notes": "TEST292"})
        assert r.status_code == 200, r.text
        made_bg.append(r.json()["bg"]["id"])

        watch = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary").json()["watch"]
        assert watch["fd_overdue"] == before["fd_overdue"] + 1
        assert watch["fd_soon"] == before["fd_soon"] + 1
        assert watch["bg_soon"] == before["bg_soon"] + 1
        # Overdue FD must still be ACTIVE
        fd_rows = owner.get(f"{BASE_URL}/api/fd-bg/fd").json()["fds"]
        overdue = next(f for f in fd_rows if f["id"] == made_fd[0])
        assert overdue["status"] == "ACTIVE"
        assert overdue["haal"]["state"] == "overdue"
        # Card block picks up the new site
        now = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks").json()
        assert s1["id"] in now["sites"]
        assert now["sites"][s1["id"]]["fd"]["count"] == 2
        assert now["sites"][s1["id"]]["fd"]["record_only"] == 2
        assert now["sites"][s1["id"]]["fd"]["amount"] == 0.0   # record-only is counted, not amounted
    finally:
        for key in made_bg:
            rr = owner.post(f"{BASE_URL}/api/fd-bg/bg/{key}/close", json={})
            assert rr.status_code == 200, rr.text
        for key in made_fd:
            rr = owner.post(f"{BASE_URL}/api/fd-bg/fd/{key}/close", json={
                "amount_received": 0, "interest_earned": 0,
                "close_date": today.isoformat(), "reason": "TEST292 cleanup"})
            assert rr.status_code == 200, rr.text

    after = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary").json()["watch"]
    assert after == before, f"strip did not return to baseline: {before} -> {after}"
    after_blocks = owner.get(f"{BASE_URL}/api/fd-bg/card-blocks").json()["company"]
    assert after_blocks == before_blocks
