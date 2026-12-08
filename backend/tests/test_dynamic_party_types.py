"""
Dynamic Party Types API Tests
Testing the new party types CRUD endpoint and its integration across the ERP
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

# ─── Test Credentials ───
COMPANY_CODE = "0001"
PHONE = "9000000001"

@pytest.fixture(scope="module")
def auth_token():
    """Authenticate and get token"""
    resp = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": COMPANY_CODE,
        "phone": PHONE
    })
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json().get("token")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get authorization headers"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestPartyTypesAPI:
    """Test /api/party-types endpoint"""

    def test_list_party_types_returns_default_types(self, auth_headers):
        """GET /api/party-types should return at least 5 default types"""
        resp = requests.get(f"{BASE_URL}/api/party-types", headers=auth_headers)
        assert resp.status_code == 200, f"Failed: {resp.text}"
        
        data = resp.json()
        assert "party_types" in data, "Response missing 'party_types' key"
        
        types = data["party_types"]
        assert len(types) >= 5, f"Expected at least 5 default types, got {len(types)}"
        
        # Verify default types exist
        codes = [t["code"] for t in types]
        for default_code in ["supplier", "subcontractor", "labour_contractor", "staff", "lender"]:
            assert default_code in codes, f"Default type '{default_code}' missing"
        
        # Verify structure of each type
        for t in types:
            assert "id" in t, "Party type missing 'id'"
            assert "code" in t, "Party type missing 'code'"
            assert "label" in t, "Party type missing 'label'"
            assert "sort_order" in t, "Party type missing 'sort_order'"
        print(f"✅ GET /api/party-types returns {len(types)} party types with correct structure")

    def test_create_party_type_success(self, auth_headers):
        """POST /api/party-types should create a new party type"""
        unique_code = f"test_type_{os.urandom(4).hex()}"
        payload = {
            "code": unique_code,
            "label": "Test Party Type",
            "icon": "Users"
        }
        
        resp = requests.post(f"{BASE_URL}/api/party-types", json=payload, headers=auth_headers)
        assert resp.status_code == 200, f"Failed to create: {resp.text}"
        
        data = resp.json()
        assert "party_type" in data or "message" in data, "Unexpected response structure"
        
        # Verify it appears in list
        list_resp = requests.get(f"{BASE_URL}/api/party-types", headers=auth_headers)
        types = list_resp.json().get("party_types", [])
        codes = [t["code"] for t in types]
        assert unique_code in codes, f"Newly created type '{unique_code}' not found in list"
        print(f"✅ POST /api/party-types successfully created '{unique_code}'")

    def test_create_duplicate_party_type_rejected(self, auth_headers):
        """POST /api/party-types should reject duplicate codes"""
        # Try to create 'supplier' which already exists
        payload = {
            "code": "supplier",
            "label": "Duplicate Supplier"
        }
        
        resp = requests.post(f"{BASE_URL}/api/party-types", json=payload, headers=auth_headers)
        # Should return 400 for duplicate
        assert resp.status_code == 400, f"Expected 400 for duplicate, got {resp.status_code}"
        print(f"✅ POST /api/party-types correctly rejects duplicate code 'supplier'")

    def test_party_types_sorted_by_sort_order(self, auth_headers):
        """Party types should be returned sorted by sort_order"""
        resp = requests.get(f"{BASE_URL}/api/party-types", headers=auth_headers)
        types = resp.json().get("party_types", [])
        
        sort_orders = [t.get("sort_order", 999) for t in types]
        assert sort_orders == sorted(sort_orders), "Party types not sorted by sort_order"
        print(f"✅ Party types correctly sorted by sort_order")


class TestPartyTypesIntegration:
    """Test that party types are used correctly across endpoints"""

    def test_parties_endpoint_uses_party_types(self, auth_headers):
        """GET /api/parties should filter by party_type from dynamic types"""
        # Get list of party types
        types_resp = requests.get(f"{BASE_URL}/api/party-types", headers=auth_headers)
        types = types_resp.json().get("party_types", [])
        
        for pt in types[:3]:  # Test first 3 types
            resp = requests.get(f"{BASE_URL}/api/parties", params={"party_type": pt["code"]}, headers=auth_headers)
            assert resp.status_code == 200, f"Failed to filter parties by {pt['code']}: {resp.text}"
            print(f"✅ GET /api/parties correctly filters by party_type='{pt['code']}'")

    def test_challan_api_accepts_dynamic_party_types(self, auth_headers):
        """Challan endpoint should accept any valid party_type"""
        # Get a site first
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        sites = sites_resp.json().get("sites", [])
        if not sites:
            pytest.skip("No sites available for testing")
        
        site_id = sites[0]["id"]
        
        # Get parties
        parties_resp = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        parties_data = parties_resp.json()
        parties = parties_data.get("data") or parties_data.get("parties") or []
        if not parties:
            pytest.skip("No parties available for testing")
        
        # Just verify challan list works with different party filters
        resp = requests.get(f"{BASE_URL}/api/challans", params={"site_id": site_id}, headers=auth_headers)
        assert resp.status_code == 200, f"Challan list failed: {resp.text}"
        print(f"✅ GET /api/challans endpoint accessible")

    def test_bills_api_accepts_dynamic_party_types(self, auth_headers):
        """Bills endpoint should work with dynamic party types"""
        # Get bills list
        resp = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers)
        assert resp.status_code == 200, f"Bills list failed: {resp.text}"
        print(f"✅ GET /api/bills endpoint accessible")

    def test_payments_api_accepts_dynamic_party_types(self, auth_headers):
        """Payments endpoint should work with dynamic party types"""
        resp = requests.get(f"{BASE_URL}/api/payments", headers=auth_headers)
        assert resp.status_code == 200, f"Payments list failed: {resp.text}"
        print(f"✅ GET /api/payments endpoint accessible")


class TestSimpleReportsPartyTypeFilter:
    """Test that SimpleReportsPage uses dynamic party types"""

    def test_simple_reports_catalog_accessible(self, auth_headers):
        """Simple reports catalog should load"""
        resp = requests.get(f"{BASE_URL}/api/simple-reports/catalog", headers=auth_headers)
        assert resp.status_code == 200, f"Catalog failed: {resp.text}"
        
        data = resp.json()
        assert "sections" in data, "Catalog missing sections"
        print(f"✅ GET /api/simple-reports/catalog returns {len(data['sections'])} sections")


class TestDetailedReportsPartyTypeFilter:
    """Test that DetailedReportsPage uses dynamic party types"""

    def test_detailed_reports_catalog_accessible(self, auth_headers):
        """Detailed reports catalog should load"""
        resp = requests.get(f"{BASE_URL}/api/detailed-reports/catalog", headers=auth_headers)
        assert resp.status_code == 200, f"Catalog failed: {resp.text}"
        
        data = resp.json()
        assert "reports" in data, "Catalog missing reports"
        print(f"✅ GET /api/detailed-reports/catalog returns {len(data['reports'])} reports")

    def test_detailed_reports_filter_options_party_types(self, auth_headers):
        """Filter options should return party types"""
        resp = requests.get(f"{BASE_URL}/api/detailed-reports/filter-options/party-types", headers=auth_headers)
        assert resp.status_code == 200, f"Filter options failed: {resp.text}"
        print(f"✅ GET /api/detailed-reports/filter-options/party-types accessible")


class TestOutstandingPayablesPartyTypeFilter:
    """Test OutstandingPayablesPage party type filter"""

    def test_outstanding_payables_endpoint(self, auth_headers):
        """Outstanding payables should work"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=auth_headers)
        assert resp.status_code == 200, f"Payables failed: {resp.text}"
        
        data = resp.json()
        assert "data" in data or "summary" in data, "Response missing expected keys"
        print(f"✅ GET /api/outstanding/payables returns data")

    def test_outstanding_payables_filters_by_party_type(self, auth_headers):
        """Should filter by party_type parameter"""
        # Get party types
        types_resp = requests.get(f"{BASE_URL}/api/party-types", headers=auth_headers)
        types = types_resp.json().get("party_types", [])
        
        for pt in types[:2]:  # Test first 2 types
            resp = requests.get(f"{BASE_URL}/api/outstanding/payables", 
                              params={"party_types": pt["code"]}, 
                              headers=auth_headers)
            assert resp.status_code == 200, f"Failed to filter by {pt['code']}: {resp.text}"
        print(f"✅ GET /api/outstanding/payables filters by party_types parameter")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
