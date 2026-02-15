"""
Test Iteration 4 Features:
- Challan Detail Page (GET /api/challans/{id})
- Bill Detail Page (GET /api/bills/{id})
- Edit Bill/Payment/Expense (GET+PUT endpoints)
- Loans module (GET/POST /api/loans)
- Staff Advances module (GET/POST /api/staff-advances)
- PDF Export (GET /api/reports/export/pdf)
- RBAC permissions (admin user has all permissions)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

class TestAuthentication:
    """Authentication and RBAC tests"""

    def test_login_admin_user(self):
        """Login with admin credentials and verify permissions"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in response"
        assert "user" in data, "No user in response"
        user = data["user"]
        assert user.get("is_admin") == True or user.get("is_owner") == True, "User should be admin"
        print(f"PASS: Login successful for {user.get('name')}, is_admin={user.get('is_admin')}")

@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for tests"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": "1234",
        "phone": "9876543210",
        "password": "password123"
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip("Authentication failed")

@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}

class TestChallanDetailPage:
    """Tests for Challan Detail endpoint"""

    def test_get_challans_list(self, auth_headers):
        """Get list of challans"""
        response = requests.get(f"{BASE_URL}/api/challans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "challans" in data
        assert "total" in data
        print(f"PASS: Got {data['total']} challans")

    def test_get_challan_detail(self, auth_headers):
        """Get challan detail by ID"""
        # First get a challan ID
        list_response = requests.get(f"{BASE_URL}/api/challans?limit=1", headers=auth_headers)
        assert list_response.status_code == 200
        challans = list_response.json().get("challans", [])
        
        if not challans:
            pytest.skip("No challans available")
        
        challan_id = challans[0]["id"]
        
        # Get challan detail
        response = requests.get(f"{BASE_URL}/api/challans/{challan_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "challan" in data
        challan = data["challan"]
        assert "challan_no" in challan
        assert "status" in challan
        assert "line_items" in challan
        assert "total_amount" in challan
        print(f"PASS: Got challan detail: {challan['challan_no']}, status={challan['status']}")

class TestBillDetailPage:
    """Tests for Bill Detail endpoint"""

    def test_get_bills_list(self, auth_headers):
        """Get list of bills"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "bills" in data
        assert "total" in data
        print(f"PASS: Got {data['total']} bills")

    def test_get_bill_detail(self, auth_headers):
        """Get bill detail by ID"""
        # First get a bill ID
        list_response = requests.get(f"{BASE_URL}/api/bills?limit=1", headers=auth_headers)
        assert list_response.status_code == 200
        bills = list_response.json().get("bills", [])
        
        if not bills:
            pytest.skip("No bills available")
        
        bill_id = bills[0]["id"]
        
        # Get bill detail
        response = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "bill" in data
        bill = data["bill"]
        assert "bill_no" in bill
        assert "bill_type" in bill
        assert "line_items" in bill
        assert "subtotal" in bill
        assert "tax_amount" in bill
        assert "total_amount" in bill
        print(f"PASS: Got bill detail: {bill['bill_no']}, type={bill['bill_type']}, total={bill['total_amount']}")

class TestExpenseEditFeature:
    """Tests for Expense GET and PUT endpoints"""

    def test_get_expense_detail(self, auth_headers):
        """Get expense detail by ID"""
        # First get an expense ID
        list_response = requests.get(f"{BASE_URL}/api/expenses?limit=1", headers=auth_headers)
        assert list_response.status_code == 200
        expenses = list_response.json().get("expenses", [])
        
        if not expenses:
            pytest.skip("No expenses available")
        
        expense_id = expenses[0]["id"]
        
        # Get expense detail
        response = requests.get(f"{BASE_URL}/api/expenses/{expense_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "expense" in data
        expense = data["expense"]
        assert "expense_no" in expense
        assert "category" in expense
        assert "amount" in expense
        print(f"PASS: Got expense detail: {expense['expense_no']}, category={expense['category']}")

    def test_update_expense(self, auth_headers):
        """Test updating an expense"""
        # Get site ID first
        sites_response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        sites = sites_response.json().get("sites", [])
        if not sites:
            pytest.skip("No sites available")
        site_id = sites[0]["id"]

        # Create a test expense
        create_response = requests.post(f"{BASE_URL}/api/expenses", headers=auth_headers, json={
            "expense_date": "2025-01-15",
            "site_id": site_id,
            "category": "Miscellaneous",
            "description": "TEST_expense for update test",
            "is_cash": True,
            "amount": 100.0
        })
        assert create_response.status_code == 200
        expense_id = create_response.json()["expense"]["id"]
        
        # Update the expense
        update_response = requests.put(f"{BASE_URL}/api/expenses/{expense_id}", headers=auth_headers, json={
            "expense_date": "2025-01-15",
            "site_id": site_id,
            "category": "Travel",
            "description": "TEST_expense updated",
            "is_cash": False,
            "amount": 150.0
        })
        assert update_response.status_code == 200
        
        # Verify update
        verify_response = requests.get(f"{BASE_URL}/api/expenses/{expense_id}", headers=auth_headers)
        assert verify_response.status_code == 200
        updated_expense = verify_response.json()["expense"]
        assert updated_expense["category"] == "Travel"
        assert updated_expense["description"] == "TEST_expense updated"
        assert updated_expense["amount"] == 150.0
        print("PASS: Expense update successful")

class TestLoansModule:
    """Tests for Loans module"""

    def test_get_loans_list(self, auth_headers):
        """Get list of loans"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "loans" in data
        print(f"PASS: Got {len(data['loans'])} loans")

    def test_create_loan_requires_lender(self, auth_headers):
        """Test loan creation requires lender party"""
        # Try to create without lender - should fail
        response = requests.post(f"{BASE_URL}/api/loans", headers=auth_headers, json={
            "lender_party_id": "",
            "principal_amount": 100000,
            "interest_rate": 12,
            "start_date": "2025-01-01"
        })
        # Expect validation error or 4xx response since lender_party_id is required
        assert response.status_code in [400, 404, 422], "Should require valid lender"
        print("PASS: Loan creation correctly requires lender party")

class TestStaffAdvancesModule:
    """Tests for Staff Advances module"""

    def test_get_advances_list(self, auth_headers):
        """Get list of staff advances"""
        response = requests.get(f"{BASE_URL}/api/staff-advances", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "advances" in data
        print(f"PASS: Got {len(data['advances'])} advances")

    def test_create_staff_advance(self, auth_headers):
        """Test creating a staff advance"""
        # Get a staff party ID
        parties_response = requests.get(f"{BASE_URL}/api/parties?party_type=staff", headers=auth_headers)
        staff_parties = parties_response.json().get("parties", [])
        
        if not staff_parties:
            pytest.skip("No staff parties available")
        
        staff_party_id = staff_parties[0]["id"]
        
        # Create advance
        response = requests.post(f"{BASE_URL}/api/staff-advances", headers=auth_headers, json={
            "advance_date": "2025-01-15",
            "staff_party_id": staff_party_id,
            "amount": 5000,
            "is_cash": True,
            "purpose": "TEST_advance for testing"
        })
        assert response.status_code == 200, f"Failed to create advance: {response.text}"
        data = response.json()
        assert "advance" in data
        advance = data["advance"]
        assert "advance_no" in advance
        assert advance["amount"] == 5000
        print(f"PASS: Created advance: {advance['advance_no']}")

class TestPDFExport:
    """Tests for PDF export functionality"""

    def test_export_bill_register_pdf(self, auth_headers):
        """Test PDF export for bill register"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/pdf?report_type=bill-register",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert len(response.content) > 0
        # PDF files start with %PDF
        assert response.content[:4] == b'%PDF', "Response should be a PDF file"
        print(f"PASS: Bill register PDF export works, size={len(response.content)} bytes")

    def test_export_payment_register_pdf(self, auth_headers):
        """Test PDF export for payment register"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/pdf?report_type=payment-register",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert len(response.content) > 0
        assert response.content[:4] == b'%PDF', "Response should be a PDF file"
        print(f"PASS: Payment register PDF export works, size={len(response.content)} bytes")

    def test_export_dues_summary_pdf(self, auth_headers):
        """Test PDF export for dues summary"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/pdf?report_type=dues-summary",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert len(response.content) > 0
        assert response.content[:4] == b'%PDF', "Response should be a PDF file"
        print(f"PASS: Dues summary PDF export works, size={len(response.content)} bytes")

class TestPaymentEditFeature:
    """Tests for Payment GET and PUT endpoints"""

    def test_get_payment_detail(self, auth_headers):
        """Get payment detail by ID"""
        # First get a payment ID
        list_response = requests.get(f"{BASE_URL}/api/payments?limit=1", headers=auth_headers)
        assert list_response.status_code == 200
        payments = list_response.json().get("payments", [])
        
        if not payments:
            pytest.skip("No payments available")
        
        payment_id = payments[0]["id"]
        
        # Get payment detail
        response = requests.get(f"{BASE_URL}/api/payments/{payment_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "payment" in data
        payment = data["payment"]
        assert "payment_no" in payment
        assert "payment_type" in payment
        assert "amount" in payment
        print(f"PASS: Got payment detail: {payment['payment_no']}, type={payment['payment_type']}")

class TestBillEditFeature:
    """Tests for Bill PUT endpoint"""

    def test_update_bill(self, auth_headers):
        """Test updating a bill"""
        # Get first bill
        list_response = requests.get(f"{BASE_URL}/api/bills?limit=1", headers=auth_headers)
        bills = list_response.json().get("bills", [])
        
        if not bills:
            pytest.skip("No bills available")
        
        bill = bills[0]
        bill_id = bill["id"]
        
        # Get full bill details
        detail_response = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=auth_headers)
        full_bill = detail_response.json()["bill"]
        
        # Update the bill with new remarks
        update_payload = {
            "bill_date": full_bill["bill_date"],
            "bill_type": full_bill["bill_type"],
            "site_id": full_bill["site_id"],
            "party_id": full_bill["party_id"],
            "party_type": full_bill.get("party_type", "supplier"),
            "line_items": [{
                "item_name": line.get("item_name", "Item"),
                "quantity": line.get("quantity", 1),
                "rate": line.get("rate", 0),
                "amount": line.get("amount", 0),
                "unit": line.get("unit", "nos"),
                "tax_percent": line.get("tax_percent", 0),
                "tax_amount": line.get("tax_amount", 0),
                "total_amount": line.get("total_amount", line.get("amount", 0))
            } for line in full_bill.get("line_items", [])],
            "subtotal": full_bill.get("subtotal", 0),
            "tax_amount": full_bill.get("tax_amount", 0),
            "total_amount": full_bill.get("total_amount", 0),
            "remarks": "TEST_Updated via API test"
        }
        
        response = requests.put(f"{BASE_URL}/api/bills/{bill_id}", headers=auth_headers, json=update_payload)
        assert response.status_code == 200, f"Failed to update bill: {response.text}"
        print("PASS: Bill update successful")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
