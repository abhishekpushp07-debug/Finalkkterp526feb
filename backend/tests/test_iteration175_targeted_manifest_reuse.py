"""Iteration 175 targeted verification using existing IT167 manifest (read-only)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/opening167_manifest.json")


def _req(session: requests.Session, method: str, path: str, expected, *, json_body=None, params=None):
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, timeout=150)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:700]}"
    return resp


@pytest.fixture(scope="module")
def ctx():
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {**data, "owner": login_session("XX0000", "1")}


def test_01_govt_opening_is_already_collected_read_only(ctx):
    # Module: reuse-run safety — government opening was already collected in prior iteration.
    owner = ctx["owner"]
    gov_opening_id = ctx["openings"]["government"]

    before = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-01-21"}).json()
    on_day = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-01-22"}).json()
    position = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-12-31"}).json()

    assert round(float(before["balances"].get("retention", 0)), 2) == 0.0
    assert round(float(on_day["balances"].get("retention", 0)), 2) == 40.0
    assert round(float(position["balances"].get("retention", 0)), 2) == 0.0
    assert round(float(position["revenue_recognized"]), 2) == 0.0
    assert position["cash_received"] == 40 and position["expense_recognized"] == 0
    assert any(e.get("kind") == "collection" and round(float(e.get("amount", 0)), 2) == 40.0 for e in position.get("events", []))


def test_02_native_reuse_fixture_state_is_stable(ctx):
    # Module: reused source state assertions with no new writes.
    owner = ctx["owner"]
    advance_id = ctx["openings"]["staff_advance"]
    advance = _req(owner, "GET", f"/api/staff-advances/{advance_id}", 200).json()["advance"]
    assert round(float(advance.get("remaining_amount", 0)), 2) == 0.0
    assert round(float(advance.get("settled_amount", 0)), 2) == 30.0
    assert advance.get("source_payment_id") is None

    fd_id = ctx["fd_id"]
    fd = _req(owner, "GET", f"/api/fd-bg/fd/{fd_id}", 200).json()["fd"]
    assert round(float(fd.get("principal_amount", 0)), 2) == 60.0
    assert round(float(fd.get("principal_remaining", 0)), 2) == 0.0

    fd_ledger = _req(owner, "GET", "/api/fd-bg-reports/fd-ledger", 200, params={
        "site_ids": ctx["site_id"], "date_from": "2031-01-01", "date_to": "2031-12-31",
    }).json()
    tiles = fd_ledger.get("tiles", {})
    assert round(float(tiles.get("created_amount", 0) or 0), 2) == 0.0
    assert round(float(tiles.get("closed_amount", 0) or 0), 2) == 50.0
    assert round(float(tiles.get("net_blocked", 0) or 0), 2) == 0.0

    loan_id = ctx["loan_id"]
    lender = _req(owner, "GET", "/api/simple-reports/people/lender-interest", 200, params={
        "date_from": "2031-01-01", "date_to": "2031-12-31", "site_ids": ctx["site_id"],
    }).json()
    positions = lender.get("sections", {}).get("positions", [])
    loan_row = next((r for r in positions if r.get("source_id") == loan_id), None)
    assert loan_row, "loan source row missing in lender-interest report"
    # Jan19 opening is introduced IN this Jan1-Dec31 period, not before Jan1.
    assert loan_row["opening_principal"] == 0
    assert loan_row["period_opening_introduced"] == 100
    payments = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json()["payments"]
    # The earlier non-reuse-safe tester recorded two actual20 repayments. Keep
    # both immutable sources; never modify financial history to fit an assertion.
    assert len(payments) == 2
    assert sum(p["allocation_principal"] for p in payments) == 40
    assert loan_row["period_principal_paid"] == 40
    assert loan_row["principal_outstanding"] == 60
    assert loan_row["opening_principal"] + loan_row["period_opening_introduced"] + loan_row["period_draws"] - loan_row["period_principal_paid"] == loan_row["principal_outstanding"]

    stock = _req(owner, "GET", "/api/inventory/stock", 200, params={"site_id": ctx["site_id"], "item_id": ctx["item_id"]}).json()
    rows = stock.get("stocks", [])
    assert rows, "opening stock row missing"
    stock_row = rows[0]
    assert round(float(stock_row.get("quantity", 0) or 0), 2) == 8.0
    assert round(float(stock_row.get("value", 0) or 0), 2) == 80.0


def test_03_correct_smoke_mapping_f10_and_parties_routes(ctx):
    # Module: endpoint mapping evidence for F10, party transaction summary, party ledger.
    owner = ctx["owner"]
    supplier_id = ctx["supplier_id"]

    f10 = _req(owner, "GET", "/api/reports/financial/bank-reconciliation", 200, params={
        "from_date": "2031-01-01", "to_date": "2031-12-31",
    }).json()
    assert f10.get("report_name") == "Bank Reconciliation"
    assert isinstance(f10.get("sections", {}).get("by_bank", []), list)
    bank = next(r for r in f10['sections']['by_bank'] if r['bank_id'] == ctx['bank_id'])
    assert bank['opening'] == 0 and bank['opening_introduced'] == 1000
    assert bank['credits'] == 120 and bank['debits'] == 40 and bank['balance'] == 1080
    totals = f10['sections']['summary']
    assert round(totals['total_opening'] + totals['total_opening_introduced'] + totals['total_credits'] - totals['total_debits'], 2) == totals['total_balance']

    tx = _req(owner, "GET", "/api/reports/parties/transaction-summary", 200, params={
        "party_id": supplier_id,
        "from_date": "2031-01-01",
        "to_date": "2031-12-31",
    }).json()
    assert "sections" in tx and "summary" in tx["sections"]

    ledger = _req(owner, "GET", f"/api/reports/parties/ledger/{supplier_id}", 200, params={
        "from_date": "2031-01-01",
        "to_date": "2031-12-31",
    }).json()
    assert ledger.get("report_name")


def test_07_reports_q03_q04_source_equation_or_smoke_downgrade(ctx):
    # Module: source-equation assertions for Q03/Q04 with explicit downgrade when no retained lines exist.
    owner = ctx["owner"]
    # Separate retained billed journey, not the deliberately invoice-free opening site.
    retained = json.loads(Path('/app/test_reports/phaud120_manifest.json').read_text())['ids']
    site_id = retained['site_id']

    # Q03: Supplier Item Spend (correct params: site_ids/date_from/date_to)
    q03 = _req(owner, "GET", "/api/simple-reports/suppliers/item-spend", 200, params={
        "date_from": "2028-01-01", "date_to": "2028-01-31", "site_ids": site_id,
    }).json()
    billed_lines = q03.get("sections", {}).get("billed_line_sources", [])
    headers = q03.get("sections", {}).get("invoice_header_bridge", [])
    unbilled = q03.get("sections", {}).get("unbilled_receipt_lines", [])
    summary = q03.get("sections", {}).get("summary", {})

    assert q03.get("report_contract") in {"source-positions-v165", "source-positions-v167", "source-positions-v175"}
    assert isinstance(billed_lines, list) and isinstance(headers, list) and isinstance(unbilled, list)
    assert summary["invoice_count"] == 1
    assert summary["verified_selected_line_value"] == 1000
    assert len(billed_lines) == 1 and billed_lines[0]["line_value"] == 1000

    # Header bridge equation: face - known = reported difference where values are complete.
    full_headers = [h for h in headers if h.get("invoice_face") is not None and h.get("verified_all_line_value") is not None and h.get("header_or_unallocated_difference") is not None]
    assert full_headers, "expected at least one complete header bridge row"
    for h in full_headers:
        lhs = round(float(h.get("invoice_face", 0)) - float(h.get("verified_all_line_value", 0)), 2)
        rhs = round(float(h.get("header_or_unallocated_difference", 0)), 2)
        assert lhs == rhs

    # Q04: Supplier Rate Compare (same filters + compatibility fields)
    q04 = _req(owner, "GET", "/api/simple-reports/suppliers/rate-compare", 200, params={
        "date_from": "2028-01-01", "date_to": "2028-01-31", "site_ids": site_id,
    }).json()
    groups = q04.get("sections", {}).get("by_supplier_item", [])
    assert q04.get("report_contract") in {"source-positions-v165", "source-positions-v167", "source-positions-v175"}
    assert isinstance(groups, list)

    for g in groups[:10]:
        if g.get("quantity") and g.get("verified_line_value") is not None and g.get("weighted_rate") is not None:
            expected = round(float(g["verified_line_value"]) / float(g["quantity"]), 6)
            assert round(float(g["weighted_rate"]), 6) == expected

    # Q04 may still have zero groups if no compatible billed lines remain in retained scope.
    assert len(groups) == 1 and groups[0]["weighted_rate"] == 1000 and groups[0]["quantity"] == 1


def test_08_reports_q11_q25_credit_subcontract_assertions(ctx):
    # Module: native assertions for Q11/Q25/credit/subcontract with exact retained fixture values.
    owner = ctx["owner"]
    supplier_id = ctx["supplier_id"]
    site_id = ctx["site_id"]

    # Q11: Party Summary uses date_from/date_to, NOT from_date/to_date.
    q11 = _req(owner, "GET", "/api/simple-reports/people/party-summary", 200, params={
        "date_from": "2031-01-01", "date_to": "2031-12-31", "site_ids": site_id, "party_ids": supplier_id,
    }).json()
    payables = q11.get("sections", {}).get("payables", [])
    receivables = q11.get("sections", {}).get("receivables", [])
    assert isinstance(payables, list) and isinstance(receivables, list)
    assert any(r.get("family") == "supplier_unapplied_advance" and round(float(r.get("amount", 0)), 2) == 70.0 for r in receivables)
    assert payables == []  # This opening-only supplier has no invoice/retention/tax.

    # Q25: Due vs Paid (supplier source positions should keep liability/advance separate)
    q25 = _req(owner, "GET", "/api/simple-reports/payments/due-vs-paid", 200, params={
        "date_from": "2031-01-01", "date_to": "2031-12-31", "site_ids": site_id, "party_ids": supplier_id,
    }).json()
    table = q25.get("table", [])
    supplier_row = next((r for r in table if r.get("supplier_id") == supplier_id), None)
    assert supplier_row, "supplier row missing in due-vs-paid"
    assert round(float(supplier_row.get("held_retention", 0) or 0), 2) == 0.0
    assert round(float(supplier_row.get("tax_due", 0) or 0), 2) == 0.0
    assert round(float(supplier_row.get("payable_now", 0) or 0), 2) == 0.0
    assert round(float(supplier_row.get("unapplied_advance", 0) or 0), 2) == 70.0
    retained = json.loads(Path('/app/test_reports/phaud120_manifest.json').read_text())['ids']
    for route in ('/api/simple-reports/people/party-summary', '/api/simple-reports/payments/due-vs-paid'):
        result = _req(owner, 'GET', route, 200, params={'date_from': '2028-02-01', 'date_to': '2028-02-29',
            'site_ids': retained['site_id'], 'party_ids': retained['party_id']}).json()
        if 'table' in result:
            row = next(r for r in result['table'] if r['supplier_id'] == retained['party_id'])
            assert row['held_retention'] == 100 and row['tax_due'] == 20 and row['payable_now'] == 0 and row['unapplied_advance'] == 0
        else:
            amounts = {r['family']: r['amount'] for r in result['sections']['payables']}
            assert amounts['supplier_retention'] == 100 and amounts['supplier_withholding'] == 20

    # Comprehensive credit + subcontract routes (correct params from_date/to_date).
    credit = _req(owner, "GET", "/api/reports/parties/credit-analysis", 200, params={
        "from_date": "2031-01-01", "to_date": "2031-12-31",
    }).json()
    assert credit.get("report_name")
    assert isinstance(credit.get("sections", {}).get("payables", []), list)

    subcontract = _req(owner, "GET", "/api/reports/projects/subcontractor-performance", 200, params={
        "from_date": "2031-01-01", "to_date": "2031-12-31",
    }).json()
    assert subcontract.get("report_name") == "Subcontractor Financial Positions"
    assert "sections" in subcontract and "summary" in subcontract["sections"]
