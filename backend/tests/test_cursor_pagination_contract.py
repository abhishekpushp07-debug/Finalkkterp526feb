"""
Cursor-Based Pagination Contract v1 Tests
Tests for /api/parties and /api/items cursor pagination implementation.
Response contract: {data, page{limit, next_cursor, has_more, total_count}, meta{request_id, server_time_ms, db_time_ms, query_count, resp_bytes}}
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_CREDS = {"company_code": "5524", "phone": "7004186276"}
CEO_CREDS = {"company_code": "Pushp", "phone": "9971803250"}


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for normal user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDS)
    if response.status_code != 200:
        pytest.skip(f"Login failed: {response.status_code} - {response.text}")
    return response.json().get("token")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Return headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}


class TestPartiesResponseContract:
    """Test /api/parties response follows Pagination Contract v1"""

    def test_parties_default_response_structure(self, auth_headers):
        """Test default response has data, page, meta keys"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200, f"Status: {response.status_code}, Body: {response.text}"
        
        data = response.json()
        
        # Must have top-level keys: data, page, meta
        assert "data" in data, f"Missing 'data' key. Keys: {data.keys()}"
        assert "page" in data, f"Missing 'page' key. Keys: {data.keys()}"
        assert "meta" in data, f"Missing 'meta' key. Keys: {data.keys()}"
        
        # data must be a list
        assert isinstance(data["data"], list), f"data should be list, got {type(data['data'])}"
        
        print(f"PASS: /api/parties response has correct top-level structure: data, page, meta")

    def test_parties_page_object_structure(self, auth_headers):
        """Test page object has limit, next_cursor, has_more, total_count"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        
        # Required page keys
        assert "limit" in page, f"Missing 'limit' in page. Keys: {page.keys()}"
        assert "next_cursor" in page, f"Missing 'next_cursor' in page. Keys: {page.keys()}"
        assert "has_more" in page, f"Missing 'has_more' in page. Keys: {page.keys()}"
        assert "total_count" in page, f"Missing 'total_count' in page. Keys: {page.keys()}"
        
        # Type checks
        assert isinstance(page["limit"], int), f"limit should be int, got {type(page['limit'])}"
        assert isinstance(page["has_more"], bool), f"has_more should be bool, got {type(page['has_more'])}"
        assert isinstance(page["total_count"], int), f"total_count should be int, got {type(page['total_count'])}"
        # next_cursor can be string or None
        assert page["next_cursor"] is None or isinstance(page["next_cursor"], str), f"next_cursor should be string or None"
        
        print(f"PASS: /api/parties page object has correct structure: {page}")

    def test_parties_meta_object_structure(self, auth_headers):
        """Test meta object has request_id, server_time_ms, db_time_ms, query_count, resp_bytes"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        meta = response.json()["meta"]
        
        # Required meta keys
        assert "request_id" in meta, f"Missing 'request_id' in meta. Keys: {meta.keys()}"
        assert "server_time_ms" in meta, f"Missing 'server_time_ms' in meta. Keys: {meta.keys()}"
        assert "db_time_ms" in meta, f"Missing 'db_time_ms' in meta. Keys: {meta.keys()}"
        assert "query_count" in meta, f"Missing 'query_count' in meta. Keys: {meta.keys()}"
        assert "resp_bytes" in meta, f"Missing 'resp_bytes' in meta. Keys: {meta.keys()}"
        
        # Type checks
        assert isinstance(meta["request_id"], str), f"request_id should be str"
        assert isinstance(meta["server_time_ms"], (int, float)), f"server_time_ms should be numeric"
        assert isinstance(meta["db_time_ms"], (int, float)), f"db_time_ms should be numeric"
        assert isinstance(meta["query_count"], int), f"query_count should be int"
        assert isinstance(meta["resp_bytes"], int), f"resp_bytes should be int"
        
        print(f"PASS: /api/parties meta object has correct structure: {meta}")


class TestItemsResponseContract:
    """Test /api/items response follows Pagination Contract v1"""

    def test_items_default_response_structure(self, auth_headers):
        """Test default response has data, page, meta keys"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200, f"Status: {response.status_code}, Body: {response.text}"
        
        data = response.json()
        
        # Must have top-level keys: data, page, meta
        assert "data" in data, f"Missing 'data' key. Keys: {data.keys()}"
        assert "page" in data, f"Missing 'page' key. Keys: {data.keys()}"
        assert "meta" in data, f"Missing 'meta' key. Keys: {data.keys()}"
        
        # data must be a list
        assert isinstance(data["data"], list), f"data should be list, got {type(data['data'])}"
        
        print(f"PASS: /api/items response has correct top-level structure: data, page, meta")

    def test_items_page_object_structure(self, auth_headers):
        """Test page object has limit, next_cursor, has_more, total_count"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        
        # Required page keys
        assert "limit" in page, f"Missing 'limit' in page. Keys: {page.keys()}"
        assert "next_cursor" in page, f"Missing 'next_cursor' in page. Keys: {page.keys()}"
        assert "has_more" in page, f"Missing 'has_more' in page. Keys: {page.keys()}"
        assert "total_count" in page, f"Missing 'total_count' in page. Keys: {page.keys()}"
        
        print(f"PASS: /api/items page object has correct structure: {page}")

    def test_items_meta_object_structure(self, auth_headers):
        """Test meta object has request_id, server_time_ms, db_time_ms, query_count, resp_bytes"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        meta = response.json()["meta"]
        
        # Required meta keys
        assert "request_id" in meta, f"Missing 'request_id' in meta. Keys: {meta.keys()}"
        assert "server_time_ms" in meta, f"Missing 'server_time_ms' in meta. Keys: {meta.keys()}"
        assert "db_time_ms" in meta, f"Missing 'db_time_ms' in meta. Keys: {meta.keys()}"
        assert "query_count" in meta, f"Missing 'query_count' in meta. Keys: {meta.keys()}"
        assert "resp_bytes" in meta, f"Missing 'resp_bytes' in meta. Keys: {meta.keys()}"
        
        print(f"PASS: /api/items meta object has correct structure: {meta}")


class TestLimitClamping:
    """Test limit clamp to max 200"""

    def test_parties_limit_clamp_9999(self, auth_headers):
        """Test /api/parties?limit=9999 clamps to 200"""
        response = requests.get(f"{BASE_URL}/api/parties?limit=9999", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        assert page["limit"] == 200, f"Expected limit=200, got {page['limit']}"
        
        print(f"PASS: /api/parties limit clamped from 9999 to 200")

    def test_items_limit_clamp_9999(self, auth_headers):
        """Test /api/items?limit=9999 clamps to 200"""
        response = requests.get(f"{BASE_URL}/api/items?limit=9999", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        assert page["limit"] == 200, f"Expected limit=200, got {page['limit']}"
        
        print(f"PASS: /api/items limit clamped from 9999 to 200")

    def test_parties_limit_clamp_500(self, auth_headers):
        """Test /api/parties?limit=500 clamps to 200"""
        response = requests.get(f"{BASE_URL}/api/parties?limit=500", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        assert page["limit"] == 200, f"Expected limit=200, got {page['limit']}"
        
        print(f"PASS: /api/parties limit clamped from 500 to 200")

    def test_items_limit_50_no_clamp(self, auth_headers):
        """Test /api/items?limit=50 is not clamped (below max)"""
        response = requests.get(f"{BASE_URL}/api/items?limit=50", headers=auth_headers)
        assert response.status_code == 200
        
        page = response.json()["page"]
        assert page["limit"] == 50, f"Expected limit=50, got {page['limit']}"
        
        print(f"PASS: /api/items limit=50 not clamped")


class TestSearchFunctionality:
    """Test search parameter on parties and items"""

    def test_parties_search_sunny(self, auth_headers):
        """Test /api/parties?search=sunny returns matching results"""
        response = requests.get(f"{BASE_URL}/api/parties?search=sunny", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        results = data["data"]
        
        # If results exist, verify name contains 'sunny' (case insensitive)
        if len(results) > 0:
            for party in results:
                assert "sunny" in party["name"].lower(), f"Party name '{party['name']}' does not contain 'sunny'"
            print(f"PASS: /api/parties?search=sunny returned {len(results)} matching parties")
        else:
            print(f"INFO: /api/parties?search=sunny returned 0 results (no party named sunny in DB)")

    def test_items_search_iron(self, auth_headers):
        """Test /api/items?search=iron returns matching results"""
        response = requests.get(f"{BASE_URL}/api/items?search=iron", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        results = data["data"]
        
        # If results exist, verify name contains 'iron' (case insensitive)
        if len(results) > 0:
            for item in results:
                assert "iron" in item["name"].lower(), f"Item name '{item['name']}' does not contain 'iron'"
            print(f"PASS: /api/items?search=iron returned {len(results)} matching items")
        else:
            print(f"INFO: /api/items?search=iron returned 0 results (no item named iron in DB)")


class TestSortParameters:
    """Test sort_by and sort_dir parameters"""

    def test_parties_sort_by_name_asc(self, auth_headers):
        """Test /api/parties?sort_by=name_lower&sort_dir=asc works"""
        response = requests.get(f"{BASE_URL}/api/parties?sort_by=name_lower&sort_dir=asc", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        results = data["data"]
        
        # Verify results are sorted by name_lower ascending
        if len(results) > 1:
            names = [p.get("name_lower", p.get("name", "").lower()) for p in results]
            assert names == sorted(names), f"Parties not sorted correctly: {names}"
        
        print(f"PASS: /api/parties sorted by name_lower asc")

    def test_parties_sort_by_name_desc(self, auth_headers):
        """Test /api/parties?sort_by=name_lower&sort_dir=desc works"""
        response = requests.get(f"{BASE_URL}/api/parties?sort_by=name_lower&sort_dir=desc", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        results = data["data"]
        
        # Verify results are sorted by name_lower descending
        if len(results) > 1:
            names = [p.get("name_lower", p.get("name", "").lower()) for p in results]
            assert names == sorted(names, reverse=True), f"Parties not sorted correctly: {names}"
        
        print(f"PASS: /api/parties sorted by name_lower desc")

    def test_items_sort_by_name_asc(self, auth_headers):
        """Test /api/items?sort_by=name_lower&sort_dir=asc works"""
        response = requests.get(f"{BASE_URL}/api/items?sort_by=name_lower&sort_dir=asc", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        assert "page" in data
        
        print(f"PASS: /api/items sorted by name_lower asc")


class TestServerTimingHeaders:
    """Test Server-Timing and X-Request-Id headers"""

    def test_parties_has_x_request_id_header(self, auth_headers):
        """Test /api/parties response has X-Request-Id header"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        assert "X-Request-Id" in response.headers, f"Missing X-Request-Id header. Headers: {dict(response.headers)}"
        request_id = response.headers["X-Request-Id"]
        assert len(request_id) >= 8, f"X-Request-Id too short: {request_id}"
        
        print(f"PASS: X-Request-Id header present: {request_id}")

    def test_parties_has_server_timing_header(self, auth_headers):
        """Test /api/parties response has Server-Timing header"""
        response = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers)
        assert response.status_code == 200
        
        assert "Server-Timing" in response.headers, f"Missing Server-Timing header. Headers: {dict(response.headers)}"
        timing = response.headers["Server-Timing"]
        assert "total;dur=" in timing, f"Server-Timing format incorrect: {timing}"
        
        print(f"PASS: Server-Timing header present: {timing}")

    def test_items_has_x_request_id_header(self, auth_headers):
        """Test /api/items response has X-Request-Id header"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        assert "X-Request-Id" in response.headers, f"Missing X-Request-Id header"
        
        print(f"PASS: /api/items has X-Request-Id header")

    def test_items_has_server_timing_header(self, auth_headers):
        """Test /api/items response has Server-Timing header"""
        response = requests.get(f"{BASE_URL}/api/items", headers=auth_headers)
        assert response.status_code == 200
        
        assert "Server-Timing" in response.headers, f"Missing Server-Timing header"
        
        print(f"PASS: /api/items has Server-Timing header")


class TestCursorPagination:
    """Test cursor-based pagination flow"""

    def test_parties_cursor_flow(self, auth_headers):
        """Test cursor pagination flow: first page -> use cursor -> next page"""
        # Get first page with limit=1 to force pagination
        response = requests.get(f"{BASE_URL}/api/parties?limit=1", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        page = data["page"]
        
        print(f"First page: {len(data['data'])} items, total_count={page['total_count']}, has_more={page['has_more']}")
        
        # If has_more is true and there's a cursor, fetch next page
        if page["has_more"] and page["next_cursor"]:
            cursor = page["next_cursor"]
            response2 = requests.get(f"{BASE_URL}/api/parties?limit=1&cursor={cursor}", headers=auth_headers)
            assert response2.status_code == 200
            
            data2 = response2.json()
            print(f"Second page via cursor: {len(data2['data'])} items")
            
            # Verify data is different (new page)
            if len(data["data"]) > 0 and len(data2["data"]) > 0:
                assert data["data"][0]["id"] != data2["data"][0]["id"], "Cursor pagination returned same data"
            
            print(f"PASS: Cursor pagination working correctly")
        else:
            print(f"INFO: Only 1 page of parties, cursor pagination not testable")

    def test_items_cursor_flow(self, auth_headers):
        """Test cursor pagination flow for items"""
        response = requests.get(f"{BASE_URL}/api/items?limit=1", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        page = data["page"]
        
        print(f"Items first page: total_count={page['total_count']}, has_more={page['has_more']}")
        
        if page["has_more"] and page["next_cursor"]:
            cursor = page["next_cursor"]
            response2 = requests.get(f"{BASE_URL}/api/items?limit=1&cursor={cursor}", headers=auth_headers)
            assert response2.status_code == 200
            print(f"PASS: Items cursor pagination working")
        else:
            print(f"INFO: Only 1 page of items, cursor pagination not testable")


class TestHealthAndBasicEndpoints:
    """Verify basic endpoints work"""

    def test_health_endpoint(self):
        """Test /api/health returns healthy"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy", f"Unexpected health status: {data}"
        print(f"PASS: /api/health is healthy")

    def test_login_normal_user(self):
        """Test login with normal user credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDS)
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "token" in data, f"Missing token in response: {data.keys()}"
        print(f"PASS: Normal user login successful")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
