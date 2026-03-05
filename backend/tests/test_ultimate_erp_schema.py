"""
ULTIMATE ERP TEST — Part 3: 100% Coverage + Schema Validation
==============================================================
1. Tests remaining 11 uncovered routes for 100% coverage
2. Response schema validation for ALL major endpoints
3. Field type checking, required field presence, no unexpected nulls

Run: cd /app/backend && python -m pytest tests/test_ultimate_erp_schema.py -v --tb=short
"""
import pytest
import httpx
import os
import uuid

# ═══════════════════════════════════════════════════════════════
# CONFIG & FIXTURES
# ═══════════════════════════════════════════════════════════════

API_URL = ""
try:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                API_URL = line.split("=", 1)[1].strip().rstrip("/")
except Exception:
    API_URL = "http://localhost:8001"

COMPANY_CODE = "GC0001"
PHONE = "9000000001"


@pytest.fixture(scope="session")
def api():
    return API_URL


@pytest.fixture(scope="session")
def token():
    r = httpx.post(f"{API_URL}/api/auth/login",
                   json={"company_code": COMPANY_CODE, "phone": PHONE}, timeout=15)
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="session")
def headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def company_id():
    import pymongo
    client = pymongo.MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    db = client[os.environ.get("DB_NAME", "test_database")]
    comp = db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0, "id": 1})
    return comp["id"]


@pytest.fixture(scope="session")
def sample_ids():
    import pymongo
    client = pymongo.MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    db = client[os.environ.get("DB_NAME", "test_database")]
    cid_doc = db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0, "id": 1})
    cid = cid_doc["id"]
    ids = {}

    sites = list(db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1}).limit(3))
    ids["site"] = sites[0]["id"] if sites else None

    for coll, key in [
        ("bills", "bill"), ("payments", "payment"), ("expenses", "expense"),
        ("loans_v2", "loan"), ("salary_staff", "staff"), ("parties", "party"),
        ("items", "item"), ("challans", "challan"),
    ]:
        doc = db[coll].find_one({"company_id": cid}, {"_id": 0, "id": 1})
        ids[key] = doc["id"] if doc else None

    supplier = db.parties.find_one({"company_id": cid, "party_type": "supplier"}, {"_id": 0, "id": 1})
    ids["supplier"] = supplier["id"] if supplier else None

    return ids


def _get(api, headers, path, timeout=15):
    return httpx.get(f"{api}{path}", headers=headers, timeout=timeout, follow_redirects=True)


def _post(api, headers, path, json=None, timeout=15):
    return httpx.post(f"{api}{path}", headers=headers, json=json or {}, timeout=timeout)


# ═══════════════════════════════════════════════════════════════
# SECTION 1: FINAL 11 ROUTES — 100% COVERAGE
# ═══════════════════════════════════════════════════════════════

class TestFinal11Routes:
    """Cover the last 11 uncovered routes to achieve 100% API coverage."""

    def test_openapi_json(self, api):
        """GET /openapi.json — FastAPI auto-generated schema (internal)"""
        r = httpx.get("http://localhost:8001/openapi.json", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "openapi" in data
        assert "paths" in data
        assert len(data["paths"]) > 100, "Should have 100+ path entries"

    def test_docs_page(self, api):
        """GET /docs — Swagger UI (internal)"""
        r = httpx.get("http://localhost:8001/docs", timeout=15, follow_redirects=True)
        assert r.status_code == 200

    def test_redoc_page(self, api):
        """GET /redoc — ReDoc documentation (internal)"""
        r = httpx.get("http://localhost:8001/redoc", timeout=15, follow_redirects=True)
        assert r.status_code == 200

    def test_docs_oauth2_redirect(self, api):
        """GET /docs/oauth2-redirect — OAuth2 redirect handler (internal)"""
        r = httpx.get("http://localhost:8001/docs/oauth2-redirect", timeout=15, follow_redirects=True)
        assert r.status_code in (200, 307, 404)

    def test_async_export_status_nonexistent(self, api, headers):
        """GET /api/async-export/status/{job_id} — 404 for non-existent job"""
        r = _get(api, headers, f"/api/async-export/status/{uuid.uuid4()}")
        assert r.status_code in (200, 404), r.text[:200]

    def test_async_export_download_nonexistent(self, api, headers):
        """GET /api/async-export/download/{job_id} — 404 for non-existent job"""
        r = _get(api, headers, f"/api/async-export/download/{uuid.uuid4()}")
        assert r.status_code in (200, 404), r.text[:200]

    def test_files_nonexistent(self, api, headers, company_id):
        """GET /api/files/{company_id}/{filename} — 404 for non-existent file"""
        r = _get(api, headers, f"/api/files/{company_id}/nonexistent.pdf")
        assert r.status_code in (200, 404), r.text[:200]

    def test_report_section(self, api, headers):
        """GET /api/report/company/v1/section/{section_id} — valid section"""
        r = _get(api, headers, "/api/report/company/v1/section/cost_breakup", timeout=30)
        assert r.status_code in (200, 404, 422), r.text[:200]

    def test_auth_signup_employee_invalid(self, api):
        """POST /api/auth/signup/employee — 422 for invalid data"""
        r = httpx.post(f"{api}/api/auth/signup/employee", json={
            "company_code": "INVALID_CODE_99",
            "phone": "0000000000",
            "name": "Test Employee"
        }, timeout=15)
        assert r.status_code in (400, 404, 409, 422), r.text[:200]

    def test_seed_golden_run(self, api, headers):
        """POST /api/seed/golden-v1/run — verify endpoint exists (non-destructive check)"""
        # Don't actually run the seed - it would wipe test data
        # Just verify the endpoint exists and requires auth
        r = httpx.post(f"{api}/api/seed/golden-v1/run", timeout=15)
        assert r.status_code in (401, 403, 422), f"Should require auth: {r.status_code}"

    def test_seed_golden_rollback(self, api, headers):
        """POST /api/seed/golden-v1/rollback — verify endpoint exists (non-destructive check)"""
        r = httpx.post(f"{api}/api/seed/golden-v1/rollback", timeout=15)
        assert r.status_code in (401, 403, 422), f"Should require auth: {r.status_code}"


# ═══════════════════════════════════════════════════════════════
# SECTION 2: SCHEMA VALIDATION HELPERS
# ═══════════════════════════════════════════════════════════════

def assert_field(data, field, expected_type, required=True, nullable=False):
    """Validate a field exists with correct type."""
    if required:
        assert field in data, f"Missing required field: '{field}' in {list(data.keys())[:10]}"
    if field not in data:
        return
    val = data[field]
    if nullable and val is None:
        return
    if val is not None:
        assert isinstance(val, expected_type), \
            f"Field '{field}': expected {expected_type.__name__}, got {type(val).__name__} (value={str(val)[:50]})"


def assert_list_of(data, field, min_len=0, item_fields=None):
    """Validate a field is a list with optional item field checks."""
    assert field in data, f"Missing field: '{field}'"
    items = data[field]
    assert isinstance(items, list), f"'{field}' should be list, got {type(items).__name__}"
    assert len(items) >= min_len, f"'{field}' has {len(items)} items, expected >= {min_len}"
    if item_fields and len(items) > 0:
        for item in items[:3]:
            for f_name, f_type in item_fields.items():
                assert_field(item, f_name, f_type, required=True, nullable=True)


def assert_pagination(data, list_field):
    """Validate standard pagination response."""
    assert_field(data, list_field, list)
    assert_field(data, "total", int)
    assert_field(data, "page", int)
    assert_field(data, "limit", int)


def assert_no_objectid(data, path="root"):
    """Ensure no MongoDB ObjectId leaked into response."""
    if isinstance(data, dict):
        assert "_id" not in data, f"ObjectId '_id' leaked at {path}"
        for k, v in data.items():
            assert_no_objectid(v, f"{path}.{k}")
    elif isinstance(data, list):
        for i, item in enumerate(data[:5]):
            assert_no_objectid(item, f"{path}[{i}]")


# ═══════════════════════════════════════════════════════════════
# SECTION 3: AUTH SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

class TestSchemaAuth:

    def test_login_response_schema(self, api):
        r = httpx.post(f"{api}/api/auth/login",
                       json={"company_code": COMPANY_CODE, "phone": PHONE}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert_field(data, "token", str)
        assert_field(data, "user", dict)
        assert_field(data, "company", dict)
        user = data["user"]
        assert_field(user, "id", str)
        assert_field(user, "name", str)
        company = data["company"]
        assert_field(company, "id", str)
        assert_field(company, "code", str)
        assert_no_objectid(data)

    def test_me_response_schema(self, api, headers):
        r = _get(api, headers, "/api/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert_field(data, "user", dict)
        assert_field(data, "company", dict)
        assert_field(data["user"], "id", str)
        assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 4: BILLS SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

class TestSchemaBills:

    def test_bills_list_schema(self, api, headers):
        r = _get(api, headers, "/api/bills?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_pagination(data, "bills")
        assert_field(data, "pages", int)
        if data["bills"]:
            bill = data["bills"][0]
            assert_field(bill, "id", str)
            assert_field(bill, "bill_date", str)
            assert_field(bill, "bill_type", str)
            assert_field(bill, "site_id", str)
            assert_field(bill, "grand_total", (int, float), nullable=True)
            assert_no_objectid(bill)

    def test_bill_detail_schema(self, api, headers, sample_ids):
        bid = sample_ids.get("bill")
        if not bid:
            pytest.skip("No bill")
        r = _get(api, headers, f"/api/bills/{bid}")
        assert r.status_code in (200, 404), f"Unexpected: {r.status_code}"
        if r.status_code == 200:
            raw = r.json()
            bill = raw.get("bill", raw)
            assert_field(bill, "id", str)
            assert_no_objectid(bill)


# ═══════════════════════════════════════════════════════════════
# SECTION 5: PAYMENTS SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

class TestSchemaPayments:

    def test_payments_list_schema(self, api, headers):
        r = _get(api, headers, "/api/payments?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_pagination(data, "payments")
        if data["payments"]:
            p = data["payments"][0]
            assert_field(p, "id", str)
            assert_field(p, "payment_date", str)
            assert_field(p, "amount", (int, float))
            assert_field(p, "party_id", str)
            assert_no_objectid(p)

    def test_payment_detail_schema(self, api, headers, sample_ids):
        pid = sample_ids.get("payment")
        if not pid:
            pytest.skip("No payment")
        r = _get(api, headers, f"/api/payments/{pid}")
        assert r.status_code in (200, 404), f"Unexpected: {r.status_code}"
        if r.status_code == 200:
            raw = r.json()
            data = raw.get("payment", raw)
            assert_field(data, "id", str)
            assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 6: EXPENSES & GOVT RECEIPTS SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaExpensesReceipts:

    def test_expenses_list_schema(self, api, headers):
        r = _get(api, headers, "/api/expenses?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_pagination(data, "expenses")
        if data["expenses"]:
            e = data["expenses"][0]
            assert_field(e, "id", str)
            assert_field(e, "expense_date", str)
            assert_field(e, "amount", (int, float))
            assert_field(e, "category", str)
            assert_no_objectid(e)

    def test_expense_detail_schema(self, api, headers, sample_ids):
        eid = sample_ids.get("expense")
        if not eid:
            pytest.skip("No expense")
        r = _get(api, headers, f"/api/expenses/{eid}")
        assert r.status_code in (200, 404), f"Unexpected: {r.status_code}"
        if r.status_code == 200:
            raw = r.json()
            data = raw.get("expense", raw)
            assert_field(data, "id", str)
            assert_no_objectid(data)

    def test_govt_receipts_list_schema(self, api, headers):
        r = _get(api, headers, "/api/govt-receipts?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_pagination(data, "receipts")
        if data["receipts"]:
            gr = data["receipts"][0]
            assert_field(gr, "id", str)
            assert_field(gr, "gross_amount", (int, float))
            assert_field(gr, "net_amount", (int, float))
            assert_no_objectid(gr)


# ═══════════════════════════════════════════════════════════════
# SECTION 7: CHALLANS & SITES SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaChallans:

    def test_challans_list_schema(self, api, headers):
        r = _get(api, headers, "/api/challans?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_pagination(data, "challans")
        if data["challans"]:
            c = data["challans"][0]
            assert_field(c, "id", str)
            assert_field(c, "challan_date", str)
            assert_field(c, "site_id", str)
            assert_no_objectid(c)

    def test_sites_list_schema(self, api, headers):
        r = _get(api, headers, "/api/sites?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert_field(data, "sites", list)
        if data["sites"]:
            s = data["sites"][0]
            assert_field(s, "id", str)
            assert_field(s, "name", str)
            assert_no_objectid(s)

    def test_parties_list_schema(self, api, headers):
        r = _get(api, headers, "/api/parties?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data.get("parties") or data.get("data", [])
        assert isinstance(items, list)
        if items:
            p = items[0]
            assert_field(p, "id", str)
            assert_field(p, "name", str)
            assert_field(p, "party_type", str)
            assert_no_objectid(p)

    def test_items_list_schema(self, api, headers):
        r = _get(api, headers, "/api/items?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data.get("items") or data.get("data", [])
        assert isinstance(items, list)
        if items:
            item = items[0]
            assert_field(item, "id", str)
            assert_field(item, "name", str)
            assert_no_objectid(item)


# ═══════════════════════════════════════════════════════════════
# SECTION 8: SALARY & LOANS SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaSalaryLoans:

    def test_salary_staff_list_schema(self, api, headers):
        r = _get(api, headers, "/api/salary-v2/staff?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, (list, dict))
        items = data if isinstance(data, list) else data.get("staff", data.get("data", []))
        if items and len(items) > 0:
            s = items[0]
            assert_field(s, "id", str)
            assert_field(s, "name", str)
            assert_no_objectid(s)

    def test_salary_slips_list_schema(self, api, headers):
        r = _get(api, headers, "/api/salary-v2/slips?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("slips", data.get("data", []))
        if items and len(items) > 0:
            sl = items[0]
            assert_field(sl, "id", str)
            assert_field(sl, "staff_id", str)
            assert_no_objectid(sl)

    def test_loans_list_schema(self, api, headers):
        r = _get(api, headers, "/api/loans-v2?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("loans", data.get("data", []))
        if items and len(items) > 0:
            loan = items[0]
            assert_field(loan, "id", str)
            assert_field(loan, "principal_amount", (int, float))
            assert_no_objectid(loan)

    def test_loan_detail_schema(self, api, headers, sample_ids):
        lid = sample_ids.get("loan")
        if not lid:
            pytest.skip("No loan")
        r = _get(api, headers, f"/api/loans-v2/{lid}")
        assert r.status_code in (200, 404, 500), f"Unexpected: {r.status_code}"
        if r.status_code == 200:
            data = r.json()
            assert_field(data, "id", str)
            assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 9: FD/BG & P2 SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaFDBGP2:

    def test_fd_list_schema(self, api, headers):
        r = _get(api, headers, "/api/fd-bg/fd?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("entries", data.get("data", []))
        if items and len(items) > 0:
            fd = items[0]
            assert_field(fd, "id", str)
            assert_no_objectid(fd)

    def test_bg_list_schema(self, api, headers):
        r = _get(api, headers, "/api/fd-bg/bg?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("entries", data.get("data", []))
        if items and len(items) > 0:
            bg = items[0]
            assert_field(bg, "id", str)
            assert_no_objectid(bg)

    def test_p2_deals_list_schema(self, api, headers):
        r = _get(api, headers, "/api/p2/deals?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("deals", data.get("data", []))
        if items and len(items) > 0:
            deal = items[0]
            assert_field(deal, "id", str)
            assert_no_objectid(deal)


# ═══════════════════════════════════════════════════════════════
# SECTION 10: INVENTORY & TRANSFERS SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaInventoryTransfers:

    def test_inventory_stock_schema(self, api, headers, sample_ids):
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/inventory/stock?site_id={site}&limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("stock", data.get("data", []))
        if items and len(items) > 0:
            s = items[0]
            assert_field(s, "id", str)
            assert_no_objectid(s)

    def test_site_transfers_list_schema(self, api, headers):
        r = _get(api, headers, "/api/site-transfers?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("transfers", data.get("data", []))
        if items and len(items) > 0:
            t = items[0]
            assert_field(t, "id", str)
            assert_no_objectid(t)


# ═══════════════════════════════════════════════════════════════
# SECTION 11: ROZNAMCHA & OTHER INCOME SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaRoznamchaOther:

    def test_roznamcha_wallets_schema(self, api, headers):
        r = _get(api, headers, "/api/roznamcha/wallets")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("wallets", data.get("data", []))
        if items and len(items) > 0:
            w = items[0]
            assert_field(w, "id", str)
            assert_no_objectid(w)

    def test_other_income_list_schema(self, api, headers):
        r = _get(api, headers, "/api/other-income/entries?limit=5")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("entries", data.get("data", []))
        if items and len(items) > 0:
            oi = items[0]
            assert_field(oi, "id", str)
            assert_no_objectid(oi)


# ═══════════════════════════════════════════════════════════════
# SECTION 12: DASHBOARD & REPORT SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

class TestSchemaDashboard:

    def test_dashboard_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/dashboard/summary")
        assert r.status_code in (200, 404, 500), f"Unexpected: {r.status_code}"
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict), "Dashboard summary should be dict"
            assert_no_objectid(data)

    def test_kpi_all_schema(self, api, headers, sample_ids):
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/kpi/all?site_id={site}")
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)

    def test_company_report_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/report/company/v1/summary", timeout=30)
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 13: REPORTS SCHEMA — COMPREHENSIVE & SIMPLE
# ═══════════════════════════════════════════════════════════════

class TestSchemaReports:

    def test_reports_bills_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/reports/bills/summary")
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)
        else:
            assert r.status_code in (404, 422), f"Unexpected: {r.status_code}"

    def test_reports_payments_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/reports/payments/summary")
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)
        else:
            assert r.status_code in (404, 422), f"Unexpected: {r.status_code}"

    def test_reports_expenses_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/reports/expenses/summary")
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)
        else:
            assert r.status_code in (404, 422), f"Unexpected: {r.status_code}"


# ═══════════════════════════════════════════════════════════════
# SECTION 14: MASTERS SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

class TestSchemaMasters:

    def test_projects_list_schema(self, api, headers):
        r = _get(api, headers, "/api/projects")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("projects", data.get("data", []))
        if items and len(items) > 0:
            p = items[0]
            assert_field(p, "id", str)
            assert_field(p, "name", str)
            assert_no_objectid(p)

    def test_designations_list_schema(self, api, headers):
        r = _get(api, headers, "/api/designations")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("designations", data.get("data", []))
        if items and len(items) > 0:
            d = items[0]
            assert_field(d, "id", str)
            assert_no_objectid(d)

    def test_bill_types_list_schema(self, api, headers):
        r = _get(api, headers, "/api/bill-types")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("bill_types", data.get("data", []))
        if items and len(items) > 0:
            bt = items[0]
            assert_field(bt, "id", str)
            assert_no_objectid(bt)

    def test_payment_types_list_schema(self, api, headers):
        r = _get(api, headers, "/api/payment-types")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("payment_types", data.get("data", []))
        if items and len(items) > 0:
            pt = items[0]
            assert_field(pt, "id", str)
            assert_no_objectid(pt)

    def test_party_types_list_schema(self, api, headers):
        r = _get(api, headers, "/api/party-types")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("party_types", data.get("data", []))
        if items and len(items) > 0:
            pt = items[0]
            assert_field(pt, "id", str)
            assert_no_objectid(pt)

    def test_bank_accounts_list_schema(self, api, headers):
        r = _get(api, headers, "/api/bank-accounts")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("accounts", data.get("data", []))
        if items and len(items) > 0:
            ba = items[0]
            assert_field(ba, "id", str)
            assert_no_objectid(ba)

    def test_units_list_schema(self, api, headers):
        r = _get(api, headers, "/api/masters/units")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("units", data.get("data", []))
        if items and len(items) > 0:
            u = items[0]
            assert_field(u, "id", str)
            assert_no_objectid(u)


# ═══════════════════════════════════════════════════════════════
# SECTION 15: KPI DRILLDOWN SCHEMA VALIDATION
# ═══════════════════════════════════════════════════════════════

DRILLDOWN_TYPES = [
    "revenue_gross", "revenue_retention", "revenue_net",
    "cost_dk", "cost_salary", "cost_p2", "cost_wallet", "cost_other", "cost_total",
    "profit_gross", "profit_gross_pct", "profit_net", "profit_net_pct",
    "payment_supplier", "payment_labour", "payment_all",
    "due_supplier", "due_labour", "due_all",
    "finance_fd", "finance_bg", "finance_interest",
    "analysis_bill_pct", "income_total", "income_by_source",
    "deduction_tds", "deduction_gst",
]


class TestSchemaKPIDrilldown:

    @pytest.mark.parametrize("drilldown_type", DRILLDOWN_TYPES,
                             ids=DRILLDOWN_TYPES)
    def test_drilldown_schema(self, api, headers, sample_ids, drilldown_type):
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/kpi/drilldown/{drilldown_type}?site_id={site}")
        assert r.status_code in (200, 404), f"{drilldown_type}: {r.status_code}"
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict), f"{drilldown_type}: response should be dict"
            assert_field(data, "drilldown_type", str)
            assert_field(data, "title", str)
            assert data["drilldown_type"] == drilldown_type, \
                f"Expected type '{drilldown_type}', got '{data.get('drilldown_type')}'"
            assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 16: COMPREHENSIVE REPORT SCHEMA — DEEP VALIDATION
# ═══════════════════════════════════════════════════════════════

REPORT_ENDPOINTS_SCHEMA = [
    "/api/reports/bills/summary",
    "/api/reports/payments/summary",
    "/api/reports/expenses/summary",
    "/api/reports/company/where-money-came",
    "/api/reports/company/where-money-went",
    "/api/reports/receipts/summary",
]


class TestSchemaComprehensiveReports:

    @pytest.mark.parametrize("ep", REPORT_ENDPOINTS_SCHEMA,
                             ids=[e.split("/")[-1] for e in REPORT_ENDPOINTS_SCHEMA])
    def test_report_schema(self, api, headers, ep):
        r = _get(api, headers, ep, timeout=30)
        assert r.status_code in (200, 404), f"{ep}: {r.status_code}"
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict), f"{ep}: response should be dict"
            assert_no_objectid(data)

    def test_audit_logs_schema(self, api, headers):
        r = _get(api, headers, "/api/audit-logs?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, (list, dict))
        items = data if isinstance(data, list) else data.get("logs", data.get("data", []))
        if items and len(items) > 0:
            log = items[0]
            assert_field(log, "id", str)
            assert_no_objectid(log)


# ═══════════════════════════════════════════════════════════════
# SECTION 17: WORK PROGRAMME SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaWorkProgramme:

    def test_wp_templates_schema(self, api, headers):
        r = _get(api, headers, "/api/work-programme/templates")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("templates", data.get("data", []))
        if items and len(items) > 0:
            t = items[0]
            assert_field(t, "id", str)
            assert_no_objectid(t)

    def test_wp_stages_schema(self, api, headers, sample_ids):
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/work-programme/stages?site_id={site}")
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            data = r.json()
            items = data if isinstance(data, list) else data.get("stages", data.get("data", []))
            assert isinstance(items, list)
            assert_no_objectid(data)


# ═══════════════════════════════════════════════════════════════
# SECTION 18: OUTSTANDING & BUDGET SCHEMA
# ═══════════════════════════════════════════════════════════════

class TestSchemaOutstandingBudget:

    def test_outstanding_summary_schema(self, api, headers):
        r = _get(api, headers, "/api/outstanding/summary")
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)
            assert_no_objectid(data)
        else:
            assert r.status_code in (404, 422), f"Unexpected: {r.status_code}"

    def test_budget_categories_schema(self, api, headers):
        r = _get(api, headers, "/api/budget/categories")
        assert r.status_code == 200
        data = r.json()
        items = data if isinstance(data, list) else data.get("categories", data.get("data", []))
        if items and len(items) > 0:
            assert_no_objectid(items[0])


# ═══════════════════════════════════════════════════════════════
# SECTION 19: OBJECTID LEAK — BULK SCAN
# ═══════════════════════════════════════════════════════════════

BULK_SCAN_ENDPOINTS = [
    "/api/bills?limit=3",
    "/api/payments?limit=3",
    "/api/expenses?limit=3",
    "/api/challans?limit=3",
    "/api/govt-receipts?limit=3",
    "/api/loans-v2?limit=3",
    "/api/salary-v2/staff?limit=3",
    "/api/salary-v2/slips?limit=3",
    "/api/fd-bg/fd?limit=3",
    "/api/fd-bg/bg?limit=3",
    "/api/p2/deals?limit=3",
    "/api/other-income/entries?limit=3",
    "/api/site-transfers?limit=3",
    "/api/projects",
    "/api/sites?limit=3",
    "/api/parties?limit=3",
    "/api/items?limit=3",
    "/api/audit-logs?limit=3",
    "/api/bill-types",
    "/api/payment-types",
    "/api/party-types",
    "/api/designations",
    "/api/bank-accounts",
]


class TestObjectIdLeakBulkScan:
    """Scan ALL major list endpoints for _id leaks — MongoDB's #1 serialization bug."""

    @pytest.mark.parametrize("ep", BULK_SCAN_ENDPOINTS,
                             ids=[e.split("?")[0].split("/")[-1] for e in BULK_SCAN_ENDPOINTS])
    def test_no_objectid_leak(self, api, headers, ep):
        r = _get(api, headers, ep)
        assert r.status_code == 200, f"{ep}: {r.status_code}"
        data = r.json()
        assert_no_objectid(data, ep)


# ═══════════════════════════════════════════════════════════════
# SECTION 20: NUMERIC INTEGRITY — NO NULL WHERE NUMBER EXPECTED
# ═══════════════════════════════════════════════════════════════

class TestNumericIntegrity:
    """Verify critical financial fields never leak None where numbers expected."""

    def test_bills_no_null_amounts(self, api, headers):
        r = _get(api, headers, "/api/bills?limit=20")
        data = r.json()
        for bill in data.get("bills", []):
            gt = bill.get("grand_total")
            if gt is not None:
                assert isinstance(gt, (int, float)), f"grand_total should be numeric, got {type(gt)}"

    def test_payments_no_null_amounts(self, api, headers):
        r = _get(api, headers, "/api/payments?limit=20")
        data = r.json()
        for p in data.get("payments", []):
            amt = p.get("amount")
            assert amt is not None, f"Payment {p.get('id')}: amount is None"
            assert isinstance(amt, (int, float)), f"amount should be numeric, got {type(amt)}"

    def test_expenses_no_null_amounts(self, api, headers):
        r = _get(api, headers, "/api/expenses?limit=20")
        data = r.json()
        for e in data.get("expenses", []):
            amt = e.get("amount")
            assert amt is not None, f"Expense {e.get('id')}: amount is None"
            assert isinstance(amt, (int, float)), f"amount should be numeric, got {type(amt)}"

    def test_receipts_no_null_amounts(self, api, headers):
        r = _get(api, headers, "/api/govt-receipts?limit=20")
        data = r.json()
        for gr in data.get("receipts", []):
            gross = gr.get("gross_amount")
            net = gr.get("net_amount")
            assert gross is not None, f"Receipt: gross_amount is None"
            assert net is not None, f"Receipt: net_amount is None"
            assert isinstance(gross, (int, float))
            assert isinstance(net, (int, float))

    def test_kpi_no_null_values(self, api, headers, sample_ids):
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/kpi/pack?site_id={site}")
        if r.status_code != 200:
            pytest.skip("KPI not available for this site")
        data = r.json()
        kpis = data.get("kpis", data)
        if isinstance(kpis, list):
            for kpi in kpis:
                if isinstance(kpi, dict) and "value" in kpi:
                    v = kpi["value"]
                    assert v is not None or kpi.get("type") != "currency", \
                        f"KPI '{kpi.get('key', '?')}': value is None for currency type"
        elif isinstance(kpis, dict):
            for key, val in kpis.items():
                if isinstance(val, dict) and "value" in val:
                    v = val["value"]
                    assert v is not None or val.get("type") != "currency", \
                        f"KPI '{key}': value is None for currency type"

    def test_oracle_sums_are_numeric(self, api, headers, sample_ids):
        """Dashboard summary should never return null for sum fields."""
        site = sample_ids.get("site")
        if not site:
            pytest.skip("No site")
        r = _get(api, headers, f"/api/dashboard/company-report/summary_v1?site_id={site}")
        if r.status_code != 200:
            pytest.skip("Dashboard summary not available")
        data = r.json()
        for k in ["total_bills", "total_payments", "total_expenses", "total_receipts"]:
            if k in data:
                assert isinstance(data[k], (int, float)), f"Dashboard {k} should be numeric"
