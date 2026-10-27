"""Iteration163 readonly verification for Current Status salary/cost/report coverage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
PAYROLL_MANIFEST = Path("/app/test_reports/phaud151_payroll_manifest.json")
SOURCE162_MANIFEST = Path("/app/test_reports/phase162_source_manifest.json")


def _money(value) -> float:
    return round(float(value or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:900]}"
    return resp


def _status(session, site_id: str, from_date: str, to_date: str) -> dict:
    return _req(
        session,
        "GET",
        "/api/dashboard/company-report/current_status_v1",
        200,
        params={"site_id": site_id, "from_date": from_date, "to_date": to_date},
    ).json()


@pytest.fixture(scope="module")
def owner_xx():
    # Module: XX0000 owner readonly verification session.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_gc():
    # Module: GC0001 owner for tenant isolation checks.
    return login_session("GC0001", "9000000001")


@pytest.fixture(scope="module")
def readonly_gc():
    # Module: GC0001 existing readonly actor for negative scope checks.
    return login_session("GC0001", "9000000108")


@pytest.fixture(scope="module")
def manifests():
    assert PAYROLL_MANIFEST.exists(), f"Missing payroll manifest: {PAYROLL_MANIFEST}"
    assert SOURCE162_MANIFEST.exists(), f"Missing source manifest: {SOURCE162_MANIFEST}"
    return {
        "payroll": json.loads(PAYROLL_MANIFEST.read_text(encoding="utf-8")),
        "source162": json.loads(SOURCE162_MANIFEST.read_text(encoding="utf-8")),
    }


def test_01_status_jan_both_sites_salary_totals_and_formula(owner_xx, manifests):
    # Module: Jan-2028 status/cashcomparison totals for retained payroll pair sites.
    ids = manifests["payroll"]["ids"]
    site_combo = f"{ids['site_a_id']},{ids['site_b_id']}"
    data = _status(owner_xx, site_combo, "2028-01-01", "2028-01-31")

    assert data.get("version") == "current_status_v1"
    assert data.get("drilldown_base") == "/api/simple-reports/company/partb-drilldown"
    totals = data["company_totals"]
    assert totals.get("calculation_basis") == "earned_source_cost_v162"
    assert _money(totals.get("salary_earned")) == 100.01
    assert _money(totals.get("salary_paid")) == 40.00
    assert _money(totals.get("salary_basis_difference")) == 60.01
    assert _money(totals.get("cash_salary_status_value")) == _money(totals.get("status_value") + totals.get("salary_basis_difference"))

    # Status = effective_revenue + income_from_source + transfer_net_effect - total_expense
    expected_status = _money(
        (totals.get("effective_revenue") or 0)
        + (totals.get("income_from_source") or 0)
        + (totals.get("transfer_net_effect") or 0)
        - (totals.get("total_expense") or 0)
    )
    assert _money(totals.get("status_value")) == expected_status

    rows = data.get("site_table", [])
    assert {r.get("site_id") for r in rows} == {ids["site_a_id"], ids["site_b_id"]}
    earned_map = {r["site_id"]: _money(r.get("salary_earned")) for r in rows}
    assert earned_map[ids["site_a_id"]] == 50.00
    assert earned_map[ids["site_b_id"]] == 50.01


def test_02_status_feb_both_sites_salary_totals_and_formula(owner_xx, manifests):
    # Module: Feb-2028 status/cashcomparison totals for retained payroll pair sites.
    ids = manifests["payroll"]["ids"]
    site_combo = f"{ids['site_a_id']},{ids['site_b_id']}"
    data = _status(owner_xx, site_combo, "2028-02-01", "2028-02-29")

    totals = data["company_totals"]
    assert _money(totals.get("salary_earned")) == 0.00
    assert _money(totals.get("salary_paid")) == 60.01
    assert _money(totals.get("salary_basis_difference")) == -60.01
    assert _money(totals.get("cash_salary_status_value")) == _money(totals.get("status_value") + totals.get("salary_basis_difference"))

    expected_status = _money(
        (totals.get("effective_revenue") or 0)
        + (totals.get("income_from_source") or 0)
        + (totals.get("transfer_net_effect") or 0)
        - (totals.get("total_expense") or 0)
    )
    assert _money(totals.get("status_value")) == expected_status


@pytest.mark.parametrize(
    "month_from,month_to,expected_site_earned",
    [
        ("2028-01-01", "2028-01-31", {"a": 50.00, "b": 50.01}),
        ("2028-02-01", "2028-02-29", {"a": 0.00, "b": 0.00}),
    ],
)
def test_03_status_each_site_alone_and_cashcomparison(owner_xx, manifests, month_from, month_to, expected_site_earned):
    # Module: site-isolated status checks preserve original payroll source allocations.
    ids = manifests["payroll"]["ids"]
    site_ids = [("a", ids["site_a_id"]), ("b", ids["site_b_id"])]
    paid_sum = 0.0

    for key, sid in site_ids:
        data = _status(owner_xx, sid, month_from, month_to)
        rows = data.get("site_table", [])
        assert len(rows) == 1
        row = rows[0]
        totals = data["company_totals"]
        assert row.get("site_id") == sid
        assert _money(row.get("salary_earned")) == expected_site_earned[key]
        assert _money(totals.get("cash_salary_status_value")) == _money(totals.get("status_value") + totals.get("salary_basis_difference"))
        paid_sum += _money(row.get("salary_paid"))

    if month_from.startswith("2028-01"):
        assert _money(paid_sum) == 40.00
    if month_from.startswith("2028-02"):
        assert _money(paid_sum) == 60.01


def test_04_cost_drilldown_contract_and_headline_match(owner_xx, manifests):
    # Module: source-cost drilldown fields and totals reconcile with current-status headline values.
    ids = manifests["payroll"]["ids"]
    site_id = ids["site_a_id"]
    fields = ["other_cost", "total_cost", "total_expense", "non_supplier_cost", "income_from_source"]

    for field in fields:
        payload = _req(
            owner_xx,
            "GET",
            "/api/simple-reports/company/partb-drilldown",
            200,
            params={"site_id": site_id, "field": field, "date_from": "2028-01-01", "date_to": "2028-01-31"},
        ).json()
        assert payload.get("meta", {}).get("field") == field
        assert payload.get("calculation_basis") == "earned_source_cost_v162"
        assert _money(payload["meta"].get("total")) == _money(payload["meta"].get("headline_total"))
        assert _money(payload["meta"].get("reconciliation_difference")) == 0.0

        # No repeated mirror rows for same source/date/id/amount tuple
        tuples = [
            (r.get("source"), r.get("source_id"), r.get("date"), r.get("site"), _money(r.get("total_amount")))
            for r in payload.get("rows", [])
        ]
        assert len(tuples) == len(set(tuples)), f"Duplicate mirrored rows found in {field} drilldown"


def test_05_office_p2_commission_jan_and_feb(owner_xx, manifests):
    # Module: office P2 commission source appears as 15000 in Jan and 0 in Feb.
    office_id = manifests["source162"]["ids"]["office_site_id"]
    jan = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/company/partb-drilldown",
        200,
        params={"site_id": office_id, "field": "other_cost", "date_from": "2026-01-01", "date_to": "2026-01-31"},
    ).json()
    feb = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/company/partb-drilldown",
        200,
        params={"site_id": office_id, "field": "other_cost", "date_from": "2026-02-01", "date_to": "2026-02-28"},
    ).json()

    jan_p2 = _money(sum((r.get("total_amount") or 0) for r in jan.get("rows", []) if r.get("source") == "P2 commission"))
    feb_p2 = _money(sum((r.get("total_amount") or 0) for r in feb.get("rows", []) if r.get("source") == "P2 commission"))
    assert jan_p2 == 15000.0
    assert feb_p2 == 0.0


def test_06_govt_deduction_and_income_source_sanity(owner_xx, manifests):
    # Module: govt deduction source parity and no principal-income leakage in source income drilldown.
    office_id = manifests["source162"]["ids"]["office_site_id"]

    status = _status(owner_xx, office_id, "2026-01-01", "2026-02-28")
    row = (status.get("site_table") or [{}])[0]
    expected_govt = _money((row.get("cost_components") or {}).get("govt_deductions"))

    drill = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/company/partb-drilldown",
        200,
        params={"site_id": office_id, "field": "other_cost", "date_from": "2026-01-01", "date_to": "2026-02-28"},
    ).json()
    govt = _money(sum((r.get("total_amount") or 0) for r in drill.get("rows", []) if r.get("source") == "Source-classified government deduction"))
    assert govt == expected_govt

    income = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/company/partb-drilldown",
        200,
        params={"site_id": office_id, "field": "income_from_source", "date_from": "2026-01-01", "date_to": "2026-02-28"},
    ).json()
    text_blob = " ".join(
        f"{(r.get('source') or '')} {(r.get('category') or '')}".lower()
        for r in income.get("rows", [])
    )
    assert "principal" not in text_blob


def test_07_actual_financial_paths_f10_and_r02(owner_xx, manifests):
    # Module: validate canonical financial/source report paths used in iteration162+.
    bank_id = manifests["payroll"]["ids"]["bank_id"]
    f10 = _req(
        owner_xx,
        "GET",
        "/api/reports/financial/bank-reconciliation",
        200,
        params={"from_date": "2028-01-01", "to_date": "2028-02-29"},
    ).json()
    r02 = _req(
        owner_xx,
        "GET",
        "/api/source-reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": "2028-01-01", "to_date": "2028-02-29"},
    ).json()
    assert f10.get("report_name") in ("Bank Reconciliation", "Site Bank Movements")
    assert (r02.get("banks") or [None])[0] is not None


def test_08_negative_cross_tenant_no_leak_on_p2_and_status(owner_xx, owner_gc, readonly_gc, manifests):
    # Module: read-only actor/site isolation; hidden tenant data must not leak.
    xx_deal = manifests["source162"]["ids"]["deal_id"]
    xx_site = manifests["source162"]["ids"]["office_site_id"]

    _req(owner_gc, "GET", f"/api/p2/deals/{xx_deal}", expected=(403, 404))
    _req(readonly_gc, "GET", f"/api/p2/deals/{xx_deal}", expected=(403, 404))

    cross = _req(
        owner_gc,
        "GET",
        "/api/dashboard/company-report/current_status_v1",
        200,
        params={"site_id": xx_site, "from_date": "2028-01-01", "to_date": "2028-01-31"},
    ).json()
    # No selected XX site should appear in GC tenant results.
    assert xx_site not in {r.get("site_id") for r in cross.get("site_table", [])}
