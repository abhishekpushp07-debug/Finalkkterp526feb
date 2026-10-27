"""Iteration142 acceptance: read-only source effects + scoped report/site/cache isolation."""

from __future__ import annotations

import json
from typing import Any

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]

OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"

SITE_A = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
SITE_B = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"

BILL120_ID = "e47b46be-ebb8-4d10-9e3e-4723b0473d76"
RECEIPT124_ID = "9600627c-57e8-4f7f-b300-6b82422f3e39"
FUEL_BILL_ID = "c1ab314f-e635-460c-a239-0fd1dfb8b62d"
FUEL_PAYMENT_ID = "5bb936b8-0977-4ffc-9c9e-933d654dac12"
FUEL_ISSUE_ID = "c7a8c77b-fc05-4998-96ed-1de1c22e4d5e"
SALARY_SLIP_ID = "b8a0619d-3b44-4209-b621-e161c28e44f6"
FOREIGN_SLIP_ID = "d5a6b193-a641-4459-a5bb-75b6f5c82f56"
CLOSED_LOAN_ID = "64d9bedb-c850-49b0-82eb-62e608c06a57"


def _json(resp):
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:800]}


def _request(session, method: str, path: str, expected=None, **kwargs):
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    if expected is not None:
        allowed = expected if isinstance(expected, tuple) else (expected,)
        assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:1000]}"
    return resp


def _find_group(payload: dict[str, Any], key: str) -> dict[str, Any]:
    row = next((g for g in payload.get("groups", []) if g.get("key") == key), None)
    assert row is not None, f"Missing effects group {key}; got={payload.get('groups', [])}"
    return row


def _save_access(owner_session, emp_id: str, expected_revision: int, role_ids: list[str], direct_keys: list[str]):
    for _ in range(2):
        resp = _request(
            owner_session,
            "PUT",
            f"/api/access-control/users/{emp_id}",
            json={
                "role_ids": role_ids,
                "direct_permission_keys": sorted(set(direct_keys)),
                "expected_revision": expected_revision,
                "confirm_super_admin": False,
            },
            expected=(200, 409),
        )
        if resp.status_code == 200:
            return resp
        latest = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}", expected=200)
        expected_revision = latest.json()["access_revision"]
    return resp


def _set_sites(owner_session, employee_row: dict, site_ids: list[str]):
    _request(
        owner_session,
        "POST",
        "/api/users/approve",
        json={
            "user_id": employee_row["id"],
            "designation_id": employee_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        },
        expected=200,
    )


def _grant(owner_session, emp_id: str, keys: list[str]):
    current = _request(owner_session, "GET", f"/api/access-control/users/{emp_id}", expected=200).json()
    saved = _save_access(owner_session, emp_id, current["access_revision"], current.get("role_ids", []), keys)
    assert saved.status_code == 200, _json(saved)


def _report_view_and_export_keys(owner_session) -> list[str]:
    catalog = _request(owner_session, "GET", "/api/access-control/catalog", expected=200).json()
    keys = []
    for row in catalog.get("permissions", []):
        key = row.get("key")
        if not key:
            continue
        if key.startswith("reports.") and key.endswith(".view"):
            keys.append(key)
        if key in {"reports.export.export", "audit.history.view", "finance.bill.view"}:
            keys.append(key)
    return sorted(set(keys))


def _effects_read_keys() -> list[str]:
    # Module: audit + source/effect read keys required for iteration142 linked-effects checks.
    return [
        "audit.history.view",
        "finance.bill.view",
        "finance.payment.view",
        "operations.supplier_settlements.view",
        "finance.receipt.view",
        "operations.inventory.view",
        "finance.salary.view",
        "finance.loan.view",
        "finance.fd_bg.view",
        "finance.p2.view",
        "finance.advance.view",
    ]


def _mongo_company_fixture() -> dict[str, Any]:
    # Module: readonly fixture lookup for company-scoped ids and cross-tenant probes.
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    company = mongo.companies.find_one({"code": OWNER_CODE}, {"_id": 0, "id": 1})
    assert company and company.get("id")
    foreign_bill = mongo.bills.find_one({"company_id": {"$ne": company["id"]}}, {"_id": 0, "id": 1})
    assert foreign_bill and foreign_bill.get("id")
    return {"company_id": company["id"], "foreign_bill_id": foreign_bill["id"]}


@pytest.fixture(scope="module")
def owner_session():
    # Module: owner auth session for grant/site scope setup and restoration.
    return login_session(OWNER_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def employee_session():
    # Module: limited actor auth session for runtime 403/404/200 verification.
    return login_session(OWNER_CODE, EMP_PHONE)


@pytest.fixture(scope="module")
def employee_state(owner_session):
    # Module: snapshot + restore grants/sites for RBAC126 employee.
    users = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee = next((u for u in users if u.get("phone") == EMP_PHONE), None)
    assert employee, "RBAC126 employee missing"
    assert employee.get("designation_id"), "designation required for site restore"

    access = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()
    snapshot = {
        "emp_id": employee["id"],
        "role_ids": access.get("role_ids", []),
        "direct_permission_keys": access.get("direct_permission_keys", []),
        "access_revision": access["access_revision"],
        "assigned_site_ids": list(employee.get("assigned_site_ids", [])),
        "designation_id": employee.get("designation_id"),
    }

    reset = _save_access(owner_session, employee["id"], access["access_revision"], [], [])
    assert reset.status_code == 200, _json(reset)

    yield {"emp_id": employee["id"], "user_row": employee, "snapshot": snapshot}

    latest = _request(owner_session, "GET", f"/api/access-control/users/{employee['id']}", expected=200).json()
    restored = _save_access(
        owner_session,
        employee["id"],
        latest["access_revision"],
        snapshot["role_ids"],
        snapshot["direct_permission_keys"],
    )
    assert restored.status_code == 200, _json(restored)

    users2 = _request(owner_session, "GET", "/api/users", expected=200).json().get("users", [])
    employee_now = next((u for u in users2 if u.get("phone") == EMP_PHONE), None)
    assert employee_now
    _set_sites(owner_session, employee_now, snapshot["assigned_site_ids"])


def _capture_readonly_snapshot(company_id: str) -> dict[str, Any]:
    # Module: immutable-state probe for repeated read-only GET requests.
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]

    counters = list(mongo.counters.find({}, {"_id": 1, "key": 1, "seq": 1, "value": 1}))
    counters_keys = sorted((str(row.get("_id")) or row.get("key") or "") for row in counters)
    counters_seq = sorted((row.get("seq", 0), row.get("value", 0)) for row in counters)

    def _doc(col: str, record_id: str):
        return mongo[col].find_one({"company_id": company_id, "id": record_id}, {"_id": 0})

    return {
        "bank_accounts_count": mongo.bank_accounts.count_documents({"company_id": company_id}),
        "stock_transactions_count": mongo.stock_transactions.count_documents({"company_id": company_id}),
        "bills_count": mongo.bills.count_documents({"company_id": company_id}),
        "govt_receipts_count": mongo.govt_receipts.count_documents({"company_id": company_id}),
        "salary_slips_count": mongo.salary_slips.count_documents({"company_id": company_id}),
        "payments_count": mongo.payments.count_documents({"company_id": company_id}),
        "loan_payments_count": mongo.loan_payments_v2.count_documents({"company_id": company_id}),
        "counters_count": len(counters),
        "counters_keys": counters_keys,
        "counters_seq": counters_seq,
        "bill120": _doc("bills", BILL120_ID),
        "receipt124": _doc("govt_receipts", RECEIPT124_ID),
        "salary": _doc("salary_slips", SALARY_SLIP_ID),
        "loan": _doc("loans_v2", CLOSED_LOAN_ID),
    }


def _clean_meta(value: Any):
    # Module: deterministic owner-vs-employee payload comparison without timestamp noise.
    volatile = {"generated_at", "timestamp", "request_id"}
    if isinstance(value, dict):
        return {k: _clean_meta(v) for k, v in value.items() if k not in volatile}
    if isinstance(value, list):
        return [_clean_meta(v) for v in value]
    return value


def test_01_bill120_effect_permissions_and_restricted_groups(owner_session, employee_session, employee_state):
    # Module: /api/global-audit/effects guard matrix (missing audit, missing source, restricted child, reveal after grant).
    _set_sites(owner_session, employee_state["user_row"], [SITE_A])
    _grant(owner_session, employee_state["emp_id"], [])

    denied_no_audit = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": BILL120_ID},
        expected=403,
    )
    assert "permission" in json.dumps(_json(denied_no_audit)).lower()

    _grant(owner_session, employee_state["emp_id"], ["audit.history.view"])
    denied_no_source = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": BILL120_ID},
        expected=403,
    )
    assert "source" in json.dumps(_json(denied_no_source)).lower()

    _grant(owner_session, employee_state["emp_id"], ["audit.history.view", "finance.bill.view"])
    partial = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": BILL120_ID},
        expected=200,
    ).json()
    assert partial["source"]["id"] == BILL120_ID
    assert partial.get("coverage") == "registered_links"
    assert float(partial["source"].get("recorded_values", {}).get("total_amount", 0)) == 1000.0

    payments_group = _find_group(partial, "payments")
    assert payments_group.get("restricted") is True
    assert "rows" not in payments_group or payments_group.get("rows") == []

    _grant(owner_session, employee_state["emp_id"], ["audit.history.view", "finance.bill.view", "finance.payment.view", "operations.supplier_settlements.view"])
    full = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": BILL120_ID},
        expected=200,
    ).json()

    payment_rows = _find_group(full, "payments").get("rows", [])
    assert payment_rows, "Expected linked payment rows for BILL120"
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    company_id = _mongo_company_fixture()["company_id"]
    linked_payment_ids = set()
    for pay in mongo.payments.find({"company_id": company_id, "bill_references": {"$exists": True}}, {"_id": 0, "id": 1, "bill_references": 1}):
        refs = pay.get("bill_references") or []
        if BILL120_ID in json.dumps(refs):
            linked_payment_ids.add(pay["id"])
    assert linked_payment_ids, "Expected DB-linked bill payment ids for BILL120"
    assert {r["id"] for r in payment_rows}.issubset(linked_payment_ids)

    rem_group = _find_group(full, "bill_withholding_remittances")
    assert rem_group.get("restricted") is False
    assert rem_group.get("rows", []), "Expected withholding remittance row(s) for BILL120"


def test_02_wrong_site_foreign_not_found_unknown_module(owner_session, employee_session, employee_state):
    # Module: wrong-site 403 + foreign record 404 + unknown module 400 contracts.
    fx = _mongo_company_fixture()
    _set_sites(owner_session, employee_state["user_row"], [SITE_B])
    _grant(owner_session, employee_state["emp_id"], ["audit.history.view", "finance.bill.view", "finance.salary.view"])

    wrong_site = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": BILL120_ID},
        expected=403,
    )
    assert "site" in json.dumps(_json(wrong_site)).lower()

    _set_sites(owner_session, employee_state["user_row"], [SITE_A])
    foreign_bill = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": fx["foreign_bill_id"]},
        expected=404,
    )
    assert "not found" in json.dumps(_json(foreign_bill)).lower()

    foreign_slip = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "salary_slips", "record_id": FOREIGN_SLIP_ID},
        expected=404,
    )
    assert "not found" in json.dumps(_json(foreign_slip)).lower()

    unknown_module = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "users", "record_id": "abc"},
        expected=400,
    )
    assert "not registered" in json.dumps(_json(unknown_module)).lower()


def test_03_known_source_links_receipt_fuel_salary_loan_fd_bg_p2(owner_session, employee_session, employee_state):
    # Module: verify real source link mappings return actual linked rows for required fixtures.
    _set_sites(owner_session, employee_state["user_row"], [SITE_A, SITE_B])
    _grant(owner_session, employee_state["emp_id"], _effects_read_keys())

    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    fx = _mongo_company_fixture()

    receipt = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "govt_receipts", "record_id": RECEIPT124_ID},
        expected=200,
    ).json()
    rec_events = _find_group(receipt, "govt_receipt_events").get("rows", [])
    rec_mirror = _find_group(receipt, "govt_receipts").get("rows", [])
    assert rec_events and rec_mirror
    expected_event_ids = {r["id"] for r in mongo.govt_receipt_events.find({"company_id": fx["company_id"], "receipt_id": RECEIPT124_ID}, {"_id": 0, "id": 1})}
    expected_mirror_ids = {r["id"] for r in mongo.govt_receipts.find({"company_id": fx["company_id"], "source_receipt_id": RECEIPT124_ID}, {"_id": 0, "id": 1})}
    assert {r["id"] for r in rec_events}.issubset(expected_event_ids)
    assert {r["id"] for r in rec_mirror}.issubset(expected_mirror_ids)

    fuel_bill = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "bills", "record_id": FUEL_BILL_ID},
        expected=200,
    ).json()
    stock_rows = _find_group(fuel_bill, "stock_transactions").get("rows", [])
    pay_rows = _find_group(fuel_bill, "payments").get("rows", [])
    assert stock_rows, "Expected stock receipt rows linked to fuel bill"
    expected_stock_ids = {r["id"] for r in mongo.stock_transactions.find({"company_id": fx["company_id"], "source_bill_id": FUEL_BILL_ID}, {"_id": 0, "id": 1})}
    assert {r["id"] for r in stock_rows}.issubset(expected_stock_ids)
    assert any(str(FUEL_PAYMENT_ID) in json.dumps(row) for row in pay_rows), "Expected known fuel payment in bill-linked payments"

    issue = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "stock_transactions", "record_id": FUEL_ISSUE_ID},
        expected=200,
    ).json()
    returns_rows = _find_group(issue, "stock_transactions").get("rows", [])
    assert returns_rows, "Expected stock return linked by source_consumption_id"
    expected_return_ids = {r["id"] for r in mongo.stock_transactions.find({"company_id": fx["company_id"], "source_consumption_id": FUEL_ISSUE_ID}, {"_id": 0, "id": 1})}
    assert {r["id"] for r in returns_rows}.issubset(expected_return_ids)

    salary = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "salary_slips", "record_id": SALARY_SLIP_ID},
        expected=200,
    ).json()
    salary_payments = _find_group(salary, "salary_payments").get("rows", [])
    cash_posts = _find_group(salary, "payments").get("rows", [])
    assert salary_payments and cash_posts
    expected_salary_payment_ids = {r["id"] for r in mongo.salary_payments.find({"company_id": fx["company_id"], "slip_id": SALARY_SLIP_ID}, {"_id": 0, "id": 1})}
    expected_salary_cash_ids = {r["id"] for r in mongo.payments.find({"company_id": fx["company_id"], "source_salary_slip_id": SALARY_SLIP_ID}, {"_id": 0, "id": 1})}
    assert {r["id"] for r in salary_payments}.issubset(expected_salary_payment_ids)
    assert {r["id"] for r in cash_posts}.issubset(expected_salary_cash_ids)

    loan = _request(
        employee_session,
        "GET",
        "/api/global-audit/effects",
        params={"module": "loans_v2", "record_id": CLOSED_LOAN_ID},
        expected=200,
    ).json()
    draw_rows = _find_group(loan, "loan_disbursements_v2").get("rows", [])
    pay_rows_loan = _find_group(loan, "loan_payments_v2").get("rows", [])
    assert draw_rows and pay_rows_loan
    expected_draw_ids = {r["id"] for r in mongo.loan_disbursements_v2.find({"company_id": fx["company_id"], "loan_id": CLOSED_LOAN_ID}, {"_id": 0, "id": 1})}
    expected_loan_pay_ids = {r["id"] for r in mongo.loan_payments_v2.find({"company_id": fx["company_id"], "loan_id": CLOSED_LOAN_ID}, {"_id": 0, "id": 1})}
    assert {r["id"] for r in draw_rows}.issubset(expected_draw_ids)
    assert {r["id"] for r in pay_rows_loan}.issubset(expected_loan_pay_ids)

    # Select an authorized saved source, never whichever new tenant row an index
    # happens to return first. This test must not broaden the employee's sites.
    fd_child = mongo.fd_cash_movements.find_one({"company_id": fx["company_id"], "site_id": {"$in": [SITE_A, SITE_B]}}, {"_id": 0, "id": 1, "fd_id": 1})
    bg_child = mongo.bg_charges.find_one({"company_id": fx["company_id"], "site_id": {"$in": [SITE_A, SITE_B]}}, {"_id": 0, "id": 1, "bg_id": 1})
    p2_child = mongo.p2_receipts.find_one(
        {
            "company_id": fx["company_id"],
            "site_id": {"$in": [SITE_A, SITE_B]},
        },
        {"_id": 0, "id": 1, "p2_deal_id": 1},
    )
    assert fd_child and bg_child
    fd_row = mongo.fd_master.find_one({"company_id": fx["company_id"], "id": fd_child["fd_id"]}, {"_id": 0, "id": 1})
    bg_row = mongo.bg_master.find_one({"company_id": fx["company_id"], "id": bg_child["bg_id"]}, {"_id": 0, "id": 1})
    p2_row = None
    if p2_child:
        p2_row = mongo.p2_deals.find_one({"company_id": fx["company_id"], "id": p2_child["p2_deal_id"]}, {"_id": 0, "id": 1})
    if not p2_row:
        p2_row = mongo.p2_deals.find_one(
            {"company_id": fx["company_id"], "office_site_id": {"$in": [SITE_A, SITE_B]}},
            {"_id": 0, "id": 1},
        )
    assert fd_row and bg_row

    fd = _request(employee_session, "GET", "/api/global-audit/effects", params={"module": "fd_master", "record_id": fd_row["id"]}, expected=200).json()
    bg = _request(employee_session, "GET", "/api/global-audit/effects", params={"module": "bg_master", "record_id": bg_row["id"]}, expected=200).json()
    p2 = None
    if p2_row:
        p2_resp = _request(
            employee_session,
            "GET",
            "/api/global-audit/effects",
            params={"module": "p2_deals", "record_id": p2_row["id"]},
            expected=200,
        )
        p2 = p2_resp.json()
    else:
        # The retained159 deal belongs to Office, not these assigned sites.
        # Prove denial explicitly rather than accepting either200or403.
        excluded = mongo.p2_deals.find_one({'company_id': fx['company_id']}, {'_id': 0, 'id': 1})
        if excluded:
            _request(employee_session, 'GET', '/api/global-audit/effects',
                     params={'module': 'p2_deals', 'record_id': excluded['id']}, expected=403)

    assert any(r.get("id") == fd_child["id"] for r in _find_group(fd, "fd_cash_movements").get("rows", []))
    assert any(r.get("id") == bg_child["id"] for r in _find_group(bg, "bg_charges").get("rows", []))
    if p2 is not None:
        p2_rows = _find_group(p2, "p2_receipts").get("rows", [])
        if p2_child:
            assert any(r.get("id") == p2_child["id"] for r in p2_rows)


def test_04_readonly_gets_do_not_mutate_banks_stock_docs_counters(owner_session, employee_session, employee_state):
    # Module: repeated read-only effects/report GETs keep bank/stock/document/counter snapshots identical.
    fx = _mongo_company_fixture()
    _set_sites(owner_session, employee_state["user_row"], [SITE_A, SITE_B])
    _grant(owner_session, employee_state["emp_id"], sorted(set(_effects_read_keys() + _report_view_and_export_keys(owner_session))))

    before = _capture_readonly_snapshot(fx["company_id"])

    for _ in range(2):
        _request(employee_session, "GET", "/api/global-audit/effects", params={"module": "bills", "record_id": BILL120_ID}, expected=200)
        _request(employee_session, "GET", "/api/global-audit/effects", params={"module": "govt_receipts", "record_id": RECEIPT124_ID}, expected=200)
        _request(employee_session, "GET", "/api/global-audit/effects", params={"module": "salary_slips", "record_id": SALARY_SLIP_ID}, expected=200)
        _request(employee_session, "GET", "/api/reports/bill-register", params={"from_date": "2027-01-01", "to_date": "2029-12-31"}, expected=200)
        _request(employee_session, "GET", "/api/reports/financial/bills-analysis", params={"from_date": "2027-01-01", "to_date": "2029-12-31"}, expected=200)

    after = _capture_readonly_snapshot(fx["company_id"])
    assert after == before


def test_05_site_scoped_reports_and_exports_isolated(owner_session, employee_session, employee_state):
    # Module: nonempty siteA/siteB and export isolation for bill-register + bills-analysis + xlsx/pdf.
    keys = _report_view_and_export_keys(owner_session)
    _grant(owner_session, employee_state["emp_id"], keys)

    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    company_id = _mongo_company_fixture()["company_id"]
    bill_a = mongo.bills.find_one({"company_id": company_id, "id": BILL120_ID}, {"_id": 0, "id": 1, "bill_no": 1, "party_name": 1, "total_amount": 1})
    bill_b = mongo.bills.find_one({"company_id": company_id, "id": FUEL_BILL_ID}, {"_id": 0, "id": 1, "bill_no": 1, "party_name": 1, "total_amount": 1})
    assert bill_a and bill_b

    _set_sites(owner_session, employee_state["user_row"], [SITE_A])
    a_bill = _request(
        employee_session,
        "GET",
        "/api/reports/bill-register",
        params={"site_id": SITE_A, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=200,
    )
    a_text = a_bill.text
    assert BILL120_ID in a_text
    assert FUEL_BILL_ID not in a_text

    a_analysis = _request(
        employee_session,
        "GET",
        "/api/reports/financial/bills-analysis",
        params={"site_id": SITE_A, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=200,
    )
    assert "1000" in a_analysis.text

    _set_sites(owner_session, employee_state["user_row"], [SITE_B])
    b_bill = _request(
        employee_session,
        "GET",
        "/api/reports/bill-register",
        params={"site_id": SITE_B, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=200,
    )
    b_text = b_bill.text
    assert FUEL_BILL_ID in b_text
    assert BILL120_ID not in b_text

    b_analysis = _request(
        employee_session,
        "GET",
        "/api/reports/financial/bills-analysis",
        params={"site_id": SITE_B, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=200,
    )
    assert "1000" in b_analysis.text
    assert _clean_meta(_json(a_analysis)) != _clean_meta(_json(b_analysis))

    denied_wrong_site = _request(
        employee_session,
        "GET",
        "/api/reports/bill-register",
        params={"site_id": SITE_A, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=403,
    )
    assert denied_wrong_site.status_code == 403

    excel = _request(employee_session, "GET", "/api/reports/export/excel", params={"report_type": "bill-register", "site_id": SITE_B}, expected=200)
    pdf = _request(employee_session, "GET", "/api/reports/export/pdf", params={"report_type": "bill-register", "site_id": SITE_B}, expected=200)
    assert len(excel.content) > 200
    assert len(pdf.content) > 200

    owner_b = _request(
        owner_session,
        "GET",
        "/api/reports/bill-register",
        params={"site_id": SITE_B, "from_date": "2027-01-01", "to_date": "2029-12-31"},
        expected=200,
    )
    assert bill_b.get("bill_no", "") in owner_b.text
    assert bill_a.get("bill_no", "") not in owner_b.text
    assert _clean_meta(_json(owner_b)) == _clean_meta(_json(b_bill))
