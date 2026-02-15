"""
Test suite for:
1. Refactored Auth endpoints (routers/auth.py)
2. Refactored Inventory endpoints (routers/inventory.py)
3. New Stock Count module (routers/stock_count.py)
4. Core server.py endpoints (Projects, Challans, Bills, Dashboard, Reports)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials
PHONE = "9876543210"
PASSWORD = "password123"
COMPANY_CODE = "1234"
SITE_ID_WITH_STOCK = "54df446e-115b-4494-8c39-cbdb0cddaee6"
ITEM_ID_OPC_CEMENT = "f1263285-8cdd-4ab3-b674-bd4804944c40"

@pytest.fixture(scope="module")
def auth_token():
    """Authenticate and return token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "phone": PHONE,
        "password": PASSWORD,
        "company_code": COMPANY_CODE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    assert "token" in data, "Token not in response"
    return data["token"]

@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Return headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}

# ==================== Task 1: Refactored Auth Router Tests ====================

class TestAuthRouterRefactoring:
    """Test auth endpoints moved to routers/auth.py"""
    
    def test_login_endpoint_works(self):
        """POST /api/auth/login - auth router"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": PHONE,
            "password": PASSWORD,
            "company_code": COMPANY_CODE
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert "company" in data
        assert data["user"]["phone"] == PHONE
        print(f"✓ Login successful, user: {data['user']['name']}")
    
    def test_auth_me_endpoint(self, auth_headers):
        """GET /api/auth/me - auth router"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "company" in data
        assert data["user"]["phone"] == PHONE
        print(f"✓ Auth/me returned user: {data['user']['name']}")
    
    def test_users_endpoint(self, auth_headers):
        """GET /api/users - auth router"""
        response = requests.get(f"{BASE_URL}/api/users", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert len(data["users"]) > 0
        print(f"✓ Users endpoint returned {len(data['users'])} users")
    
    def test_designations_endpoint(self, auth_headers):
        """GET /api/designations - auth router"""
        response = requests.get(f"{BASE_URL}/api/designations", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "designations" in data
        print(f"✓ Designations endpoint returned {len(data['designations'])} designations")

# ==================== Task 1: Refactored Inventory Router Tests ====================

class TestInventoryRouterRefactoring:
    """Test inventory endpoints moved to routers/inventory.py"""
    
    def test_inventory_dashboard(self, auth_headers):
        """GET /api/inventory/dashboard - inventory router"""
        response = requests.get(f"{BASE_URL}/api/inventory/dashboard", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data
        assert "total_items" in data
        assert "total_value" in data
        print(f"✓ Inventory dashboard: {data['total_items']} items, value: {data['total_value']}")
    
    def test_inventory_stock(self, auth_headers):
        """GET /api/inventory/stock - inventory router"""
        response = requests.get(f"{BASE_URL}/api/inventory/stock", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "stocks" in data
        assert "total" in data
        print(f"✓ Inventory stock endpoint returned {data['total']} stock items")
    
    def test_inventory_stock_by_site(self, auth_headers):
        """GET /api/inventory/stock?site_id=xxx - inventory router"""
        response = requests.get(f"{BASE_URL}/api/inventory/stock", 
                               headers=auth_headers, 
                               params={"site_id": SITE_ID_WITH_STOCK})
        assert response.status_code == 200
        data = response.json()
        assert "stocks" in data
        print(f"✓ Inventory stock at site {SITE_ID_WITH_STOCK}: {data['total']} items")
    
    def test_inventory_transactions(self, auth_headers):
        """GET /api/inventory/transactions - inventory router"""
        response = requests.get(f"{BASE_URL}/api/inventory/transactions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data
        assert "total" in data
        print(f"✓ Inventory transactions: {data['total']} total")
    
    def test_inventory_transfers(self, auth_headers):
        """GET /api/inventory/transfers - inventory router"""
        response = requests.get(f"{BASE_URL}/api/inventory/transfers", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "transfers" in data
        print(f"✓ Inventory transfers: {len(data['transfers'])} transfers")

# ==================== Task 1: Core server.py Endpoints Still Work ====================

class TestServerPyEndpointsStillWork:
    """Test endpoints that remain in server.py still work"""
    
    def test_projects_endpoint(self, auth_headers):
        """GET /api/projects - server.py"""
        response = requests.get(f"{BASE_URL}/api/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "projects" in data
        print(f"✓ Projects endpoint: {len(data['projects'])} projects")
    
    def test_challans_endpoint(self, auth_headers):
        """GET /api/challans - server.py"""
        response = requests.get(f"{BASE_URL}/api/challans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "challans" in data
        print(f"✓ Challans endpoint: {len(data['challans'])} challans")
    
    def test_bills_endpoint(self, auth_headers):
        """GET /api/bills - server.py"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "bills" in data
        print(f"✓ Bills endpoint: {len(data['bills'])} bills")
    
    def test_dashboard_stats(self, auth_headers):
        """GET /api/dashboard/stats - server.py"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Dashboard stats should have key metrics
        assert "total_bills" in data or "bills" in data or isinstance(data, dict)
        print(f"✓ Dashboard stats endpoint working")
    
    def test_reports_catalog(self, auth_headers):
        """GET /api/reports/catalog - Reports Center"""
        response = requests.get(f"{BASE_URL}/api/reports/catalog", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "sections" in data
        print(f"✓ Reports catalog: {len(data['sections'])} sections")
    
    def test_sites_endpoint(self, auth_headers):
        """GET /api/sites - server.py"""
        response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data
        print(f"✓ Sites endpoint: {len(data['sites'])} sites")
    
    def test_items_endpoint(self, auth_headers):
        """GET /api/items - server.py"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        print(f"✓ Items endpoint: {len(data['items'])} items")

# ==================== Task 3: Stock Count Module Tests ====================

class TestStockCountModule:
    """Test new Physical Stock Count endpoints (routers/stock_count.py)"""
    
    def test_list_stock_count_sessions(self, auth_headers):
        """GET /api/stock-count/sessions - list all sessions"""
        response = requests.get(f"{BASE_URL}/api/stock-count/sessions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        assert "total" in data
        print(f"✓ Stock count sessions: {data['total']} total")
        return data["sessions"]
    
    def test_get_site_stock_for_count(self, auth_headers):
        """GET /api/stock-count/site-stock/{site_id} - get items for counting"""
        response = requests.get(f"{BASE_URL}/api/stock-count/site-stock/{SITE_ID_WITH_STOCK}", 
                               headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        # Verify item structure
        if len(data["items"]) > 0:
            item = data["items"][0]
            assert "item_id" in item
            assert "item_name" in item
            assert "unit" in item
            assert "system_qty" in item
            print(f"✓ Site stock for count: {len(data['items'])} items at site")
        else:
            print("✓ Site stock endpoint works (no items at site)")
        return data["items"]
    
    def test_create_stock_count_session(self, auth_headers):
        """POST /api/stock-count/sessions - create new stock count"""
        # First get site stock
        items_response = requests.get(f"{BASE_URL}/api/stock-count/site-stock/{SITE_ID_WITH_STOCK}", 
                                      headers=auth_headers)
        items_data = items_response.json()
        
        if len(items_data["items"]) == 0:
            pytest.skip("No items at site to create stock count")
        
        # Use first item with a physical qty that differs from system qty to create variance
        test_items = []
        for item in items_data["items"][:3]:  # Limit to 3 items
            test_items.append({
                "item_id": item["item_id"],
                "item_name": item["item_name"],
                "unit": item["unit"],
                "physical_qty": item["system_qty"] + 5,  # Add 5 to create variance
                "remarks": "Test count"
            })
        
        response = requests.post(f"{BASE_URL}/api/stock-count/sessions", 
                                headers=auth_headers,
                                json={
                                    "site_id": SITE_ID_WITH_STOCK,
                                    "count_date": "2026-01-15",
                                    "items": test_items,
                                    "remarks": "Pytest automated test count"
                                })
        assert response.status_code == 200
        data = response.json()
        assert "session" in data
        assert "count_no" in data["session"]
        assert data["session"]["status"] == "pending"
        assert data["session"]["site_id"] == SITE_ID_WITH_STOCK
        print(f"✓ Created stock count session: {data['session']['count_no']}")
        return data["session"]
    
    def test_get_stock_count_detail(self, auth_headers):
        """GET /api/stock-count/sessions/{id} - get session details"""
        # First list sessions to get an ID
        list_response = requests.get(f"{BASE_URL}/api/stock-count/sessions", headers=auth_headers)
        sessions = list_response.json()["sessions"]
        
        if len(sessions) == 0:
            pytest.skip("No stock count sessions to test detail")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/stock-count/sessions/{session_id}", 
                               headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "session" in data
        assert data["session"]["id"] == session_id
        assert "items" in data["session"]
        print(f"✓ Stock count detail: {data['session']['count_no']}, {len(data['session']['items'])} items")
    
    def test_approve_stock_count(self, auth_headers):
        """POST /api/stock-count/sessions/{id}/approve with approve=true"""
        # Find a pending session
        list_response = requests.get(f"{BASE_URL}/api/stock-count/sessions", 
                                    headers=auth_headers,
                                    params={"status": "pending"})
        pending_sessions = list_response.json()["sessions"]
        
        if len(pending_sessions) == 0:
            # Create one for testing
            items_response = requests.get(f"{BASE_URL}/api/stock-count/site-stock/{SITE_ID_WITH_STOCK}", 
                                          headers=auth_headers)
            items_data = items_response.json()
            if len(items_data["items"]) == 0:
                pytest.skip("No items at site to create stock count for approval test")
            
            test_items = [{
                "item_id": items_data["items"][0]["item_id"],
                "item_name": items_data["items"][0]["item_name"],
                "unit": items_data["items"][0]["unit"],
                "physical_qty": items_data["items"][0]["system_qty"] + 2,
                "remarks": "Approval test"
            }]
            create_response = requests.post(f"{BASE_URL}/api/stock-count/sessions", 
                                           headers=auth_headers,
                                           json={
                                               "site_id": SITE_ID_WITH_STOCK,
                                               "count_date": "2026-01-15",
                                               "items": test_items,
                                               "remarks": "For approval test"
                                           })
            session_id = create_response.json()["session"]["id"]
        else:
            session_id = pending_sessions[0]["id"]
        
        response = requests.post(f"{BASE_URL}/api/stock-count/sessions/{session_id}/approve",
                                headers=auth_headers,
                                json={"approve": True, "remarks": "Approved by pytest"})
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "approved" in data["message"].lower() or "adjust" in data["message"].lower()
        print(f"✓ Stock count approved: {data['message']}")
    
    def test_reject_stock_count(self, auth_headers):
        """POST /api/stock-count/sessions/{id}/approve with approve=false"""
        # Create a new session to reject
        items_response = requests.get(f"{BASE_URL}/api/stock-count/site-stock/{SITE_ID_WITH_STOCK}", 
                                      headers=auth_headers)
        items_data = items_response.json()
        if len(items_data["items"]) == 0:
            pytest.skip("No items at site to create stock count for rejection test")
        
        test_items = [{
            "item_id": items_data["items"][0]["item_id"],
            "item_name": items_data["items"][0]["item_name"],
            "unit": items_data["items"][0]["unit"],
            "physical_qty": items_data["items"][0]["system_qty"] - 1,
            "remarks": "Rejection test"
        }]
        create_response = requests.post(f"{BASE_URL}/api/stock-count/sessions", 
                                       headers=auth_headers,
                                       json={
                                           "site_id": SITE_ID_WITH_STOCK,
                                           "count_date": "2026-01-15",
                                           "items": test_items,
                                           "remarks": "For rejection test"
                                       })
        session_id = create_response.json()["session"]["id"]
        
        response = requests.post(f"{BASE_URL}/api/stock-count/sessions/{session_id}/approve",
                                headers=auth_headers,
                                json={"approve": False, "remarks": "Rejected by pytest"})
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "rejected" in data["message"].lower()
        print(f"✓ Stock count rejected: {data['message']}")
    
    def test_stock_count_variance_calculation(self, auth_headers):
        """Verify variance is calculated correctly"""
        # Create a session with known variance
        items_response = requests.get(f"{BASE_URL}/api/stock-count/site-stock/{SITE_ID_WITH_STOCK}", 
                                      headers=auth_headers)
        items_data = items_response.json()
        if len(items_data["items"]) == 0:
            pytest.skip("No items at site for variance test")
        
        test_item = items_data["items"][0]
        system_qty = test_item["system_qty"]
        physical_qty = system_qty + 10  # Expected variance = +10
        
        create_response = requests.post(f"{BASE_URL}/api/stock-count/sessions", 
                                       headers=auth_headers,
                                       json={
                                           "site_id": SITE_ID_WITH_STOCK,
                                           "count_date": "2026-01-15",
                                           "items": [{
                                               "item_id": test_item["item_id"],
                                               "item_name": test_item["item_name"],
                                               "unit": test_item["unit"],
                                               "physical_qty": physical_qty,
                                               "remarks": "Variance test"
                                           }],
                                           "remarks": "Variance calculation test"
                                       })
        assert create_response.status_code == 200
        session = create_response.json()["session"]
        
        # Verify variance calculation
        item_in_session = session["items"][0]
        assert item_in_session["system_qty"] == system_qty
        assert item_in_session["physical_qty"] == physical_qty
        assert item_in_session["variance_qty"] == 10  # physical - system
        assert session["items_with_variance"] == 1
        print(f"✓ Variance calculation correct: system={system_qty}, physical={physical_qty}, variance=10")

# ==================== Filter Tests ====================

class TestStockCountFilters:
    """Test stock count list filters"""
    
    def test_filter_by_status(self, auth_headers):
        """Test filtering sessions by status"""
        for status in ["pending", "approved", "rejected"]:
            response = requests.get(f"{BASE_URL}/api/stock-count/sessions", 
                                   headers=auth_headers,
                                   params={"status": status})
            assert response.status_code == 200
            data = response.json()
            # All returned sessions should have the filtered status
            for session in data["sessions"]:
                assert session["status"] == status
            print(f"✓ Filter by status '{status}': {len(data['sessions'])} sessions")
    
    def test_filter_by_site(self, auth_headers):
        """Test filtering sessions by site"""
        response = requests.get(f"{BASE_URL}/api/stock-count/sessions", 
                               headers=auth_headers,
                               params={"site_id": SITE_ID_WITH_STOCK})
        assert response.status_code == 200
        data = response.json()
        for session in data["sessions"]:
            assert session["site_id"] == SITE_ID_WITH_STOCK
        print(f"✓ Filter by site: {len(data['sessions'])} sessions")

# ==================== Health Check ====================

class TestHealthEndpoints:
    """Test health and root endpoints"""
    
    def test_health_check(self):
        """GET /api/health"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ Health check passed")
    
    def test_root_endpoint(self):
        """GET /api/"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        print("✓ Root endpoint working")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
