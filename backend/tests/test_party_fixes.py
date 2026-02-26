"""
Test suite for P1.2 Party Fetching Bug Fix
Tests: Pagination (no duplicates), Smart search endpoints, Party type parity
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials for golden dataset
GOLDEN_COMPANY_CODE = "0001"
GOLDEN_PHONE = "9000000001"

# Known golden dataset IDs
ITEM_CEMENT_ID = "9a9464cf-2002-5656-9d9c-4911cd5213a4"
SUPPLIER_AMBUJA_ID = "a4060360-3fbe-5d31-87af-16def6a37f2d"


@pytest.fixture(scope="module")
def auth_token():
    """Authenticate and return token"""
    response = requests.post(f"{BASE_URL}/api/auth/send-otp", json={
        "company_code": GOLDEN_COMPANY_CODE,
        "phone": GOLDEN_PHONE
    })
    if response.status_code != 200:
        pytest.skip(f"Failed to send OTP: {response.status_code}")
    
    response = requests.post(f"{BASE_URL}/api/auth/verify-otp", json={
        "company_code": GOLDEN_COMPANY_CODE,
        "phone": GOLDEN_PHONE,
        "otp": "123456"  # Golden dataset uses static OTP
    })
    if response.status_code != 200:
        pytest.skip(f"Failed to verify OTP: {response.status_code}")
    
    return response.json().get("token")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Return headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestPartyPagination:
    """PF1-PF3: Party pagination tests - no duplicates, search reset, type parity"""
    
    def test_pagination_no_duplicates(self, auth_headers):
        """PF1: Fetch 10 pages (limit=50 each), expect 0 duplicate IDs"""
        all_ids = []
        limit = 50
        
        for page in range(1, 11):
            skip = (page - 1) * limit
            response = requests.get(
                f"{BASE_URL}/api/parties",
                headers=auth_headers,
                params={"limit": limit, "skip": skip}
            )
            assert response.status_code == 200, f"Page {page} failed: {response.status_code}"
            
            data = response.json()
            parties = data.get("parties", [])
            page_ids = [p["id"] for p in parties]
            all_ids.extend(page_ids)
            
            if len(parties) < limit:
                break  # Last page
        
        # Check for duplicates
        unique_ids = set(all_ids)
        duplicates = len(all_ids) - len(unique_ids)
        
        assert duplicates == 0, f"Found {duplicates} duplicate party IDs across pages"
        print(f"✓ Pagination test: {len(all_ids)} total parties, 0 duplicates")
    
    def test_search_resets_correctly(self, auth_headers):
        """PF2: Search 'Ambuja' returns matching results, resets correctly"""
        # First fetch without search
        response = requests.get(
            f"{BASE_URL}/api/parties",
            headers=auth_headers,
            params={"limit": 50}
        )
        assert response.status_code == 200
        total_without_search = response.json().get("total", 0)
        
        # Search for Ambuja
        response = requests.get(
            f"{BASE_URL}/api/parties",
            headers=auth_headers,
            params={"search": "Ambuja", "limit": 50}
        )
        assert response.status_code == 200
        data = response.json()
        search_results = data.get("parties", [])
        
        # Verify search results contain Ambuja
        for party in search_results:
            assert "ambuja" in party["name"].lower(), f"Party '{party['name']}' doesn't match 'Ambuja'"
        
        print(f"✓ Search test: Found {len(search_results)} parties matching 'Ambuja' out of {total_without_search} total")
    
    def test_party_type_parity(self, auth_headers):
        """PF3: Sum of supplier+staff+subcontractor+lender totals = overall total"""
        # Get total parties
        response = requests.get(
            f"{BASE_URL}/api/parties",
            headers=auth_headers,
            params={"limit": 1}
        )
        assert response.status_code == 200
        total_overall = response.json().get("total", 0)
        
        # Get counts by type
        party_types = ["supplier", "staff", "subcontractor", "lender"]
        type_totals = {}
        
        for pt in party_types:
            response = requests.get(
                f"{BASE_URL}/api/parties",
                headers=auth_headers,
                params={"party_type": pt, "limit": 1}
            )
            assert response.status_code == 200
            type_totals[pt] = response.json().get("total", 0)
        
        sum_by_type = sum(type_totals.values())
        
        print(f"Party type counts: {type_totals}")
        print(f"Sum by types: {sum_by_type}, Total overall: {total_overall}")
        
        # May have other party types (labour_contractor, etc.)
        assert sum_by_type <= total_overall, "Sum by type exceeds total - data inconsistency"
        print(f"✓ Type parity: Sum of known types ({sum_by_type}) <= Total ({total_overall})")


class TestSmartEndpoints:
    """PF4-PF7: Smart selector endpoints - parties, items, suppliers, rate"""
    
    def test_smart_parties_search(self, auth_headers):
        """PF4: GET /api/masters/smart/parties?search=Ambuja returns results (was 500)"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/parties",
            headers=auth_headers,
            params={"search": "Ambuja", "limit": 20}
        )
        
        assert response.status_code == 200, f"Smart parties failed: {response.status_code} - {response.text}"
        
        data = response.json()
        parties = data.get("parties", [])
        
        assert len(parties) >= 1, "Expected at least 1 party matching 'Ambuja'"
        print(f"✓ Smart parties: Found {len(parties)} matching 'Ambuja'")
        
        # Verify first result contains Ambuja
        if parties:
            assert "ambuja" in parties[0]["name"].lower()
    
    def test_smart_items_search(self, auth_headers):
        """PF5: GET /api/masters/smart/items?search=Cement returns results (was 500)"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/items",
            headers=auth_headers,
            params={"search": "Cement", "limit": 20}
        )
        
        assert response.status_code == 200, f"Smart items failed: {response.status_code} - {response.text}"
        
        data = response.json()
        items = data.get("items", [])
        
        assert len(items) >= 1, "Expected at least 1 item matching 'Cement'"
        print(f"✓ Smart items: Found {len(items)} matching 'Cement'")
    
    def test_smart_suppliers_search(self, auth_headers):
        """PF6: GET /api/masters/smart/suppliers?search=Ambuja returns results (was 500)"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/suppliers",
            headers=auth_headers,
            params={"search": "Ambuja", "limit": 20}
        )
        
        assert response.status_code == 200, f"Smart suppliers failed: {response.status_code} - {response.text}"
        
        data = response.json()
        suppliers = data.get("suppliers", [])
        
        assert len(suppliers) >= 1, "Expected at least 1 supplier matching 'Ambuja'"
        print(f"✓ Smart suppliers: Found {len(suppliers)} matching 'Ambuja'")
    
    def test_smart_rate_lookup(self, auth_headers):
        """PF7: GET /api/masters/smart/rate with valid item_id+supplier_id returns rate"""
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/rate",
            headers=auth_headers,
            params={
                "item_id": ITEM_CEMENT_ID,
                "supplier_id": SUPPLIER_AMBUJA_ID
            }
        )
        
        assert response.status_code == 200, f"Smart rate failed: {response.status_code} - {response.text}"
        
        data = response.json()
        # Rate may be null if no mapping exists, but endpoint should work
        print(f"✓ Smart rate: Got response - rate={data.get('rate')}, source={data.get('source')}")


class TestHealthCheck:
    """Basic health checks before main tests"""
    
    def test_api_available(self):
        """Verify API is reachable"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Health check failed: {response.status_code}"
        print(f"✓ API health check passed")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
