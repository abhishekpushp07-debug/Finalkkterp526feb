"""
Iteration 72: Production Hardening Tests
- POST /api/client-errors endpoint
- Auth login with company_code/phone
- Core report endpoints
- ErrorBoundary frontend integration
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL')
if not BASE_URL:
    raise ValueError("REACT_APP_BACKEND_URL not set")
BASE_URL = BASE_URL.rstrip('/')

# Test credentials
TEST_COMPANY_CODE = "0001"
TEST_PHONE = "9000000001"
TEST_PASSWORD = "admin123"


class TestClientErrorsEndpoint:
    """Tests for POST /api/client-errors - crash reporting endpoint"""
    
    def test_client_errors_accepts_report(self):
        """POST /api/client-errors should accept error report and return {ok: true}"""
        response = requests.post(f"{BASE_URL}/api/client-errors", json={
            "route": "/dashboard",
            "message": "Test error from iteration 72",
            "stack": "Error: Test\n  at TestComponent (TestComponent.js:10)",
            "component_stack": "    in TestComponent",
            "timestamp": "2026-01-15T10:00:00.000Z"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data.get("ok") == True, f"Expected {{'ok': True}}, got {data}"

    def test_client_errors_handles_minimal_payload(self):
        """POST /api/client-errors should handle minimal payload"""
        response = requests.post(f"{BASE_URL}/api/client-errors", json={
            "message": "Minimal test error"
        })
        assert response.status_code == 200
        data = response.json()
        assert data.get("ok") == True

    def test_client_errors_handles_empty_payload(self):
        """POST /api/client-errors should handle empty payload gracefully"""
        response = requests.post(f"{BASE_URL}/api/client-errors", json={})
        assert response.status_code == 200
        data = response.json()
        assert data.get("ok") == True


class TestAuthLogin:
    """Tests for POST /api/auth/login - authentication"""
    
    def test_login_success(self):
        """POST /api/auth/login should work with company_code and phone"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": TEST_COMPANY_CODE,
            "phone": TEST_PHONE
        })
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "token" in data, f"No token in response: {data}"
        assert "user" in data, f"No user in response: {data}"
        return data["token"]

    def test_login_returns_valid_user_data(self):
        """Login should return proper user data"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": TEST_COMPANY_CODE,
            "phone": TEST_PHONE
        })
        assert response.status_code == 200
        data = response.json()
        user = data.get("user", {})
        assert "id" in user or "name" in user, f"User data missing id/name: {user}"

    def test_login_invalid_credentials(self):
        """Login with invalid credentials should return 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "9999",
            "phone": "0000000000"
        })
        assert response.status_code in [401, 404], f"Expected 401/404, got {response.status_code}"


class TestCoreReportEndpoints:
    """Tests for core report endpoints - verify no regressions"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": TEST_COMPANY_CODE,
            "phone": TEST_PHONE
        })
        if response.status_code != 200:
            pytest.skip(f"Login failed: {response.status_code}")
        return response.json().get("token")

    def test_dues_summary_endpoint(self, auth_token):
        """GET /api/reports/dues-summary should return valid data"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/reports/dues-summary", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        # Should return a list or dict with parties/summary
        assert isinstance(data, (list, dict)), f"Unexpected response type: {type(data)}"

    def test_party_outstanding_endpoint(self, auth_token):
        """GET /api/reports/party-outstanding should return valid data"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/reports/party-outstanding", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert isinstance(data, (list, dict)), f"Unexpected response type: {type(data)}"

    def test_audit_payment_report_endpoint(self, auth_token):
        """GET /api/audit-payment-report should return valid data"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/audit-payment-report", headers=headers)
        # This might return 200 or 404 depending on data availability
        assert response.status_code in [200, 404], f"Expected 200/404, got {response.status_code}: {response.text}"


class TestHealthAndServiceEndpoints:
    """Tests for health and service info endpoints"""
    
    def test_health_endpoint(self):
        """GET /api/health should return healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Health check failed: {response.status_code}"
        data = response.json()
        assert data.get("status") == "healthy" or "db" in data

    def test_api_root(self):
        """GET /api/ should return running status"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200


class TestAuthRefreshMechanism:
    """Tests for auth token refresh (verify 401 handling exists)"""
    
    def test_invalid_token_returns_401(self):
        """Request with invalid token should return 401"""
        headers = {"Authorization": "Bearer invalid_token_12345"}
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
        # Should return 401 for invalid token
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"

    def test_no_token_requires_auth(self):
        """Request without token to protected endpoint should require auth"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats")
        # Should return 401/403 for missing token
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"


class TestDashboardEndpoint:
    """Tests for dashboard endpoint - used after login"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token for tests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": TEST_COMPANY_CODE,
            "phone": TEST_PHONE
        })
        if response.status_code != 200:
            pytest.skip(f"Login failed: {response.status_code}")
        return response.json().get("token")

    def test_dashboard_stats(self, auth_token):
        """GET /api/dashboard/stats should return valid data"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
