"""Verify-only checks for Clean Story Phase A (no setup writes)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from .config import CHRONOLOGY_PATH, COMPANY, COVERAGE_PATH, EVIDENCE_PATH, EXPECTED
from .helpers_api import expect_list_envelope, login, req
from .helpers_io import load_manifest


def _d(v: Any) -> Decimal:
    return Decimal(str(v or 0))


def _row(rows: list[dict[str, Any]], *, source_id: str, date: str, actor: str, endpoint: str, expected: Any, actual: Any):
    delta = None
    status = "PASS"
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        delta = float(_d(actual) - _d(expected))
        status = "PASS" if abs(delta) < 0.01 else "FAIL"
    elif expected != actual:
        status = "FAIL"
    rows.append({
        "sourceID": source_id,
        "date": date,
        "actor": actor,
        "endpoint": endpoint,
        "expected": expected,
        "actual": actual,
        "delta": delta,
        "status": status,
    })


def test_clean_story_phase_a_verify_only():
    manifest = load_manifest()
    if not manifest.get("company"):
        pytest.skip("Setup manifest missing. Run: python -m backend.tests.clean_story_phase_a.setup_phase_a")

    runtime_code = manifest.get("company", {}).get("identity", {}).get("actual_code") or COMPANY["code"]
    owner = login(runtime_code, COMPANY["owner_phone"])
    owner_me = req(owner, "GET", "/api/auth/me", 200).json()
    owner_id = owner_me["user"]["id"]

    sessions = {"owner": owner}
    for phone in ["9000000202", "9000000203", "9000000204", "9000000205", "9000000206", "9000000207", "9000000208"]:
        sessions[phone] = login(runtime_code, phone)

    ev_rows: list[dict[str, Any]] = []
    m = manifest["masters"]
    site_a = m["site_a"]["id"]
    site_b = m["site_b"]["id"]
    suresh = m["party_suresh26"]["id"]
    farida = m["party_farida26"]["id"]

    parties = expect_list_envelope(req(owner, "GET", "/api/parties?limit=500", 200).json(), ("data",))
    ananya = [p for p in parties if p.get("code") == "ANANYA26"]
    _row(ev_rows, source_id=ananya[0]["id"] if ananya else "missing", date="2026-01-01", actor="Owner", endpoint="GET /api/parties", expected=owner_id, actual=(ananya[0].get("created_by") if ananya else None))

    for label, phone in [("Meera", "9000000202"), ("Iqbal", "9000000203"), ("Ravi", "9000000204"), ("Nisha", "9000000205"), ("Mohan", "9000000206"), ("Kavita", "9000000207"), ("Dev", "9000000208")]:
        me = req(sessions[phone], "GET", "/api/auth/me", 200).json()
        _row(ev_rows, source_id=me["user"]["id"], date="2026-01-31", actor=label, endpoint="GET /api/auth/me", expected=False, actual=bool(me["user"].get("is_admin")))

    auditor = sessions["9000000208"]
    su_ledger = req(auditor, "GET", f"/api/ledgers/{suresh}", 200).json()
    fa_ledger = req(auditor, "GET", f"/api/ledgers/{farida}", 200).json()
    _row(ev_rows, source_id=suresh, date="2026-01-31", actor="Dev", endpoint=f"GET /api/ledgers/{suresh}", expected=EXPECTED["phase_a"]["suresh_due"], actual=float(su_ledger["summary"]["closing_balance"]))
    _row(ev_rows, source_id=farida, date="2026-01-31", actor="Dev", endpoint=f"GET /api/ledgers/{farida}", expected=EXPECTED["phase_a"]["farida_due"], actual=float(fa_ledger["summary"]["closing_balance"]))

    stock = req(auditor, "GET", "/api/inventory/stock", 200).json()["stocks"]
    cement_rows = [s for s in stock if s.get("item_id") == m["item_cement50"]["id"]]
    steel_rows = [s for s in stock if s.get("item_id") == m["item_steeltmt"]["id"]]
    sand_rows = [s for s in stock if s.get("item_id") == m["item_sand"]["id"]]
    c_a = sum(float(s.get("quantity", 0)) for s in cement_rows if s.get("site_id") == site_a)
    c_b = sum(float(s.get("quantity", 0)) for s in cement_rows if s.get("site_id") == site_b)
    c_t = sum(float(s.get("quantity", 0)) for s in cement_rows)
    c_v = sum(float(s.get("value", 0)) for s in cement_rows)
    st_q = sum(float(s.get("quantity", 0)) for s in steel_rows)
    st_v = sum(float(s.get("value", 0)) for s in steel_rows)
    sa_q = sum(float(s.get("quantity", 0)) for s in sand_rows)
    sa_v = sum(float(s.get("value", 0)) for s in sand_rows)

    _row(ev_rows, source_id=m["item_cement50"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["cement_qty"]["A"], actual=c_a)
    _row(ev_rows, source_id=m["item_cement50"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["cement_qty"]["B"], actual=c_b)
    _row(ev_rows, source_id=m["item_cement50"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["cement_qty"]["total"], actual=c_t)
    _row(ev_rows, source_id=m["item_cement50"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["cement_value"], actual=c_v)
    _row(ev_rows, source_id=m["item_steeltmt"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["steel_qty"], actual=st_q)
    _row(ev_rows, source_id=m["item_steeltmt"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["steel_value"], actual=st_v)
    _row(ev_rows, source_id=m["item_sand"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["sand_qty"], actual=sa_q)
    _row(ev_rows, source_id=m["item_sand"]["id"], date="2026-01-31", actor="Dev", endpoint="GET /api/inventory/stock", expected=EXPECTED["phase_a"]["sand_value"], actual=sa_v)

    bank_resp = req(auditor, "GET", "/api/reports/bank-book", 200,
                    params={"bank_account_id": m["bank"]["id"], "to_date": "2026-01-31"}).json()
    bank_rows = [bank for bank in bank_resp["banks"] if bank["bank_id"] == m["bank"]["id"]]
    assert len(bank_rows) == 1
    # Preserve the original prefix checkpoint: three specific Phase-A payments,
    # not every later-entered transaction whose business date falls in January.
    phase_a_debits = Decimal(0)
    for event, expected_amount in [("A01_payment_advance", 10000), ("A08_payment_20000", 20000), ("A13_payment_30000", 30000)]:
        source_id = manifest["events"][event]["id"]
        payment = req(auditor, "GET", f"/api/payments/{source_id}", 200).json()["payment"]
        assert payment["bank_account_id"] == m["bank"]["id"] and payment["is_cash"] is False
        _row(ev_rows, source_id=source_id, date=payment["payment_date"], actor="Dev", endpoint=f"GET /api/payments/{source_id}", expected=expected_amount, actual=payment["amount"])
        phase_a_debits += _d(payment["amount"])
    _row(ev_rows, source_id=m["bank"]["id"], date="2026-01-31", actor="Dev", endpoint="Phase-A-only source journal (not full-month bank book)", expected=EXPECTED["phase_a"]["bank_closing"], actual=float(_d(EXPECTED["bank_opening"]) - phase_a_debits))

    # CLEAN_STORY_PHASE_B.md explicitly says the A-only checkpoint ceases to be
    # the month closing after B entries. These figures come from that frozen
    # journal, not the API's observed closing or a relaxed tolerance.
    has_phase_b = bool(manifest.get("events", {}).get("B01_loan_lata"))
    january_debits = 214400 if has_phase_b else 60000
    january_credits = 280000 if has_phase_b else 0
    expected_closing = EXPECTED["bank_opening"] + january_credits - january_debits
    for field, expected in [("opening_balance", 500000), ("total_debit", january_debits), ("total_credit", january_credits), ("closing_balance", expected_closing)]:
        _row(ev_rows, source_id=m["bank"]["id"], date="2026-01-31", actor="Dev", endpoint=f"GET /api/reports/bank-book:{field}", expected=expected, actual=bank_rows[0][field])
    if has_phase_b:
        sources = bank_rows[0]["source_totals"]
        for source, direction, expected in [("payments", "debit", 163400), ("fd_master", "debit", 50000), ("bg_charges", "debit", 1000), ("loan_disbursements_v2", "credit", 100000), ("govt_receipts", "credit", 180000)]:
            _row(ev_rows, source_id=m["bank"]["id"], date="2026-01-31", actor="Dev", endpoint=f"GET /api/reports/bank-book:source_totals.{source}.{direction}", expected=expected, actual=sources.get(source, {}).get(direction))

    evidence = {
        "summary": "Clean Story Phase A verify-only evidence",
        "company": manifest.get("company", {}),
        "rows": ev_rows,
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    pass_count = len([r for r in ev_rows if r["status"] == "PASS"])
    coverage = {
        "phase": "A",
        "pass": pass_count,
        "fail": len(ev_rows) - pass_count,
        "not_executed_external_cast": [
            "Harish", "Omar", "Rakesh", "Vikram", "Asha", "Salim", "Pooja", "Deepak", "Lata", "Neel", "Priya", "Bhavesh"
        ],
    }
    COVERAGE_PATH.write_text(json.dumps(coverage, indent=2), encoding="utf-8")

    lines = ["# Clean Story Phase A chronology", "", f"Company requested={COMPANY['code']} runtime={runtime_code}"]
    for c in manifest.get("checkpoints", []):
        lines.append(f"- {c.get('checkpoint')}: {c.get('date')} | {c.get('actor')} | {c.get('endpoint')} | {c.get('source_id')}")
    CHRONOLOGY_PATH.write_text("\n".join(lines), encoding="utf-8")

    assert Path(EVIDENCE_PATH).exists()
    failures = [row for row in ev_rows if row["status"] != "PASS"]
    assert not failures, json.dumps(failures, indent=2)
