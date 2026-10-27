"""Iteration164 readonly supplier/labour/report-scope and export regression checks."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from supplier_report_math import snapshot


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
PHAUD120 = Path("/app/test_reports/phaud120_manifest.json")


def _money(value) -> float:
    return round(float(value or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    response = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert response.status_code in allowed, (
        f"{method} {path} -> {response.status_code}, expected={allowed}, body={response.text[:900]}"
    )
    return response


@pytest.fixture(scope="module")
def owner_xx():
    # Module: owner session for XX0000 readonly supplier-report checks.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def helper_xx():
    # Module: restricted helper (no grants) for scope-negative checks.
    return login_session("XX0000", "9000000126")


@pytest.fixture(scope="module")
def owner_gc():
    # Module: foreign tenant owner for leak checks.
    return login_session("GC0001", "9000000001")


@pytest.fixture(scope="module")
def phaud120():
    assert PHAUD120.exists(), f"Missing fixture manifest: {PHAUD120}"
    return json.loads(PHAUD120.read_text(encoding="utf-8"))


def _due_summary(owner, site_id: str, party_id: str, date_from: str, date_to: str) -> dict:
    return _req(
        owner,
        "GET",
        "/api/simple-reports/suppliers/due-summary",
        200,
        params={
            "date_from": date_from,
            "date_to": date_to,
            "site_ids": site_id,
            "supplier_ids": party_id,
        },
    ).json()


def _find_party_row(payload: dict, party_id: str, site_id: str) -> dict:
    rows = payload.get("table", [])
    row = next((r for r in rows if r.get("supplier_id") == party_id and r.get("site_id") == site_id), None)
    assert row is not None, f"Missing supplier row for party={party_id} site={site_id}"
    return row


@pytest.mark.parametrize(
    "month_from,month_to,expected",
    [
        ("2028-01-01", "2028-01-31", {"supplier_liability": 780.0, "payable_now": 680.0, "held_retention": 100.0, "tax_due": 20.0, "unapplied_advance": 0.0}),
        ("2028-02-01", "2028-02-29", {"supplier_liability": 100.0, "payable_now": 0.0, "held_retention": 100.0, "tax_due": 20.0, "unapplied_advance": 0.0}),
        ("2028-03-01", "2028-03-31", {"supplier_liability": 60.0, "payable_now": 0.0, "held_retention": 60.0, "tax_due": 20.0, "unapplied_advance": 0.0}),
        ("2028-04-01", "2028-04-30", {"supplier_liability": 0.0, "payable_now": 0.0, "held_retention": 0.0, "tax_due": 0.0, "unapplied_advance": 0.0}),
    ],
)
def test_01_due_summary_phaud120_monthly_bridge(owner_xx, phaud120, month_from, month_to, expected):
    # Module: frozen PHAUD120 monthly balances against source-settlement bridge.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    payload = _due_summary(owner_xx, site_id, party_id, month_from, month_to)
    row = _find_party_row(payload, party_id, site_id)

    for key, expected_value in expected.items():
        assert _money(row.get(key)) == expected_value

    assert payload.get("basis") == "supplier-settlement-v164"
    assert payload.get("coverage", {}).get("complete_row_set") is True


def test_02_due_summary_invalid_and_reversed_date_rejected(owner_xx, phaud120):
    # Module: invalid date windows must fail; no silent fallback to full-history.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    _req(
        owner_xx,
        "GET",
        "/api/simple-reports/suppliers/due-summary",
        expected=400,
        params={
            "date_from": "2028-04-30",
            "date_to": "2028-04-01",
            "site_ids": site_id,
            "supplier_ids": party_id,
        },
    )


def test_03_labour_subcontract_route_matches_q14_scope(owner_xx, phaud120):
    # Module: /people/labour-subcontract returns same scoped row and basis as supplier contract.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/people/labour-subcontract",
        200,
        params={
            "date_from": "2028-02-01",
            "date_to": "2028-02-29",
            "site_ids": site_id,
            "party_ids": party_id,
        },
    ).json()
    row = _find_party_row(payload, party_id, site_id)
    assert payload.get("report_name") == "Labour/Subcontract Summary"
    assert _money(row.get("supplier_liability")) == 100.0
    assert _money(row.get("held_retention")) == 100.0


def test_04_parties_comprehensive_routes_include_frozen_row(owner_xx, phaud120):
    # Module: V37/V39/V40 report routes keep source-settlement rows and scopes.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    paths = [
        "/api/reports/parties/supplier-analysis",
        "/api/reports/parties/subcontractor-analysis",
        "/api/reports/parties/labour-contractor-analysis",
    ]
    for path in paths:
        payload = _req(owner_xx, "GET", path, 200, params={"from_date": "2028-02-01", "to_date": "2028-02-29", "site_id": site_id}).json()
        rows = payload.get("sections", {}).get("by_supplier_site", [])
        hit = next((r for r in rows if r.get("supplier_id") == party_id and r.get("site_id") == site_id), None)
        assert payload.get("basis") == "supplier-settlement-v164"
        assert all(r.get("site_id") == site_id for r in rows)
        if path.endswith("/subcontractor-analysis"):
            assert hit is None  # This fixture is labour_contractor, not subcontractor.
            assert all(r["type"] == "subcontractor" for r in rows)
        else:
            assert hit is not None
            assert _money(hit.get("supplier_liability")) == 100.0
            assert _money(hit.get("held_retention")) == 100.0


@pytest.mark.parametrize(
    "as_of,expected_due",
    [
        ("2028-02-29", 100.0),
        ("2028-03-31", 60.0),
        ("2028-04-30", 0.0),
    ],
)
def test_05_supplier_settlement_as_of_summary_and_allocations(owner_xx, phaud120, as_of, expected_due):
    # Module: supplier-settlements as_of summary reflects dated reversals/allocations consistently.
    party_id = phaud120["ids"]["party_id"]
    site_id = phaud120["ids"]["site_id"]
    payload = _req(
        owner_xx,
        "GET",
        f"/api/supplier-settlements/{party_id}",
        200,
        params={"site_id": site_id, "as_of": as_of, "limit": 20},
    ).json()
    summary = payload.get("summary", {})
    assert _money(summary.get("net_due")) == expected_due
    assert _money(summary.get("unallocated")) == 0.0
    assert _money(summary.get("allocated")) == 980.0 - expected_due
    assert _money(summary.get("paid")) == 980.0 - expected_due


def test_06_foreign_tenant_negative_and_no_scope_leak(owner_gc, phaud120):
    # Module: XX fixture identifiers cannot be queried as valid supplier position by GC tenant.
    party_id = phaud120["ids"]["party_id"]
    _req(owner_gc, "GET", f"/api/supplier-settlements/{party_id}", expected=(403, 404), params={"as_of": "2028-02-29"})


def test_07_restricted_helper_scope_is_not_broader_than_owner(helper_xx, owner_xx, phaud120):
    # Module: restricted helper must not expose broader data than owner scoped result.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    owner_payload = _due_summary(owner_xx, site_id, party_id, "2028-02-01", "2028-02-29")
    helper_response = helper_xx.get(
        f"{BASE_URL}/api/simple-reports/suppliers/due-summary",
        params={"date_from": "2028-02-01", "date_to": "2028-02-29", "site_ids": site_id, "supplier_ids": party_id},
        timeout=120,
    )
    assert helper_response.status_code == 403  # Frozen actor has NO report grants.


def test_08_source_salary_slip_nullable_payments_not_excluded(owner_xx, phaud120):
    # Module: ordinary supplier payments (null/empty salary link) remain present in scoped payment sources.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    ids = phaud120["ids"]
    payload = _due_summary(owner_xx, site_id, party_id, "2028-02-01", "2028-02-29")
    source_ids = {r.get("source_id") for r in payload.get("payment_sources", [])}
    assert ids["advance_payment_id"] in source_ids
    assert ids["pay300_id"] in source_ids
    assert ids["pay380_id"] in source_ids


def test_09_export_supplier_settlement_full_rows_csv_excel_pdf(owner_xx):
    # Module: supplier-settlement-v164 export path handles >50 rows / >10 columns without generic truncation.
    rows = []
    for i in range(55):
        rows.append(
            {
                "supplier_id": f"S{i}",
                "site_id": f"SITE{i%3}",
                "supplier": f"Supplier {i}",
                "site": f"Site {i%3}",
                "payable_now": i * 1.0,
                "held_retention": i * 2.0,
                "supplier_liability": i * 3.0,
                "tax_due": i * 0.5,
                "unapplied_advance": 0.0,
                "net_position": i * 3.0,
                "legacy_unclassified_cash": 0.0,
                "oldest_payable_due_date": "2028-02-28",
            }
        )

    payload = {
        "report_name": "Synthetic Supplier Export",
        "basis": "supplier-settlement-v164",
        "period": {"from": "2028-02-01", "to": "2028-02-29"},
        "coverage": {"complete_row_set": True},
        "tiles": {"supplier_liability": 4455.0},
        "table": rows,
        "invoice_positions": rows[:5],
        "payment_sources": rows[:5],
        "settlement_events": rows[:5],
    }

    csv_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={"report_name": "Synthetic Supplier Export", "data": payload, "format": "csv"})
    csv_text = csv_resp.content.decode("utf-8-sig", errors="ignore")
    parsed = list(csv.reader(io.StringIO(csv_text)))
    flat_text = "\n".join(",".join(r) for r in parsed)
    assert "Supplier 54" in flat_text

    xlsx_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={"report_name": "Synthetic Supplier Export", "data": payload, "format": "excel"})
    pdf_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={"report_name": "Synthetic Supplier Export", "data": payload, "format": "pdf"})
    assert len(xlsx_resp.content) > 1200
    assert len(pdf_resp.content) > 1200
    with zipfile.ZipFile(io.BytesIO(xlsx_resp.content)) as book:
        strings = book.read("xl/sharedStrings.xml").decode()
        assert "Supplier 54" in strings
        assert "oldest_payable_due_date" in strings
    from pypdf import PdfReader
    text = "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf_resp.content)).pages)
    assert "Supplier 54" in text
    assert "oldest_payable_due_date" in text.replace("\n", "")


def test_10_snapshot_opening_sign_and_cutoff_bucketing():
    # Module: pure in-memory snapshot checks for debit/credit opening and cutoff isolation.
    sources = {
        "parties": [
            {"id": "P1", "name": "Same Name", "party_type": "supplier", "assigned_site_id": "A", "opening_balance": 100, "opening_balance_type": "cr"},
            {"id": "P2", "name": "Same Name", "party_type": "supplier", "assigned_site_id": "A", "opening_balance": 50, "opening_balance_type": "dr"},
        ],
        "bills": [
            {"id": "B1", "party_id": "P1", "site_id": "A", "bill_date": "2028-01-05", "checked_status": "checked"},
            {"id": "B2", "party_id": "P2", "site_id": "A", "bill_date": "2028-03-01", "checked_status": "unchecked"},
        ],
        "payments": [],
        "invoice_filtered": False,
    }
    positions = {
        "B1": {"invoice_amount": 100, "withholding_amount": 0, "retention_amount": 0, "allocated_amount": 0, "payable_now": 100, "retention_held": 0, "outstanding_amount": 100, "retention_released": 0, "withholding_remitted": 0, "withholding_due": 0},
        "B2": {"invoice_amount": 40, "withholding_amount": 0, "retention_amount": 0, "allocated_amount": 0, "payable_now": 40, "retention_held": 0, "outstanding_amount": 40, "retention_released": 0, "withholding_remitted": 0, "withholding_due": 0},
    }
    snap = snapshot(sources, positions, "2028-02-28")
    p1 = snap[("P1", "A")]
    p2 = snap[("P2", "A")]
    assert _money(p1["opening_balance"]) == 100.0
    assert _money(p2["opening_balance"]) == -50.0
    assert _money(p1["supplier_liability"]) == 200.0
    assert _money(p2["supplier_liability"]) == 0.0


def test_11_snapshot_cash_only_legacy_not_auto_advance_and_contra_safe():
    # Module: pure in-memory cash-only contractor payment is unclassified; contra payment remains bounded.
    sources = {
        "parties": [{"id": "LC", "party_type": "labour_contractor", "assigned_site_id": "S1", "opening_balance": 0, "opening_balance_type": "cr"}],
        "bills": [],
        "payments": [
            {"id": "P100", "party_id": "LC", "site_id": "S1", "payment_date": "2028-01-01", "amount": 100, "allocations": []},
            {"id": "P101", "party_id": "LC", "site_id": "S1", "payment_date": "2028-01-02", "amount": -20, "allocations": []},
        ],
        "invoice_filtered": False,
    }
    snap = snapshot(sources, {}, "2028-01-31")
    row = snap[("LC", "S1")]
    assert _money(row["cash_paid"]) == 0.0
    assert _money(row["unclassified_cash"]) == 80.0
    assert _money(row["unapplied_advance"]) == 0.0


def test_12_invoice_filtered_contract_reports_unknown_cash_not_fake_zero(owner_xx, phaud120):
    # Module: invoice-only filters return unknown cash/advance/net fields as null.
    site_id = phaud120["ids"]["site_id"]
    party_id = phaud120["ids"]["party_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/suppliers/due-summary",
        200,
        params={
            "date_from": "2028-02-01",
            "date_to": "2028-02-29",
            "site_ids": site_id,
            "supplier_ids": party_id,
            "checked": "checked",
        },
    ).json()
    row = _find_party_row(payload, party_id, site_id)
    assert row.get("period_cash_paid") is None
    assert row.get("unapplied_advance") is None
    assert row.get("net_position") is None


def test_13_comprehensive_export_matches_real_scoped_payload(owner_xx, phaud120):
    import xml.etree.ElementTree as ET
    params = {"from_date": "2028-02-01", "to_date": "2028-02-29", "site_id": phaud120["ids"]["site_id"]}
    payload = _req(owner_xx, "GET", "/api/reports/parties/labour-contractor-analysis", params=params).json()
    exported = _req(owner_xx, "GET", "/api/reports/export/parties/labour-contractor-analysis", params={**params, "format": "excel"})
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(exported.content)) as book:
        strings = ["".join(node.itertext()) for node in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        values = {}
        for row in ET.fromstring(book.read("xl/worksheets/sheet1.xml")).findall(".//s:row", ns):
            cells = []
            for cell in row.findall("s:c", ns):
                value = cell.find("s:v", ns)
                text = value.text if value is not None else ""
                cells.append(strings[int(text)] if cell.get("t") == "s" else text)
            if len(cells) >= 2:
                values[cells[0]] = cells[1]
        for key, value in payload["sections"]["summary"].items():
            assert float(values[key]) == value
        assert "PHAUD120 Contractor" in strings
