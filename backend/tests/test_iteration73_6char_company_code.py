"""
Iteration 73: Test 6-character company code format (2 letters + 4 digits)
- Backend: signup creates 6-char code, login accepts 6-char, duplicate code blocked
- Employee signup accepts 6-char code
"""
import pytest
import requests
import os
import uuid
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# ═══════════════════════════════════════════════════════════════════════════
# Test existing company KK5524 login (6-char code)
# ═══════════════════════════════════════════════════════════════════════════

class TestExistingCompanyLogin:
    """Test login with existing 6-char company code KK5524"""
    
    def test_login_with_6char_code_kk5524(self):
        """POST /api/auth/login accepts 6-char company code KK5524"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "KK5524",
            "phone": "9000000001"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify token
        assert "token" in data
        assert len(data["token"]) > 0
        
        # Verify user data
        assert "user" in data
        assert data["user"]["is_owner"] == True
        
        # Verify company data
        assert "company" in data
        assert data["company"]["code"] == "KK5524"
        assert data["company"]["name"] == "KKT Constructions"
        print(f"✅ Login with KK5524 successful - company: {data['company']['name']}")

    def test_login_lowercase_code_normalized(self):
        """POST /api/auth/login normalizes lowercase code to uppercase"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "kk5524",  # lowercase
            "phone": "9000000001"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["company"]["code"] == "KK5524"
        print("✅ Lowercase code 'kk5524' normalized to 'KK5524'")

    def test_login_invalid_company_code_format(self):
        """POST /api/auth/login rejects old 4-digit format"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "5524",  # old 4-digit format
            "phone": "9000000001"
        })
        # Should fail with 401 (company not found)
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Old 4-digit format '5524' rejected")

    def test_login_invalid_credentials(self):
        """POST /api/auth/login returns 401 for wrong phone"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "KK5524",
            "phone": "9999999999"  # wrong phone
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print("✅ Invalid credentials properly rejected")


# ═══════════════════════════════════════════════════════════════════════════
# Test company signup with 6-char code generation
# ═══════════════════════════════════════════════════════════════════════════

class TestCompanySignupWith6CharCode:
    """Test POST /api/auth/signup/company generates 6-char code"""
    
    def test_company_signup_generates_6char_code(self):
        """Company signup creates 6-char code: 2 letters from name + 4 digits"""
        unique_phone = f"90{int(time.time()) % 100000000:08d}"
        # Use unique digits based on timestamp to avoid collisions
        unique_digits = f"{int(time.time()) % 10000:04d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "Zeta Enterprise Corp",  # Use Z prefix to avoid collisions
            "phone": unique_phone,
            "owner_name": "Test Owner",
            "owner_digits_4": unique_digits
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify 6-char code generated
        assert "company_code" in data
        code = data["company_code"]
        assert len(code) == 6, f"Expected 6-char code, got {len(code)}: {code}"
        assert code[:2].isalpha(), f"First 2 chars should be letters: {code}"
        assert code[2:].isdigit(), f"Last 4 chars should be digits: {code}"
        assert code == f"ZE{unique_digits}", f"Expected 'ZE{unique_digits}' (from 'Zeta Enterprise'), got {code}"
        
        # Verify token
        assert "token" in data
        
        # Verify user
        assert data["user"]["is_owner"] == True
        
        print(f"✅ Company signup created 6-char code: {code}")
    
    def test_company_signup_with_short_name(self):
        """Company signup pads short names with X"""
        unique_phone = f"91{int(time.time()) % 100000000:08d}"
        # Use unique digits
        unique_digits = f"{(int(time.time()) + 1) % 10000:04d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "Q",  # only 1 letter
            "phone": unique_phone,
            "owner_name": "Short Owner",
            "owner_digits_4": unique_digits
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        code = data["company_code"]
        # Should be "QX{digits}" (1 letter + X + 4 digits)
        assert len(code) == 6
        assert code[:2] == "QX", f"Expected 'QX' prefix for single letter company, got {code}"
        print(f"✅ Short company name padded correctly: {code}")

    def test_company_signup_with_numbers_in_name(self):
        """Company signup ignores numbers in company name"""
        unique_phone = f"92{int(time.time()) % 100000000:08d}"
        # Use unique digits
        unique_digits = f"{(int(time.time()) + 2) % 10000:04d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "123 YZ Builders 456",  # Use YZ prefix
            "phone": unique_phone,
            "owner_name": "Numeric Owner",
            "owner_digits_4": unique_digits
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        code = data["company_code"]
        # Should extract first 2 letters: "YZ{digits}"
        assert len(code) == 6
        assert code[:2] == "YZ", f"Expected 'YZ' prefix from '123 YZ', got {code}"
        print(f"✅ Numbers in name ignored correctly: {code}")

    def test_company_signup_strips_nondigits(self):
        """Company signup strips non-digits and pads to 4 digits"""
        unique_phone = f"93{int(time.time()) % 100000000:08d}"
        # Use unique digits
        unique_digits = f"{(int(time.time()) + 3) % 10000:04d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "WX Stripped Corp",  # Use WX prefix
            "phone": unique_phone,
            "owner_name": "Strip Owner",
            "owner_digits_4": f"a{unique_digits[1:]}bc"  # mixed - should extract digits
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        code = data["company_code"]
        assert len(code) == 6
        assert code[:2] == "WX", f"Expected 'WX' prefix, got {code}"
        print(f"✅ Non-digits stripped, code generated: {code}")


# ═══════════════════════════════════════════════════════════════════════════
# Test duplicate company code blocking
# ═══════════════════════════════════════════════════════════════════════════

class TestDuplicateCompanyCodeBlocking:
    """Test that duplicate company codes are blocked"""
    
    def test_duplicate_code_rejected(self):
        """Attempting to create company with same code as KK5524 fails"""
        unique_phone = f"94{int(time.time()) % 100000000:08d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/company", json={
            "company_name": "KK New Company",  # would generate KK prefix
            "phone": unique_phone,
            "owner_name": "Duplicate Owner",
            "owner_digits_4": "5524"  # same as KK5524
        })
        # Should fail with 400 - duplicate code
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        data = response.json()
        assert "detail" in data
        assert "already taken" in data["detail"].lower() or "KK5524" in data["detail"]
        print(f"✅ Duplicate code KK5524 properly rejected: {data['detail']}")


# ═══════════════════════════════════════════════════════════════════════════
# Test employee signup with 6-char code
# ═══════════════════════════════════════════════════════════════════════════

class TestEmployeeSignupWith6CharCode:
    """Test POST /api/auth/signup/employee accepts 6-char code"""
    
    def test_employee_signup_with_6char_code(self):
        """Employee signup accepts 6-char company code"""
        unique_phone = f"95{int(time.time()) % 100000000:08d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": "KK5524",
            "phone": unique_phone,
            "name": "Test Employee"
        })
        # Should succeed with pending status
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["status"] == "pending"
        assert "user_id" in data
        print(f"✅ Employee signup with KK5524 successful - status: {data['status']}")

    def test_employee_signup_lowercase_code_normalized(self):
        """Employee signup normalizes lowercase code"""
        unique_phone = f"96{int(time.time()) % 100000000:08d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": "kk5524",  # lowercase
            "phone": unique_phone,
            "name": "Lowercase Employee"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✅ Lowercase employee code normalized")

    def test_employee_signup_invalid_code_format(self):
        """Employee signup rejects invalid code format"""
        unique_phone = f"97{int(time.time()) % 100000000:08d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": "INVALID",  # 7 chars, wrong format
            "phone": unique_phone,
            "name": "Invalid Employee"
        })
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✅ Invalid code format rejected")

    def test_employee_signup_nonexistent_code(self):
        """Employee signup rejects non-existent company code"""
        unique_phone = f"98{int(time.time()) % 100000000:08d}"
        response = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={
            "company_code": "ZZ9999",  # valid format but doesn't exist
            "phone": unique_phone,
            "name": "Nonexistent Employee"
        })
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        data = response.json()
        assert "detail" in data
        print("✅ Non-existent code properly rejected")


# ═══════════════════════════════════════════════════════════════════════════
# Test backend validation helpers
# ═══════════════════════════════════════════════════════════════════════════

class TestBackendCodeValidation:
    """Test the backend validates 6-char format AA0000"""
    
    def test_code_format_validation(self):
        """Test various code formats against login"""
        invalid_formats = [
            ("12345", "5 digits no letters"),
            ("ABCDE", "5 letters no digits"),
            ("A1234", "only 1 letter"),
            ("ABC123", "3 letters + 3 digits"),
            ("AB12345", "7 chars total"),
            ("AB123", "5 chars total"),
        ]
        for code, desc in invalid_formats:
            response = requests.post(f"{BASE_URL}/api/auth/login", json={
                "company_code": code,
                "phone": "9000000001"
            })
            # Should fail (either invalid format or not found)
            assert response.status_code in [400, 401], f"Code '{code}' ({desc}) should fail, got {response.status_code}"
        print("✅ All invalid code formats rejected")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
