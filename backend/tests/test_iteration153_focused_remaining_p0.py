"""Iteration153 focused P0 verification: historical P2, budget boundaries, and warning-state fixture prep."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from budget_actuals import budget_period, fetch_actuals
from p2_reconciliation import commission_cost
from report_logic_canonical.oracle import canonical_p2_commission


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]
MANIFEST_PATH = Path("/app/test_reports/clean_story/manifest.json")
WARNING_FIXTURE_PATH = Path("/app/test_reports/iteration153_warning_fixture.json")


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _money(v) -> float:
    return round(float(v or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:700]}"
    return resp


@pytest.fixture(scope="module")
def sessions_and_ids():
    # Module: real owner sessions + company ids for JO2026 and XX0000.
    mongo = _db()
    jo = mongo.companies.find_one({"code": "JO2026"}, {"_id": 0, "id": 1})
    xx = mongo.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert jo and xx
    return {
        "jo_owner": login_session("JO2026", "9000000201"),
        "xx_owner": login_session("XX0000", "1"),
        "jo_company_id": jo["id"],
        "xx_company_id": xx["id"],
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_01_phase_b_historical_p2_boundary_and_snapshots(sessions_and_ids):
    # Module: frozen JO2026 Phase-B P2 contract + snapshot immutability checks.
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    events = manifest["events"]
    deal_id = events["B24_priya_deal"]["id"]
    receipt_id = events["B24_priya_receipt"]["id"]
    payment_id = events["B25_priya_settlement_payment"]["id"]
    reversal_id = events["B25_priya_settlement_reversal"]["id"]
    bank_id = manifest["masters"]["bank"]["id"]
    site_a = manifest["masters"]["site_a"]["id"]
    site_b = manifest["masters"]["site_b"]["id"]
    office_site = events["B24_priya_deal"]["office_site_id"]
    jo_owner = sessions_and_ids["jo_owner"]
    company_id = sessions_and_ids["jo_company_id"]
    mongo = _db()

    before = {
        "deal": mongo.p2_deals.find_one({"id": deal_id, "company_id": company_id}, {"_id": 0}),
        "receipt": mongo.p2_receipts.find_one({"id": receipt_id, "company_id": company_id}, {"_id": 0}),
        "expense_rows": list(mongo.p2_expenses.find({"company_id": company_id, "p2_deal_id": deal_id}, {"_id": 0})),
        "payment": mongo.payments.find_one({"id": payment_id, "company_id": company_id}, {"_id": 0}),
        "reversal": mongo.payments.find_one({"id": reversal_id, "company_id": company_id}, {"_id": 0}),
    }
    assert before["deal"] and before["receipt"] and before["payment"] and before["reversal"]

    deal = _req(jo_owner, "GET", f"/api/p2/deals/{deal_id}", 200).json()["deal"]
    assert _money(deal["bill_amount"]) == 20000.0
    assert _money(deal["commission_amount"]) == 15000.0
    assert _money(deal["net_receivable_amount"]) == 5000.0
    assert _money(deal["received_total"]) == 5000.0
    assert _money(deal["pending_amount"]) == 0.0
    assert deal["status"] == "CLOSED"

    effects = _req(jo_owner, "GET", "/api/global-audit/effects", 200, params={"module": "p2_deals", "record_id": deal_id}).json()
    checks = effects.get("reconciliation", {}).get("checks", [])
    commission_check = next((c for c in checks if "commission" in c.get("key", "") or "commission" in c.get("title", "").lower()), None)
    assert commission_check is not None and commission_check["status"] == "matched"
    assert all(c["status"] == "matched" for c in checks if c["key"] != "p2-source-evidence")
    # Phase155 distinguishes financial link integrity from unvalidated commercial evidence.
    assert next(c for c in checks if c["key"] == "p2-source-evidence")["status"] == "unresolved"

    bank_feb = _req(
        jo_owner,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": "2026-02-01", "to_date": "2026-02-28"},
    ).json()["banks"][0]
    p2_receipt_credit = bank_feb.get("source_totals", {}).get("p2_receipts", {}).get("credit", 0)
    assert _money(p2_receipt_credit) == 5000.0

    comm_total, comm_def = await commission_cost(company_id, "2026-02-01", "2026-02-28")
    canonical_total, canonical_def = await canonical_p2_commission(company_id, "2026-02-01", "2026-02-28")
    assert _money(comm_total) == 15000.0
    assert _money(canonical_total) == 15000.0
    assert canonical_def.get("function") == "canonical_p2_commission"

    exec_a_total, _ = await commission_cost(company_id, "2026-02-01", "2026-02-28", [site_a])
    exec_b_total, _ = await commission_cost(company_id, "2026-02-01", "2026-02-28", [site_b])
    office_total, _ = await commission_cost(company_id, "2026-02-01", "2026-02-28", [office_site])
    assert _money(exec_a_total) == 0.0
    assert _money(exec_b_total) == 0.0
    assert _money(office_total) == 15000.0
    assert "fallback" in comm_def.get("basis", "")

    after = {
        "deal": mongo.p2_deals.find_one({"id": deal_id, "company_id": company_id}, {"_id": 0}),
        "receipt": mongo.p2_receipts.find_one({"id": receipt_id, "company_id": company_id}, {"_id": 0}),
        "expense_rows": list(mongo.p2_expenses.find({"company_id": company_id, "p2_deal_id": deal_id}, {"_id": 0})),
        "payment": mongo.payments.find_one({"id": payment_id, "company_id": company_id}, {"_id": 0}),
        "reversal": mongo.payments.find_one({"id": reversal_id, "company_id": company_id}, {"_id": 0}),
    }
    assert before == after


@pytest.mark.asyncio(loop_scope="session")
async def test_02_isolated_missing_commission_warning_and_contra_zero(sessions_and_ids):
    # Module: isolated test namespace for missing-commission warning + fallback and contra-zero contract.
    xx_owner = sessions_and_ids["xx_owner"]
    company_id = sessions_and_ids["xx_company_id"]
    mongo = _db()
    office = mongo.sites.find_one({"company_id": company_id, "is_office": True}, {"_id": 0, "id": 1, "name": 1})
    if not office:
        office = mongo.sites.find_one({"company_id": company_id, "status": "active"}, {"_id": 0, "id": 1, "name": 1})
    assert office

    tag = f"TEST153-P2-{uuid.uuid4().hex[:8]}"
    deal_id = f"{tag}-DEAL"
    receipt_id = f"{tag}-RECEIPT"
    expense1_id = f"{tag}-EXP1"
    expense2_id = f"{tag}-EXP2"
    now = datetime.now(timezone.utc).isoformat()
    cleanup_ids = {"deal": deal_id, "receipt": receipt_id, "exp1": expense1_id, "exp2": expense2_id}
    baseline, baseline_def = await commission_cost(company_id, "2028-01-01", "2028-01-31")

    try:
        mongo.p2_deals.insert_one({
            "id": deal_id,
            "company_id": company_id,
            "deal_no": tag,
            "deal_date": "2028-01-15",
            "counterparty_party_id": f"{tag}-PARTY",
            "counterparty_name": tag,
            "bill_amount": 100.0,
            "commission_type": "PERCENT",
            "commission_rate_or_amount": 75.0,
            "commission_amount": 75.0,
            "net_receivable_amount": 25.0,
            "received_total": 25.0,
            "pending_amount": 0.0,
            "office_site_id": office["id"],
            "office_site_name": office.get("name", "OFFICE"),
            "status": "CLOSED",
            "notes": tag,
            "created_at": now,
            "updated_at": now,
        })
        mongo.p2_receipts.insert_one({
            "id": receipt_id,
            "company_id": company_id,
            "receipt_no": tag,
            "p2_deal_id": deal_id,
            "receipt_date": "2028-01-15",
            "amount_received": 25.0,
            "mode": "bank",
            "site_id": office["id"],
            "created_at": now,
            "updated_at": now,
        })

        effects = _req(xx_owner, "GET", "/api/global-audit/effects", 200, params={"module": "p2_deals", "record_id": deal_id}).json()
        warnings = [c for c in effects.get("reconciliation", {}).get("checks", []) if c.get("status") == "warning"]
        assert any("commission" in (w.get("key", "") + w.get("title", "").lower()) for w in warnings)

        pre_total, pre_def = await commission_cost(company_id, "2028-01-01", "2028-01-31")
        assert _money(pre_total) == _money(baseline + 75.0)
        assert pre_def["unlinked_legacy_count"] == baseline_def["unlinked_legacy_count"] + 1
        assert "explicit_unlinked_legacy_fallback" in pre_def.get("basis", "")

        mongo.p2_expenses.insert_one({
            "id": expense1_id,
            "company_id": company_id,
            "p2_deal_id": deal_id,
            "amount": 75.0,
            "expense_date": "2028-01-15",
            "site_id": office["id"],
            "created_at": now,
        })
        mongo.p2_expenses.insert_one({
            "id": expense2_id,
            "company_id": company_id,
            "p2_deal_id": deal_id,
            "amount": -75.0,
            "reversal_of": expense1_id,
            "expense_date": "2028-01-15",
            "site_id": office["id"],
            "created_at": now,
        })
        post_total, _ = await commission_cost(company_id, "2028-01-01", "2028-01-31")
        assert _money(post_total) == _money(baseline)
    finally:
        mongo.p2_expenses.delete_many({"company_id": company_id, "id": {"$in": [cleanup_ids["exp1"], cleanup_ids["exp2"]]}})
        mongo.p2_receipts.delete_many({"company_id": company_id, "id": cleanup_ids["receipt"]})
        mongo.p2_deals.delete_many({"company_id": company_id, "id": cleanup_ids["deal"]})


@pytest.mark.asyncio(loop_scope="session")
async def test_03_budget_boundaries_actual_basis_and_recalc_override(sessions_and_ids):
    # Module: budget period boundaries + selected-month actuals + p2_sent metadata + override persistence across recalc.
    xx_owner = sessions_and_ids["xx_owner"]
    company_id = sessions_and_ids["xx_company_id"]
    mongo = _db()

    jan_prev, jan_today = await fetch_actuals(company_id, "salaries", None, "2028-01-01", "2028-03-01", "2028-01-31")
    feb_prev, feb_today = await fetch_actuals(company_id, "salaries", None, "2028-02-01", "2028-03-01", "2028-02-29")
    # Cleanup160 removed duplicate payroll branch; actuals now follow single retained staff stream.
    assert _money(jan_prev) == 40.0 and _money(jan_today) == 0.0
    assert _money(feb_prev) == 60.01 and _money(feb_today) == 0.0

    assert budget_period("2028-12-01", "2029-01-10") == ("2028-12-01", "2028-12-31")
    assert budget_period("2028-02-01", "2028-02-01") == ("2028-02-01", None)
    assert budget_period("2028-01-01", "2028-03-15") == ("2028-01-01", "2028-01-31")
    assert budget_period("2099-01-01", "2028-03-01") == ("2099-01-01", None)

    budget_payload = _req(xx_owner, "GET", "/api/budget/monthly", 200, params={"month": "2028-02-01"}).json()
    p2_sent = next((r for r in budget_payload.get("rows", []) if r.get("category_key") == "p2_sent"), None)
    assert p2_sent is not None
    assert "unavailable" in (p2_sent.get("actual_basis") or "").lower()
    assert budget_payload.get("totals", {}).get("basis") == "planning_row_sum_not_consolidated_expense"
    assert "overlap" in (budget_payload.get("reconciliation_note") or "").lower()

    tag = f"TEST153-BUDGET-{uuid.uuid4().hex[:8]}"
    cat_id = f"{tag}-CAT"
    row_id = f"{tag}-ROW"
    now = datetime.now(timezone.utc).isoformat()
    try:
        mongo.budget_categories.insert_one({
            "id": cat_id,
            "company_id": company_id,
            "category_type": "CUSTOM",
            "category_key": f"custom_{tag.lower()}",
            "name": tag,
            "site_id": None,
            "is_active": True,
            "created_at": now,
        })
        mongo.monthly_budgets.insert_one({
            "id": row_id,
            "company_id": company_id,
            "month": "2028-02-01",
            "category_id": cat_id,
            "budget_amount": 100.0,
            "exp_till_yesterday_auto": 0.0,
            "exp_today_auto": 0.0,
            "exp_till_yesterday_override": 11.0,
            "exp_today_override": 22.0,
            "created_at": now,
            "updated_at": now,
        })
        _req(xx_owner, "POST", "/api/budget/recalculate", 200, params={"month": "2028-02-01"})
        row = mongo.monthly_budgets.find_one({"id": row_id, "company_id": company_id}, {"_id": 0})
        assert _money(row.get("exp_till_yesterday_override")) == 11.0
        assert _money(row.get("exp_today_override")) == 22.0
    finally:
        mongo.monthly_budgets.delete_many({"company_id": company_id, "id": row_id})
        mongo.budget_categories.delete_many({"company_id": company_id, "id": cat_id})


@pytest.mark.skipif(os.environ.get("WARN_UI_FIXTURE") != "1", reason="Diagnostic UI source requires opt-in and exact-ID cleanup; never create on ordinary rerun")
def test_04_prepare_warning_state_fixture_for_ui(sessions_and_ids):
    # Module: raw Mongo diagnostic salary-slip fixture for real UI warning verification.
    company_id = sessions_and_ids["xx_company_id"]
    mongo = _db()
    site = mongo.sites.find_one({"company_id": company_id, "status": "active"}, {"_id": 0, "id": 1})
    assert site

    # No wildcard removal, even for diagnostics. Refuse an unclean previous run.
    if WARNING_FIXTURE_PATH.exists():
        previous = json.loads(WARNING_FIXTURE_PATH.read_text())
        assert not mongo.salary_slips.find_one({"company_id": previous["company_id"], "id": previous["slip_id"]}), "Run exact-ID diagnostic cleanup before recreating"

    slip_id = f"TEST153-WARNING-{uuid.uuid4().hex[:10]}"
    staff_id = f"TEST153-WARN-STF-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "id": slip_id,
        "company_id": company_id,
        "record_type": "salary_slip",
        "financial_contract_version": 2,
        "staff_id": staff_id,
        "staff_name": "TEST153-WARNING Diagnostic Staff",
        "month": "2028-03",
        "salary_date": "2028-03-15",
        "designation": "TEST153-WARNING",
        "gross": 10.0,
        "total_deductions": 0.0,
        "net_salary": 10.0,
        "salary_cost": 0.0,
        "paid_amount": 10.0,
        "balance": 0.0,
        "payment_status": "paid",
        "advance_recovery_amount": 0.0,
        "site_id": site["id"],
        "site_costs": [],
        "created_at": now,
        "updated_at": now,
    }
    mongo.salary_slips.insert_one(doc)

    fx = {
        "company_code": "XX0000",
        "company_id": company_id,
        "slip_id": slip_id,
        "staff_id": staff_id,
        "expected_warning_key": "salary-paid",
        "expected_recorded": 10.0,
        "expected_linked": 0.0,
    }
    WARNING_FIXTURE_PATH.write_text(json.dumps(fx, indent=2), encoding="utf-8")

    xx_owner = sessions_and_ids["xx_owner"]
    payload = _req(xx_owner, "GET", "/api/global-audit/effects", 200, params={"module": "salary_slips", "record_id": slip_id}).json()
    checks = payload.get("reconciliation", {}).get("checks", [])
    salary_paid = next(c for c in checks if c.get("key") == "salary-paid")
    assert salary_paid.get("status") == "warning"
    assert _money(salary_paid.get("expected_amount")) == 10.0
    assert _money(salary_paid.get("linked_amount")) == 0.0
