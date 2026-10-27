"""Iteration157 focused regression: legacy-interest site scoping + frozen PHAUD155 profit contracts."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session
from deps import raw_db
from loan_interest_cost import accrued_loan_cost
from profit_engine import calculate_profit
from report_logic_canonical.oracle import canonical_interest


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
M155 = Path("/app/test_reports/phaud155_manifest.json")


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:900]}"
    return res


def _money(v) -> float:
    return round(float(v or 0), 2)


@pytest.fixture(scope="module")
def owner_xx():
    # Module: readonly owner session for frozen XX0000 contracts and public report assertions.
    return login_session("XX0000", "1")


@pytest.mark.asyncio(loop_scope="session")
async def test_01_isolated_legacy_interest_site_scope_and_boundaries():
    # Module: isolated TEST157-only legacy loan schedule scoping for accrued_loan_cost + canonical_interest.
    tag = f"TEST157-{uuid.uuid4().hex[:8]}"
    cid = f"{tag}-CID"
    foreign_cid = f"{tag}-FOREIGN"
    site_a = f"{tag}-SITE-A"
    site_b = f"{tag}-SITE-B"
    foreign_site = f"{tag}-SITE-FOREIGN"

    loan_a = f"{tag}-LOAN-A"
    loan_b = f"{tag}-LOAN-B"
    loan_unassigned = f"{tag}-LOAN-U"
    loan_closed = f"{tag}-LOAN-CLOSED"
    loan_foreign = f"{tag}-LOAN-FOREIGN"

    await raw_db.companies.insert_many([
        {"id": cid, "code": f"T{uuid.uuid4().hex[:4].upper()}", "name": f"{tag} Co", "status": "active"},
        {"id": foreign_cid, "code": f"F{uuid.uuid4().hex[:4].upper()}", "name": f"{tag} Foreign", "status": "active"},
    ])
    await raw_db.sites.insert_many([
        {"id": site_a, "company_id": cid, "name": f"{tag} Site A", "status": "active", "is_office": False},
        {"id": site_b, "company_id": cid, "name": f"{tag} Site B", "status": "active", "is_office": False},
        {"id": foreign_site, "company_id": foreign_cid, "name": f"{tag} Foreign Site", "status": "active", "is_office": False},
    ])

    await raw_db.loans_v2.insert_many([
        {"id": loan_a, "company_id": cid, "loan_name": "legacy-A", "status": "active", "interest_contract_version": 1, "site_id": site_a},
        {"id": loan_b, "company_id": cid, "loan_name": "legacy-B", "status": "active", "interest_contract_version": 1, "site_id": site_b},
        {"id": loan_unassigned, "company_id": cid, "loan_name": "legacy-unassigned", "status": "active", "interest_contract_version": 1},
        {"id": loan_closed, "company_id": cid, "loan_name": "legacy-closed", "status": "closed", "interest_contract_version": 1, "site_id": site_a},
        {"id": loan_foreign, "company_id": foreign_cid, "loan_name": "legacy-foreign", "status": "active", "interest_contract_version": 1, "site_id": foreign_site},
    ])

    await raw_db.loan_schedule_v2.insert_many([
        {"company_id": cid, "loan_id": loan_a, "period_end_date": "2026-01-31", "interest_due_final": 10},
        {"company_id": cid, "loan_id": loan_b, "period_end_date": "2026-06-30", "interest_due_final": 20},
        {"company_id": cid, "loan_id": loan_unassigned, "period_end_date": "2026-12-31", "interest_due_final": 30},
        {"company_id": cid, "loan_id": loan_a, "period_end_date": "2025-12-31", "interest_due_final": 55},
        {"company_id": cid, "loan_id": loan_closed, "period_end_date": "2026-03-31", "interest_due_final": 77},
        # Cross-company join traps: must never leak into cid totals.
        {"company_id": cid, "loan_id": loan_foreign, "period_end_date": "2026-07-31", "interest_due_final": 999},
        {"company_id": foreign_cid, "loan_id": loan_a, "period_end_date": "2026-08-31", "interest_due_final": 888},
    ])

    try:
        c_a, d_a = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", [site_a])
        c_b, d_b = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", [site_b])
        c_ab, d_ab = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", [site_a, site_b])
        c_company, d_company = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", None)
        c_empty, _ = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", [])
        c_foreign, _ = await accrued_loan_cost(cid, "2026-01-01", "2026-12-31", [foreign_site])

        assert _money(c_a) == 10.00
        assert _money(c_b) == 20.00
        assert _money(c_ab) == 30.00
        assert _money(c_company) == 60.00
        assert _money(c_empty) == 0.00
        assert _money(c_foreign) == 0.00

        assert _money(d_a["legacy_schedule_cost"]) == 10.00
        assert _money(d_b["legacy_schedule_cost"]) == 20.00
        assert _money(d_ab["legacy_schedule_cost"]) == 30.00
        assert _money(d_company["legacy_schedule_cost"]) == 60.00

        jan_only, _ = await accrued_loan_cost(cid, "2026-01-01", "2026-01-31", [site_a])
        post_jan, _ = await accrued_loan_cost(cid, "2026-02-01", "2026-12-31", [site_a])
        assert _money(jan_only) == 10.00
        assert _money(post_jan) == 0.00

        can_a, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", [site_a])
        can_b, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", [site_b])
        can_ab, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", [site_a, site_b])
        can_company, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", None)
        can_empty, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", [])
        can_foreign, _ = await canonical_interest(cid, "2026-01-01", "2026-12-31", [foreign_site])

        assert _money(can_a) == 10.00
        assert _money(can_b) == 20.00
        assert _money(can_ab) == 30.00
        assert _money(can_company) == 60.00
        assert _money(can_empty) == 0.00
        assert _money(can_foreign) == 0.00
    finally:
        await raw_db.loan_schedule_v2.delete_many({"company_id": {"$in": [cid, foreign_cid]}})
        await raw_db.loans_v2.delete_many({"company_id": {"$in": [cid, foreign_cid]}})
        await raw_db.sites.delete_many({"company_id": {"$in": [cid, foreign_cid]}})
        await raw_db.companies.delete_many({"id": {"$in": [cid, foreign_cid]}})


def _discover_financial_summary_path(owner_session: requests.Session) -> str:
    catalog = _req(owner_session, "GET", "/api/reports/catalog", 200).json()
    for section in catalog.get("sections", []):
        for report in section.get("reports", []):
            ep = report.get("endpoint", "")
            name = (report.get("name") or "").lower()
            if ep == "/financial/summary" or "financial summary" in name:
                return f"/api/reports{ep}"
    # Mounted-path fallback if catalog shape changes.
    return "/api/reports/financial/summary"


@pytest.mark.asyncio(loop_scope="session")
async def test_02_frozen_phaud155_fd_profit_and_financial_summary_scope(owner_xx):
    # Module: frozen PHAUD155 readonly contracts for calculate_profit + FD ledger + discovered financial summary route.
    assert M155.exists(), f"Missing manifest: {M155}"
    m155 = json.loads(M155.read_text(encoding="utf-8"))
    ids = m155["ids"]

    me = _req(owner_xx, "GET", "/api/auth/me", 200).json()
    company_id = me.get("company_id") or (me.get("company") or {}).get("id")
    assert company_id, f"Unexpected /api/auth/me payload: {me}"

    profit = await calculate_profit(company_id, site_ids=[ids["site_id"]], date_from="2026-01-01", date_to="2026-12-31")
    assert _money(profit["revenue"]["other_income"]) == 2.00
    assert _money(profit["expenses"]["fd_principal_loss"]) == 1.00
    assert _money(profit["expenses"]["interest_accrued"]) == 0.00
    assert _money(profit["expenses"]["total"]) == 1.00
    assert _money(profit["profit"]["net_profit"]) == 1.00

    ledger = _req(owner_xx, "GET", "/api/fd-bg-reports/fd-ledger", 200, params={
        "site_ids": ids["site_id"], "date_from": "2026-01-01", "date_to": "2026-12-31"
    }).json()
    assert _money(ledger["tiles"]["interest_received"]) == 2.00
    assert _money(ledger["tiles"]["principal_loss"]) == 1.00
    assert _money(ledger["tiles"]["net_blocked"]) == 0.00

    bank = _req(owner_xx, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_id"], "from_date": "2026-01-01", "to_date": "2026-12-31"
    }).json()
    assert _money(bank["total_balance"]) == 1001.00

    summary_path = _discover_financial_summary_path(owner_xx)
    summary = _req(owner_xx, "GET", summary_path, 200, params={
        "from_date": "2026-01-01", "to_date": "2026-12-31", "site_id": ids["site_id"]
    }).json()
    overview = summary.get("sections", {}).get("overview", {})
    assert _money(overview.get("revenue")) == 2.00
    assert _money(overview.get("total_expense")) == 1.00
    assert _money(overview.get("net_profit")) == 1.00
