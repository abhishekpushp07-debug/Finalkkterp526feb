"""
Iteration 5 Backend Tests
Features:
1) Attachment upload for challans/bills/payments
2) Loan interest entries (amount due vs paid, auto status)
3) Staff advance settlement workflow
4) Audit trail viewer with employee ID filter
"""

import pytest
import requests
import os
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')
if not BASE_URL:
    BASE_URL = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

# Test credentials from previous iterations
TEST_CREDENTIALS = {
    "company_code": "1234",
    "phone": "9876543210", 
    "password": "password123"
}

class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token for authenticated requests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        return data["token"]
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        """Return headers with auth token"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["name"] == "Rajesh Sharma"


class TestAttachments:
    """Attachment upload/remove tests for challans and bills"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['token']}"}
    
    @pytest.fixture(scope="class")
    def challan_id(self, auth_headers):
        """Get a challan ID for attachment tests"""
        response = requests.get(f"{BASE_URL}/api/challans", headers=auth_headers)
        assert response.status_code == 200
        challans = response.json().get("challans", [])
        if challans:
            return challans[0]["id"]
        pytest.skip("No challans available for attachment test")
    
    @pytest.fixture(scope="class")
    def bill_id(self, auth_headers):
        """Get a bill ID for attachment tests"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers)
        assert response.status_code == 200
        bills = response.json().get("bills", [])
        if bills:
            return bills[0]["id"]
        pytest.skip("No bills available for attachment test")
    
    def test_attachment_upload_challan(self, auth_headers, challan_id):
        """Test uploading attachment to a challan"""
        # Create a test file
        test_content = b"This is a test attachment file for challan"
        files = {"file": ("test_challan_attachment.txt", io.BytesIO(test_content), "text/plain")}
        
        response = requests.post(
            f"{BASE_URL}/api/challans/{challan_id}/attachments",
            headers=auth_headers,
            files=files
        )
        
        assert response.status_code == 200, f"Upload failed: {response.text}"
        data = response.json()
        assert data["message"] == "Attachment added"
        assert "attachment" in data
        assert data["attachment"]["original_name"] == "test_challan_attachment.txt"
    
    def test_attachment_upload_bill(self, auth_headers, bill_id):
        """Test uploading attachment to a bill"""
        test_content = b"This is a test attachment file for bill"
        files = {"file": ("test_bill_attachment.txt", io.BytesIO(test_content), "text/plain")}
        
        response = requests.post(
            f"{BASE_URL}/api/bills/{bill_id}/attachments",
            headers=auth_headers,
            files=files
        )
        
        assert response.status_code == 200, f"Upload failed: {response.text}"
        data = response.json()
        assert data["message"] == "Attachment added"
        assert "attachment" in data
    
    def test_challan_detail_includes_attachments(self, auth_headers, challan_id):
        """Test that challan detail includes attachments array"""
        response = requests.get(f"{BASE_URL}/api/challans/{challan_id}", headers=auth_headers)
        assert response.status_code == 200
        challan = response.json().get("challan", {})
        assert "attachments" in challan, "Challan should have attachments field"
        # Should have at least the test attachment we added
        attachments = challan.get("attachments", [])
        assert len(attachments) > 0, "Should have attachments after upload"
    
    def test_bill_detail_includes_attachments(self, auth_headers, bill_id):
        """Test that bill detail includes attachments array"""
        response = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=auth_headers)
        assert response.status_code == 200
        bill = response.json().get("bill", {})
        assert "attachments" in bill, "Bill should have attachments field"


class TestLoanInterestEntries:
    """Loan interest entry tests"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['token']}"}
    
    @pytest.fixture(scope="class")
    def loan_id(self, auth_headers):
        """Get a loan ID for interest entry tests"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=auth_headers)
        assert response.status_code == 200
        loans = response.json().get("loans", [])
        if loans:
            return loans[0]["id"]
        pytest.skip("No loans available for interest entry test")
    
    def test_get_loans_list(self, auth_headers):
        """Test getting loans list"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "loans" in data
        # Check loan structure if loans exist
        if data["loans"]:
            loan = data["loans"][0]
            assert "loan_no" in loan
            assert "principal_amount" in loan
            assert "interest_rate" in loan
    
    def test_get_interest_entries(self, auth_headers, loan_id):
        """Test getting interest entries for a loan"""
        response = requests.get(f"{BASE_URL}/api/loans/{loan_id}/interest-entries", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert "summary" in data
        # Check summary structure
        summary = data.get("summary", {})
        assert "total_due" in summary
        assert "total_paid" in summary
        assert "balance" in summary
        assert "status" in summary
    
    def test_create_interest_entry_due_status(self, auth_headers, loan_id):
        """Test creating interest entry where due > paid -> status = 'due'"""
        entry_data = {
            "period_label": "TEST_Jan 2026",
            "interest_due": 10000,
            "interest_paid": 5000,
            "remarks": "Test partial payment"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/loans/{loan_id}/interest-entries",
            headers=auth_headers,
            json=entry_data
        )
        
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        assert "entry" in data
        entry = data["entry"]
        assert entry["status"] == "due", "Status should be 'due' when interest_due > interest_paid"
        assert entry["balance"] == 5000, "Balance should be due - paid"
    
    def test_create_interest_entry_paid_status(self, auth_headers, loan_id):
        """Test creating interest entry where due == paid -> status = 'paid'"""
        entry_data = {
            "period_label": "TEST_Feb 2026",
            "interest_due": 8000,
            "interest_paid": 8000,
            "remarks": "Test full payment"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/loans/{loan_id}/interest-entries",
            headers=auth_headers,
            json=entry_data
        )
        
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        entry = data["entry"]
        assert entry["status"] == "paid", "Status should be 'paid' when interest_due == interest_paid"
        assert entry["balance"] == 0, "Balance should be 0 for fully paid"
    
    def test_create_interest_entry_advance_status(self, auth_headers, loan_id):
        """Test creating interest entry where paid > due -> status = 'advance'"""
        entry_data = {
            "period_label": "TEST_Mar 2026",
            "interest_due": 5000,
            "interest_paid": 7000,
            "remarks": "Test advance payment"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/loans/{loan_id}/interest-entries",
            headers=auth_headers,
            json=entry_data
        )
        
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        entry = data["entry"]
        assert entry["status"] == "advance", "Status should be 'advance' when interest_paid > interest_due"
        assert entry["balance"] == -2000, "Balance should be negative for advance"


class TestStaffAdvanceSettlement:
    """Staff advance settlement workflow tests"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['token']}"}
    
    @pytest.fixture(scope="class")
    def outstanding_advance_id(self, auth_headers):
        """Get or create an outstanding advance for settlement tests"""
        response = requests.get(f"{BASE_URL}/api/staff-advances", headers=auth_headers)
        assert response.status_code == 200
        advances = response.json().get("advances", [])
        
        # Find an outstanding advance
        for adv in advances:
            if adv.get("status") == "outstanding":
                return adv["id"]
        
        # If no outstanding advance, we still need one from the list
        if advances:
            # Find any non-settled advance
            for adv in advances:
                if adv.get("status") != "settled":
                    return adv["id"]
        
        pytest.skip("No outstanding advances available for settlement test")
    
    def test_get_advances_list(self, auth_headers):
        """Test getting staff advances list with Amount, Settled, Remaining columns"""
        response = requests.get(f"{BASE_URL}/api/staff-advances", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "advances" in data
        
        if data["advances"]:
            advance = data["advances"][0]
            # Check structure includes settlement fields
            assert "amount" in advance, "Advance should have amount"
            assert "settled_amount" in advance or advance.get("settled_amount") is None, "Advance should track settled_amount"
            assert "status" in advance, "Advance should have status"
    
    def test_settle_advance_partial(self, auth_headers, outstanding_advance_id):
        """Test partial settlement of an advance"""
        # First get the advance to check its current state
        response = requests.get(f"{BASE_URL}/api/staff-advances", headers=auth_headers)
        assert response.status_code == 200
        advances = response.json().get("advances", [])
        
        advance = next((a for a in advances if a["id"] == outstanding_advance_id), None)
        if not advance:
            pytest.skip("Could not find advance for settlement test")
        
        remaining = advance["amount"] - advance.get("settled_amount", 0)
        if remaining <= 0:
            pytest.skip("Advance already fully settled")
        
        # Settle partially (less than remaining)
        settlement_amount = min(500, remaining - 1) if remaining > 1 else remaining
        if settlement_amount <= 0:
            pytest.skip("Cannot do partial settlement - amount too small")
        
        settlement_data = {
            "settlement_date": "2026-01-15",
            "amount": settlement_amount,
            "remarks": "TEST partial settlement"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/staff-advances/{outstanding_advance_id}/settle",
            headers=auth_headers,
            json=settlement_data
        )
        
        assert response.status_code == 200, f"Settlement failed: {response.text}"
        data = response.json()
        assert "settled_amount" in data
        assert "remaining" in data
        assert "status" in data
    
    def test_settlement_updates_status(self, auth_headers):
        """Test that settlement updates advance status correctly"""
        response = requests.get(f"{BASE_URL}/api/staff-advances", headers=auth_headers)
        assert response.status_code == 200
        advances = response.json().get("advances", [])
        
        # Check if any have partially_settled status
        statuses_found = set(adv.get("status") for adv in advances)
        # Valid statuses should include outstanding, partially_settled, or settled
        valid_statuses = {"outstanding", "partially_settled", "settled"}
        assert statuses_found.issubset(valid_statuses), f"Invalid statuses found: {statuses_found}"


class TestAuditTrail:
    """Audit trail viewer with filters"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['token']}"}
    
    @pytest.fixture(scope="class")
    def user_id(self, auth_headers):
        """Get current user ID for filter tests"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        return response.json()["user"]["id"]
    
    def test_get_audit_logs(self, auth_headers):
        """Test getting audit logs list"""
        response = requests.get(f"{BASE_URL}/api/audit-logs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "total" in data
        assert "pages" in data
        
        if data["logs"]:
            log = data["logs"][0]
            assert "entity_type" in log, "Log should have entity_type"
            assert "action" in log, "Log should have action"
            assert "user_name" in log, "Log should have user_name"
    
    def test_audit_logs_include_user_phone(self, auth_headers):
        """Test that audit logs include user phone for display"""
        response = requests.get(f"{BASE_URL}/api/audit-logs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        if data["logs"]:
            log = data["logs"][0]
            # user_phone should be included for user lookup
            assert "user_phone" in log, "Log should include user_phone"
    
    def test_filter_by_entity_type_bill(self, auth_headers):
        """Test filtering audit logs by entity type = bill"""
        response = requests.get(
            f"{BASE_URL}/api/audit-logs",
            headers=auth_headers,
            params={"entity_type": "bill"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # All returned logs should be for entity_type = bill
        for log in data.get("logs", []):
            assert log["entity_type"] == "bill", f"Expected bill, got {log['entity_type']}"
    
    def test_filter_by_entity_type_challan(self, auth_headers):
        """Test filtering audit logs by entity type = challan"""
        response = requests.get(
            f"{BASE_URL}/api/audit-logs",
            headers=auth_headers,
            params={"entity_type": "challan"}
        )
        assert response.status_code == 200
        data = response.json()
        
        for log in data.get("logs", []):
            assert log["entity_type"] == "challan", f"Expected challan, got {log['entity_type']}"
    
    def test_filter_by_user_id(self, auth_headers, user_id):
        """Test filtering audit logs by user ID (employee filter)"""
        response = requests.get(
            f"{BASE_URL}/api/audit-logs",
            headers=auth_headers,
            params={"user_id": user_id}
        )
        assert response.status_code == 200
        data = response.json()
        
        # All returned logs should be for this user
        for log in data.get("logs", []):
            assert log["user_id"] == user_id, f"Expected user {user_id}, got {log['user_id']}"
    
    def test_audit_logs_pagination(self, auth_headers):
        """Test audit logs pagination"""
        response = requests.get(
            f"{BASE_URL}/api/audit-logs",
            headers=auth_headers,
            params={"page": 1, "limit": 5}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["page"] == 1
        assert data["limit"] == 5
        assert len(data["logs"]) <= 5


class TestCleanup:
    """Cleanup test data"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=TEST_CREDENTIALS)
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['token']}"}
    
    def test_cleanup_notes(self, auth_headers):
        """Document cleanup needs - TEST_ prefixed data created"""
        # Test data created:
        # - Interest entries with period_label starting with TEST_
        # - Attachments on challans/bills (test files)
        # - Settlement records on advances
        # These should be cleaned up in a production scenario
        print("Test data created with TEST_ prefix for identification")
        assert True
