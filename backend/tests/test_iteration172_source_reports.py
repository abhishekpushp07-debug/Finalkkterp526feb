"""Iteration172 focused readonly regression: expense/salary source equations + CTC snapshot helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from salary_report_ctc import slip_cost_shares


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OPENING169 = Path("/app/test_reports/opening169_specialised_manifest.json")
PHAUD151 = Path("/app/test_reports/phaud151_payroll_manifest.json")
PHAUD120 = Path("/app/test_reports/phaud120_manifest.json")
PHAUD155 = Path("/app/test_reports/phaud155_manifest.json")
ROUTES171 = Path("/app/test_reports/report_175_routes_171.json")


def _money(value) -> float:
    return round(float(value or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=180, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, body={resp.text[:900]}"
    return resp


@pytest.fixture(scope="module")
def owner():
    # Module: read-only owner session for XX0000 production-safe assertions.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def manifests():
    return {
        "opening169": json.loads(OPENING169.read_text(encoding="utf-8")),
        "phaud151": json.loads(PHAUD151.read_text(encoding="utf-8")),
        "phaud120": json.loads(PHAUD120.read_text(encoding="utf-8")),
        "phaud155": json.loads(PHAUD155.read_text(encoding="utf-8")),
    }


def test_01_e01_to_e09_opening169_cost_zero_cashbridge_205(owner, manifests):
    # Module: E01-E09 totals stay cost=0 while cash bridge reflects real bank outflow 205.
    site_id = manifests["opening169"]["site_id"]
    params = {"sites": site_id, "date_from": "2033-01-01", "date_to": "2033-01-31"}

    endpoints = [
        "/api/expense-reports/summary",
        "/api/expense-reports/by-site",
        "/api/expense-reports/by-category",
        "/api/expense-reports/monthly-trend",
        "/api/expense-reports/cash-vs-accrual",
        "/api/expense-reports/top-expenses",
        "/api/expense-reports/by-party",
        "/api/expense-reports/checking-status",
        "/api/expense-reports/daily",
    ]
    payloads = {ep: _req(owner, "GET", ep, 200, params=params).json() for ep in endpoints}
    for ep in endpoints:
        assert payloads[ep]["summary"]["total_expense"] is not None
        assert payloads[ep]["summary"]["missing_history_count"] == 0
        assert _money(payloads[ep].get("summary", {}).get("total_expense", 0)) == 0.0, ep

    payroll = manifests["phaud151"]["ids"]
    for ep in endpoints:
        for month, expected in (("01", 100.01), ("02", 0)):
            value = _req(owner, "GET", ep, 200, params={"sites": f"{payroll['site_a_id']},{payroll['site_b_id']}",
                "date_from": f"2028-{month}-01", "date_to": "2028-01-31" if month == "01" else "2028-02-29"}).json()
            assert value["summary"]["total_expense"] == expected, ep
            assert _money(sum(r["amount"] for r in value["sections"]["sources"])) == expected, ep

    summary = payloads["/api/expense-reports/summary"]
    cash_bridge = summary.get("cash_bridge") or summary.get("sections", {}).get("cash_bridge", {})
    assert _money(summary.get("summary", {}).get("known_source_cost", 0)) == 0.0
    assert _money(cash_bridge.get("source_cost", 0)) == 0.0
    assert _money(cash_bridge.get("net_recorded_cash_outflow", 0)) == 205.0

    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": manifests["opening169"]["bank_id"],
        "from_date": "2033-01-01",
        "to_date": "2033-12-31",
    }).json()["banks"][0]
    assert _money(bank.get("opening_balance")) == 0.0
    assert _money(bank.get("opening_introduced")) == 10000.0
    assert _money(bank.get("closing_balance")) == 9795.0


def test_02_expense_filters_staff_party_and_no_duplicate_mirrors(owner, manifests):
    # Module: by-party/category/amount/keyword/checked filters identify staff and avoid duplicate mirrors.
    ids = manifests["phaud151"]["ids"]
    site_ids = f"{ids['site_a_id']},{ids['site_b_id']}"
    base = {"sites": site_ids, "date_from": "2028-01-01", "date_to": "2028-01-31"}

    by_party = _req(owner, "GET", "/api/expense-reports/by-party", 200, params=base).json()
    row = next((r for r in by_party.get("data", []) if r.get("party_id") == ids["staff_party_id"]), None)
    assert row is not None
    assert _money(row.get("total")) == 100.01

    category_filtered = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        **base,
        "categories": "salary",
    }).json()
    assert _money(category_filtered.get("summary", {}).get("salary_earned", 0)) == 100.01

    amount_filtered = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        **base,
        "party_id": ids["staff_party_id"],
        "amount_min": 50,
        "amount_max": 51,
    }).json()
    assert _money(amount_filtered.get("summary", {}).get("salary_earned", 0)) == 100.01

    checked_filtered = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        **base,
        "party_id": ids["staff_party_id"],
        "checked_status": "unchecked",
    }).json()
    assert _money(checked_filtered.get("summary", {}).get("salary_earned", 0)) == 100.01

    keyword_filtered = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        **base,
        "keyword": "PHAUD151",
    }).json()
    assert _money(keyword_filtered.get("summary", {}).get("salary_earned", 0)) == 100.01

    # No duplicate mirrored tuples for source rows under same filter scope.
    tuples = [
        (
            r.get("source_type"),
            r.get("source_id"),
            r.get("site_id"),
            r.get("date"),
            r.get("party_id"),
            _money(r.get("amount")),
        )
        for r in amount_filtered["sections"]["sources"]
    ]
    assert len(tuples) == 2
    assert len(tuples) == len(set(tuples))


def test_03_s03_s07_s04_opening169_dated_behavior(owner, manifests):
    # Module: salary opening arrears behave by cutoff date (before opening, Jan2 unpaid, Jan3 partial).
    m = manifests["opening169"]
    site_id = m["site_id"]
    staff_id = m["salary_staff_id"]

    before = _req(owner, "GET", "/api/salary-v2/reports/payment-status", 200, params={"site_id": site_id, "date_to": "2032-12-31"}).json()
    assert int(before.get("tiles", {}).get("opening_arrears_count", 0) or 0) == 0
    assert _money(before.get("tiles", {}).get("opening_arrears_due", 0)) == 0.0

    jan2 = _req(owner, "GET", "/api/salary-v2/reports/payment-status", 200, params={"site_id": site_id, "date_to": "2033-01-02"}).json()
    assert int(jan2.get("tiles", {}).get("opening_arrears_count", 0) or 0) == 1
    assert _money(jan2.get("tiles", {}).get("opening_arrears_due", 0)) == 300.0

    jan3 = _req(owner, "GET", "/api/salary-v2/reports/payment-status", 200, params={"site_id": site_id, "date_to": "2033-01-03"}).json()
    assert int(jan3.get("tiles", {}).get("opening_arrears_count", 0) or 0) == 1
    assert _money(jan3.get("tiles", {}).get("opening_arrears_due", 0)) == 180.0

    s03 = _req(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", 200, params={"site_id": site_id, "date_to": "2033-12-31"}).json()
    s03_row = next((r for r in s03.get("data", []) if r.get("staff_id") == staff_id), None)
    assert s03_row is not None
    assert _money(s03_row.get("total_salary_due")) == 300.0
    assert _money(s03_row.get("total_salary_paid")) == 120.0
    assert _money(s03_row.get("balance")) == 180.0
    assert _money(s03_row.get("period_earned_salary_cost")) == 0.0

    s07 = _req(owner, "GET", "/api/salary-v2/reports/total-report", 200, params={
        "site_id": site_id,
        "staff_id": staff_id,
        "date_from": "2033-01-01",
        "date_to": "2033-12-31",
    }).json()
    s07_row = next((r for r in s07.get("data", []) if r.get("staff_id") == staff_id), None)
    assert s07_row is not None
    assert _money(s07_row.get("total_salary_due")) == 300.0
    assert _money(s07_row.get("total_salary_paid")) == 120.0
    assert _money(s07_row.get("balance")) == 180.0
    carry = _req(owner, "GET", "/api/salary-v2/reports/total-report", 200, params={
        "site_id": site_id, "staff_id": staff_id, "date_from": "2033-02-01", "date_to": "2033-02-28"}).json()["data"][0]
    assert carry["opening_salary_balance"] == 180
    assert carry["opening_arrears_introduced"] == 0
    assert carry["period_salary_entitlement_change"] == 0
    assert carry["period_salary_paid"] == 0
    assert carry["balance"] == carry["opening_salary_balance"] + carry["period_salary_entitlement_change"] - carry["period_salary_paid"]


def test_04_phaud151_salary_split_and_cash_months(owner, manifests):
    # Module: retained PHAUD151 Jan/Feb values preserve original-site split and cash timing.
    ids = manifests["phaud151"]["ids"]
    both = f"{ids['site_a_id']},{ids['site_b_id']}"

    jan = _req(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", 200, params={
        "site_id": both,
        "date_from": "2028-01-01",
        "date_to": "2028-01-31",
        "search": "PHAUD151",
    }).json()
    row = next((r for r in jan.get("data", []) if r.get("staff_id") == ids["staff_id"]), None)
    assert row is not None
    assert _money(row.get("period_earned_salary_cost")) == 100.01
    assert _money(row.get("period_salary_paid")) == 40.0

    feb = _req(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", 200, params={
        "site_id": both,
        "date_from": "2028-02-01",
        "date_to": "2028-02-29",
        "search": "PHAUD151",
    }).json()
    row_feb = next((r for r in feb.get("data", []) if r.get("staff_id") == ids["staff_id"]), None)
    assert row_feb is not None
    assert _money(row_feb.get("period_earned_salary_cost")) == 0.0
    assert _money(row_feb.get("period_salary_paid")) == 60.01

    site_cost = _req(owner, "GET", "/api/salary-v2/reports/site-cost-summary", 200, params={"month": "2028-01", "site_id": both}).json()
    totals = {_money(r.get("total_cost")) for r in site_cost.get("data", [])}
    assert 50.0 in totals
    assert 50.01 in totals


def test_05_nonzero_supplier_and_nonzero_loan_fd_sources(owner, manifests):
    # Module: nonzero supplier1000 + loan/FD source values from retained manifests.
    retained = manifests["phaud120"]["ids"]
    q03 = _req(owner, "GET", "/api/simple-reports/suppliers/item-spend", 200, params={
        "date_from": "2028-01-01",
        "date_to": "2028-01-31",
        "site_ids": retained["site_id"],
    }).json()
    lines = q03.get("sections", {}).get("billed_line_sources", [])
    assert len(lines) == 1
    assert _money(lines[0].get("line_value")) == 1000.0
    expense = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        "sites": retained["site_id"], "party_id": retained["party_id"],
        "date_from": "2028-01-01", "date_to": "2028-01-31"}).json()
    assert expense["summary"]["known_source_cost"] == 1000
    assert any(r["source_id"] == retained["bill_id"] and r["amount"] == 1000 for r in expense["sections"]["sources"])

    ids155 = manifests["phaud155"]["ids"]
    loan = _req(owner, "GET", "/api/simple-reports/people/lender-interest", 200, params={
        "date_from": "2026-03-01",
        "date_to": "2026-03-10",
        "site_ids": ids155["site_id"],
    }).json()
    loan_row = next((r for r in loan.get("sections", {}).get("positions", []) if r.get("source_id") == ids155["loan_id"]), None)
    assert loan_row is not None
    assert _money(loan_row.get("period_draws")) == 100.0
    assert _money(loan_row.get("period_principal_paid")) == 40.0

    fd = _req(owner, "GET", f"/api/fd-bg/fd/{ids155['fd_funded_id']}", 200).json()
    move = next((m for m in fd.get("cash_movements", []) if m.get("movement_date") == "2026-01-12"), None)
    assert move is not None
    assert _money(move.get("principal_loss")) == 1.0
    expense = _req(owner, "GET", "/api/expense-reports/summary", 200, params={
        "sites": ids155["site_id"], "categories": "fd_loss", "date_from": "2026-01-01", "date_to": "2026-01-31"}).json()
    assert expense["summary"]["known_source_cost"] == 1
    assert _money(sum(r["amount"] for r in expense["sections"]["sources"] if r["source_id"] == ids155["fd_funded_id"])) == 1
    interest = json.loads(Path("/app/test_reports/phaud122_manifest.json").read_text())["ids"]
    for route in ("monthly-trend", "daily"):
        expense = _req(owner, "GET", "/api/expense-reports/" + route, 200, params={
            "sites": interest["loan_site_id"], "categories": "interest", "date_from": "2029-01-01", "date_to": "2029-02-16"}).json()
        actual = [r for r in expense["sections"]["sources"] if r["source_id"] == interest["loan_id"]]
        assert actual
        assert _money(sum(r["amount"] for r in actual)) == 38.5
        assert _money(sum(r["amount"] for r in actual if r["date"] <= "2029-01-31")) == 31


def test_06_ctc_helper_snapshot_not_mutable_and_rounding_split():
    # Module: CTC helper keeps payroll-time snapshot fixed even if current flags/settings change.
    slip = {
        "id": "synthetic-slip-1",
        "staff_id": "staff-1",
        "staff_name": "Synthetic Staff",
        "month": "2028-01",
        "salary_date": "2028-01-31",
        "financial_contract_version": 2,
        "gross": 100.01,
        "site_costs": [
            {"site_id": "A", "site_name": "Site A", "allocation_pct": 50, "cost": 50.0},
            {"site_id": "B", "site_name": "Site B", "allocation_pct": 50, "cost": 50.01},
        ],
        "employer_contributions": {"pf": 12.0, "esi": 3.25, "base": 100.0, "pf_rate": 12, "esi_rate": 3.25},
    }
    rows = slip_cost_shares(slip, selected={"A", "B"})
    by_site = {r["site_id"]: r for r in rows}
    assert _money(by_site["A"]["gross"]) == 50.0
    assert _money(by_site["B"]["gross"]) == 50.01
    assert _money(by_site["A"]["employer_pf"] + by_site["B"]["employer_pf"]) == 12.0
    assert _money(by_site["A"]["employer_esi"] + by_site["B"]["employer_esi"]) == 3.25

    # Simulate mutable current flags/rates changing now; stored snapshot should remain unchanged.
    mutated = {**slip, "pf_enabled": False, "esi_enabled": False}
    rows_after_mutation = slip_cost_shares(mutated, selected={"A", "B"})
    assert [_money(r["ctc"]) for r in rows_after_mutation] == [_money(r["ctc"]) for r in rows]


def test_07_ctc_helper_missing_snapshot_returns_null_ctc_with_history_flag():
    # Module: missing contribution snapshot keeps gross visible but ctc null with explicit history status.
    slip = {
        "id": "synthetic-slip-2",
        "staff_id": "staff-2",
        "staff_name": "No Snapshot",
        "month": "2028-01",
        "salary_date": "2028-01-31",
        "financial_contract_version": 2,
        "gross": 100.01,
        "site_costs": [{"site_id": "A", "site_name": "Site A", "allocation_pct": 100, "cost": 100.01}],
        "employer_contributions": None,
    }
    rows = slip_cost_shares(slip, selected={"A"})
    assert len(rows) == 1
    assert _money(rows[0]["gross"]) == 100.01
    assert rows[0]["ctc"] is None
    assert rows[0]["history_status"] == "Employer contribution history unavailable"
    unallocated = {**slip, "site_costs": []}
    company_rows = slip_cost_shares(unallocated)
    assert len(company_rows) == 1
    assert company_rows[0]["gross"] == 100.01
    assert company_rows[0]["ctc"] is None
    assert company_rows[0]["site_id"] is None
    assert slip_cost_shares(unallocated, selected={"A"}) == []


def test_08_ctc01_02_03_live_contract_selected_sites(owner, manifests):
    # Module: CTC01/02/03 live endpoints return retained slip/source with selected-site scope.
    ids = manifests["phaud151"]["ids"]
    both = f"{ids['site_a_id']},{ids['site_b_id']}"
    endpoints = ["site-wise", "month-wise", "period-wise"]
    for ep in endpoints:
        payload = _req(owner, "GET", f"/api/salary-v2/ctc-reports/{ep}", 200, params={
            "site_id": both,
            "date_from": "2028-01-01",
            "date_to": "2028-01-31",
        }).json()
        sources = payload.get("sections", {}).get("sources", [])
        assert any(s.get("source_id") == ids["jan_slip_id"] for s in sources)
        assert _money(payload.get("tiles", {}).get("total_gross")) == 100.01
        assert payload["tiles"]["total_ctc"] is None
        assert payload["tiles"]["missing_history_count"] == 1
        assert len(sources) == 2
        assert sorted(r["gross"] for r in sources) == [50, 50.01]


def test_09_175_mapping_explicit_alias_precedence_preserved():
    # Module: corrected aliases N02/N08/N09/T06/L09 map to native endpoints in generated 175 map.
    doc = json.loads(ROUTES171.read_text(encoding="utf-8"))
    entries = {e["id"]: e.get("mapped_route") for e in doc.get("entries", [])}
    assert entries.get("N02") == "/api/inventory-reports/movement"
    assert entries.get("N08") == "/api/inventory-reports/consumption"
    assert entries.get("N09") == "/api/inventory-reports/dead-stock"
    assert entries.get("T06") == "/api/site-transfer-reports/register"
    assert entries.get("L09") == "/api/reports/challan-register"
    assert entries.get("Q21") == "/api/simple-reports/company/detailed-analysis"
