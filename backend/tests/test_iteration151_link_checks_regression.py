"""Iteration151: global-audit link expectations/effects regression over real Mongo + public effects API."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from global_audit.expectations import check_expected_links


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _effects(owner_session, module: str, record_id: str):
    # Module: public linked-effects GET contract verification (no internal mocks).
    res = owner_session.get(
        f"{BASE_URL}/api/global-audit/effects",
        params={"module": module, "record_id": record_id},
        timeout=120,
    )
    assert res.status_code == 200, f"effects {module}/{record_id} -> {res.status_code}: {res.text[:700]}"
    return res.json()


@pytest.fixture(scope="module")
def owner_session():
    # Module: real actor login using paced/cached helper.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def company_ids():
    # Module: tenant ids for same-tenant vs foreign-tenant mirror checks.
    mongo = _db()
    xx = mongo.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    gc = mongo.companies.find_one({"code": "GC0001"}, {"_id": 0, "id": 1})
    site = mongo.sites.find_one({"company_id": xx["id"], "status": "active"}, {"_id": 0, "id": 1})
    bank = mongo.bank_accounts.find_one({"company_id": xx["id"]}, {"_id": 0, "id": 1})
    assert xx and gc and site and bank
    return {"xx": xx["id"], "gc": gc["id"], "site_id": site["id"], "bank_id": bank["id"]}


@pytest.fixture()
def isolated_docs():
    # Module: exact-id isolated fixture writer; cleanup by exact ids only.
    mongo = _db()
    inserted: dict[str, list[str]] = {}

    def add(collection: str, doc: dict):
        inserted.setdefault(collection, []).append(doc["id"])
        mongo[collection].insert_one(doc)
        return doc

    yield add

    for collection, ids in inserted.items():
        if ids:
            mongo[collection].delete_many({"id": {"$in": ids}})


def _now():
    return datetime.now(timezone.utc).isoformat()


def _salary_slip_doc(company_id: str, site_id: str, slip_id: str, *, paid: float, recovery: float):
    return {
        "id": slip_id,
        "company_id": company_id,
        "record_type": "salary_slip",
        "financial_contract_version": 2,
        "staff_id": f"TEST151-STF-{uuid.uuid4().hex[:10]}",
        "staff_name": "TEST151 Staff",
        "month": "2028-01",
        "salary_date": "2028-01-31",
        "net_salary": float(paid),
        "salary_cost": float(paid),
        "paid_amount": float(paid),
        "advance_recovery_amount": float(recovery),
        "site_id": site_id,
        "site_costs": [{"site_id": site_id, "allocation_pct": 100, "cost": float(paid)}],
        "created_at": _now(),
        "updated_at": _now(),
    }


def test_01_known_saved_sources_match(owner_session):
    # Module: saved116/117 payroll + 122/123 loan + 124 receipt + 116 FD should reconcile cleanly.
    known = [
        ("salary_slips", "b8a0619d-3b44-4209-b621-e161c28e44f6"),
        ("salary_slips", "add58642-089d-462c-8bab-6a69c8895359"),
        ("loans_v2", "64d9bedb-c850-49b0-82eb-62e608c06a57"),
        ("loans_v2", "7432d1ac-f229-4274-9cb4-73e26df437a4"),
        ("govt_receipts", "9600627c-57e8-4f7f-b300-6b82422f3e39"),
        ("fd_master", "69f97ec8-6252-4e4e-84a9-da585e8e1398"),
    ]
    for module, record_id in known:
        payload = _effects(owner_session, module, record_id)
        warnings = [c for c in payload.get("reconciliation", {}).get("checks", []) if c.get("status") == "warning"]
        assert not warnings, f"Unexpected warning for {module}/{record_id}: {warnings}"


def test_02_unpaid_payroll_has_no_missing_payment_warning(owner_session, company_ids, isolated_docs):
    # Module: unpaid payroll must not warn for absent payout/settlement links.
    slip_id = f"TEST151-SLIP-UNPAID-{uuid.uuid4().hex[:8]}"
    isolated_docs("salary_slips", _salary_slip_doc(company_ids["xx"], company_ids["site_id"], slip_id, paid=0, recovery=0))

    payload = _effects(owner_session, "salary_slips", slip_id)
    checks = payload["reconciliation"]["checks"]
    salary_paid = next(c for c in checks if c["key"] == "salary-paid")
    salary_recovery = next(c for c in checks if c["key"] == "salary-recovery")
    assert salary_paid["status"] == "matched"
    assert salary_recovery["status"] == "matched"


@pytest.mark.asyncio(loop_scope="session")
async def test_03_service_only_bill_no_material_receipt_warning(company_ids):
    # Module: service-only bill should not require stock receipt posting.
    user = {"company_id": company_ids["xx"], "is_owner": True, "permission_keys": []}
    source = {
        "id": f"TEST151-BILL-SERVICE-{uuid.uuid4().hex[:8]}",
        "bill_type": "service_bill",
        "line_items": [{"item_name": "Service only", "track_inventory": False, "quantity": 1, "amount": 100}],
    }
    reconciliation = await check_expected_links(user, "bills", source)
    warnings = [c for c in reconciliation.get("checks", []) if c.get("status") == "warning"]
    assert not warnings


def test_04_salary_recovery_must_use_settlement_type_salary_recovery(owner_session, company_ids, isolated_docs):
    # Module: advance recovery links must be filtered by settlement_type=salary_recovery.
    slip_id = f"TEST151-SLIP-REC-{uuid.uuid4().hex[:8]}"
    isolated_docs("salary_slips", _salary_slip_doc(company_ids["xx"], company_ids["site_id"], slip_id, paid=0, recovery=15.0))

    isolated_docs(
        "staff_advance_settlements",
        {
            "id": f"TEST151-SET-WRONG-{uuid.uuid4().hex[:8]}",
            "company_id": company_ids["xx"],
            "advance_id": f"TEST151-ADV-{uuid.uuid4().hex[:8]}",
            "salary_slip_id": slip_id,
            "settlement_type": "cash_refund",
            "amount": 15.0,
            "settlement_date": "2028-01-31",
        },
    )
    first = _effects(owner_session, "salary_slips", slip_id)
    recovery_check = next(c for c in first["reconciliation"]["checks"] if c["key"] == "salary-recovery")
    assert recovery_check["status"] == "warning"

    isolated_docs(
        "staff_advance_settlements",
        {
            "id": f"TEST151-SET-RIGHT-{uuid.uuid4().hex[:8]}",
            "company_id": company_ids["xx"],
            "advance_id": f"TEST151-ADV-{uuid.uuid4().hex[:8]}",
            "salary_slip_id": slip_id,
            "settlement_type": "salary_recovery",
            "amount": 15.0,
            "settlement_date": "2028-01-31",
        },
    )
    second = _effects(owner_session, "salary_slips", slip_id)
    recovery_check2 = next(c for c in second["reconciliation"]["checks"] if c["key"] == "salary-recovery")
    assert recovery_check2["status"] == "matched"


def test_05_missing_link_after_first50_detected_and_get_is_readonly(owner_session, company_ids, isolated_docs):
    # Module: mirrors must evaluate all children (51+) and repeated effects GET must not mutate docs.
    slip_id = f"TEST151-SLIP-51-{uuid.uuid4().hex[:8]}"
    isolated_docs("salary_slips", _salary_slip_doc(company_ids["xx"], company_ids["site_id"], slip_id, paid=51.0, recovery=0.0))

    mongo = _db()
    for idx in range(1, 52):
        pay_id = f"TEST151-SP-{idx:02d}-{uuid.uuid4().hex[:4]}"
        mirror_id = f"TEST151-PM-{idx:02d}-{uuid.uuid4().hex[:4]}"
        isolated_docs(
            "salary_payments",
            {
                "id": pay_id,
                "company_id": company_ids["xx"],
                "slip_id": slip_id,
                "staff_id": f"TEST151-STF-{idx:02d}",
                "amount": 1.0,
                "payment_date": "2028-01-31",
                "bank_account_id": company_ids["bank_id"],
                "source_payment_id": mirror_id,
            },
        )
        if idx <= 50:
            isolated_docs(
                "payments",
                {
                    "id": mirror_id,
                    "company_id": company_ids["xx"],
                    "source_salary_payment_id": pay_id,
                    "source_payment_id": mirror_id,
                    "source_salary_slip_id": slip_id,
                    "amount": 1.0,
                    "payment_date": "2028-01-31",
                    "bank_account_id": company_ids["bank_id"],
                    "site_id": company_ids["site_id"],
                },
            )

    before = {
        "slip": mongo.salary_slips.find_one({"id": slip_id}, {"_id": 0}),
        "salary_payments": mongo.salary_payments.count_documents({"company_id": company_ids["xx"], "slip_id": slip_id}),
        "payments": mongo.payments.count_documents({"company_id": company_ids["xx"], "source_salary_slip_id": slip_id}),
        "audit": mongo.audit_logs.count_documents({"company_id": company_ids["xx"], "record_id": slip_id}),
    }

    first = _effects(owner_session, "salary_slips", slip_id)
    second = _effects(owner_session, "salary_slips", slip_id)
    group = next(g for g in first["groups"] if g["key"] == "salary_payments")
    assert group["has_more"] is True and len(group["rows"]) == 50
    cash_check = next(c for c in first["reconciliation"]["checks"] if c["key"] == "salary-cash")
    assert cash_check["status"] == "warning"
    assert int(cash_check.get("unmatched_records", 0)) >= 1

    after = {
        "slip": mongo.salary_slips.find_one({"id": slip_id}, {"_id": 0}),
        "salary_payments": mongo.salary_payments.count_documents({"company_id": company_ids["xx"], "slip_id": slip_id}),
        "payments": mongo.payments.count_documents({"company_id": company_ids["xx"], "source_salary_slip_id": slip_id}),
        "audit": mongo.audit_logs.count_documents({"company_id": company_ids["xx"], "record_id": slip_id}),
    }
    assert second["source"]["id"] == slip_id
    assert after == before


def test_06_wrong_tenant_mirror_cannot_satisfy_link(owner_session, company_ids, isolated_docs):
    # Module: cross-tenant mirror rows must never satisfy required links.
    slip_id = f"TEST151-SLIP-TENANT-{uuid.uuid4().hex[:8]}"
    pay_id = f"TEST151-SP-TENANT-{uuid.uuid4().hex[:6]}"
    mirror_id = f"TEST151-PM-TENANT-{uuid.uuid4().hex[:6]}"

    isolated_docs("salary_slips", _salary_slip_doc(company_ids["xx"], company_ids["site_id"], slip_id, paid=10, recovery=0))
    isolated_docs(
        "salary_payments",
        {
            "id": pay_id,
            "company_id": company_ids["xx"],
            "slip_id": slip_id,
            "amount": 10.0,
            "payment_date": "2028-01-31",
            "bank_account_id": company_ids["bank_id"],
            "source_payment_id": mirror_id,
        },
    )
    isolated_docs(
        "payments",
        {
            "id": mirror_id,
            "company_id": company_ids["gc"],  # wrong tenant on purpose
            "source_salary_payment_id": pay_id,
            "source_payment_id": mirror_id,
            "source_salary_slip_id": slip_id,
            "amount": 10.0,
            "payment_date": "2028-01-31",
            "bank_account_id": company_ids["bank_id"],
            "site_id": company_ids["site_id"],
        },
    )
    payload = _effects(owner_session, "salary_slips", slip_id)
    cash_check = next(c for c in payload["reconciliation"]["checks"] if c["key"] == "salary-cash")
    assert cash_check["status"] == "warning"


@pytest.mark.asyncio(loop_scope="session")
async def test_07_deleted_or_unsupported_module_not_evaluated(company_ids):
    # Module: deleted/unsupported paths should return not_evaluated (no fabricated checks).
    user = {"company_id": company_ids["xx"], "is_owner": True, "permission_keys": []}
    deleted = await check_expected_links(user, "salary_slips", {"id": "TEST151-DEL"}, deleted=True)
    unsupported = await check_expected_links(user, "unknown_module", {"id": "TEST151-UNK"}, deleted=False)
    assert deleted["status"] == "not_evaluated"
    assert unsupported["status"] == "not_evaluated"


@pytest.mark.asyncio(loop_scope="session")
async def test_08_restricted_checks_do_not_expose_amounts_or_ids(company_ids):
    # Module: restricted reconciliation must hide detailed amounts/counts/identifiers.
    user = {"company_id": company_ids["xx"], "permission_keys": [], "is_owner": False, "is_admin": False}
    source = {
        "id": f"TEST151-REST-{uuid.uuid4().hex[:8]}",
        "financial_contract_version": 2,
        "paid_amount": 123.45,
        "advance_recovery_amount": 6.0,
    }
    payload = await check_expected_links(user, "salary_slips", source)
    assert payload["status"] == "partial"
    for check in payload.get("checks", []):
        assert check.get("status") == "restricted"
        assert "expected_amount" not in check
        assert "linked_amount" not in check
        assert "unmatched_records" not in check


def test_09_duplicate_and_wrong_mirror_details_warn(owner_session, company_ids, isolated_docs):
    # Module: duplicate/wrong-amount/date/identity mirrors must trigger warning.
    slip_id = f"TEST151-SLIP-MIR-{uuid.uuid4().hex[:8]}"
    isolated_docs("salary_slips", _salary_slip_doc(company_ids["xx"], company_ids["site_id"], slip_id, paid=2.0, recovery=0.0))

    pay1 = f"TEST151-SPA-{uuid.uuid4().hex[:5]}"
    pay2 = f"TEST151-SPB-{uuid.uuid4().hex[:5]}"
    mirror1 = f"TEST151-PMA-{uuid.uuid4().hex[:5]}"
    mirror2 = f"TEST151-PMB-{uuid.uuid4().hex[:5]}"

    isolated_docs("salary_payments", {
        "id": pay1,
        "company_id": company_ids["xx"],
        "slip_id": slip_id,
        "amount": 1.0,
        "payment_date": "2028-01-31",
        "bank_account_id": company_ids["bank_id"],
        "source_payment_id": mirror1,
    })
    isolated_docs("salary_payments", {
        "id": pay2,
        "company_id": company_ids["xx"],
        "slip_id": slip_id,
        "amount": 1.0,
        "payment_date": "2028-01-31",
        "bank_account_id": company_ids["bank_id"],
        "source_payment_id": mirror2,
    })

    # Duplicate mirrors for pay1
    isolated_docs("payments", {
        "id": mirror1,
        "company_id": company_ids["xx"],
        "source_salary_payment_id": pay1,
        "source_payment_id": mirror1,
        "source_salary_slip_id": slip_id,
        "amount": 1.0,
        "payment_date": "2028-01-31",
        "bank_account_id": company_ids["bank_id"],
        "site_id": company_ids["site_id"],
    })
    isolated_docs("payments", {
        "id": f"TEST151-DUP-{uuid.uuid4().hex[:5]}",
        "company_id": company_ids["xx"],
        "source_salary_payment_id": pay1,
        "source_payment_id": mirror1,
        "source_salary_slip_id": slip_id,
        "amount": 1.0,
        "payment_date": "2028-01-31",
        "bank_account_id": company_ids["bank_id"],
        "site_id": company_ids["site_id"],
    })

    # Wrong amount/date for pay2
    isolated_docs("payments", {
        "id": mirror2,
        "company_id": company_ids["xx"],
        "source_salary_payment_id": pay2,
        "source_payment_id": mirror2,
        "source_salary_slip_id": slip_id,
        "amount": 2.0,
        "payment_date": "2028-02-01",
        "bank_account_id": company_ids["bank_id"],
        "site_id": company_ids["site_id"],
    })

    payload = _effects(owner_session, "salary_slips", slip_id)
    cash_check = next(c for c in payload["reconciliation"]["checks"] if c["key"] == "salary-cash")
    assert cash_check["status"] == "warning"
    assert int(cash_check.get("unmatched_records", 0)) >= 2
