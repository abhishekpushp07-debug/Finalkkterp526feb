"""Iteration 171: read-only payroll/expense mismatch reproduction + 175-route mapping smoke."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OPENING169_MANIFEST = Path("/app/test_reports/opening169_specialised_manifest.json")
PHAUD151_MANIFEST = Path("/app/test_reports/phaud151_payroll_manifest.json")
COVERAGE_175 = Path("/app/test_reports/report_175_coverage.json")
ROUTES_171_OUT = Path("/app/test_reports/report_175_routes_171.json")


def _req(session: requests.Session, method: str, path: str, expected, *, params=None, json_body=None):
    resp = session.request(method.upper(), f"{BASE_URL}{path}", params=params, json=json_body, timeout=180)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:900]}"
    return resp


@pytest.fixture(scope="module")
def ctx():
    opening = json.loads(OPENING169_MANIFEST.read_text(encoding="utf-8"))
    phaud = json.loads(PHAUD151_MANIFEST.read_text(encoding="utf-8"))
    return {
        "owner": login_session("XX0000", "1"),
        "opening169": opening,
        "phaud151": phaud,
    }


def test_01_opening169_positions_remain_final_readonly(ctx):
    """Module: specialised opening cohort should remain at final expected source positions."""
    owner = ctx["owner"]
    m = ctx["opening169"]

    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": m["bank_id"],
        "from_date": "2033-01-01",
        "to_date": "2033-12-31",
    }).json()["banks"][0]
    assert round(float(bank.get("closing_balance", 0) or 0), 2) == 9795.0

    retention = _req(owner, "GET", f"/api/opening-balances/{m['openings']['supplier_retention']}/position", 200,
                     params={"as_of": "2033-12-31"}).json()
    assert round(float(retention.get("retention_held", 0)), 2) == 40.0
    assert round(float(retention.get("payable_now", 0)), 2) == 0.0

    tax = _req(owner, "GET", f"/api/opening-balances/{m['openings']['supplier_tax']}/position", 200,
               params={"as_of": "2033-12-31"}).json()
    assert round(float(tax.get("withholding_due", 0)), 2) == 25.0

    salary = _req(owner, "GET", f"/api/opening-balances/{m['openings']['salary_arrears']}/position", 200,
                  params={"as_of": "2033-12-31"}).json()
    assert round(float(salary.get("remaining", 0)), 2) == 180.0
    assert round(float(salary.get("cash_paid", 0)), 2) == 120.0
    assert round(float(salary.get("new_salary_cost", 0)), 2) == 0.0

    loan = _req(owner, "GET", f"/api/loans-v2/{m['loan_id']}/position", 200, params={"as_of": "2033-12-31"}).json()["stats"]
    assert round(float(loan.get("opening_interest_remaining", 0)), 2) == 150.0
    assert round(float(loan.get("prepaid_interest", 0)), 2) == 60.0
    assert round(float(loan.get("interest_accrued_total", 0)), 2) == 0.0


def test_02_s03_staff_ledger_summary_must_show_arrears_not_zero(ctx):
    """Module: S03 mismatch reproduction (expect salary liability 180 and paid 120 for dedicated staff)."""
    owner = ctx["owner"]
    m = ctx["opening169"]
    response = _req(owner, "GET", "/api/salary-v2/reports/staff-ledger-summary", 200, params={
        "site_id": m["site_id"],
        "date_to": "2033-12-31",
    }).json()
    row = next((r for r in response.get("data", []) if r.get("staff_id") == m["salary_staff_id"]), None)
    assert row is not None, "expected dedicated opening169 staff row in S03"
    # Existing column means entitlement BEFORE cash, not closing liability.
    assert round(float(row.get("total_salary_due", 0)), 2) == 300.0
    assert round(float(row.get("outstanding", 0)), 2) == 180.0
    assert round(float(row.get("total_paid", 0)), 2) == 120.0


def test_03_s07_total_report_must_show_arrears_not_zero(ctx):
    """Module: S07 mismatch reproduction (expect liability/paid values from source ledger)."""
    owner = ctx["owner"]
    m = ctx["opening169"]
    response = _req(owner, "GET", "/api/salary-v2/reports/total-report", 200, params={
        "site_id": m["site_id"],
        "staff_id": m["salary_staff_id"],
        "date_from": "2033-01-01",
        "date_to": "2033-12-31",
    }).json()
    row = next((r for r in response.get("data", []) if r.get("staff_id") == m["salary_staff_id"]), None)
    assert row is not None, "expected dedicated opening169 staff row in S07"
    assert round(float(row.get("total_salary_due", 0)), 2) == 300.0
    assert round(float(row.get("balance", 0)), 2) == 180.0
    assert round(float(row.get("total_salary_paid", 0)), 2) == 120.0


def test_04_s01_s04_s05_should_not_invent_current_month_payslip_cost(ctx):
    """Module: salary register/payment status/components should keep current earned payroll cost at zero."""
    owner = ctx["owner"]
    m = ctx["opening169"]

    s01 = _req(owner, "GET", "/api/salary-v2/reports/salary-register", 200, params={
        "site_id": m["site_id"],
        "month": "2033-01",
    }).json()
    assert round(float(s01.get("tiles", {}).get("total_gross", 0)), 2) == 0.0
    assert round(float(s01.get("tiles", {}).get("total_net", 0)), 2) == 0.0

    s04 = _req(owner, "GET", "/api/salary-v2/reports/payment-status", 200, params={
        "site_id": m["site_id"],
        "month": "2033-01",
    }).json()
    assert int(s04.get("tiles", {}).get("total_slips", 0) or 0) == 0

    s05 = _req(owner, "GET", "/api/salary-v2/reports/components-breakdown", 200, params={
        "site_id": m["site_id"],
        "month": "2033-01",
    }).json()
    assert round(float(s05.get("tiles", {}).get("total_earnings", 0)), 2) == 0.0


def test_05_e01_to_e09_expense_reports_should_not_convert_cash_settlements_into_cost(ctx):
    """Module: E01-E09 mismatch reproduction (source cost expected zero, cash bridge tracked separately)."""
    owner = ctx["owner"]
    m = ctx["opening169"]

    common = {
        "sites": m["site_id"],
        "date_from": "2033-01-01",
        "date_to": "2033-01-31",
    }

    summary = _req(owner, "GET", "/api/expense-reports/summary", 200, params=common).json()
    assert round(float(summary.get("summary", {}).get("total_expense", 0)), 2) == 0.0
    assert round(float(summary.get("summary", {}).get("direct_cost", 0)), 2) == 0.0
    assert round(float(summary.get("summary", {}).get("interest", 0)), 2) == 0.0

    by_site = _req(owner, "GET", "/api/expense-reports/by-site", 200, params={
        "date_from": "2033-01-01",
        "date_to": "2033-01-31",
        "checked": "all",
    }).json()
    site_row = next((r for r in by_site.get("data", []) if m["tag"] in (r.get("site") or "")), None)
    if site_row:
        assert round(float(site_row.get("total", 0)), 2) == 0.0

    by_category = _req(owner, "GET", "/api/expense-reports/by-category", 200, params=common).json()
    assert round(sum(float(row.get("amount", 0)) for row in by_category.get("data", [])), 2) == 0.0

    monthly = _req(owner, "GET", "/api/expense-reports/monthly-trend", 200, params=common).json()
    jan = next((r for r in monthly.get("data", []) if r.get("month") == "2033-01"), None)
    if jan:
        assert round(float(jan.get("total", 0)), 2) == 0.0

    top = _req(owner, "GET", "/api/expense-reports/top-expenses", 200, params={**common, "limit": 50}).json()
    assert len(top.get("data", [])) == 0

    by_party = _req(owner, "GET", "/api/expense-reports/by-party", 200, params=common).json()
    assert len(by_party.get("data", [])) == 0

    checking = _req(owner, "GET", "/api/expense-reports/checking-status", 200, params=common).json()
    chk = checking.get("summary", {})
    assert round(float(chk.get("total_checked", 0)) + float(chk.get("total_unchecked", 0)), 2) == 0.0

    daily = _req(owner, "GET", "/api/expense-reports/daily", 200, params=common).json()
    assert round(sum(float(r.get("total", 0)) for r in daily.get("data", [])), 2) == 0.0

    # Read-only cash bridge check should stay explicit and separate from source cost.
    bank_jan = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": m["bank_id"],
        "from_date": "2033-01-01",
        "to_date": "2033-01-31",
    }).json()["banks"][0]
    bridge = round(float(bank_jan.get("opening_balance", 0) or 0) + float(bank_jan.get("opening_introduced", 0) or 0) - float(bank_jan.get("closing_balance", 0) or 0), 2)
    assert bridge == 205.0


def test_06_phaud151_retained_payroll_source_and_cash_expectations(ctx):
    """Module: retained PHAUD151 source checks (earned100.01; Jan40 + Feb60.01; site split A50/B50.01)."""
    owner = ctx["owner"]
    p = ctx["phaud151"]
    ids = p["ids"]
    exp = p["frozen_expected_before_writes"]

    reg = _req(owner, "GET", "/api/salary-v2/reports/salary-register", 200, params={
        "month": "2028-01",
        "search": "PHAUD151",
    }).json()
    row = next((r for r in reg.get("data", []) if r.get("slip_id") == ids["jan_slip_id"]), None)
    assert row is not None
    assert round(float(row.get("gross", 0)), 2) == round(float(exp["gross_jan"]), 2)

    site_cost = _req(owner, "GET", "/api/salary-v2/reports/site-cost-summary", 200, params={
        "month": "2028-01",
        "site_id": f"{ids['site_a_id']},{ids['site_b_id']}",
    }).json()
    by_site = {r.get("site"): round(float(r.get("total_cost", 0)), 2) for r in site_cost.get("data", [])}
    assert round(sum(by_site.values()), 2) == round(float(exp["gross_jan"]), 2)
    assert any(abs(v - 50.0) <= 0.01 for v in by_site.values())
    assert any(abs(v - 50.01) <= 0.01 for v in by_site.values())

    jan_bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_id"],
        "from_date": "2028-01-01",
        "to_date": "2028-01-31",
    }).json()["banks"][0]
    feb_bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_id"],
        "from_date": "2028-02-01",
        "to_date": "2028-02-29",
    }).json()["banks"][0]
    # Dated opening introduced on Jan1 is not a pre-period carry or cash receipt.
    assert jan_bank["opening_balance"] == 0
    assert round(float(jan_bank.get("opening_introduced", 0) or 0), 2) == round(float(exp["bank_jan"]["opening"]), 2)
    assert round(float(jan_bank.get("closing_balance", 0) or 0), 2) == round(float(exp["bank_jan"]["closing"]), 2)
    assert round(float(feb_bank.get("opening_balance", 0) or 0), 2) == round(float(exp["bank_feb"]["opening"]), 2)
    assert round(float(feb_bank.get("closing_balance", 0) or 0), 2) == round(float(exp["bank_feb"]["closing"]), 2)


def test_07_generate_175_routes_mapping_and_smoke(ctx):
    """Module: map previous 85 unmapped IDs to existing routes and smoke them read-only."""
    owner = ctx["owner"]
    m = ctx["opening169"]
    coverage = json.loads(COVERAGE_175.read_text(encoding="utf-8"))

    id_to_route = {
        # Detailed
        "D01": "/api/detailed-reports/bills", "D02": "/api/detailed-reports/payments", "D03": "/api/detailed-reports/receipts",
        "D04": "/api/detailed-reports/challans", "D05": "/api/detailed-reports/total-expense", "D06": "/api/detailed-reports/roznamcha",
        "D07": "/api/detailed-reports/salary-payments", "D08": "/api/detailed-reports/other-income", "D09": "/api/detailed-reports/site-transfers",
        "D10": "/api/detailed-reports/p2-deals", "D11": "/api/detailed-reports/loans", "D12": "/api/detailed-reports/fd-bg",
        "D13": "/api/detailed-reports/inventory-transactions",
        # Expense
        "E01": "/api/expense-reports/summary", "E02": "/api/expense-reports/by-site", "E03": "/api/expense-reports/by-category",
        "E04": "/api/expense-reports/monthly-trend", "E05": "/api/expense-reports/cash-vs-accrual", "E06": "/api/expense-reports/top-expenses",
        "E07": "/api/expense-reports/by-party", "E08": "/api/expense-reports/checking-status", "E09": "/api/expense-reports/daily",
        # Inventory specialist
        "N01": "/api/inventory-reports/valuation", "N03": "/api/inventory-reports/low-stock", "N04": "/api/inventory-reports/by-item",
        "N05": "/api/inventory-reports/by-site", "N06": "/api/inventory-reports/rate-history", "N07": "/api/inventory-reports/supplier-purchase",
        "N10": "/api/inventory-reports/transfers",
        # P2
        "P01": "/api/p2-reports/deal-summary", "P02": "/api/p2-reports/pending", "P03": "/api/p2-reports/receipts",
        "P04": "/api/p2-reports/commission-cost", "P05": "/api/p2-reports/party-statement",
        # FD/BG
        "G01": "/api/fd-bg-reports/fd-summary", "G02": "/api/fd-bg-reports/fd-maturity", "G03": "/api/fd-bg-reports/fd-ledger",
        "G04": "/api/fd-bg-reports/bg-summary", "G05": "/api/fd-bg-reports/bg-charges", "G06": "/api/fd-bg-reports/fd-bg-linked",
        # Wallet/Roznamcha
        "Z01": "/api/roznamcha-reports/wallet-balances", "Z02": "/api/roznamcha-reports/transfers-summary",
        "Z03": "/api/roznamcha-reports/site-expenses", "Z04": "/api/roznamcha-reports/staff-expenses", "Z05": "/api/roznamcha-reports/pending-expenses",
        # Transfers
        "T01": "/api/site-transfer-reports/summary", "T02": "/api/site-transfer-reports/in-transit", "T03": "/api/site-transfer-reports/by-source",
        "T04": "/api/site-transfer-reports/by-destination", "T05": "/api/site-transfer-reports/by-item", "T07": "/api/site-transfer-reports/value-impact",
        "T08": "/api/site-transfer-reports/warehouse-movement", "T09": "/api/site-transfer-reports/delayed-receipts", "T10": "/api/site-transfer-reports/exceptions",
        # WP
        "WPS1": "/api/wp-reports/S1-stock-vs-planned", "WPS2": "/api/wp-reports/S2-upcoming-need", "WPS3": "/api/wp-reports/S3-availability-risk",
        "WPS4": "/api/wp-reports/S4-movement-variance", "WPS5": "/api/wp-reports/S5-excess-stock", "WPT1": "/api/wp-reports/T1-planned-vs-achieved",
        "WPT2": "/api/wp-reports/T2-slippage", "WPM1": "/api/wp-reports/M1-target-vs-executed", "WPM2": "/api/wp-reports/M2-material-by-stage",
        "WPM3": "/api/wp-reports/M3-monthly-trend",
        # Salary + CTC
        "S01": "/api/salary-v2/reports/salary-register", "S02": "/api/salary-v2/reports/site-cost-summary", "S03": "/api/salary-v2/reports/staff-ledger-summary",
        "S04": "/api/salary-v2/reports/payment-status", "S05": "/api/salary-v2/reports/components-breakdown", "S06": "/api/salary-v2/reports/designation-summary",
        "S07": "/api/salary-v2/reports/total-report", "CTC01": "/api/salary-v2/ctc-reports/site-wise", "CTC02": "/api/salary-v2/ctc-reports/month-wise",
        "CTC03": "/api/salary-v2/ctc-reports/period-wise",
        # Legacy + Source
        "L01": "/api/reports/dues-summary", "L02": "/api/reports/site-profit", "L03": "/api/reports/bill-register",
        "L04": "/api/reports/payment-register", "L05": "/api/reports/expense-register", "L06": "/api/reports/party-outstanding",
        "L07": "/api/reports/bank-book", "L08": "/api/reports/checking-summary",
        "R01": "/api/source-reports/loan-interest", "R02": "/api/source-reports/bank-book", "R03": "/api/source-reports/site-cost",
    }
    # Existing mapped but currently marked unverified in coverage.
    # Same report titles in different families are NOT interchangeable handlers.
    id_to_route.update({"N02": "/api/inventory-reports/movement", "N08": "/api/inventory-reports/consumption",
                        "N09": "/api/inventory-reports/dead-stock", "T06": "/api/site-transfer-reports/register",
                        "L09": "/api/reports/challan-register", "Q21": "/api/simple-reports/company/detailed-analysis"})

    default_params = {
        "date_from": "2033-01-01", "date_to": "2033-01-31", "from_date": "2033-01-01", "to_date": "2033-01-31",
        "site_ids": m["site_id"], "site_id": m["site_id"], "sites": m["site_id"], "staff_id": m["salary_staff_id"],
    }

    special_params = {
        "/api/reports/bank-book": {"bank_account_id": m["bank_id"], "from_date": "2033-01-01", "to_date": "2033-01-31"},
        "/api/source-reports/bank-book": {"bank_account_id": m["bank_id"], "from_date": "2033-01-01", "to_date": "2033-01-31"},
        "/api/source-reports/loan-interest": {"from_date": "2033-01-01", "to_date": "2033-12-31", "loan_id": m["loan_id"]},
        "/api/source-reports/site-cost": {"site_id": m["site_id"], "from_date": "2033-01-01", "to_date": "2033-01-31"},
        "/api/wp-reports/S1-stock-vs-planned": {"site_id": m["site_id"]},
        "/api/wp-reports/S2-upcoming-need": {"site_id": m["site_id"], "window_months": 3},
        "/api/wp-reports/S3-availability-risk": {"site_id": m["site_id"]},
        "/api/wp-reports/S4-movement-variance": {"site_id": m["site_id"]},
        "/api/wp-reports/S5-excess-stock": {"site_id": m["site_id"]},
        "/api/wp-reports/T1-planned-vs-achieved": {"site_id": m["site_id"], "as_of_month": 1},
        "/api/wp-reports/T2-slippage": {"site_id": m["site_id"]},
        "/api/wp-reports/M1-target-vs-executed": {"site_id": m["site_id"]},
        "/api/wp-reports/M2-material-by-stage": {"site_id": m["site_id"]},
        "/api/wp-reports/M3-monthly-trend": {"site_id": m["site_id"]},
        "/api/salary-v2/reports/salary-register": {"site_id": m["site_id"], "month": "2033-01"},
        "/api/salary-v2/reports/site-cost-summary": {"site_id": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-12-31"},
        "/api/salary-v2/reports/payment-status": {"site_id": m["site_id"], "month": "2033-01"},
        "/api/salary-v2/reports/components-breakdown": {"site_id": m["site_id"], "month": "2033-01"},
        "/api/salary-v2/reports/staff-ledger-summary": {"site_id": m["site_id"], "search": "IT169SP"},
        "/api/salary-v2/reports/total-report": {"site_id": m["site_id"], "staff_id": m["salary_staff_id"], "date_from": "2033-01-01", "date_to": "2033-12-31"},
        "/api/salary-v2/ctc-reports/site-wise": {"site_id": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-12-31"},
        "/api/salary-v2/ctc-reports/month-wise": {"site_id": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-12-31"},
        "/api/salary-v2/ctc-reports/period-wise": {"site_id": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-12-31"},
        "/api/reports/site-profit": {"date_from": "2033-01-01", "date_to": "2033-01-31", "site_ids": m["site_id"]},
        "/api/reports/checking-summary": {"date_from": "2033-01-01", "date_to": "2033-01-31", "site_ids": m["site_id"]},
        "/api/reports/dues-summary": {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"},
        "/api/reports/bill-register": {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"},
        "/api/reports/payment-register": {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"},
        "/api/reports/expense-register": {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"},
        "/api/reports/party-outstanding": {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"},
        "/api/reports/parties/transaction-summary": {"party_id": m["supplier_id"], "from_date": "2033-01-01", "to_date": "2033-01-31"},
    }

    results = []
    route_smoke = {}
    entries = coverage["entries"]
    for entry in entries:
        eid = entry.get("id")
        mapped = id_to_route.get(eid) or entry.get("mapped_route")
        smoke = None
        if mapped:
            path = mapped.replace("{party_id}", m["supplier_id"])
            if path not in route_smoke:
                params = dict(default_params)
                params.update(special_params.get(path, {}))
                # avoid noisy/unsupported generic keys for endpoints with strict signatures
                if path.startswith("/api/detailed-reports"):
                    params = {"date_from": "2033-01-01", "date_to": "2033-01-31", "site_ids": m["site_id"]}
                if path.startswith("/api/inventory-reports"):
                    params = {"date_from": "2033-01-01", "date_to": "2033-01-31", "sites": m["site_id"]}
                if path.startswith("/api/p2-reports"):
                    params = {"date_from": "2033-01-01", "date_to": "2033-01-31", "site_ids": m["site_id"]}
                if path.startswith("/api/fd-bg-reports"):
                    params = {"site_ids": m["site_id"], "date_from": "2033-01-01", "date_to": "2033-01-31"}
                if path.startswith("/api/roznamcha-reports"):
                    params = {"date_from": "2033-01-01", "date_to": "2033-01-31", "site_ids": m["site_id"]}
                if path.startswith("/api/site-transfer-reports"):
                    params = {"date_from": "2033-01-01", "date_to": "2033-01-31"}

                resp = owner.get(f"{BASE_URL}{path}", params=params, timeout=180)
                route_smoke[path] = {
                    "status_code": resp.status_code,
                    "ok": 200 <= resp.status_code < 300 and isinstance(resp.json(), (dict, list)),
                    "params": params,
                    "response_preview": (resp.text or "")[:300],
                }
            smoke = route_smoke[path]

        results.append({
            "id": eid,
            "sheet_name": entry.get("sheet_name"),
            "previous_verification": entry.get("verification"),
            "mapped_route": mapped,
            "smoke": smoke,
        })

    output = {
        "summary": {
            "total_entries": len(results),
            "source_equation_verified": coverage.get("summary", {}).get("source_equation_verified", 0),
            "generated_for": "iteration_171",
            "note": "Read-only mapping+smoke inventory. Source-equation statuses are historical and unchanged from report_175_coverage.json.",
        },
        "entries": results,
        "route_smoke": route_smoke,
    }
    ROUTES_171_OUT.write_text(json.dumps(output, indent=2), encoding="utf-8")

    assert len(results) == 175
    assert not [r for r in results if not r.get("mapped_route")]
    assert all(r["smoke"]["ok"] for r in results), "A mapped route did not return a successful JSON report"

    # Publish evidence only after the full, separately executed regression pack
    # has passed. Mapping/smoke alone must never promote equation certification.
    from os import environ
    if environ.get("UPDATE_REPORT_COVERAGE") == "1":
        from collections import Counter
        from datetime import datetime, timezone
        from xml.etree import ElementTree
        checked = ElementTree.parse("/app/test_reports/pytest/iteration172_all_verified.xml").getroot()
        assert len(list(checked.iter("testcase"))) >= 90
        assert not list(checked.iter("failure")) and not list(checked.iter("error"))
        known = {f"E{i:02}": "Zero-cost opening settlements; Jan earned100.01 vs cash40; Feb cost0 vs cash60.01; dated source totals" for i in range(1, 10)}
        known.update({key: "Arrears300-paid120=180; pre-opening exclusion; dated payroll cash/site allocation and entitlement bridge" for key in ("S03", "S04", "S07")})
        known.update({key: "Original payroll gross100.01 split50/50.01; historical employer CTC unknown remains null; snapshot helper tests" for key in ("CTC01", "CTC02", "CTC03")})
        extended_xml = Path("/app/test_reports/pytest/iteration174_full.xml")
        new_report_ids = {f"N{i:02}" for i in range(1, 11)} | {f"T{i:02}" for i in range(1, 11)} | {f"Z{i:02}" for i in range(1, 6)}
        if extended_xml.exists():
            extended = ElementTree.parse(extended_xml).getroot()
            assert not list(extended.iter("failure")) and not list(extended.iter("error"))
            assert len(list(extended.iter("testcase"))) >= 107
            known.update({key: "Dated movement proofs; native stock/transfer/cash source checks, signed corrections, identity/unit grouping, zero-company and scope checks. Sampled scenarios only, not full certification."
                          for key in new_report_ids})
        previous = {r["id"]: r for r in coverage["entries"]}
        revised = []
        for result in results:
            entry = {**previous[result["id"]], "mapped_route": result["mapped_route"], "smoke": result["smoke"]}
            if result["id"] in known:
                entry.update(verification="source_equation_partial", evidence=known[result["id"]],
                    equation_tests="tests/test_iteration174_report_proofs.py" if result["id"] in new_report_ids else "backend/tests/test_iteration172_source_reports.py", full_certification=False)
            elif entry["verification"] != "source_equation_verified":
                entry.update(verification="http_smoke_only", evidence="Successful scoped JSON report; amount equation not certified")
            revised.append(entry)
        counts = Counter(r["verification"] for r in revised)
        coverage.update(generated_on=datetime.now(timezone.utc).isoformat(), entries=revised,
            summary={"total_entries": 175, "mapped_routes": len({r["mapped_route"] for r in revised}),
                "unmapped_entries": 0, **counts, "unverified": 0,
                "note": "All routes mapped and JSON-smoke tested. Historical5 equation records retained; additional scoped equation evidence records are PARTIAL, not full certification. All175 certification remains incomplete."})
        COVERAGE_175.write_text(json.dumps(coverage, indent=2), encoding="utf-8")
