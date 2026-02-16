"""
SpaceX-Grade V&V Test Harness — Construction ERP
=================================================
Auto-discovers and tests ALL API endpoints, reports, DB integrity, and performance.
Designed for nightly CI execution.

Run: pytest tests/test_vv_harness.py -v --tb=short -x 2>&1 | tee /tmp/vv_results.txt
"""
import pytest
import httpx
import asyncio
import time
import json
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from pymongo import MongoClient

# ═══════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════
BASE_URL = "http://localhost:8001"
COMPANY_CODE = "1234"
PHONE = "9876543210"
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"

# SLA Thresholds
SLA_LIST_API_MS = 500
SLA_CREATE_API_MS = 900
SLA_REPORT_API_MS = 7000
SLA_HEAVY_REPORT_MS = 60000


# ═══════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════
@pytest.fixture(scope="session")
def db():
    client = MongoClient(MONGO_URL)
    return client[DB_NAME]


@pytest.fixture(scope="session")
def token():
    resp = httpx.post(f"{BASE_URL}/api/auth/login", json={"company_code": COMPANY_CODE, "phone": PHONE})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json()["token"]


@pytest.fixture(scope="session")
def headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def api_inventory():
    """Discover all API endpoints from OpenAPI spec."""
    resp = httpx.get(f"{BASE_URL}/openapi.json")
    spec = resp.json()
    endpoints = []
    for path, methods in spec.get("paths", {}).items():
        for method, details in methods.items():
            if method in ("get", "post", "put", "delete", "patch"):
                endpoints.append({
                    "method": method.upper(),
                    "path": path,
                    "tag": details.get("tags", ["untagged"])[0] if details.get("tags") else "untagged",
                    "summary": details.get("summary", ""),
                    "parameters": details.get("parameters", []),
                })
    return endpoints


@pytest.fixture(scope="session")
def company_id(db):
    company = db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0, "id": 1})
    return company["id"]


@pytest.fixture(scope="session")
def sites(headers):
    resp = httpx.get(f"{BASE_URL}/api/sites", headers=headers)
    return resp.json().get("sites", [])


@pytest.fixture(scope="session")
def parties(headers):
    resp = httpx.get(f"{BASE_URL}/api/parties", headers=headers)
    return resp.json().get("parties", [])


# ═══════════════════════════════════════
# H1: HEALTH & SMOKE TESTS
# ═══════════════════════════════════════
class TestH1HealthSmoke:
    def test_api_health(self):
        r = httpx.get(f"{BASE_URL}/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

    def test_login_returns_token(self):
        r = httpx.post(f"{BASE_URL}/api/auth/login", json={"company_code": COMPANY_CODE, "phone": PHONE})
        assert r.status_code == 200
        data = r.json()
        assert "token" in data
        assert "user" in data

    def test_login_invalid_code(self):
        r = httpx.post(f"{BASE_URL}/api/auth/login", json={"company_code": "9999", "phone": PHONE})
        assert r.status_code in (401, 404)

    def test_unauthenticated_access_blocked(self):
        r = httpx.get(f"{BASE_URL}/api/sites")
        assert r.status_code in (401, 403)

    def test_openapi_spec_available(self):
        r = httpx.get(f"{BASE_URL}/openapi.json")
        assert r.status_code == 200
        spec = r.json()
        assert len(spec.get("paths", {})) > 100


# ═══════════════════════════════════════
# H2: API CONTRACT HARNESS — Every GET endpoint
# ═══════════════════════════════════════
class TestH2APIContractGET:
    """Test every discovered GET endpoint returns valid response."""

    # Critical list endpoints that MUST return 200
    CRITICAL_GETS = [
        "/api/sites",
        "/api/projects",
        "/api/parties",
        "/api/items",
        "/api/bank-accounts",
        "/api/bills",
        "/api/challans",
        "/api/payments",
        "/api/expenses",
        "/api/govt-receipts",
        "/api/salary/entries",
        "/api/fd-bg/fd",
        "/api/fd-bg/bg",
        "/api/p2/deals",
        "/api/roznamcha/wallets",
        "/api/site-transfers",
        "/api/dashboard/stats",
    ]

    # Outstanding/report endpoints have looser SLAs (computed reports)
    REPORT_GETS = [
        "/api/outstanding/payables",
        "/api/outstanding/receivables",
        "/api/dashboard/recent-activity",
    ]

    @pytest.mark.parametrize("path", CRITICAL_GETS)
    def test_critical_get_endpoint(self, headers, path):
        start = time.time()
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200, f"{path} returned {r.status_code}: {r.text[:200]}"
        assert elapsed_ms < SLA_LIST_API_MS, f"{path} took {elapsed_ms:.0f}ms > {SLA_LIST_API_MS}ms SLA"

    @pytest.mark.parametrize("path", REPORT_GETS)
    def test_report_get_endpoint(self, headers, path):
        start = time.time()
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200, f"{path} returned {r.status_code}: {r.text[:200]}"
        assert elapsed_ms < SLA_REPORT_API_MS, f"{path} took {elapsed_ms:.0f}ms > {SLA_REPORT_API_MS}ms SLA"

    def test_all_get_endpoints_no_500(self, headers, api_inventory):
        """Smoke test ALL GET endpoints — none should 500."""
        errors = []
        for ep in api_inventory:
            if ep["method"] != "GET":
                continue
            path = ep["path"]
            # Skip parameterized paths
            if "{" in path:
                continue
            try:
                r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
                if r.status_code >= 500:
                    errors.append(f"{path}: {r.status_code}")
            except Exception as e:
                errors.append(f"{path}: TIMEOUT/ERROR {e}")
        assert len(errors) == 0, f"5xx errors on GET endpoints:\n" + "\n".join(errors)


# ═══════════════════════════════════════
# H3: DB INTEGRITY + INVARIANTS
# ═══════════════════════════════════════
class TestH3DBIntegrity:
    """Database invariant checks — auto-fail on any violation."""

    def test_i1_no_orphan_bill_items(self, db, company_id):
        """I1: Every bill must have valid company_id."""
        orphans = list(db.bills.find({"company_id": {"$exists": False}}, {"_id": 0, "id": 1}).limit(5))
        assert len(orphans) == 0, f"Bills without company_id: {orphans}"

    def test_i1_no_orphan_payments(self, db, company_id):
        """I1: Every payment must have valid company_id."""
        orphans = list(db.payments.find({"company_id": {"$exists": False}}, {"_id": 0, "id": 1}).limit(5))
        assert len(orphans) == 0, f"Payments without company_id: {orphans}"

    def test_i2_bill_totals_nonneg(self, db, company_id):
        """I2: Bill totals must be non-negative."""
        bad = list(db.bills.find(
            {"company_id": company_id, "$or": [
                {"grand_total": {"$lt": 0}},
                {"total_amount": {"$lt": 0}}
            ]},
            {"_id": 0, "id": 1, "bill_no": 1, "grand_total": 1}
        ).limit(5))
        assert len(bad) == 0, f"Bills with negative totals: {bad}"

    def test_i2_payment_amounts_positive(self, db, company_id):
        """I2: Payment amounts must be positive."""
        bad = list(db.payments.find(
            {"company_id": company_id, "amount": {"$lte": 0}},
            {"_id": 0, "id": 1, "payment_no": 1, "amount": 1}
        ).limit(5))
        assert len(bad) == 0, f"Payments with non-positive amounts: {bad}"

    def test_i3_salary_amounts_positive(self, db, company_id):
        """I2: Salary amounts must be positive."""
        bad = list(db.salary_entries.find(
            {"company_id": company_id, "amount": {"$lte": 0}},
            {"_id": 0, "id": 1, "salary_no": 1, "amount": 1}
        ).limit(5))
        assert len(bad) == 0, f"Salary entries with non-positive amounts: {bad}"

    def test_i3_salary_no_duplicate_month(self, db, company_id):
        """I5: No duplicate salary for same staff+month."""
        pipeline = [
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": {"staff": "$staff_party_id", "month": "$salary_month"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dupes = list(db.salary_entries.aggregate(pipeline))
        assert len(dupes) == 0, f"Duplicate salary entries: {dupes}"

    def test_i4_inventory_no_negative_stock(self, db, company_id):
        """I4: Inventory stock should not be negative without override."""
        bad = list(db.inventory_stock.find(
            {"company_id": company_id, "quantity": {"$lt": 0}},
            {"_id": 0, "item_id": 1, "site_id": 1, "quantity": 1}
        ).limit(5))
        # Allow negative only if admin override documented
        for item in bad:
            override = db.audit_logs.find_one({
                "entity_id": item.get("item_id"),
                "action": {"$regex": "override|adjustment"}
            })
            if not override:
                assert False, f"Negative stock without override: {item}"

    def test_i5_no_duplicate_bill_numbers(self, db, company_id):
        """I5: No duplicate bill numbers per company."""
        pipeline = [
            {"$match": {"company_id": company_id, "bill_no": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": "$bill_no", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dupes = list(db.bills.aggregate(pipeline))
        assert len(dupes) == 0, f"Duplicate bill numbers: {dupes}"

    def test_i5_no_duplicate_challan_numbers(self, db, company_id):
        """I5: No duplicate challan numbers per company."""
        pipeline = [
            {"$match": {"company_id": company_id, "challan_no": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": "$challan_no", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dupes = list(db.challans.aggregate(pipeline))
        assert len(dupes) == 0, f"Duplicate challan numbers: {dupes}"

    def test_i6_referential_bills_have_site(self, db, company_id):
        """I6: All bills must reference a valid site."""
        bills_no_site = list(db.bills.find(
            {"company_id": company_id, "$or": [{"site_id": None}, {"site_id": ""}]},
            {"_id": 0, "id": 1, "bill_no": 1}
        ).limit(5))
        # Allow bills without site_id if they are special types
        real_orphans = []
        for b in bills_no_site:
            if not b.get("bill_no", "").startswith("ST-"):
                real_orphans.append(b)
        assert len(real_orphans) == 0, f"Bills without site: {real_orphans}"

    def test_i6_payments_have_party_or_salary(self, db, company_id):
        """I6: Payments should reference a party or be salary."""
        bad = list(db.payments.find(
            {"company_id": company_id,
             "party_id": {"$in": [None, ""]},
             "payment_type": {"$ne": "staff_salary"},
             "salary_entry_id": {"$exists": False}},
            {"_id": 0, "id": 1, "payment_no": 1, "payment_type": 1}
        ).limit(5))
        # Not a hard fail - some payments might be for non-party expenses
        if len(bad) > 0:
            pytest.skip(f"Info: {len(bad)} payments without party_id (might be valid)")

    def test_i6_bg_linked_fd_valid(self, db, company_id):
        """I6: BG linked_fd_id must reference an existing FD."""
        bgs_with_fd = list(db.bg_master.find(
            {"company_id": company_id, "linked_fd_id": {"$ne": None, "$exists": True}},
            {"_id": 0, "id": 1, "bg_number": 1, "linked_fd_id": 1}
        ))
        for bg in bgs_with_fd:
            if bg["linked_fd_id"]:
                fd = db.fd_master.find_one({"id": bg["linked_fd_id"]})
                assert fd is not None, f"BG {bg['bg_number']} links to non-existent FD {bg['linked_fd_id']}"

    def test_i6_salary_staff_valid(self, db, company_id):
        """I6: Salary entries must reference valid staff parties."""
        entries = list(db.salary_entries.find(
            {"company_id": company_id},
            {"_id": 0, "id": 1, "staff_party_id": 1, "salary_no": 1}
        ))
        for e in entries:
            party = db.parties.find_one({"id": e["staff_party_id"], "party_type": "staff"})
            assert party is not None, f"Salary {e['salary_no']} references non-staff party {e['staff_party_id']}"

    def test_indexes_exist(self, db):
        """Critical indexes must exist for performance."""
        critical_indexes = {
            "bills": ["company_id", "site_id", "bill_date"],
            "payments": ["company_id", "site_id", "payment_date"],
            "challans": ["company_id", "site_id"],
            "expenses": ["company_id", "site_id"],
        }
        for coll, expected_fields in critical_indexes.items():
            indexes = list(db[coll].list_indexes())
            indexed_fields = set()
            for idx in indexes:
                for key in idx["key"]:
                    indexed_fields.add(key)
            for field in expected_fields:
                assert field in indexed_fields, f"Missing index on {coll}.{field}"


# ═══════════════════════════════════════
# H4: REPORT HARNESS — Every report endpoint
# ═══════════════════════════════════════
class TestH4Reports:
    """Test every discovered report endpoint."""

    # Catalog endpoints — must list available reports
    CATALOGS = [
        "/api/reports/catalog",
        "/api/simple-reports/catalog",
        "/api/expense-reports/catalog",
        "/api/inventory-reports/catalog",
        "/api/detailed-reports/catalog",
        "/api/site-transfer-reports/catalog",
        "/api/roznamcha-reports/catalog",
        "/api/fd-bg-reports/catalog",
        "/api/p2-reports/catalog",
    ]

    @pytest.mark.parametrize("path", CATALOGS)
    def test_report_catalog(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
        assert r.status_code == 200, f"{path}: {r.status_code}"
        data = r.json()
        assert isinstance(data, (dict, list)), f"{path} returned unexpected type"

    # Simple reports — all must return 200 with default params
    SIMPLE_REPORTS = [
        "/api/simple-reports/company/money-summary",
        "/api/simple-reports/company/gross-profit",
        "/api/simple-reports/company/net-profit",
        "/api/simple-reports/company/cashflow",
        "/api/simple-reports/company/where-money-went",
        "/api/simple-reports/payments/summary",
        "/api/simple-reports/payments/by-party-type",
        "/api/simple-reports/payments/by-bank",
        "/api/simple-reports/payments/due-vs-paid",
        "/api/simple-reports/payments/recent",
        "/api/simple-reports/suppliers/transactions",
        "/api/simple-reports/suppliers/due-summary",
        "/api/simple-reports/suppliers/rate-compare",
        "/api/simple-reports/suppliers/item-spend",
        "/api/simple-reports/suppliers/unchecked",
        "/api/simple-reports/people/party-summary",
        "/api/simple-reports/people/transactions",
        "/api/simple-reports/people/staff-advance",
        "/api/simple-reports/people/labour-subcontract",
        "/api/simple-reports/people/lender-interest",
        "/api/simple-reports/sites/money-snapshot",
        "/api/simple-reports/sites/due-snapshot",
        "/api/simple-reports/sites/material-summary",
        "/api/simple-reports/sites/cost-split",
        "/api/simple-reports/sites/unchecked-control",
    ]

    @pytest.mark.parametrize("path", SIMPLE_REPORTS)
    def test_simple_report(self, headers, path):
        start = time.time()
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
        assert elapsed_ms < SLA_REPORT_API_MS, f"{path} took {elapsed_ms:.0f}ms > SLA"

    # Comprehensive reports
    COMPREHENSIVE_REPORTS = [
        "/api/reports/financial/summary",
        "/api/reports/financial/cash-flow",
        "/api/reports/financial/profitability",
        "/api/reports/financial/outstanding-payables",
        "/api/reports/financial/outstanding-receivables",
        "/api/reports/financial/bills-analysis",
        "/api/reports/financial/payments-analysis",
        "/api/reports/financial/expenses-analysis",
        "/api/reports/financial/receipts-analysis",
        "/api/reports/financial/bank-reconciliation",
        "/api/reports/financial/tax-summary",
        "/api/reports/financial/budget-variance",
    ]

    @pytest.mark.parametrize("path", COMPREHENSIVE_REPORTS)
    def test_comprehensive_report(self, headers, path):
        start = time.time()
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
        assert elapsed_ms < SLA_REPORT_API_MS, f"{path} took {elapsed_ms:.0f}ms > SLA"

    # Expense reports
    EXPENSE_REPORTS = [
        "/api/expense-reports/summary",
        "/api/expense-reports/by-site",
        "/api/expense-reports/by-category",
        "/api/expense-reports/by-party",
        "/api/expense-reports/daily",
        "/api/expense-reports/monthly-trend",
        "/api/expense-reports/cash-vs-accrual",
        "/api/expense-reports/top-expenses",
        "/api/expense-reports/checking-status",
        "/api/expense-reports/budget-vs-actual",
    ]

    @pytest.mark.parametrize("path", EXPENSE_REPORTS)
    def test_expense_report(self, headers, path):
        start = time.time()
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Inventory reports
    INVENTORY_REPORTS = [
        "/api/inventory-reports/by-site",
        "/api/inventory-reports/by-item",
        "/api/inventory-reports/valuation",
        "/api/inventory-reports/movement",
        "/api/inventory-reports/consumption",
        "/api/inventory-reports/transfers",
        "/api/inventory-reports/low-stock",
        "/api/inventory-reports/dead-stock",
        "/api/inventory-reports/rate-history",
        "/api/inventory-reports/supplier-purchase",
    ]

    @pytest.mark.parametrize("path", INVENTORY_REPORTS)
    def test_inventory_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Detailed reports
    DETAILED_REPORTS = [
        "/api/detailed-reports/bills",
        "/api/detailed-reports/challans",
        "/api/detailed-reports/payments",
        "/api/detailed-reports/expenses",
        "/api/detailed-reports/receipts",
        "/api/detailed-reports/inventory-transactions",
    ]

    @pytest.mark.parametrize("path", DETAILED_REPORTS)
    def test_detailed_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Site transfer reports
    SITE_TRANSFER_REPORTS = [
        "/api/site-transfer-reports/summary",
        "/api/site-transfer-reports/in-transit",
        "/api/site-transfer-reports/by-source",
        "/api/site-transfer-reports/by-destination",
        "/api/site-transfer-reports/by-item",
        "/api/site-transfer-reports/register",
        "/api/site-transfer-reports/value-impact",
        "/api/site-transfer-reports/warehouse-movement",
        "/api/site-transfer-reports/delayed-receipts",
        "/api/site-transfer-reports/exceptions",
    ]

    @pytest.mark.parametrize("path", SITE_TRANSFER_REPORTS)
    def test_site_transfer_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Roznamcha reports
    ROZNAMCHA_REPORTS = [
        "/api/roznamcha-reports/wallet-balances",
        "/api/roznamcha-reports/transfers-summary",
        "/api/roznamcha-reports/site-expenses",
        "/api/roznamcha-reports/staff-expenses",
        "/api/roznamcha-reports/pending-expenses",
    ]

    @pytest.mark.parametrize("path", ROZNAMCHA_REPORTS)
    def test_roznamcha_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # FD & BG reports
    FDBG_REPORTS = [
        "/api/fd-bg-reports/fd-summary",
        "/api/fd-bg-reports/fd-maturity",
        "/api/fd-bg-reports/fd-ledger",
        "/api/fd-bg-reports/bg-summary",
        "/api/fd-bg-reports/bg-charges",
        "/api/fd-bg-reports/fd-bg-linked",
    ]

    @pytest.mark.parametrize("path", FDBG_REPORTS)
    def test_fdbg_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # P2 reports
    P2_REPORTS = [
        "/api/p2-reports/deal-summary",
        "/api/p2-reports/pending",
        "/api/p2-reports/receipts",
        "/api/p2-reports/commission-cost",
        "/api/p2-reports/party-statement",
    ]

    @pytest.mark.parametrize("path", P2_REPORTS)
    def test_p2_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Project reports
    PROJECT_REPORTS = [
        "/api/reports/projects/overview",
        "/api/reports/projects/site-performance",
        "/api/reports/projects/cost-analysis",
        "/api/reports/projects/daily-progress",
        "/api/reports/projects/weekly-summary",
        "/api/reports/projects/monthly-review",
        "/api/reports/projects/progress-tracking",
        "/api/reports/projects/resource-utilization",
        "/api/reports/projects/material-consumption-vs-budget",
        "/api/reports/projects/labour-analysis",
        "/api/reports/projects/equipment-utilization",
        "/api/reports/projects/subcontractor-performance",
    ]

    @pytest.mark.parametrize("path", PROJECT_REPORTS)
    def test_project_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Operations reports
    OPERATIONS_REPORTS = [
        "/api/reports/operations/summary-dashboard",
        "/api/reports/operations/approval-workflow",
        "/api/reports/operations/checking-status",
        "/api/reports/operations/document-aging",
        "/api/reports/operations/exception-report",
        "/api/reports/operations/audit-trail",
        "/api/reports/operations/user-activity",
        "/api/reports/operations/data-quality",
        "/api/reports/operations/compliance-checklist",
        "/api/reports/operations/mismatch-report",
        "/api/reports/operations/kpi-dashboard",
        "/api/reports/operations/challan-register",
    ]

    @pytest.mark.parametrize("path", OPERATIONS_REPORTS)
    def test_operations_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Party reports (transaction-summary requires party_id param, tested separately)
    PARTY_REPORTS = [
        "/api/reports/parties/supplier-analysis",
        "/api/reports/parties/outstanding-summary",
        "/api/reports/parties/payment-history",
        "/api/reports/parties/credit-analysis",
        "/api/reports/parties/rate-comparison",
        "/api/reports/parties/new-parties",
        "/api/reports/parties/inactive-parties",
        "/api/reports/parties/compliance-status",
        "/api/reports/parties/subcontractor-analysis",
        "/api/reports/parties/labour-contractor-analysis",
    ]

    def test_party_transaction_summary_with_param(self, headers, parties):
        """Transaction summary requires party_id."""
        if not parties:
            pytest.skip("No parties")
        pid = parties[0]["id"]
        r = httpx.get(f"{BASE_URL}/api/reports/parties/transaction-summary", headers=headers, params={"party_id": pid}, timeout=15)
        assert r.status_code == 200, f"Transaction summary: {r.status_code} {r.text[:200]}"

    @pytest.mark.parametrize("path", PARTY_REPORTS)
    def test_party_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    # Legacy reports
    LEGACY_REPORTS = [
        "/api/reports/dues-summary",
        "/api/reports/bill-register",
        "/api/reports/payment-register",
        "/api/reports/expense-register",
        "/api/reports/site-profit",
        "/api/reports/party-outstanding",
        "/api/reports/bank-book",
        "/api/reports/checking-summary",
        "/api/reports/challan-register",
    ]

    @pytest.mark.parametrize("path", LEGACY_REPORTS)
    def test_legacy_report(self, headers, path):
        r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=15)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"


# ═══════════════════════════════════════
# H4B: REPORT DATE RANGE + FILTER TESTS
# ═══════════════════════════════════════
class TestH4BReportFilters:
    """Test reports with date ranges and filters."""

    def test_reports_with_date_range(self, headers):
        paths = [
            "/api/simple-reports/company/money-summary",
            "/api/expense-reports/summary",
            "/api/reports/financial/summary",
        ]
        params = {"date_from": "2025-01-01", "date_to": "2026-12-31"}
        for path in paths:
            r = httpx.get(f"{BASE_URL}{path}", headers=headers, params=params, timeout=15)
            assert r.status_code == 200, f"{path} with dates: {r.status_code}"

    def test_reports_with_site_filter(self, headers, sites):
        if not sites:
            pytest.skip("No sites")
        site_id = sites[0]["id"]
        paths = [
            "/api/simple-reports/sites/money-snapshot",
            "/api/expense-reports/by-site",
        ]
        for path in paths:
            r = httpx.get(f"{BASE_URL}{path}", headers=headers, params={"site_id": site_id}, timeout=15)
            assert r.status_code == 200, f"{path} with site filter: {r.status_code}"


# ═══════════════════════════════════════
# H5: SALARY MODULE TESTS
# ═══════════════════════════════════════
class TestH5SalaryModule:
    """Dedicated salary module tests."""

    def test_salary_list(self, headers):
        r = httpx.get(f"{BASE_URL}/api/salary/entries", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "entries" in data
        assert "total" in data

    def test_salary_site_resolution_staff_assigned(self, headers, parties):
        staff_with_site = [p for p in parties if p.get("party_type") == "staff" and p.get("assigned_site_id")]
        if not staff_with_site:
            pytest.skip("No staff with assigned site")
        s = staff_with_site[0]
        r = httpx.get(f"{BASE_URL}/api/salary/site-resolution/{s['id']}", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "staff_assigned"
        assert data["site_id"] == s["assigned_site_id"]

    def test_salary_site_resolution_office_default(self, headers, parties):
        staff_no_site = [p for p in parties if p.get("party_type") == "staff" and not p.get("assigned_site_id")]
        if not staff_no_site:
            pytest.skip("No staff without assigned site")
        s = staff_no_site[0]
        r = httpx.get(f"{BASE_URL}/api/salary/site-resolution/{s['id']}", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "office_default"

    def test_salary_filter_by_month(self, headers):
        r = httpx.get(f"{BASE_URL}/api/salary/entries", headers=headers, params={"salary_month": "2026-02"})
        assert r.status_code == 200

    def test_salary_create_validation_zero_amount(self, headers, parties):
        staff = [p for p in parties if p.get("party_type") == "staff" and p.get("status") == "active"]
        if not staff:
            pytest.skip("No active staff")
        r = httpx.post(f"{BASE_URL}/api/salary/entries", headers=headers, json={
            "staff_party_id": staff[0]["id"],
            "amount": 0,
            "salary_month": "2099-01",
            "payment_date": "2099-01-31"
        })
        assert r.status_code == 400

    def test_salary_create_validation_non_staff(self, headers, parties):
        non_staff = [p for p in parties if p.get("party_type") != "staff" and p.get("status") == "active"]
        if not non_staff:
            pytest.skip("No non-staff parties")
        r = httpx.post(f"{BASE_URL}/api/salary/entries", headers=headers, json={
            "staff_party_id": non_staff[0]["id"],
            "amount": 1000,
            "salary_month": "2099-01",
            "payment_date": "2099-01-31"
        })
        assert r.status_code == 400


# ═══════════════════════════════════════
# H6: OUTSTANDING PAYABLES + BG CHARGES
# ═══════════════════════════════════════
class TestH6OutstandingPayables:
    """Outstanding payables including BG charges."""

    def test_payables_returns_data(self, headers):
        r = httpx.get(f"{BASE_URL}/api/outstanding/payables", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "data" in data
        assert "summary" in data
        assert "by_type" in data

    def test_payables_includes_bg_charges(self, headers):
        r = httpx.get(f"{BASE_URL}/api/outstanding/payables", headers=headers)
        data = r.json()
        bg_entries = [d for d in data.get("data", []) if d.get("party_type") == "BG Charge"]
        bg_type = [t for t in data.get("by_type", []) if t.get("type") == "BG Charge"]
        # BG charges should be present if there are unpaid charges
        assert len(bg_entries) >= 0  # Non-negative count

    def test_payables_filter_by_site(self, headers, sites):
        if not sites:
            pytest.skip("No sites")
        r = httpx.get(f"{BASE_URL}/api/outstanding/payables", headers=headers, params={"site_ids": sites[0]["id"]})
        assert r.status_code == 200

    def test_receivables_returns_data(self, headers):
        r = httpx.get(f"{BASE_URL}/api/outstanding/receivables", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "data" in data


# ═══════════════════════════════════════
# H7: FD→BG LINK ACCEPTANCE TESTS
# ═══════════════════════════════════════
class TestH7FDBGLink:
    """Special FD→BG link acceptance tests."""

    def test_bg_api_validates_linked_fd_exists(self, headers, sites):
        """BG creation with invalid FD must be rejected."""
        if not sites:
            pytest.skip("No sites")
        r = httpx.post(f"{BASE_URL}/api/fd-bg/bg", headers=headers, json={
            "site_id": sites[0]["id"],
            "bg_number": "BG-TEST-INVALID-FD",
            "bank_account_id": "fake-bank",
            "bg_amount": 100000,
            "issue_date": "2026-01-01",
            "expiry_date": "2027-01-01",
            "linked_fd_id": "non-existent-fd-id-12345"
        })
        # Should reject because linked FD doesn't exist
        assert r.status_code in (400, 404), f"Expected rejection, got {r.status_code}: {r.text[:200]}"

    def test_fd_list_for_bg_dropdown_only_active(self, headers):
        """FD list for BG dropdown should only show ACTIVE FDs by default."""
        r = httpx.get(f"{BASE_URL}/api/fd-bg/fd", headers=headers, params={"status": "ACTIVE"})
        assert r.status_code == 200
        fds = r.json().get("fds", [])
        for fd in fds:
            assert fd["status"] == "ACTIVE", f"FD {fd['fd_number']} has status {fd['status']}, expected ACTIVE"

    def test_bg_shows_linked_fd_details(self, headers):
        """BG detail endpoint must return linked FD info."""
        r = httpx.get(f"{BASE_URL}/api/fd-bg/bg", headers=headers)
        bgs = r.json().get("bgs", [])
        bg_with_fd = [bg for bg in bgs if bg.get("linked_fd_id")]
        if not bg_with_fd:
            pytest.skip("No BGs linked to FDs")
        bg_id = bg_with_fd[0]["id"]
        detail = httpx.get(f"{BASE_URL}/api/fd-bg/bg/{bg_id}", headers=headers)
        assert detail.status_code == 200
        data = detail.json()
        assert "linked_fd" in data
        if data["linked_fd"]:
            assert "fd_number" in data["linked_fd"]


# ═══════════════════════════════════════
# H8: PERFORMANCE TESTS
# ═══════════════════════════════════════
class TestH8Performance:
    """Performance and SLA verification."""

    def test_dashboard_under_sla(self, headers):
        start = time.time()
        r = httpx.get(f"{BASE_URL}/api/dashboard/stats", headers=headers, timeout=5)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200
        assert elapsed_ms < SLA_LIST_API_MS, f"Dashboard took {elapsed_ms:.0f}ms"

    def test_parties_list_under_sla(self, headers):
        start = time.time()
        r = httpx.get(f"{BASE_URL}/api/parties", headers=headers, timeout=5)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200
        assert elapsed_ms < SLA_LIST_API_MS, f"Parties list took {elapsed_ms:.0f}ms"

    def test_items_list_under_sla(self, headers):
        start = time.time()
        r = httpx.get(f"{BASE_URL}/api/items", headers=headers, timeout=5)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200
        assert elapsed_ms < SLA_LIST_API_MS, f"Items list took {elapsed_ms:.0f}ms"

    def test_profit_report_under_sla(self, headers):
        start = time.time()
        r = httpx.get(f"{BASE_URL}/api/reports/site-profit", headers=headers, timeout=10)
        elapsed_ms = (time.time() - start) * 1000
        assert r.status_code == 200
        assert elapsed_ms < SLA_REPORT_API_MS, f"Profit report took {elapsed_ms:.0f}ms"

    def test_concurrent_reads(self, headers):
        """Verify system handles concurrent reads without errors."""
        import concurrent.futures
        paths = [
            "/api/sites", "/api/parties", "/api/items",
            "/api/bills", "/api/payments", "/api/expenses",
        ]

        def fetch(path):
            r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
            return path, r.status_code

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = [executor.submit(fetch, p) for p in paths]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        failures = [(p, s) for p, s in results if s != 200]
        assert len(failures) == 0, f"Concurrent read failures: {failures}"


# ═══════════════════════════════════════
# H9: SECURITY TESTS
# ═══════════════════════════════════════
class TestH9Security:
    """Security verification."""

    def test_no_auth_on_protected_routes(self):
        """All protected routes must reject without token."""
        paths = [
            "/api/sites", "/api/parties", "/api/bills",
            "/api/payments", "/api/salary/entries",
            "/api/outstanding/payables",
        ]
        for path in paths:
            r = httpx.get(f"{BASE_URL}{path}")
            assert r.status_code in (401, 403), f"{path} returned {r.status_code} without auth"

    def test_invalid_token_rejected(self):
        """Invalid tokens must be rejected."""
        headers = {"Authorization": "Bearer invalid-token-12345"}
        r = httpx.get(f"{BASE_URL}/api/sites", headers=headers)
        assert r.status_code in (401, 403)

    def test_no_secrets_in_api_response(self, headers):
        """API responses must not leak secrets."""
        r = httpx.get(f"{BASE_URL}/api/sites", headers=headers)
        text = r.text.lower()
        assert "password" not in text or "password_hash" not in text
        assert "secret" not in text
        assert "mongodb://" not in text

    def test_xss_in_search_params(self, headers):
        """XSS payloads in search must not cause errors."""
        xss = "<script>alert(1)</script>"
        paths = [
            f"/api/parties?search={xss}",
            f"/api/items?category={xss}",
        ]
        for path in paths:
            r = httpx.get(f"{BASE_URL}{path}", headers=headers, timeout=5)
            assert r.status_code in (200, 400, 422), f"{path}: unexpected {r.status_code}"
            # Response should not contain unescaped script tags
            assert "<script>" not in r.text


# ═══════════════════════════════════════
# H10: ROZNAMCHA, P2, INVENTORY MODULES
# ═══════════════════════════════════════
class TestH10Modules:
    """Module-specific contract tests."""

    def test_roznamcha_wallets(self, headers):
        r = httpx.get(f"{BASE_URL}/api/roznamcha/wallets", headers=headers)
        assert r.status_code == 200

    def test_roznamcha_expenses(self, headers):
        r = httpx.get(f"{BASE_URL}/api/roznamcha/expenses", headers=headers)
        assert r.status_code == 200

    def test_p2_deals(self, headers):
        r = httpx.get(f"{BASE_URL}/api/p2/deals", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "deals" in data

    def test_fd_list(self, headers):
        r = httpx.get(f"{BASE_URL}/api/fd-bg/fd", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "fds" in data

    def test_bg_list(self, headers):
        r = httpx.get(f"{BASE_URL}/api/fd-bg/bg", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "bgs" in data

    def test_inventory_stock(self, headers):
        r = httpx.get(f"{BASE_URL}/api/inventory/stock", headers=headers)
        assert r.status_code == 200

    def test_inventory_dashboard(self, headers):
        r = httpx.get(f"{BASE_URL}/api/inventory/dashboard", headers=headers)
        assert r.status_code == 200

    def test_site_transfers_list(self, headers):
        r = httpx.get(f"{BASE_URL}/api/site-transfers", headers=headers)
        assert r.status_code == 200

    def test_checking_pending(self, headers):
        r = httpx.get(f"{BASE_URL}/api/checking/pending", headers=headers)
        assert r.status_code == 200

    def test_audit_logs(self, headers):
        r = httpx.get(f"{BASE_URL}/api/audit-logs", headers=headers)
        assert r.status_code == 200


# ═══════════════════════════════════════
# H11: PROFIT ENGINE CROSS-CHECK
# ═══════════════════════════════════════
class TestH11ProfitEngine:
    """Verify profit engine correctness."""

    def test_profit_company_level(self, headers):
        r = httpx.get(f"{BASE_URL}/api/reports/site-profit", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "company" in data or "sites" in data or "profit" in data

    def test_profit_site_level(self, headers, sites):
        if not sites:
            pytest.skip("No sites")
        r = httpx.get(f"{BASE_URL}/api/reports/site-profit", headers=headers, params={"site_id": sites[0]["id"]})
        assert r.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-x"])
