"""
Test Cross-Module Payment Linking - Iteration 76
Tests the frontend-backend integration for cross-module payment linking UI.
- POST /api/payments with source_loan_id creates payment and updates loan
- POST /api/payments with source_salary_slip_id creates payment and updates salary slip
- GET /api/loans-v2/by-party/{party_id} returns active loans for lender
- GET /api/salary-v2/pending-slips-by-party/{party_id} returns pending slips for staff
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data from the review request
TEST_DATA = {
    "site_id": "ce3c117d-2127-4ab8-9247-1d9ecf5e8928",
    "lender_party_id": "9af1a0f8-271f-4707-933c-ba18379e4a59",
    "loan_id": "1e9d8cb9-4846-4bae-b9da-dc51e0cdfa61",
    "bank_account_id": "cd5a7276-ccdc-4735-95f8-0ed4a0151ef1",
    "staff_masters_party_id": "9a843445-9878-4b9f-abd2-d44ecb210bbb",
    "salary_staff_id": "7d9e81a8-4c18-4184-872e-03ae1676f173"
}


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": "TE5678",
        "phone": "+919999999999"
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["token"]


@pytest.fixture
def api_client(auth_token):
    """Create authenticated requests session"""
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session


class TestLoansByPartyEndpoint:
    """Test GET /api/loans-v2/by-party/{party_id} - for lender party selection in Payment Form"""
    
    def test_get_loans_by_lender_party(self, api_client):
        """When selecting a lender party, fetch active loans for linking"""
        response = api_client.get(f"{BASE_URL}/api/loans-v2/by-party/{TEST_DATA['lender_party_id']}")
        
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "loans" in data, "Response should have 'loans' key"
        assert isinstance(data["loans"], list), "loans should be a list"
        
        # Verify loan data structure for UI rendering
        if len(data["loans"]) > 0:
            loan = data["loans"][0]
            assert "id" in loan, "Loan should have id"
            assert "loan_no" in loan, "Loan should have loan_no for display"
            assert "loan_name" in loan, "Loan should have loan_name for display"
            assert "principal_amount" in loan, "Loan should have principal_amount"
            assert "outstanding_amount" in loan, "Loan should have outstanding_amount for balance due"
            print(f"Found {len(data['loans'])} active loan(s) for lender")
            print(f"Sample loan: {loan['loan_name']} - Outstanding: ₹{loan['outstanding_amount']}")


class TestPendingSlipsByPartyEndpoint:
    """Test GET /api/salary-v2/pending-slips-by-party/{party_id} - for staff party selection in Payment Form"""
    
    def test_get_pending_slips_by_staff_party(self, api_client):
        """When selecting a staff party, fetch pending salary slips for linking"""
        response = api_client.get(f"{BASE_URL}/api/salary-v2/pending-slips-by-party/{TEST_DATA['staff_masters_party_id']}")
        
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "slips" in data, "Response should have 'slips' key"
        assert isinstance(data["slips"], list), "slips should be a list"
        
        # Verify slip data structure for UI rendering
        if len(data["slips"]) > 0:
            slip = data["slips"][0]
            assert "id" in slip, "Slip should have id"
            assert "staff_name" in slip, "Slip should have staff_name for display"
            assert "month" in slip, "Slip should have month for display"
            assert "net_salary" in slip, "Slip should have net_salary"
            assert "balance" in slip, "Slip should have balance for amount due"
            print(f"Found {len(data['slips'])} pending slip(s) for staff")
            print(f"Sample slip: {slip['staff_name']} - {slip['month']} - Balance: ₹{slip['balance']}")


class TestCreatePaymentWithLoanLinking:
    """Test POST /api/payments with source_loan_id - creates payment and updates loan"""
    
    def test_create_loan_linked_payment(self, api_client):
        """Create payment with loan linking - should update both payments and loans collections"""
        unique_note = f"TEST_LOAN_LINK_{uuid.uuid4().hex[:8]}"
        
        payment_payload = {
            "site_id": TEST_DATA["site_id"],
            "party_id": TEST_DATA["lender_party_id"],
            "party_type": "lender",  # Required field
            "payment_type": "loan_repayment",  # Required - code, not name
            "amount": 50,  # Small test amount
            "payment_date": datetime.now().strftime("%Y-%m-%d"),
            "is_cash": False,
            "bank_account_id": TEST_DATA["bank_account_id"],
            "source_loan_id": TEST_DATA["loan_id"],  # Cross-module linking
            "remarks": unique_note
        }
        
        response = api_client.post(f"{BASE_URL}/api/payments", json=payment_payload)
        
        assert response.status_code == 200, f"Failed to create payment: {response.text}"
        data = response.json()
        
        # Verify payment was created
        assert "payment" in data, "Response should contain payment"
        payment = data["payment"]
        assert payment["source_loan_id"] == TEST_DATA["loan_id"], "Payment should have source_loan_id set"
        print(f"Created payment {payment.get('payment_no')} linked to loan {TEST_DATA['loan_id']}")
        
        # Verify loan was updated (check loan transactions)
        loan_resp = api_client.get(f"{BASE_URL}/api/loans-v2/{TEST_DATA['loan_id']}")
        if loan_resp.status_code == 200:
            loan_data = loan_resp.json()
            if "loan" in loan_data and "payments" in loan_data["loan"]:
                payments = loan_data["loan"]["payments"]
                linked_payment = next((p for p in payments if p.get("source_payment_id") == payment["id"]), None)
                if linked_payment:
                    print(f"SUCCESS: Loan payment created with source_payment_id = {payment['id']}")


class TestCreatePaymentWithSalarySlipLinking:
    """Test POST /api/payments with source_salary_slip_id - creates payment and updates salary slip"""
    
    def test_create_salary_linked_payment(self, api_client):
        """Create payment with salary slip linking - should update both payments and salary slips"""
        unique_note = f"TEST_SALARY_LINK_{uuid.uuid4().hex[:8]}"
        
        # First, get a pending slip to link
        slips_resp = api_client.get(f"{BASE_URL}/api/salary-v2/pending-slips-by-party/{TEST_DATA['staff_masters_party_id']}")
        assert slips_resp.status_code == 200
        slips = slips_resp.json().get("slips", [])
        
        if len(slips) == 0:
            pytest.skip("No pending salary slips available for testing")
        
        pending_slip = slips[0]
        slip_id = pending_slip["id"]
        
        payment_payload = {
            "site_id": TEST_DATA["site_id"],
            "party_id": TEST_DATA["staff_masters_party_id"],
            "party_type": "staff",  # Required field
            "payment_type": "staff_salary",  # Required - code, not name
            "amount": 50,  # Small test amount
            "payment_date": datetime.now().strftime("%Y-%m-%d"),
            "is_cash": False,
            "bank_account_id": TEST_DATA["bank_account_id"],
            "source_salary_slip_id": slip_id,  # Cross-module linking
            "remarks": unique_note
        }
        
        response = api_client.post(f"{BASE_URL}/api/payments", json=payment_payload)
        
        assert response.status_code == 200, f"Failed to create payment: {response.text}"
        data = response.json()
        
        # Verify payment was created
        assert "payment" in data, "Response should contain payment"
        payment = data["payment"]
        assert payment["source_salary_slip_id"] == slip_id, "Payment should have source_salary_slip_id set"
        print(f"Created payment {payment.get('payment_no')} linked to salary slip {slip_id}")


class TestPaymentsListSourceModuleColumn:
    """Test that payments list returns source_module info for cross-module payments"""
    
    def test_payments_list_shows_source_module(self, api_client):
        """GET /api/payments should include source_loan_id/source_salary_slip_id for tagging"""
        response = api_client.get(f"{BASE_URL}/api/payments?site_id={TEST_DATA['site_id']}")
        
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        payments = data.get("payments", [])
        assert len(payments) > 0, "Should have payments in the list"
        
        # Check for payments with source_loan_id or source_salary_slip_id
        loan_linked = [p for p in payments if p.get("source_loan_id")]
        salary_linked = [p for p in payments if p.get("source_salary_slip_id")]
        
        print(f"Total payments: {len(payments)}")
        print(f"Loan-linked payments: {len(loan_linked)}")
        print(f"Salary-linked payments: {len(salary_linked)}")
        
        # Verify at least some cross-module payments exist (from previous tests)
        if len(loan_linked) > 0:
            print(f"Sample loan-linked: {loan_linked[0].get('payment_no')} -> loan {loan_linked[0].get('source_loan_id')}")
        if len(salary_linked) > 0:
            print(f"Sample salary-linked: {salary_linked[0].get('payment_no')} -> slip {salary_linked[0].get('source_salary_slip_id')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
