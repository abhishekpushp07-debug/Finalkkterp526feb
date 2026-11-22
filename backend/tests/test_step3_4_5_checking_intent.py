"""Step 3/4/5 end-to-end: Checking registry for new entry types, 30s timer + checkbox,
BG close re-queues, Control & Audit parity, and FD/BG Ongoing/To-be-broken intent.
ALL writes in ST7301. JO2026 is used read-only for cross-company 404 and permission checks."""
from __future__ import annotations

import time
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
import requests

from auth_session_helper import BASE_URL, login_session


RUN_TAG = f"S4T{int(time.time()) % 100000}"
TODAY = date.today().isoformat()
MATURITY = (date.today() + timedelta(days=365)).isoformat()
EXPIRY = (date.today() + timedelta(days=180)).isoformat()


# --- fixtures -----------------------------------------------------------------

@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


CHECKER_PHONE, CHECKER_NAME = "9111107303", "Step Checker"


@pytest.fixture(scope="module")
def checker(owner):
    """Maker-checker (owner rule 2026-11-22): the maker never checks his own entry, so a second ST7301 person checks.
    Made once by normal employee signup; giving access is the approval."""
    def find():
        rows = owner.get(f"{BASE_URL}/api/access-control/users", params={"search": CHECKER_NAME}).json()["users"]
        return next((u for u in rows if u["name"] == CHECKER_NAME), None)
    person = find()
    if not person:
        r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": "ST7301", "phone": CHECKER_PHONE, "name": CHECKER_NAME}, timeout=60)
        assert r.status_code == 200, r.text
        person = find()
    sections = {s["section"]: s["columns"] for s in owner.get(f"{BASE_URL}/api/access-control/sections").json()["sections"]}
    wanted = set(sections["Checking"]["view"] + sections["Checking"]["check"] + sections["FD & BG"]["view"] + sections["Receipts & Income"]["view"])
    access = owner.get(f"{BASE_URL}/api/access-control/users/{person['id']}").json()
    if not wanted <= set(access.get("permission_keys") or []):
        r = owner.put(f"{BASE_URL}/api/access-control/users/{person['id']}", json={
            "role_ids": access.get("role_ids") or [], "expected_revision": access.get("access_revision") or 0,
            "direct_permission_keys": sorted(wanted | set(access.get("direct_permission_keys") or []))})
        assert r.status_code == 200, r.text
    return login_session("ST7301", CHECKER_PHONE)


@pytest.fixture(scope="module")
def jo_owner():
    """Cross-company read-only owner (JO2026)."""
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def site_id(owner):
    r = owner.get(f"{BASE_URL}/api/sites")
    assert r.status_code == 200, r.text
    sites = r.json().get("sites") or []
    assert sites, "no sites in ST7301"
    # Prefer a real site (not OFFICE) so site_scope works
    for s in sites:
        if s.get("name") != "OFFICE":
            return s["id"]
    return sites[0]["id"]


@pytest.fixture(scope="module")
def bank_id(owner):
    """Create a bank account once per run."""
    r = owner.get(f"{BASE_URL}/api/bank-accounts")
    assert r.status_code == 200, r.text
    existing = [a for a in r.json().get("accounts", []) if a.get("bank_name", "").startswith(RUN_TAG) or True]
    if existing:
        return existing[0]["id"]
    payload = {
        "bank_name": f"{RUN_TAG} Bank",
        "account_name": f"{RUN_TAG} Account",
        "account_no": f"999{int(time.time())%10000000:07d}",
        "ifsc_code": "HDFC0000001",
        "branch": "Main",
        "opening_balance": 0,
        "opening_balance_date": TODAY,
    }
    c = owner.post(f"{BASE_URL}/api/bank-accounts", json=payload)
    assert c.status_code == 200, c.text
    return c.json()["account"]["id"]


# --- Step 4: create new-type entries so they reach Checking -------------------

@pytest.fixture(scope="module")
def made(owner, site_id, bank_id):
    """Create: FD, linked BG, BG charge, Other-income. Return ids used by tests."""
    created = {}

    # FD
    r = owner.post(f"{BASE_URL}/api/fd-bg/fd", json={
        "site_id": site_id, "bank_account_id": bank_id,
        "fd_number": f"{RUN_TAG}-FD",
        "principal_amount": 100000.0,
        "start_date": TODAY, "maturity_date": MATURITY,
        "interest_rate": 7.0, "funding_basis": "funded",
    })
    assert r.status_code == 200, r.text
    created["fd"] = r.json()["fd"]["id"]

    # BG linked to FD
    r = owner.post(f"{BASE_URL}/api/fd-bg/bg", json={
        "site_id": site_id, "bank_account_id": bank_id,
        "bg_number": f"{RUN_TAG}-BG",
        "beneficiary_name": f"{RUN_TAG} Beneficiary",
        "bg_amount": 50000.0,
        "issue_date": TODAY, "expiry_date": EXPIRY,
        "linked_fd_id": created["fd"], "lien_amount": 50000.0,
    })
    assert r.status_code == 200, r.text
    created["bg"] = r.json()["bg"]["id"]

    # BG charge
    r = owner.post(f"{BASE_URL}/api/fd-bg/bg/{created['bg']}/charges", json={
        "charge_date": TODAY, "charge_type": "COMMISSION",
        "amount": 1000.0, "gst_amount": 180.0, "remarks": f"{RUN_TAG} charge",
    })
    assert r.status_code == 200, r.text
    created["bg_charge"] = r.json()["charge"]["id"]

    # Other income
    r = owner.post(f"{BASE_URL}/api/other-income/entries", json={
        "site_id": site_id, "income_source": "Service Income",
        "received_from": f"{RUN_TAG} Customer", "income_date": TODAY,
        "payment_mode": "cash", "cash_amount": 2500.0,
        "remarks": f"{RUN_TAG} oi",
    })
    assert r.status_code == 200, r.text
    created["other_income"] = r.json()["entry"]["id"]

    return created


# --- STEP 4 tests -------------------------------------------------------------

class TestCheckingPending:
    def test_new_types_in_pending(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/checking/pending")
        assert r.status_code == 200, r.text
        body = r.json()
        by_id = {e["id"]: e for e in body["entries"]}
        for key in ("fd", "bg", "bg_charge", "other_income"):
            eid = made[key]
            assert eid in by_id, f"{key} missing in pending (id {eid})"
            e = by_id[eid]
            assert e.get("_generic") is True
            assert e.get("_module")
            assert e.get("_label")
            assert e.get("_ref")
            assert e.get("_amount") is not None
            assert e.get("checked_status") == "unchecked"
        # types[] with counts, and legacy_total exists
        assert "legacy_total" in body
        assert isinstance(body["types"], list) and body["types"]
        type_keys = {t["key"] for t in body["types"]}
        for k in ("fd_master", "bg_master", "bg_charges", "other_income"):
            assert k in type_keys, f"type {k} missing in types[]"

    def test_module_filter(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "fd_master"})
        assert r.status_code == 200
        entries = r.json()["entries"]
        assert entries, "fd_master filter returned none"
        assert all(e["_module"] == "fd_master" for e in entries)
        assert any(e["id"] == made["fd"] for e in entries)

    def test_include_legacy_only_returns_legacy(self, owner):
        r = owner.get(f"{BASE_URL}/api/checking/pending", params={"include_legacy": "true"})
        assert r.status_code == 200
        entries = r.json()["entries"]
        # all returned entries must be marked legacy=True
        for e in entries:
            assert e.get("_legacy") is True, f"non-legacy leaked: {e.get('_module')} {e.get('id')}"


class TestCheckingDetail:
    def test_detail_ok(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/checking/fd_master/{made['fd']}/detail")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["entry"]["id"] == made["fd"]
        assert isinstance(body["fields"], list) and body["fields"]
        assert "lines" in body and isinstance(body["lines"], list)
        assert "attachments" in body and isinstance(body["attachments"], list)

    def test_detail_unknown_module_400(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/checking/not_a_module/{made['fd']}/detail")
        assert r.status_code == 400, r.text

    def test_detail_wrong_id_404(self, owner):
        r = owner.get(f"{BASE_URL}/api/checking/fd_master/{uuid.uuid4()}/detail")
        assert r.status_code == 404, r.text

    def test_cross_company_404(self, jo_owner, made):
        # JO2026 owner asking for ST7301's FD id -> must 404 (not cross-company leak)
        r = jo_owner.get(f"{BASE_URL}/api/checking/fd_master/{made['fd']}/detail")
        assert r.status_code == 404, r.text


class TestCheckingTimerCheckbox:
    def test_open_then_before_30s_429_then_flag_ok_then_pass(self, owner, checker, made):
        oid = made["other_income"]
        # Open
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{oid}/open", json={"page_session_id": "s1"})
        assert r.status_code == 200, r.text
        assert r.json()["min_review_seconds"] == 30

        # The maker (owner made it) can never check his own entry -> 403
        r = owner.post(f"{BASE_URL}/api/checking/other_income/{oid}/verify",
                       json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 403, r.text

        # Attempt pass immediately -> 429
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{oid}/verify",
                         json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 429, r.text

        # Flag immediately (bypasses timer+checkbox)
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{oid}/verify",
                         json={"checked_status": "flagged", "comment": f"{RUN_TAG} flag"})
        assert r.status_code == 200, r.text

        # Un-flag by opening a fresh one (BG charge) and doing a full pass
        bgc = made["bg_charge"]
        r = checker.post(f"{BASE_URL}/api/checking/bg_charges/{bgc}/open", json={"page_session_id": "s2"})
        assert r.status_code == 200, r.text
        # Wait 31 seconds
        time.sleep(31)
        # Checkbox-missing -> 400
        r = checker.post(f"{BASE_URL}/api/checking/bg_charges/{bgc}/verify",
                         json={"checked_status": "checked", "checkbox_confirmed": False})
        assert r.status_code == 400, r.text
        # Pass
        r = checker.post(f"{BASE_URL}/api/checking/bg_charges/{bgc}/verify",
                         json={"checked_status": "checked", "checkbox_confirmed": True, "comment": f"{RUN_TAG} pass"})
        assert r.status_code == 200, r.text

        # bg_charge now gone from pending
        r = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "bg_charges"})
        assert r.status_code == 200
        ids = {e["id"] for e in r.json()["entries"]}
        assert bgc not in ids, "verified bg_charge still pending"

        # Audit row exists
        r = owner.get(f"{BASE_URL}/api/checking/audit",
                      params={"module": "bg_charges", "entity_id": bgc})
        assert r.status_code == 200
        logs = r.json()["logs"]
        assert logs, "no audit row for verified bg_charge"
        assert any(l.get("result") == "success" and l.get("action") == "checked" for l in logs)


class TestBGCloseReQueues:
    def test_bg_close_queues_label(self, owner, checker, made):
        bg_id = made["bg"]
        # First check and pass the BG (open, wait, pass): by the checker, never by its maker
        r = checker.post(f"{BASE_URL}/api/checking/bg_master/{bg_id}/open", json={"page_session_id": "bg1"})
        assert r.status_code == 200
        time.sleep(31)
        r = checker.post(f"{BASE_URL}/api/checking/bg_master/{bg_id}/verify",
                         json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 200, r.text

        # Now close the BG
        r = owner.post(f"{BASE_URL}/api/fd-bg/bg/{bg_id}/close")
        assert r.status_code == 200, r.text

        # It reappears with label "BG close"
        r = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "bg_master"})
        assert r.status_code == 200
        hits = [e for e in r.json()["entries"] if e["id"] == bg_id]
        assert hits, "closed BG not back in pending"
        assert hits[0]["_label"] == "BG close", f"got label {hits[0].get('_label')}"


class TestControlAuditParity:
    def test_checking_summary_includes_new_kinds(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/reports/checking-summary", params={"to_date": TODAY})
        assert r.status_code == 200, r.text
        body = r.json()
        sections = body.get("sections") or body
        by_module = sections.get("by_module", [])
        kinds = {row.get("kind") for row in by_module}
        # At minimum FD must appear (its start_date is today and other-income is pending)
        for expected in ("FD", "Other income"):
            assert expected in kinds, f"{expected} missing from checking-summary by_module ({kinds})"

        # Pending (unchecked+flagged) count for fd_master == count in /api/checking/pending for fd_master
        checking_fd = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "fd_master"}).json()
        n_pending = len(checking_fd["entries"])
        # pick FD row
        fd_row = next((row for row in by_module if row.get("kind") == "FD"), None)
        assert fd_row is not None
        # pending in report = unchecked + flagged
        reported_pending = fd_row.get("unchecked", 0) + fd_row.get("flagged", 0)
        assert reported_pending == n_pending, f"report pending {reported_pending} != checking pending {n_pending}"


class TestPermission:
    def test_cross_company_pending_excludes_other_company(self, jo_owner, made):
        """JO2026 owner must NOT see ST7301 fd_master entries in their pending."""
        r = jo_owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "fd_master"})
        # may be 200 with 0 or without that id
        if r.status_code == 200:
            ids = {e["id"] for e in r.json().get("entries", [])}
            assert made["fd"] not in ids

    def test_cross_company_open_404(self, jo_owner, made):
        r = jo_owner.post(f"{BASE_URL}/api/checking/fd_master/{made['fd']}/open", json={})
        assert r.status_code in (403, 404), r.text


# --- STEP 5 tests -------------------------------------------------------------

class TestIntent:
    def test_intent_summary_equals_active(self, owner, made):
        r = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ongoing_fd"]["count"] + body["fd_to_be_broken"]["count"] == body["running_fd"]["count"]
        assert body["ongoing_bg"]["count"] + body["bg_to_be_broken"]["count"] == body["running_bg"]["count"]

    def test_invalid_date_400(self, owner, made):
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd/{made['fd']}/intent",
                       json={"intent": "to_be_broken", "break_date": "not-a-date"})
        assert r.status_code == 400, r.text

    def test_mark_to_be_broken_then_ongoing_no_balance_change(self, owner, made):
        fd_id = made["fd"]
        before = owner.get(f"{BASE_URL}/api/fd-bg/fd/{fd_id}").json()
        pos_before = before.get("position")
        # Mark to be broken
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd/{fd_id}/intent",
                       json={"intent": "to_be_broken", "break_date": TODAY, "note": f"{RUN_TAG} note"})
        assert r.status_code == 200, r.text
        mid = owner.get(f"{BASE_URL}/api/fd-bg/fd/{fd_id}").json()
        assert mid["fd"].get("break_intent") == "to_be_broken"
        assert mid["fd"].get("break_date") == TODAY
        assert mid["fd"].get("break_note", "").startswith(RUN_TAG)
        assert mid.get("position", {}).get("principal_remaining") == pos_before.get("principal_remaining")

        # Switch back to ongoing
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd/{fd_id}/intent", json={"intent": "ongoing"})
        assert r.status_code == 200, r.text
        after = owner.get(f"{BASE_URL}/api/fd-bg/fd/{fd_id}").json()
        assert after["fd"].get("break_intent") == "ongoing"
        assert after["fd"].get("break_date") is None
        assert after["fd"].get("break_note") is None
        assert after.get("position", {}).get("principal_remaining") == pos_before.get("principal_remaining")

    def test_bg_links_show_linked_fd_and_warning(self, owner, made):
        # Mark FD to be broken again
        r = owner.post(f"{BASE_URL}/api/fd-bg/fd/{made['fd']}/intent",
                       json={"intent": "to_be_broken", "break_date": TODAY})
        assert r.status_code == 200
        # Note: BG was closed earlier in TestBGCloseReQueues, so create a fresh active BG
        r = owner.post(f"{BASE_URL}/api/fd-bg/bg", json={
            "site_id": owner.get(f"{BASE_URL}/api/sites").json()["sites"][1]["id"],
            "bank_account_id": owner.get(f"{BASE_URL}/api/bank-accounts").json()["accounts"][0]["id"],
            "bg_number": f"{RUN_TAG}-BG2",
            "beneficiary_name": f"{RUN_TAG} B2",
            "bg_amount": 20000.0,
            "issue_date": TODAY, "expiry_date": EXPIRY,
            "linked_fd_id": made["fd"], "lien_amount": 20000.0,
        })
        assert r.status_code == 200, r.text
        new_bg_id = r.json()["bg"]["id"]

        # bg list carries linked_fd_number + linked_fd_to_be_broken=True
        bgs = owner.get(f"{BASE_URL}/api/fd-bg/bg").json()["bgs"]
        row = next(b for b in bgs if b["id"] == new_bg_id)
        assert row.get("linked_fd_number") == f"{RUN_TAG}-FD"
        assert row.get("linked_fd_to_be_broken") is True

        # fd list carries active_bg_numbers including the new one
        fds = owner.get(f"{BASE_URL}/api/fd-bg/fd").json()["fds"]
        fd_row = next(f for f in fds if f["id"] == made["fd"])
        assert f"{RUN_TAG}-BG2" in (fd_row.get("active_bg_numbers") or [])

    def test_closed_record_intent_400(self, owner, made):
        # Close the fresh BG (bg was closed earlier). Close the new one we just made via list
        bgs = owner.get(f"{BASE_URL}/api/fd-bg/bg").json()["bgs"]
        new_bg = next(b for b in bgs if b["bg_number"] == f"{RUN_TAG}-BG2")
        r = owner.post(f"{BASE_URL}/api/fd-bg/bg/{new_bg['id']}/close")
        assert r.status_code == 200, r.text
        # Now intent on CLOSED -> 400
        r = owner.post(f"{BASE_URL}/api/fd-bg/bg/{new_bg['id']}/intent",
                       json={"intent": "to_be_broken"})
        assert r.status_code == 400, r.text

        # After closing, it must leave both buckets
        summary = owner.get(f"{BASE_URL}/api/fd-bg/intent-summary").json()
        # The closed BG shouldn't be in running_bg
        active_ids = {b["id"] for b in bgs if b["status"] == "ACTIVE"}
        # cross-check with fresh pull
        bgs_now = owner.get(f"{BASE_URL}/api/fd-bg/bg", params={"status": "ACTIVE"}).json()["bgs"]
        assert new_bg["id"] not in {b["id"] for b in bgs_now}
