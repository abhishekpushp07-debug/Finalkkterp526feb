"""Iteration133: readonly source-report contracts for PHAUD122/PHAUD124 frozen journeys."""

from __future__ import annotations

import json
from pathlib import Path

import pymongo
import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]

M122 = Path("/app/test_reports/phaud122_manifest.json")
M124 = Path("/app/test_reports/phaud124_manifest.json")


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:800]}"
    return res


def _manifest(path: Path) -> dict:
    assert path.exists(), f"Missing manifest: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def owner_xx():
    # Module: owner readonly source-report verification for XX0000 frozen manifests.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def zero_employee():
    # Module: zero-access employee guard checks (read/export denied).
    return login_session("XX0000", "9000000126")


@pytest.fixture(scope="module")
def ids122():
    return _manifest(M122)["ids"]


@pytest.fixture(scope="module")
def ids124():
    return _manifest(M124)["ids"]


def test_01_loan_interest_jan_for_exact_manifest_loan(owner_xx, ids122):
    # Module: /api/source-reports/loan-interest Jan contract from PHAUD122 manifest.
    loan_id = ids122["loan_id"]
    payload = _req(owner_xx, "GET", "/api/source-reports/loan-interest", 200, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "loan_id": loan_id,
    }).json()

    assert payload["from_date"] == "2029-01-01"
    assert payload["to_date"] == "2029-01-31"
    assert isinstance(payload.get("excluded_legacy_count"), int)
    assert payload.get("basis") and "page" in payload["basis"].lower()

    rows = payload.get("rows", [])
    assert len(rows) == 1
    row = rows[0]
    assert row["id"] == loan_id
    assert row["status"] == "active"
    assert row["current_status"] == "closed"
    assert round(float(row["period_interest_cost"]), 2) == 31.00
    assert round(float(row["period_interest_cash"]), 2) == 100.00
    assert round(float(row["closing_principal"]), 2) == 1000.00
    assert round(float(row["closing_prepaid"]), 2) == 69.00

    totals = payload.get("page_totals", {})
    assert round(float(totals.get("period_interest_cost", 0)), 2) == 31.00
    assert round(float(totals.get("period_interest_cash", 0)), 2) == 100.00
    assert round(float(totals.get("closing_principal", 0)), 2) == 1000.00


def test_02_loan_interest_full_period_through_march(owner_xx, ids122):
    # Module: /api/source-reports/loan-interest full period through Mar (post-close cost invariant).
    loan_id = ids122["loan_id"]
    payload = _req(owner_xx, "GET", "/api/source-reports/loan-interest", 200, params={
        "from_date": "2029-01-01",
        "to_date": "2029-03-31",
        "loan_id": loan_id,
    }).json()
    row = payload["rows"][0]
    assert round(float(row["period_interest_cost"]), 2) == 38.50
    assert round(float(row["closing_principal"]), 2) == 0.00
    assert round(float(payload["page_totals"]["period_interest_cost"]), 2) == 38.50


def test_03_loan_interest_pagination_and_invalid_dates(owner_xx):
    # Module: loan-interest cursor behavior + invalid date guard (from_date > to_date).
    page = _req(owner_xx, "GET", "/api/source-reports/loan-interest", 200, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "limit": 1,
    }).json()
    rows = page.get("rows", [])
    assert len(rows) <= 1
    assert "has_more" in page
    if page.get("has_more"):
        assert page.get("next_cursor")
        page2 = _req(owner_xx, "GET", "/api/source-reports/loan-interest", 200, params={
            "from_date": "2029-01-01",
            "to_date": "2029-01-31",
            "limit": 1,
            "after": page["next_cursor"],
        }).json()
        ids1 = {r["id"] for r in rows}
        ids2 = {r["id"] for r in page2.get("rows", [])}
        assert ids1.isdisjoint(ids2)
    else:
        assert page.get("next_cursor") is None

    bad = _req(owner_xx, "GET", "/api/source-reports/loan-interest", 400, params={
        "from_date": "2029-02-01",
        "to_date": "2029-01-31",
    }).json()
    assert "must not follow" in str(bad).lower()


def test_04_cross_company_guard_loan(owner_xx):
    # Module: cross-company loan id should not be readable in XX0000 source report.
    gc_owner = login_session("GC0001", "9000000001")
    loan_rows = _req(gc_owner, "GET", "/api/loans-v2", 200, params={"limit": 1}).json().get("loans", [])
    if not loan_rows:
        pytest.skip("No GC0001 loan found for cross-company guard check")
    foreign_loan_id = loan_rows[0]["id"]

    _req(owner_xx, "GET", "/api/source-reports/loan-interest", 404, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "loan_id": foreign_loan_id,
    })


def test_05_bank_book_exact_id_contract(owner_xx, ids124):
    # Module: /api/source-reports/bank-book exact bank id from manifest; 9990 closing invariant.
    bank_id = ids124["bank_id"]
    payload = _req(owner_xx, "GET", "/api/source-reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    }).json()
    assert payload["banks"]
    row = payload["banks"][0]
    assert row["bank_id"] == bank_id
    assert round(float(row["closing_balance"]), 2) == 9990.00


def test_06_site_cost_exact_id_contract(owner_xx, ids124):
    # Module: /api/source-reports/site-cost exact site id; purchase/stock/fuel invariance.
    site_id = ids124["site_id"]
    payload = _req(owner_xx, "GET", "/api/source-reports/site-cost", 200, params={
        "site_id": site_id,
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    }).json()
    assert payload["site"]["id"] == site_id
    assert round(float(payload["purchase_cost"]), 2) == 1000.00
    assert round(float(payload["closing_stock_value"]), 2) == 500.00
    assert round(float(payload["fuel_allocation"]), 2) == 500.00
    assert round(float(payload["fuel_net_litres"]), 4) == 5.0000
    assert round(float(payload["purchase_cost"] + payload["fuel_allocation"]), 2) == 1500.00
    assert "not added a second time" in payload.get("basis", "").lower()


def test_07_options_prefix_search_return_exact_manifest_ids(owner_xx, ids124):
    # Module: source report options include exact PHAUD124 ids for deterministic selection.
    bank_id = ids124["bank_id"]
    site_id = ids124["site_id"]

    banks = _req(owner_xx, "GET", "/api/source-reports/bank-book/options", 200, params={"search": "PHAUD124"}).json().get("banks", [])
    assert any(b.get("id") == bank_id for b in banks)

    sites = _req(owner_xx, "GET", "/api/source-reports/site-cost/options", 200, params={"search": "PHAUD124"}).json().get("sites", [])
    assert any(s.get("id") == site_id for s in sites)


def test_08_readonly_gets_do_not_mutate_loan_or_create_audit(owner_xx, ids122, ids124):
    # Module: GET source-report endpoints are readonly (loan row unchanged, no audit writes).
    client = pymongo.MongoClient(MONGO_URL)
    db = client[DB_NAME]
    company = db.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert company and company.get("id")
    company_id = company["id"]
    loan_id = ids122["loan_id"]

    loan_before = db.loans_v2.find_one({"company_id": company_id, "id": loan_id}, {"_id": 0, "revision": 1, "updated_at": 1})
    assert loan_before is not None
    aud_before = db.audit_logs.count_documents({"company_id": company_id})

    _req(owner_xx, "GET", "/api/source-reports/loan-interest", 200, params={"from_date": "2029-01-01", "to_date": "2029-01-31", "loan_id": loan_id})
    _req(owner_xx, "GET", "/api/source-reports/bank-book", 200, params={"bank_account_id": ids124["bank_id"], "from_date": "2029-04-01", "to_date": "2029-06-30"})
    _req(owner_xx, "GET", "/api/source-reports/site-cost", 200, params={"site_id": ids124["site_id"], "from_date": "2029-04-01", "to_date": "2029-06-30"})

    loan_after = db.loans_v2.find_one({"company_id": company_id, "id": loan_id}, {"_id": 0, "revision": 1, "updated_at": 1})
    aud_after = db.audit_logs.count_documents({"company_id": company_id})

    assert loan_after == loan_before
    assert aud_after == aud_before


def test_09_export_permission_split_and_file_contract(owner_xx, zero_employee, ids122, ids124):
    # Module: export endpoint access split + CSV payload contract (loan label current-page).
    loan_csv = _req(owner_xx, "GET", "/api/source-reports/loan-interest/export", 200, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "loan_id": ids122["loan_id"],
    })
    cd = loan_csv.headers.get("Content-Disposition", "")
    assert "loan-interest-current-page.csv" in cd
    body = loan_csv.text
    assert "period_interest_cost" in body
    assert "31.0" in body or "31" in body

    bank_csv = _req(owner_xx, "GET", "/api/source-reports/bank-book/export", 200, params={
        "bank_account_id": ids124["bank_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })
    assert "bank-book.csv" in bank_csv.headers.get("Content-Disposition", "")
    assert "closing_balance" in bank_csv.text
    assert "9990" in bank_csv.text

    site_csv = _req(owner_xx, "GET", "/api/source-reports/site-cost/export", 200, params={
        "site_id": ids124["site_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })
    assert "site-purchase-usage.csv" in site_csv.headers.get("Content-Disposition", "")
    assert "purchase_cost" in site_csv.text and "1000" in site_csv.text

    _req(zero_employee, "GET", "/api/source-reports/loan-interest", 403, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "loan_id": ids122["loan_id"],
    })
    _req(zero_employee, "GET", "/api/source-reports/loan-interest/export", 403, params={
        "from_date": "2029-01-01",
        "to_date": "2029-01-31",
        "loan_id": ids122["loan_id"],
    })
    _req(zero_employee, "GET", "/api/source-reports/bank-book", 403, params={
        "bank_account_id": ids124["bank_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })
    _req(zero_employee, "GET", "/api/source-reports/bank-book/export", 403, params={
        "bank_account_id": ids124["bank_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })
    _req(zero_employee, "GET", "/api/source-reports/site-cost", 403, params={
        "site_id": ids124["site_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })
    _req(zero_employee, "GET", "/api/source-reports/site-cost/export", 403, params={
        "site_id": ids124["site_id"],
        "from_date": "2029-04-01",
        "to_date": "2029-06-30",
    })