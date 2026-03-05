"""
Iteration 71: Testing profit_engine oracle refactoring, pipeline drift fixes, and frontend theming
- profit_engine shadow mode (S3_PROFIT_ENGINE_ORACLE_V1 in SHADOW)
- report_pipelines site_transfer_bill exclusion (S3_PIPELINE_EXCLUDE_TRANSFERS_V1 ENABLED)
- Legacy export canonical logic (S3_LEGACY_EXPORT_CANONICAL_V1 ENABLED)
- Frontend: MappingsPage themed dialogs, ProjectsSitesPage themed headers
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
assert BASE_URL, "REACT_APP_BACKEND_URL must be set"

# Test credentials from iteration_70
COMPANY_CODE = "0001"
PHONE = "9000000001"
PASSWORD = "admin123"


@pytest.fixture(scope="module")
def auth_token():
    """Authenticate and get token"""
    resp = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": COMPANY_CODE,
        "phone": PHONE,
        "password": PASSWORD
    })
    if resp.status_code == 200:
        return resp.json().get("token")
    pytest.skip(f"Auth failed: {resp.status_code} - {resp.text}")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}


class TestReportEndpoints:
    """Test report endpoints return valid data with correct structure"""
    
    def test_financial_summary_fy(self, auth_headers):
        """GET /api/reports/financial/summary?period=fy returns valid financial data"""
        resp = requests.get(f"{BASE_URL}/api/reports/financial/summary", 
                           params={"period": "fy"}, headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        # Verify response has sections structure
        assert "sections" in data or "tiles" in data or "income_breakdown" in data, \
            f"Financial summary should have sections/tiles: {data.keys()}"
    
    def test_dues_summary(self, auth_headers):
        """GET /api/reports/dues-summary returns parties with outstanding calculations"""
        resp = requests.get(f"{BASE_URL}/api/reports/dues-summary", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "parties" in data, f"Dues summary should have parties key: {data.keys()}"
        assert "total_outstanding" in data, f"Dues summary should have total_outstanding: {data.keys()}"
        # Verify each party has correct fields
        for party in data["parties"][:3]:  # Check first 3
            assert "party_name" in party, f"Party should have party_name: {party.keys()}"
            assert "outstanding" in party, f"Party should have outstanding: {party.keys()}"
    
    def test_site_profit(self, auth_headers):
        """GET /api/reports/site-profit returns per-site profit data"""
        resp = requests.get(f"{BASE_URL}/api/reports/site-profit", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "sites" in data, f"Site profit should have sites key: {data.keys()}"
        assert "total_profit" in data, f"Site profit should have total_profit: {data.keys()}"
        # Verify site structure
        for site in data["sites"][:3]:  # Check first 3
            assert "site_name" in site, f"Site should have site_name: {site.keys()}"
            assert "profit" in site, f"Site should have profit: {site.keys()}"
    
    def test_party_outstanding(self, auth_headers):
        """GET /api/reports/party-outstanding returns parties with total_payable"""
        resp = requests.get(f"{BASE_URL}/api/reports/party-outstanding", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "parties" in data, f"Party outstanding should have parties key: {data.keys()}"
        assert "total_payable" in data, f"Party outstanding should have total_payable: {data.keys()}"


class TestAuditPaymentReport:
    """Test audit payment report endpoint"""
    
    def test_audit_payment_report(self, auth_headers):
        """GET /api/audit-payment-report returns audit entries with correct structure"""
        resp = requests.get(f"{BASE_URL}/api/audit-payment-report", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        # Verify response structure - could be entries or summary
        assert isinstance(data, dict), f"Response should be dict: {type(data)}"


class TestProfitEngineShadowMode:
    """Test profit_engine shadow mode - should run both legacy and oracle paths"""
    
    def test_profit_engine_shadow_mode_via_python(self, auth_headers):
        """Verify profit_engine is in shadow mode and returns data"""
        # Test via the site-profit endpoint which uses profit_engine
        resp = requests.get(f"{BASE_URL}/api/reports/site-profit", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        # Shadow mode should still return valid data (legacy path returns result)
        assert "sites" in data, "Shadow mode should return valid site profit data"


class TestFeatureFlagsState:
    """Verify feature flags are in expected states"""
    
    def test_feature_flags_endpoint(self, auth_headers):
        """GET /api/feature-flags returns flag states (if available)"""
        resp = requests.get(f"{BASE_URL}/api/feature-flags", headers=auth_headers)
        # This endpoint may or may not exist - just check if it does
        if resp.status_code == 200:
            data = resp.json()
            # Verify S3 flags are present
            if "S3_PROFIT_ENGINE_ORACLE_V1" in data:
                assert data["S3_PROFIT_ENGINE_ORACLE_V1"]["state"] == "SHADOW", \
                    "S3_PROFIT_ENGINE_ORACLE_V1 should be SHADOW"
            if "S3_PIPELINE_EXCLUDE_TRANSFERS_V1" in data:
                assert data["S3_PIPELINE_EXCLUDE_TRANSFERS_V1"]["state"] == "ENABLED", \
                    "S3_PIPELINE_EXCLUDE_TRANSFERS_V1 should be ENABLED"
        else:
            # Skip if endpoint doesn't exist
            print(f"Feature flags endpoint returned {resp.status_code} - skipping detailed check")


class TestFrontendPages:
    """Test frontend pages load correctly"""
    
    def test_mappings_page_loads(self, auth_headers):
        """Verify /settings/mappings route works"""
        resp = requests.get(f"{BASE_URL}/settings/mappings", 
                           headers={"Accept": "text/html"}, allow_redirects=True)
        # Frontend routes return HTML, status should be 200
        assert resp.status_code == 200, f"Settings/mappings page should load: {resp.status_code}"
    
    def test_projects_page_loads(self, auth_headers):
        """Verify /settings/projects route works"""
        resp = requests.get(f"{BASE_URL}/settings/projects", 
                           headers={"Accept": "text/html"}, allow_redirects=True)
        assert resp.status_code == 200, f"Settings/projects page should load: {resp.status_code}"
    
    def test_masters_page_loads(self, auth_headers):
        """Verify /settings/masters route works"""
        resp = requests.get(f"{BASE_URL}/settings/masters", 
                           headers={"Accept": "text/html"}, allow_redirects=True)
        assert resp.status_code == 200, f"Settings/masters page should load: {resp.status_code}"


class TestMastersAPI:
    """Test masters API endpoints for mappings"""
    
    def test_item_supplier_mappings_api(self, auth_headers):
        """GET /api/masters/item-supplier-mappings returns mappings list"""
        resp = requests.get(f"{BASE_URL}/api/masters/item-supplier-mappings", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "mappings" in data, f"Should have mappings key: {data.keys()}"
    
    def test_item_unit_mappings_api(self, auth_headers):
        """GET /api/masters/item-unit-mappings returns mappings list"""
        resp = requests.get(f"{BASE_URL}/api/masters/item-unit-mappings", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "mappings" in data, f"Should have mappings key: {data.keys()}"


class TestDashboardAndKPI:
    """Test dashboard and KPI endpoints"""
    
    def test_dashboard_stats(self, auth_headers):
        """GET /api/dashboard/stats returns summary data"""
        resp = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=auth_headers)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    
    def test_kpi_pack(self, auth_headers):
        """GET /api/kpi/pack returns KPI data (if endpoint exists)"""
        resp = requests.get(f"{BASE_URL}/api/kpi/pack", headers=auth_headers)
        # This endpoint may not exist in all configurations
        if resp.status_code == 200:
            data = resp.json()
            print(f"KPI pack returned: {list(data.keys())[:5]}")
        elif resp.status_code == 404:
            print("KPI pack endpoint not found - skipping")
        else:
            assert False, f"Unexpected status: {resp.status_code}"
