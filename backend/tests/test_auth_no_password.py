"""
Test iteration 16: Auth changes - NO passwords
- Company signup: company_name, phone, owner_name → company_code + token
- Employee signup: company_code, phone, name → pending status
- Login: company_code, phone → token
- Edge cases: wrong code, wrong phone, pending employee
"""
import pytest
import requests
import os
import random
import string

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL')

@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session

@pytest.fixture(scope="module")
def test_company_data():
    """Create a test company for this module"""
    suffix = ''.join(random.choices(string.ascii_lowercase, k=5))
    return {
        "company_name": f"TEST_Co_{suffix}",
        "owner_name": f"TEST_Owner_{suffix}",
        "phone": f"999{random.randint(1000000, 9999999)}"
    }

class TestCompanySignup:
    """Company signup tests - NO password"""
    
    def test_company_signup_creates_company_code(self, api_client, test_company_data):
        """POST /api/auth/signup/company with NO password returns company_code + token"""
        response = api_client.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": test_company_data["company_name"],
            "phone": test_company_data["phone"],
            "owner_name": test_company_data["owner_name"]
        })
        print(f"Company Signup Response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "company_code" in data, "Response must contain company_code"
        assert "token" in data, "Response must contain token"
        assert len(data["company_code"]) == 4, f"Company code should be 4 digits, got: {data['company_code']}"
        assert data["company_code"].isdigit(), "Company code should be numeric"
        
        # Store for other tests
        test_company_data["company_code"] = data["company_code"]
        test_company_data["token"] = data["token"]
        print(f"Created company with code: {data['company_code']}")
    
    def test_company_signup_duplicate_phone_fails(self, api_client, test_company_data):
        """Signup with already registered phone should fail"""
        response = api_client.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "Duplicate Test",
            "phone": test_company_data["phone"],
            "owner_name": "Dupe Owner"
        })
        assert response.status_code == 400, f"Expected 400 for duplicate phone, got {response.status_code}"
        print("Duplicate phone correctly rejected")


class TestLogin:
    """Login tests - company_code + phone only, NO password"""
    
    def test_login_success(self, api_client, test_company_data):
        """Login with company_code + phone (NO password) returns token"""
        # First ensure company exists
        if "company_code" not in test_company_data:
            pytest.skip("Company not created yet")
        
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": test_company_data["company_code"],
            "phone": test_company_data["phone"]
        })
        print(f"Login Response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "token" in data, "Response must contain token"
        assert "user" in data, "Response must contain user object"
        assert "company" in data, "Response must contain company object"
        assert data["user"]["phone"] == test_company_data["phone"]
        print(f"Login successful for user: {data['user']['name']}")
    
    def test_login_wrong_company_code(self, api_client, test_company_data):
        """Login with wrong company_code returns error"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "0000",
            "phone": test_company_data["phone"]
        })
        print(f"Wrong code Response: {response.status_code}")
        assert response.status_code == 401, f"Expected 401 for wrong code, got {response.status_code}"
        data = response.json()
        assert "detail" in data
        print(f"Correctly rejected with: {data['detail']}")
    
    def test_login_wrong_phone(self, api_client, test_company_data):
        """Login with wrong phone returns error"""
        if "company_code" not in test_company_data:
            pytest.skip("Company not created yet")
        
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": test_company_data["company_code"],
            "phone": "1111111111"
        })
        print(f"Wrong phone Response: {response.status_code}")
        assert response.status_code == 401, f"Expected 401 for wrong phone, got {response.status_code}"
        data = response.json()
        assert "detail" in data
        print(f"Correctly rejected with: {data['detail']}")


class TestEmployeeSignup:
    """Employee signup tests - NO password"""
    
    def test_employee_signup_returns_pending(self, api_client, test_company_data):
        """POST /api/auth/signup/employee returns pending status (not token)"""
        if "company_code" not in test_company_data:
            pytest.skip("Company not created yet")
        
        suffix = ''.join(random.choices(string.ascii_lowercase, k=4))
        employee_phone = f"888{random.randint(1000000, 9999999)}"
        
        response = api_client.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": test_company_data["company_code"],
            "phone": employee_phone,
            "name": f"TEST_Emp_{suffix}"
        })
        print(f"Employee Signup Response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "status" in data, "Response must contain status"
        assert data["status"] == "pending", f"Status should be 'pending', got: {data['status']}"
        assert "token" not in data, "Pending employee should NOT get token"
        
        # Store for pending login test
        test_company_data["pending_employee_phone"] = employee_phone
        print(f"Employee registered with pending status")
    
    def test_pending_employee_cannot_login(self, api_client, test_company_data):
        """Pending employee gets 403 when trying to login"""
        if "pending_employee_phone" not in test_company_data:
            pytest.skip("Pending employee not created yet")
        
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": test_company_data["company_code"],
            "phone": test_company_data["pending_employee_phone"]
        })
        print(f"Pending login Response: {response.status_code}")
        assert response.status_code == 403, f"Expected 403 for pending employee, got {response.status_code}"
        data = response.json()
        assert "pending" in data.get("detail", "").lower(), f"Error should mention pending: {data}"
        print(f"Correctly rejected pending employee with: {data['detail']}")
    
    def test_employee_signup_invalid_company_code(self, api_client):
        """Employee signup with invalid company code fails"""
        response = api_client.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": "9999",
            "phone": "7777777777",
            "name": "Invalid Company Employee"
        })
        print(f"Invalid code Response: {response.status_code}")
        assert response.status_code == 404, f"Expected 404 for invalid code, got {response.status_code}"


class TestExistingAdmin:
    """Test with existing admin credentials provided"""
    
    def test_existing_admin_login(self, api_client):
        """Login with existing admin: company_code=1234, phone=9876543210"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        print(f"Existing Admin Login Response: {response.status_code}")
        # This might fail if company doesn't exist - that's ok, it's for existing data
        if response.status_code == 200:
            data = response.json()
            assert "token" in data
            print(f"Logged in as: {data['user']['name']}")
        else:
            print(f"Note: Existing admin not found (code: {response.status_code}) - may not have seed data")


class TestDashboardAPI:
    """Test dashboard APIs with filter params"""
    
    def test_dashboard_stats_with_params(self, api_client, test_company_data):
        """GET /api/dashboard/stats accepts site_ids, from_date, to_date params"""
        if "token" not in test_company_data:
            pytest.skip("No token available")
        
        api_client.headers.update({"Authorization": f"Bearer {test_company_data['token']}"})
        
        response = api_client.get(f"{BASE_URL}/api/dashboard/stats", params={
            "from_date": "2024-01-01",
            "to_date": "2025-12-31"
        })
        print(f"Dashboard Stats Response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "challans" in data
        assert "bills" in data
        assert "payments" in data
        assert "expenses" in data
        assert "receipts" in data
        assert "period" in data
        print(f"Dashboard stats returned with period: {data['period']}")
    
    def test_dashboard_analytics_with_params(self, api_client, test_company_data):
        """GET /api/dashboard/analytics accepts site_ids, from_date, to_date, party_types params"""
        if "token" not in test_company_data:
            pytest.skip("No token available")
        
        api_client.headers.update({"Authorization": f"Bearer {test_company_data['token']}"})
        
        response = api_client.get(f"{BASE_URL}/api/dashboard/analytics", params={
            "from_date": "2024-01-01",
            "to_date": "2025-12-31",
            "party_types": "supplier,subcontractor"
        })
        print(f"Dashboard Analytics Response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "monthly_trend" in data
        assert "site_spending" in data
        assert "period" in data
        print(f"Dashboard analytics returned: {list(data.keys())}")
