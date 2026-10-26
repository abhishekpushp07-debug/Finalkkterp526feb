"""Iteration111 targeted Phase1 API contracts: transfers, allocation guards, service-line stock effects."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pymongo
import pytest
import requests
from dotenv import dotenv_values
from auth_session_helper import login_session


FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BACKEND_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = BACKEND_ENV["MONGO_URL"]
DB_NAME = BACKEND_ENV["DB_NAME"]
MANIFEST_PATH = Path("/app/test_reports/clean_story/manifest.json")


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _login(company_code: str, phone: str) -> requests.Session:
    return login_session(company_code, phone)


def _req(s: requests.Session, method: str, path: str, expected, **kwargs):
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected={exp}, body={r.text[:700]}"
    return r


@lru_cache(maxsize=1)
def _jo_context():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    jo_code = manifest["company"]["identity"]["actual_code"]
    sess = _login(jo_code, "9000000201")
    me = _req(sess, "GET", "/api/auth/me", 200).json().get("user", {})
    manifest["runtime_company_id"] = me.get("company_id")
    if not manifest["runtime_company_id"]:
        company = _db().companies.find_one({"code": jo_code}, {"_id": 0, "id": 1})
        manifest["runtime_company_id"] = (company or {}).get("id")
    return sess, manifest


def test_transfer_alias_list_and_detail_consistency_contract():
    owner, _ = _jo_context()
    canonical = _req(owner, "GET", "/api/site-transfers?limit=100", 200).json().get("transfers", [])
    legacy_alias = _req(owner, "GET", "/api/inventory/transfers", 200).json().get("transfers", [])

    canonical_ids = {row.get("id") for row in canonical if row.get("id")}
    alias_ids = {row.get("id") for row in legacy_alias if row.get("id")}

    # P0 contract: inventory alias must reflect canonical transfer lifecycle list/details.
    assert canonical_ids == alias_ids, (
        f"Mismatch between /api/site-transfers ({len(canonical_ids)}) and "
        f"/api/inventory/transfers ({len(alias_ids)}). "
        f"Missing in alias={sorted(canonical_ids - alias_ids)[:5]}"
    )

    if canonical:
        transfer_id = canonical[0]["id"]
        detail = _req(owner, "GET", f"/api/site-transfers/{transfer_id}", 200).json().get("transfer", {})
        assert detail.get("id") == transfer_id


def test_transfer_tenant_isolation_denies_cross_company_read():
    owner, _ = _jo_context()
    canonical = _req(owner, "GET", "/api/site-transfers?limit=50", 200).json().get("transfers", [])
    assert canonical, "Expected at least one JO transfer for isolation probe"
    transfer_id = canonical[0]["id"]

    xx_owner = _login("XX0000", "1")
    _req(xx_owner, "GET", f"/api/site-transfers/{transfer_id}", (403, 404))


def test_payment_allocation_rejects_wrong_site_and_excess_allocation():
    owner, manifest = _jo_context()
    db = _db()
    jo_company_id = manifest.get("runtime_company_id")
    assert jo_company_id, "runtime company_id missing from /api/auth/me"
    payment_type = db.payment_types.find_one(
        {"company_id": jo_company_id, "is_active": True},
        {"_id": 0, "code": 1},
    )
    assert payment_type and payment_type.get("code"), "No active payment_type found"

    bill_id = manifest["events"]["A04_cement_bill"]["bill"]["id"]
    bill = _req(owner, "GET", f"/api/bills/{bill_id}", 200).json()["bill"]
    other_site = manifest["masters"]["site_b"]["id"]

    wrong_site_payload = {
        "payment_date": "2026-01-31",
        "payment_type": payment_type["code"],
        "site_id": other_site,
        "party_id": bill["party_id"],
        "party_type": bill["party_type"],
        "is_cash": True,
        "amount": 1,
        "bill_references": [],
        "allocations": [{"bill_id": bill["id"], "amount": 1, "allocation_date": "2026-01-31"}],
        "remarks": "PH1V111 wrong-site allocation should fail",
    }
    _req(owner, "POST", "/api/payments", 409, json=wrong_site_payload)

    excess = round(float(bill.get("grand_total", bill.get("total_amount", 0))) + 1, 2)
    excess_payload = {
        "payment_date": "2026-01-31",
        "payment_type": payment_type["code"],
        "site_id": bill["site_id"],
        "party_id": bill["party_id"],
        "party_type": bill["party_type"],
        "is_cash": True,
        "amount": excess,
        "bill_references": [],
        "allocations": [{"bill_id": bill["id"], "amount": excess, "allocation_date": "2026-01-31"}],
        "remarks": "PH1V111 excess allocation should fail",
    }
    _req(owner, "POST", "/api/payments", 409, json=excess_payload)


def test_service_bills_have_no_physical_receipt_stock_effect():
    owner, manifest = _jo_context()
    _ = owner  # explicit read-only API auth check occurs in helper calls above
    db = _db()
    jo_company_id = manifest.get("runtime_company_id")
    assert jo_company_id, "runtime company_id missing from /api/auth/me"

    service_bill_ids = [
        manifest["events"]["B07_omar_service_bill"]["id"],
        manifest["events"]["B09_rakesh_service_bill"]["id"],
        manifest["events"]["B11_vikram_bill"]["id"],
        manifest["events"]["B15_salim_labour_bill"]["id"],
    ]

    rows = list(
        db.stock_transactions.find(
            {
                "company_id": jo_company_id,
                "txn_type": "bill_receive",
                "source_bill_id": {"$in": service_bill_ids},
            },
            {"_id": 0, "id": 1, "source_bill_id": 1, "items": 1},
        )
    )
    assert rows == [], f"Service-only bills created physical bill_receive rows: {rows[:3]}"
