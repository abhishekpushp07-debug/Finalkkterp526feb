"""
Shared test fixtures for Ultimate ERP Test Suite.
Ensures test company exists before running tests.
"""
import pytest
import httpx
import pymongo
import os
import uuid
from datetime import datetime, timezone

API_URL = ""
try:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                API_URL = line.split("=", 1)[1].strip().rstrip("/")
except Exception:
    API_URL = "http://localhost:8001"

TEST_COMPANY_ID = "d584ffa5-3c0f-5558-9f95-eda8944789ae"
TEST_COMPANY_CODE = "GC0001"
TEST_PHONE = "9000000001"


def _get_db():
    client = pymongo.MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    return client[os.environ.get("DB_NAME", "test_database")]


def _ensure_test_company():
    """Ensure the test company and user exist."""
    db = _get_db()
    comp = db.companies.find_one({"id": TEST_COMPANY_ID})
    if not comp:
        db.companies.insert_one({
            "id": TEST_COMPANY_ID,
            "name": "Golden Construction Co",
            "code": TEST_COMPANY_CODE,
            "phone": TEST_PHONE,
            "gstin": "07AAACG0001A1Z5",
            "address": "Delhi",
            "status": "active",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    elif comp.get("code") != TEST_COMPANY_CODE:
        db.companies.update_one({"id": TEST_COMPANY_ID}, {"$set": {"code": TEST_COMPANY_CODE}})

    user = db.users.find_one({"company_id": TEST_COMPANY_ID, "phone": TEST_PHONE})
    if not user:
        db.users.insert_one({
            "id": str(uuid.uuid4()),
            "company_id": TEST_COMPANY_ID,
            "name": "Admin",
            "phone": TEST_PHONE,
            "role": "admin",
            "is_owner": True,
            "is_admin": True,
            "status": "approved",
            "designation": "Super Admin",
            "permissions": [
                "challan_create","challan_view","challan_edit","challan_delete","challan_approve","challan_convert",
                "bill_create","bill_view","bill_edit","bill_delete","bill_approve",
                "payment_create","payment_view","payment_edit","payment_delete","payment_approve",
                "expense_create","expense_view","expense_edit","expense_delete",
                "receipt_create","receipt_view","receipt_edit",
                "checking_verify","checking_view",
                "master_site","master_project","master_party","master_item","master_bank",
                "user_manage","user_approve","designation_manage",
                "report_view","report_export","ledger_view","audit_view",
                "loan_manage","loan_view","advance_create","advance_view",
                "salary_create","salary_view","fd_manage","fd_view","bg_manage","bg_view",
                "p2_manage","p2_view","roznamcha_manage","roznamcha_view",
                "site_transfer_create","site_transfer_view","export_data"
            ],
            "assigned_site_ids": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        })


# Auto-run on import
_ensure_test_company()
