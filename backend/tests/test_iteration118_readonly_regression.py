"""Iteration118 readonly regression: PHAUD117 correction-v2 values + PHAUD116 FD proofs + Mongo explain."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from deps import raw_db


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
M117 = Path("/app/test_reports/phaud117_manifest.json")
M116 = Path("/app/test_reports/phaud116_manifest.json")
EXPLAIN_PATH = Path("/app/test_reports/iteration118_mongo_explain.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _req(sess, method: str, path: str, expected=200, **kwargs):
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, body={res.text[:500]}"
    return res


@pytest.fixture(scope="module")
def ctx():
    # Module: readonly setup using existing manifests and owner auth
    assert M117.exists(), "Missing /app/test_reports/phaud117_manifest.json"
    assert M116.exists(), "Missing /app/test_reports/phaud116_manifest.json"
    return {
        "owner": login_session("XX0000", "1"),
        "m117": _load(M117),
        "m116": _load(M116),
    }


def test_iteration118_manifest_has_captured_source_ids(ctx):
    # Feature: manifest continuity after UI writes
    src = ctx["m117"]["source_ids"]
    assert src["advance_create_advance_id"]
    assert src["advance_create_payment_id"]
    assert src["salary_recovery_settlement_id"]
    assert src["salary_recovery_source_id"] == ctx["m117"]["ids"]["march_slip_id"]
    assert src["desktop_salary_payment_id"]
    assert src["mobile_salary_payment_id"]
    assert src["final_salary_payment_id"]
    assert src["bank_refund_settlement_id"]
    assert src["bank_refund_payment_id"]
    assert src["generic_cash_advance_payment_id"]
    assert src["generic_cash_refund_payment_id"]
    assert src["generic_cash_refund_settlement_id"]


def test_iteration118_salary_values_match_correction_v2(ctx):
    # Feature: correction-v2 independent salary values (gross242, net222, paid222, balance0)
    owner = ctx["owner"]
    ids = ctx["m117"]["ids"]

    slip = _req(owner, "GET", "/api/salary-v2/slips", params={
        "month": "2027-03",
        "staff_id": ids["staff_id"],
        "limit": 20,
    }).json()["slips"][0]
    assert slip["id"] == ids["march_slip_id"]
    assert round(float(slip["gross"]), 2) == 242.0
    assert round(float(slip["net_salary"]), 2) == 222.0
    assert round(float(slip["paid_amount"]), 2) == 222.0
    assert round(float(slip["balance"]), 2) == 0.0

    payments = _req(owner, "GET", "/api/salary-v2/payments", params={
        "staff_id": ids["staff_id"],
        "month": "2027-03",
        "limit": 100,
    }).json().get("payments", [])
    triplet = [p for p in payments if p.get("slip_id") == ids["march_slip_id"] and p.get("payment_date") in {"2027-04-05", "2027-04-06", "2027-04-07"}]
    assert sorted(round(float(p["amount"]), 2) for p in triplet) == [22.0, 100.0, 100.0]
    assert len(triplet) == 3


def test_iteration118_advance_and_cash_cycle_closures(ctx):
    # Feature: advance40 fully closed with exactly one recovery20 and one refund20; generic cash cycles closed
    owner = ctx["owner"]
    ids = ctx["m117"]["ids"]
    src = ctx["m117"]["source_ids"]

    adv_detail = _req(owner, "GET", f"/api/staff-advances/{src['advance_create_advance_id']}").json()
    advance = adv_detail["advance"]
    settlements = adv_detail.get("settlements", [])
    assert round(float(advance["remaining_amount"]), 2) == 0.0
    assert round(float(advance["settled_amount"]), 2) == 40.0

    rec = [s for s in settlements if s.get("settlement_type") == "salary_recovery" and round(float(s.get("amount", 0)), 2) == 20.0]
    ref = [s for s in settlements if s.get("settlement_type") == "bank_refund" and round(float(s.get("amount", 0)), 2) == 20.0]
    assert len(rec) == 1
    assert len(ref) == 1
    assert rec[0]["salary_slip_id"] == ids["march_slip_id"]

    all_adv = _req(owner, "GET", "/api/staff-advances", params={"limit": 100}).json().get("advances", [])
    generic = [a for a in all_adv if a.get("staff_party_id") == ids["staff_party_id"] and "generic cash advance10" in (a.get("remarks") or "").lower()]
    assert generic, "Expected at least one existing PHAUD117-B generic advance"
    assert all(round(float(a.get("remaining_amount", 0)), 2) == 0.0 for a in generic)


def test_iteration118_bank_and_ledgers_are_zeroed(ctx):
    # Feature: bank758 closing + party ledger0 + salary ledger0 + salary cost242
    owner = ctx["owner"]
    ids = ctx["m117"]["ids"]

    bank = _req(owner, "GET", "/api/reports/bank-book", params={
        "bank_account_id": ids["bank_id"],
        "from_date": "2027-03-01",
        "to_date": "2027-04-30",
    }).json()["banks"][0]
    assert round(float(bank["opening_balance"]), 2) == 1000.0
    assert round(float(bank["closing_balance"]), 2) == 758.0

    party_ledger = _req(owner, "GET", f"/api/ledgers/{ids['staff_party_id']}", params={
        "from_date": "2027-03-01",
        "to_date": "2027-04-30",
    }).json()["summary"]
    assert round(float(party_ledger["closing_balance"]), 2) == 0.0

    salary_ledger = _req(owner, "GET", f"/api/salary-v2/ledger/{ids['staff_id']}").json()["summary"]
    assert round(float(salary_ledger["outstanding"]), 2) == 0.0
    assert round(float(salary_ledger["total_salary_due"]), 2) == 242.0
    assert round(float(salary_ledger["total_paid"]), 2) == 242.0

    kpis = _req(owner, "GET", "/api/salary-v2/home-kpis", params={
        "staff_id": ids["staff_id"],
        "site_id": ids["site_id"],
        "date_from": "2027-03-01",
        "date_to": "2027-04-30",
    }).json()
    assert round(float(kpis["cost_to_company"]), 2) == 242.0


def test_iteration118_preserved_phaud116_fd_proof(ctx):
    # Feature: preserve original PHAUD116 FD closure evidence (closure2100 + interest100 + bank5050)
    owner = ctx["owner"]
    m116 = ctx["m116"]

    fd_detail = _req(owner, "GET", f"/api/fd-bg/fd/{m116['fd_id']}").json()
    assert round(float(fd_detail["fd"].get("interest_earned", 0)), 2) == 100.0
    closure_rows = [r for r in fd_detail.get("cash_movements", []) if r.get("movement_type") == "closure" and round(float(r.get("amount", 0)), 2) == 2100.0]
    assert len(closure_rows) == 1

    fd_bank = _req(owner, "GET", "/api/reports/bank-book", params={
        "bank_account_id": m116["fd_bank_id"],
        "from_date": "2027-01-01",
        "to_date": "2027-01-31",
    }).json()["banks"][0]
    assert round(float(fd_bank["closing_balance"]), 2) == 5050.0


@pytest.mark.asyncio(loop_scope="session")
async def test_iteration118_mongo_explain_for_staff_advance_cursor(ctx):
    # Feature: real Mongo explain for tenant staff-advance cursor query
    company_id = ctx["m117"]["ids"] and ctx["m117"]["ids"].get("staff_party_id")
    list_row = await raw_db.staff_advances.find_one({"staff_party_id": company_id}, {"_id": 0, "company_id": 1, "staff_party_id": 1})
    assert list_row and list_row.get("company_id") and list_row.get("staff_party_id")

    query = {"company_id": list_row["company_id"], "staff_party_id": list_row["staff_party_id"]}
    explain = await raw_db.staff_advances.find(query).sort([("advance_date", -1), ("id", -1)]).limit(25).explain()

    planner = explain.get("queryPlanner", {})
    winning = planner.get("winningPlan", {})
    EXEC = explain.get("executionStats", {})
    payload = {
        "query": query,
        "winning_plan": winning,
        "n_returned": EXEC.get("nReturned"),
        "total_docs_examined": EXEC.get("totalDocsExamined"),
        "total_keys_examined": EXEC.get("totalKeysExamined"),
    }
    EXPLAIN_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    assert payload["winning_plan"]
