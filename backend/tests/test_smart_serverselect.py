"""
Server-Side Search / Smart Selector Endpoints Tests
Tests for /api/masters/smart/* endpoints that power ServerSelect components
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

class TestSmartPartySearch:
    """Tests for /api/masters/smart/parties endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_initial_load_returns_top_n_parties(self, auth_headers):
        """When no search param, returns top N parties alphabetically"""
        response = requests.get(f"{BASE_URL}/api/masters/smart/parties", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "parties" in data
        parties = data["parties"]
        assert len(parties) > 0
        assert len(parties) <= 30  # Default limit is 20-30
        
        # Verify alphabetical order
        names = [p["name"] for p in parties]
        assert names == sorted(names), "Parties should be sorted alphabetically"
        print(f"Initial load returned {len(parties)} parties, first: {parties[0]['name']}")
    
    def test_search_filters_by_name(self, auth_headers):
        """Search param filters parties by name using MongoDB regex"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"search": "cement"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        parties = data["parties"]
        
        # All results should contain "cement" in name (case insensitive)
        for party in parties:
            assert "cement" in party["name"].lower(), f"Party {party['name']} doesn't match 'cement'"
        
        print(f"Search 'cement' returned {len(parties)} parties")
    
    def test_party_type_filter(self, auth_headers):
        """party_type param filters to specific type"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"party_type": "supplier"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        parties = data["parties"]
        
        # All results should be suppliers
        for party in parties:
            assert party["party_type"] == "supplier", f"Party {party['name']} is not supplier"
        
        print(f"Filter party_type=supplier returned {len(parties)} parties")
    
    def test_search_with_party_type(self, auth_headers):
        """Combined search and party_type filter"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"search": "cement", "party_type": "supplier"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        parties = data["parties"]
        
        for party in parties:
            assert "cement" in party["name"].lower()
            assert party["party_type"] == "supplier"
        
        print(f"Combined filter returned {len(parties)} cement suppliers")
    
    def test_staff_party_type(self, auth_headers):
        """Filter for staff party type (used by Salary page)"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"party_type": "staff"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        parties = data["parties"]
        
        assert len(parties) > 0, "Should have staff parties"
        for party in parties:
            assert party["party_type"] == "staff"
        
        print(f"Staff filter returned {len(parties)} staff members")
    
    def test_lender_party_type(self, auth_headers):
        """Filter for lender party type (used by Loans page)"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"party_type": "lender"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "parties" in data
        print(f"Lender filter returned {len(data['parties'])} lenders")
    
    def test_limit_parameter(self, auth_headers):
        """Custom limit parameter controls result count"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"limit": 5},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        parties = data["parties"]
        assert len(parties) <= 5
        print(f"limit=5 returned {len(parties)} parties")


class TestSmartItemSearch:
    """Tests for /api/masters/smart/items endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_initial_load_returns_items(self, auth_headers):
        """When no search, returns top N items alphabetically"""
        response = requests.get(f"{BASE_URL}/api/masters/smart/items", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        items = data["items"]
        assert len(items) > 0
        print(f"Initial load returned {len(items)} items")
    
    def test_search_filters_items(self, auth_headers):
        """Search param filters items by name"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/items",
            params={"search": "cement"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        items = data["items"]
        
        for item in items:
            assert "cement" in item["name"].lower(), f"Item {item['name']} doesn't match 'cement'"
        
        print(f"Search 'cement' returned {len(items)} items")
    
    def test_items_include_valid_units(self, auth_headers):
        """Items include valid_units array for unit selection"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/items",
            params={"search": "cement"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        items = response.json()["items"]
        
        # Check structure
        for item in items:
            assert "valid_units" in item, f"Item {item['name']} missing valid_units"
            # valid_units can be empty array for items without unit mappings
            assert isinstance(item["valid_units"], list)
        
        print("Items include valid_units field")


class TestSmartSupplierSearch:
    """Tests for /api/masters/smart/suppliers endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_initial_load_returns_suppliers(self, auth_headers):
        """When no search, returns suppliers alphabetically"""
        response = requests.get(f"{BASE_URL}/api/masters/smart/suppliers", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "suppliers" in data
        suppliers = data["suppliers"]
        assert len(suppliers) > 0
        print(f"Initial load returned {len(suppliers)} suppliers")
    
    def test_search_filters_suppliers(self, auth_headers):
        """Search param filters suppliers by name"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/suppliers",
            params={"search": "cement"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        suppliers = data["suppliers"]
        
        for supplier in suppliers:
            assert "cement" in supplier["name"].lower()
        
        print(f"Search 'cement' returned {len(suppliers)} suppliers")


class TestSmartVehicleSearch:
    """Tests for /api/masters/smart/vehicles endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_initial_load_returns_vehicles(self, auth_headers):
        """When no search, returns vehicles sorted by vehicle_no"""
        response = requests.get(f"{BASE_URL}/api/masters/smart/vehicles", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "vehicles" in data
        print(f"Initial load returned {len(data['vehicles'])} vehicles")


class TestUnitsForItem:
    """Tests for /api/masters/smart/units-for-item/{item_id}"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_get_units_for_valid_item(self, auth_headers):
        """Get valid units for an existing item"""
        # First get an item
        items_response = requests.get(
            f"{BASE_URL}/api/masters/smart/items",
            params={"search": "cement"},
            headers=auth_headers
        )
        items = items_response.json().get("items", [])
        if not items:
            pytest.skip("No cement items found")
        
        item_id = items[0]["id"]
        
        # Get units for this item
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/units-for-item/{item_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "units" in data
        print(f"Units for item: {data['units']}")


class TestRelevanceScoring:
    """Tests for search relevance scoring"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        return response.json().get("token")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_search_adds_relevance_scores(self, auth_headers):
        """Search results include relevance scores"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            params={"search": "cement"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        parties = response.json()["parties"]
        
        # When search is provided, results should have scores
        for party in parties:
            assert "score" in party, f"Party {party['name']} missing score"
        
        # Verify scoring: exact match > prefix match > contains
        # ACC Cement should have score based on position
        scores = [(p["name"], p.get("score", 0)) for p in parties]
        print(f"Relevance scores: {scores[:5]}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
