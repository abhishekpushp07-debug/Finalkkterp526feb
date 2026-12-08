"""
Test Suite: Stage 2 (Virtualization) & Stage 3 (Pagination)
Tests pagination for /api/parties and /api/items endpoints
Tests performance middleware headers (X-Request-Id, Server-Timing)

Features tested:
1. Login authentication
2. /api/parties pagination with page, limit, search params
3. /api/items pagination with page, limit, search params  
4. Performance middleware headers
5. Pagination response format validation
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    BASE_URL = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

# Test credentials
COMPANY_CODE = "5524"
PHONE = "7004186276"


class TestAuthentication:
    """Authentication tests - must pass before other tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token for test session"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "token" in data, "No token in login response"
        return data["token"]
    
    def test_login_success(self, auth_token):
        """Test login with valid credentials returns token"""
        assert auth_token is not None
        assert len(auth_token) > 20
        print(f"✓ Login successful, token received")


class TestPartiesPagination:
    """Tests for /api/parties pagination endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_parties_default_pagination(self, auth_headers):
        """Test /api/parties returns paginated response with default params"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        # Verify pagination response format
        assert "parties" in data, "Missing 'parties' key"
        assert "total" in data, "Missing 'total' key"
        assert "page" in data, "Missing 'page' key"
        assert "limit" in data, "Missing 'limit' key"
        assert "has_more" in data, "Missing 'has_more' key"
        assert "pages" in data, "Missing 'pages' key"
        
        # Verify default values
        assert data["page"] == 1, f"Default page should be 1, got {data['page']}"
        assert data["limit"] == 50, f"Default limit should be 50, got {data['limit']}"
        assert isinstance(data["parties"], list)
        assert isinstance(data["total"], int)
        assert isinstance(data["has_more"], bool)
        print(f"✓ Parties default pagination: total={data['total']}, page={data['page']}, limit={data['limit']}")
    
    def test_parties_custom_page_limit(self, auth_headers):
        """Test /api/parties with custom page and limit params"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"page": 1, "limit": 50},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 50
        assert len(data["parties"]) <= 50
        print(f"✓ Parties custom pagination: page=1, limit=50, returned={len(data['parties'])}")
    
    def test_parties_search_param(self, auth_headers):
        """Test /api/parties with search parameter"""
        # Search for 'sunny' as mentioned in test data
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"search": "sunny"},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "parties" in data
        assert "total" in data
        # Search should filter results
        for party in data["parties"]:
            assert "sunny" in party.get("name", "").lower(), f"Party name doesn't match search: {party.get('name')}"
        print(f"✓ Parties search 'sunny': found {len(data['parties'])} results, total={data['total']}")
    
    def test_parties_limit_200(self, auth_headers):
        """Test /api/parties with limit=200 (max limit for dropdowns)"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["limit"] == 200, f"Limit should be 200, got {data['limit']}"
        assert len(data["parties"]) <= 200
        print(f"✓ Parties limit=200: returned={len(data['parties'])}, limit={data['limit']}")
    
    def test_parties_limit_exceeds_max(self, auth_headers):
        """Test /api/parties with limit > 200 gets capped to 200"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"limit": 500},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        # Backend should cap limit to 200 (MAX_LIMIT)
        assert data["limit"] == 200, f"Limit should be capped to 200, got {data['limit']}"
        print(f"✓ Parties limit=500 capped to 200: limit={data['limit']}")
    
    def test_parties_with_party_type(self, auth_headers):
        """Test /api/parties filtered by party_type"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"party_type": "supplier", "limit": 50},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        for party in data["parties"]:
            assert party.get("party_type") == "supplier"
        print(f"✓ Parties party_type=supplier: found {len(data['parties'])}")
    
    def test_parties_staff_type_for_wallet(self, auth_headers):
        """Test /api/parties with party_type=staff and limit=200 (WalletSetupPage pattern)"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"party_type": "staff", "limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["limit"] == 200
        for party in data["parties"]:
            assert party.get("party_type") == "staff"
        print(f"✓ Parties staff with limit=200: found {len(data['parties'])}")


class TestItemsPagination:
    """Tests for /api/items pagination endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_items_default_pagination(self, auth_headers):
        """Test /api/items returns paginated response with default params"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        # Verify pagination response format
        assert "items" in data, "Missing 'items' key"
        assert "total" in data, "Missing 'total' key"
        assert "page" in data, "Missing 'page' key"
        assert "limit" in data, "Missing 'limit' key"
        assert "has_more" in data, "Missing 'has_more' key"
        assert "pages" in data, "Missing 'pages' key"
        
        # Verify default values
        assert data["page"] == 1
        assert data["limit"] == 50
        print(f"✓ Items default pagination: total={data['total']}, page={data['page']}, limit={data['limit']}")
    
    def test_items_custom_page_limit(self, auth_headers):
        """Test /api/items with custom page and limit params"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            params={"page": 1, "limit": 50},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 50
        print(f"✓ Items custom pagination: page=1, limit=50, returned={len(data['items'])}")
    
    def test_items_search_param(self, auth_headers):
        """Test /api/items with search parameter"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            params={"search": "cement"},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "items" in data
        # Search is case-insensitive on name_lower field
        print(f"✓ Items search 'cement': found {len(data['items'])} results, total={data['total']}")
    
    def test_items_limit_200(self, auth_headers):
        """Test /api/items with limit=200 (max limit for dropdowns)"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            params={"limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["limit"] == 200
        print(f"✓ Items limit=200: returned={len(data['items'])}, limit={data['limit']}")
    
    def test_items_with_category(self, auth_headers):
        """Test /api/items filtered by category"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            params={"category": "Cement", "limit": 50},
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        for item in data["items"]:
            assert item.get("category") == "Cement"
        print(f"✓ Items category=Cement: found {len(data['items'])}")


class TestPerformanceMiddleware:
    """Tests for performance middleware headers"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_x_request_id_header(self, auth_headers):
        """Test X-Request-Id header is present on API responses"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        # Check for X-Request-Id header
        x_request_id = response.headers.get("X-Request-Id")
        assert x_request_id is not None, "Missing X-Request-Id header"
        assert len(x_request_id) == 8, f"X-Request-Id should be 8 chars, got {len(x_request_id)}"
        print(f"✓ X-Request-Id header present: {x_request_id}")
    
    def test_server_timing_header(self, auth_headers):
        """Test Server-Timing header is present on API responses"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        # Check for Server-Timing header
        server_timing = response.headers.get("Server-Timing")
        assert server_timing is not None, "Missing Server-Timing header"
        assert "total;dur=" in server_timing, f"Server-Timing format incorrect: {server_timing}"
        print(f"✓ Server-Timing header present: {server_timing}")
    
    def test_perf_headers_on_items(self, auth_headers):
        """Test perf headers on /api/items endpoint"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        x_request_id = response.headers.get("X-Request-Id")
        server_timing = response.headers.get("Server-Timing")
        
        assert x_request_id is not None, "Missing X-Request-Id on /api/items"
        assert server_timing is not None, "Missing Server-Timing on /api/items"
        print(f"✓ Perf headers on /api/items: X-Request-Id={x_request_id}, Server-Timing={server_timing}")


class TestDropdownCallers:
    """Tests for pages that call parties/items with limit=200 for dropdowns"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_simple_reports_parties_pattern(self, auth_headers):
        """Test pattern used by SimpleReportsPage: getParties with limit=200"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 200
        assert "parties" in data
        print(f"✓ SimpleReportsPage pattern: parties with limit=200, got {len(data['parties'])}")
    
    def test_simple_reports_items_pattern(self, auth_headers):
        """Test pattern used by SimpleReportsPage: getItems with limit=200"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            params={"limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 200
        assert "items" in data
        print(f"✓ SimpleReportsPage pattern: items with limit=200, got {len(data['items'])}")
    
    def test_inventory_reports_supplier_pattern(self, auth_headers):
        """Test pattern used by InventoryReportsNewPage: parties with party_type=supplier, limit=200"""
        response = requests.get(
            f"{BASE_URL}/api/parties",
            params={"party_type": "supplier", "limit": 200},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 200
        for party in data["parties"]:
            assert party.get("party_type") == "supplier"
        print(f"✓ InventoryReportsPage pattern: supplier parties with limit=200, got {len(data['parties'])}")
    
    def test_mappings_page_pattern(self, auth_headers):
        """Test pattern used by MappingsPage: items and suppliers with limit=200"""
        # Items
        items_resp = requests.get(
            f"{BASE_URL}/api/items",
            params={"limit": 200},
            headers=auth_headers
        )
        assert items_resp.status_code == 200
        items_data = items_resp.json()
        
        # Suppliers
        suppliers_resp = requests.get(
            f"{BASE_URL}/api/parties",
            params={"party_type": "supplier", "limit": 200},
            headers=auth_headers
        )
        assert suppliers_resp.status_code == 200
        suppliers_data = suppliers_resp.json()
        
        print(f"✓ MappingsPage pattern: items={len(items_data['items'])}, suppliers={len(suppliers_data['parties'])}")


class TestHealthAndDashboard:
    """Tests for health check and dashboard endpoints"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_health_check(self):
        """Test /api/health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print(f"✓ Health check passed: {data}")
    
    def test_dashboard_stats(self, auth_headers):
        """Test /api/dashboard/stats endpoint"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Dashboard should return stats
        assert isinstance(data, dict)
        print(f"✓ Dashboard stats returned: {list(data.keys())[:5]}...")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
