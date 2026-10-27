"""Iteration155 Phase1 source-to-close: focused real-API contracts (A, C, and P2 unresolved checks)."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
MANIFEST_PATH = Path("/app/test_reports/phaud155_manifest.json")
CLEAN_STORY_MANIFEST = Path("/app/test_reports/clean_story/manifest.json")


def _req(session, method: str, path: str, expected=200, *, idem_key: str | None = None, **kwargs):
    headers = kwargs.pop("headers", {}) or {}
    if idem_key:
        headers["Idempotency-Key"] = idem_key
    resp = session.request(method, f"{BASE_URL}{path}", headers=headers, timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:700]}"
    return resp


def _money(v):
    return round(float(v or 0), 2)


def _save_manifest(data: dict):
    MANIFEST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _load_manifest() -> dict:
    assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def owner_session():
    # Module: paced real owner login for XX0000.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def ctx(owner_session):
    # Module: one-time setup when WRITE_SETUP=1, otherwise readonly verification via persisted manifest.
    if MANIFEST_PATH.exists() and not WRITE_SETUP:
        m = _load_manifest()
        m["owner"] = owner_session
        return m

    if MANIFEST_PATH.exists() and WRITE_SETUP:
        pytest.skip("phaud155 manifest already exists; run with WRITE_SETUP=0 for readonly verification")

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to initialize /app/test_reports/phaud155_manifest.json")

    me = _req(owner_session, "GET", "/api/auth/me", 200).json()
    company_id = me.get("company_id") or (me.get("company") or {}).get("id")
    assert company_id, f"Unexpected /api/auth/me payload: {me}"

    idempotency = []
    tag = f"PHAUD155-{uuid.uuid4().hex[:8]}"

    # Shared masters
    project_key = f"{tag}-project"
    project = _req(
        owner_session,
        "POST",
        "/api/projects",
        200,
        idem_key=project_key,
        json={"name": f"{tag} Project", "code": tag[-6:].upper(), "start_date": "2026-01-01"},
    ).json()["project"]
    idempotency.append({"op": "create_project", "key": project_key})

    site_key = f"{tag}-site"
    site = _req(
        owner_session,
        "POST",
        "/api/sites",
        200,
        idem_key=site_key,
        json={"project_id": project["id"], "name": f"{tag} Site", "code": f"{tag[-5:].upper()}S", "is_office": False},
    ).json()["site"]
    idempotency.append({"op": "create_site", "key": site_key})

    bank_key = f"{tag}-bank"
    bank = _req(
        owner_session,
        "POST",
        "/api/bank-accounts",
        200,
        idem_key=bank_key,
        json={
            "bank_name": f"{tag} Bank",
            "account_name": f"{tag} A/c",
            "account_no": f"155{uuid.uuid4().int % 10**8:08d}",
            "ifsc_code": "HDFC0001234",
            "branch": "PHAUD",
            "opening_balance": 1000,
            "opening_balance_date": "2026-01-01",
        },
    ).json()["account"]
    idempotency.append({"op": "create_bank", "key": bank_key})

    # Story A: funded FD + BG + source actions
    fd_key = f"{tag}-fd-funded"
    fd = _req(
        owner_session,
        "POST",
        "/api/fd-bg/fd",
        200,
        idem_key=fd_key,
        json={
            "site_id": site["id"],
            "bank_account_id": bank["id"],
            "fd_number": f"{tag}-FD-A",
            "principal_amount": 100,
            "start_date": "2026-01-10",
            "maturity_date": "2026-12-31",
            "interest_rate": 0,
            "funding_basis": "funded",
        },
    ).json()["fd"]
    idempotency.append({"op": "create_fd_funded", "key": fd_key})

    bg_key = f"{tag}-bg"
    bg = _req(
        owner_session,
        "POST",
        "/api/fd-bg/bg",
        200,
        idem_key=bg_key,
        json={
            "site_id": site["id"],
            "bg_number": f"{tag}-BG-A",
            "bank_account_id": bank["id"],
            "beneficiary_name": f"{tag} Beneficiary",
            "bg_amount": 60,
            "issue_date": "2026-01-11",
            "expiry_date": "2026-12-31",
            "linked_fd_id": fd["id"],
            "lien_amount": 60,
        },
    ).json()["bg"]
    idempotency.append({"op": "create_bg_linked", "key": bg_key})

    rel1_key = f"{tag}-fd-release-1"
    rel1 = _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd['id']}",
        200,
        idem_key=rel1_key,
        json={
            "action": "release",
            "date": "2026-01-12",
            "reason": "PHAUD155 funded release1",
            "amount": 40,
            "interest": 2,
            "principal_loss": 1,
        },
    ).json()
    idempotency.append({"op": "fd_release_40", "key": rel1_key})

    # Must be denied while lien still 60 and remaining principal is 60.
    deny_release = _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd['id']}",
        409,
        idem_key=f"{tag}-fd-release-deny",
        json={
            "action": "release",
            "date": "2026-01-13",
            "reason": "PHAUD155 deny release",
            "amount": 1,
            "interest": 0,
            "principal_loss": 0,
        },
    )

    lien0_key = f"{tag}-bg-lien0"
    _req(
        owner_session,
        "POST",
        f"/api/source-actions/bg_master/{bg['id']}",
        200,
        idem_key=lien0_key,
        json={"action": "change_lien", "date": "2026-01-14", "reason": "PHAUD155 clear lien", "amount": 0},
    )
    idempotency.append({"op": "bg_change_lien_0", "key": lien0_key})

    rel2_key = f"{tag}-fd-release-2"
    _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd['id']}",
        200,
        idem_key=rel2_key,
        json={
            "action": "release",
            "date": "2026-01-15",
            "reason": "PHAUD155 funded release2",
            "amount": 60,
            "interest": 0,
            "principal_loss": 0,
        },
    )
    idempotency.append({"op": "fd_release_60", "key": rel2_key})

    fd_after_release = _req(owner_session, "GET", f"/api/fd-bg/fd/{fd['id']}", 200).json()
    latest_movement_id = fd_after_release["cash_movements"][0]["id"]

    rev_key = f"{tag}-fd-reverse"
    _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd['id']}",
        200,
        idem_key=rev_key,
        json={
            "action": "reverse_release",
            "target_id": latest_movement_id,
            "date": "2026-01-16",
            "reason": "PHAUD155 reverse latest release",
        },
    )
    idempotency.append({"op": "fd_reverse_release", "key": rev_key})

    rel3_key = f"{tag}-fd-release-3"
    rel3_resp = _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd['id']}",
        (200, 409, 503),
        idem_key=rel3_key,
        json={
            "action": "release",
            "date": "2026-01-17",
            "reason": "PHAUD155 reclose",
            "amount": 60,
            "interest": 0,
            "principal_loss": 0,
        },
    )
    idempotency.append({"op": "fd_reclose_60", "key": rel3_key})

    close_bg_key = f"{tag}-close-bg"
    _req(owner_session, "POST", f"/api/fd-bg/bg/{bg['id']}/close", 200, idem_key=close_bg_key)
    idempotency.append({"op": "close_bg", "key": close_bg_key})

    ro_fd_key = f"{tag}-fd-record-only"
    fd_record = _req(
        owner_session,
        "POST",
        "/api/fd-bg/fd",
        200,
        idem_key=ro_fd_key,
        json={
            "site_id": site["id"],
            "bank_account_id": bank["id"],
            "fd_number": f"{tag}-FD-RO",
            "principal_amount": 100,
            "start_date": "2026-01-20",
            "maturity_date": "2026-12-31",
            "interest_rate": 0,
            "funding_basis": "record_only",
        },
    ).json()["fd"]
    idempotency.append({"op": "create_fd_record_only", "key": ro_fd_key})

    link_ro_denied = _req(
        owner_session,
        "POST",
        "/api/fd-bg/bg",
        409,
        idem_key=f"{tag}-bg-link-record-only",
        json={
            "site_id": site["id"],
            "bg_number": f"{tag}-BG-RO-DENY",
            "bank_account_id": bank["id"],
            "beneficiary_name": "record-only deny",
            "bg_amount": 10,
            "issue_date": "2026-01-21",
            "expiry_date": "2026-12-31",
            "linked_fd_id": fd_record["id"],
            "lien_amount": 10,
        },
    )

    close_ro_key = f"{tag}-close-record-only"
    _req(
        owner_session,
        "POST",
        f"/api/source-actions/fd_master/{fd_record['id']}",
        200,
        idem_key=close_ro_key,
        json={"action": "close_record", "date": "2026-01-22", "reason": "PHAUD155 record-only close"},
    )
    idempotency.append({"op": "close_record_only_fd", "key": close_ro_key})

    # Story C: draw, payment, payment reversal, draw reversal.
    lender_key = f"{tag}-lender"
    lender = _req(
        owner_session,
        "POST",
        "/api/parties",
        200,
        idem_key=lender_key,
        json={"party_type": "lender", "name": f"{tag} Lender", "opening_balance": 0},
    ).json()["party"]
    idempotency.append({"op": "create_lender_party", "key": lender_key})

    loan_key = f"{tag}-loan"
    loan = _req(
        owner_session,
        "POST",
        "/api/loans-v2",
        200,
        idem_key=loan_key,
        json={
            "lender_type": "PARTY",
            "lender_party_id": lender["id"],
            "loan_name": f"{tag} Loan",
            "start_date": "2026-03-01",
            "principal_amount": 100,
            "principal_basis": "drawdowns",
            "interest_rate": 0,
            "interest_frequency": "MONTHLY",
            "repayment_type": "INTEREST_ONLY",
            "day_count_convention": "ACTUAL/365",
            "site_id": site["id"],
            "bank_account_id": bank["id"],
        },
    ).json()["loan"]
    idempotency.append({"op": "create_loan", "key": loan_key})

    draw_key = f"{tag}-loan-draw"
    draw = _req(
        owner_session,
        "POST",
        f"/api/loans-v2/{loan['id']}/disbursements",
        200,
        idem_key=draw_key,
        json={"date": "2026-03-05", "amount": 100, "bank_account_id": bank["id"], "remarks": "PHAUD155 draw"},
    ).json()["disbursement"]
    idempotency.append({"op": "loan_draw", "key": draw_key})

    pay_key = f"{tag}-loan-pay"
    pay = _req(
        owner_session,
        "POST",
        f"/api/loans-v2/{loan['id']}/payments",
        200,
        idem_key=pay_key,
        json={"date": "2026-03-10", "amount_total": 40, "allocation_principal": 40, "allocation_interest": 0, "bank_account_id": bank["id"], "remarks": "PHAUD155 repay"},
    ).json()["payment"]
    idempotency.append({"op": "loan_payment_40", "key": pay_key})

    reverse_draw_denied = _req(
        owner_session,
        "POST",
        f"/api/source-actions/loans_v2/{loan['id']}",
        409,
        idem_key=f"{tag}-reverse-draw-denied",
        json={"action": "reverse_drawdown", "target_id": draw["id"], "date": "2026-03-11", "reason": "deny while payment active"},
    )

    reverse_payment_key = f"{tag}-loan-payment-reversal"
    _req(
        owner_session,
        "POST",
        f"/api/loans-v2/{loan['id']}/payments/{pay['id']}/reverse",
        200,
        idem_key=reverse_payment_key,
        json={"date": "2026-03-12", "reason": "PHAUD155 reverse payment"},
    )
    idempotency.append({"op": "loan_reverse_payment", "key": reverse_payment_key})

    reverse_draw_key = f"{tag}-loan-draw-reversal"
    _req(
        owner_session,
        "POST",
        f"/api/source-actions/loans_v2/{loan['id']}",
        200,
        idem_key=reverse_draw_key,
        json={"action": "reverse_drawdown", "target_id": draw["id"], "date": "2026-03-13", "reason": "PHAUD155 reverse draw"},
    )
    idempotency.append({"op": "loan_reverse_draw", "key": reverse_draw_key})

    close_loan_key = f"{tag}-loan-close"
    _req(
        owner_session,
        "POST",
        f"/api/loans-v2/{loan['id']}/close",
        200,
        idem_key=close_loan_key,
        json={"date": "2026-03-14", "reason": "PHAUD155 close loan"},
    )
    idempotency.append({"op": "loan_close", "key": close_loan_key})

    manifest = {
        "story": "PHAUD155",
        "company_code": "XX0000",
        "company_id": company_id,
        "write_setup_initialized": True,
        "tag": tag,
        "ids": {
            "project_id": project["id"],
            "site_id": site["id"],
            "bank_id": bank["id"],
            "fd_funded_id": fd["id"],
            "bg_id": bg["id"],
            "fd_record_only_id": fd_record["id"],
            "loan_id": loan["id"],
            "loan_draw_id": draw["id"],
            "loan_payment_id": pay["id"],
        },
        "expected": {
            "fd_interest_total": 2.0,
            "fd_principal_loss_total": 1.0,
            "fd_final_principal_remaining": 0.0,
            "loan_final_principal": 0.0,
        },
        "assertions_during_setup": {
            "release_denied_under_lien_status": deny_release.status_code,
            "record_only_link_denied_status": link_ro_denied.status_code,
            "reverse_draw_denied_before_payment_reversal_status": reverse_draw_denied.status_code,
            "fd_reclose_status": rel3_resp.status_code,
            "fd_reclose_body": rel3_resp.text[:300],
        },
        "idempotency_keys": idempotency,
    }
    _save_manifest(manifest)
    manifest["owner"] = owner_session
    return manifest


def test_01_manifest_ids_and_keys_exist(ctx):
    # Module: manifest continuity and pre-captured per-operation idempotency keys.
    m = _load_manifest()
    assert m.get("story") == "PHAUD155"
    assert m.get("write_setup_initialized") is True
    assert len(m.get("idempotency_keys", [])) >= 10
    ids = m["ids"]
    for key in ("fd_funded_id", "bg_id", "fd_record_only_id", "loan_id"):
        assert ids.get(key)


def test_02_story_a_fd_bg_and_record_only_contract(ctx):
    # Module: FD/BG source-actions story contract (funded + record_only closure invariants).
    owner = ctx["owner"]
    m = _load_manifest()
    ids = m["ids"]

    fd_detail = _req(owner, "GET", f"/api/fd-bg/fd/{ids['fd_funded_id']}", 200).json()
    fd = fd_detail["fd"]
    assert fd["status"] in ("MATURED", "BROKEN", "CLOSED")
    assert _money(fd.get("principal_remaining")) == _money(m["expected"]["fd_final_principal_remaining"])
    assert _money(fd.get("interest_earned")) == 2.0
    assert _money(fd.get("principal_loss")) == 1.0
    assert len(fd_detail["position"]["movements"]) == 4
    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={"bank_account_id": ids["bank_id"],
        "from_date": "2026-01-01", "to_date": "2026-12-31"}).json()
    assert _money(bank["total_balance"]) == 1001.0  # FD net+1, same-bank loan sources net0
    fd_ledger = _req(owner, "GET", "/api/fd-bg-reports/fd-ledger", 200, params={"site_ids": ids["site_id"],
        "date_from": "2026-01-14", "date_to": "2026-01-16"}).json()
    assert fd_ledger["tiles"]["opening_principal"] == 60
    assert fd_ledger["tiles"]["net_blocked"] == 60
    assert fd_ledger["tiles"]["closed_amount"] == 0

    bg_detail = _req(owner, "GET", f"/api/fd-bg/bg/{ids['bg_id']}", 200).json()
    assert bg_detail["bg"]["status"] == "CLOSED"

    record_only = _req(owner, "GET", f"/api/fd-bg/fd/{ids['fd_record_only_id']}", 200).json()["fd"]
    assert record_only.get("funding_basis") == "record_only"
    assert record_only["status"] == "CLOSED"
    assert _money(record_only.get("amount_received")) == 0.0
    assert _money(record_only.get("interest_earned")) == 0.0
    assert _money(record_only.get("principal_loss")) == 0.0


def test_03_story_c_loan_draw_reversal_contract(ctx):
    # Module: loan reversal sequence contract with source-actions reverse_drawdown.
    owner = ctx["owner"]
    m = _load_manifest()
    loan_id = m["ids"]["loan_id"]

    loan_payload = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200).json()
    loan = loan_payload.get("loan", loan_payload)
    assert loan["status"] == "closed"

    pos = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200).json()["stats"]
    assert _money(pos["principal_outstanding"]) == _money(m["expected"]["loan_final_principal"])

    draws = _req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json()["disbursements"]
    assert any(d.get("event_type") == "drawdown_reversal" for d in draws)


def test_04_p2_historical_remains_source_unresolved_readonly():
    # Module: P2 historical JO readonly should remain source_unresolved while closed financially.
    assert CLEAN_STORY_MANIFEST.exists(), "Missing clean story manifest"
    clean = json.loads(CLEAN_STORY_MANIFEST.read_text(encoding="utf-8"))
    deal_id = clean["events"]["B24_priya_deal"]["id"]
    owner = login_session("JO2026", "9000000201")
    effects = _req(owner, "GET", "/api/global-audit/effects", 200, params={"module": "p2_deals", "record_id": deal_id}).json()
    checks = effects.get("reconciliation", {}).get("checks", [])
    evidence = next(c for c in checks if c.get("key") == "p2-source-evidence")
    assert evidence["status"] == "unresolved"
