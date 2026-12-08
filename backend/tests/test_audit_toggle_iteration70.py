"""
Iteration 70: Audit/Non-Audit Toggle Tests for Challans, Bills, Payments

Testing features:
1. Challan form: audit toggle visible, GST auto-toggle (default ON if GST > 0)
2. Bill form: audit toggle visible, GST auto-toggle (default ON if GST > 0)
3. Payment form: audit status based on is_cash (ACCOUNT=audit, CASH=non-audit)
4. Convert Challan→Bill: inherits is_audit from source challan
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

# Test credentials
COMPANY_CODE = "0001"
PHONE = "9000000001"

@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": COMPANY_CODE, "phone": PHONE}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    return data["token"]

@pytest.fixture(scope="module")
def test_data(auth_token):
    """Get site and party for testing"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Get a site
    sites_resp = requests.get(f"{BASE_URL}/api/sites?limit=5", headers=headers)
    sites = sites_resp.json().get("sites", [])
    # Prefer a non-office, active site
    active_sites = [s for s in sites if s.get("status") == "active" and not s.get("is_office")]
    site = active_sites[0] if active_sites else sites[0]
    
    # Get a supplier party
    parties_resp = requests.get(f"{BASE_URL}/api/parties?party_type=supplier&limit=5", headers=headers)
    parties = parties_resp.json().get("data", [])
    party = parties[0] if parties else None
    
    return {"site_id": site["id"], "party_id": party["id"] if party else None}


class TestChallanAuditToggle:
    """Test challan is_audit field - should be true if GST > 0"""
    
    def test_challan_with_gst_has_is_audit_true(self, auth_token, test_data):
        """Challan with GST% > 0 should have is_audit=True"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        challan_payload = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "vehicle_no": "TEST1234",
            "gst_percent": 18.0,  # GST > 0 should trigger is_audit=True
            "gst_amount": 180.0,
            "grand_total": 1180.0,
            "line_items": [
                {"item_name": "Test Cement", "unit": "bag", "quantity": 10, "rate": 100, "amount": 1000}
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/challans", json=challan_payload, headers=headers)
        assert response.status_code == 200, f"Create challan failed: {response.text}"
        
        challan = response.json().get("challan", {})
        assert challan.get("is_audit") == True, f"Challan with GST should have is_audit=True, got {challan.get('is_audit')}"
        print(f"✅ Challan with GST has is_audit=True: {challan.get('id')}")
    
    def test_challan_without_gst_default_is_audit_false(self, auth_token, test_data):
        """Challan without GST should have is_audit=False by default"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        challan_payload = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "vehicle_no": "TEST5678",
            "gst_percent": 0,  # No GST
            "gst_amount": 0,
            "grand_total": 1000.0,
            "line_items": [
                {"item_name": "Test Sand", "unit": "cft", "quantity": 10, "rate": 100, "amount": 1000}
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/challans", json=challan_payload, headers=headers)
        assert response.status_code == 200, f"Create challan failed: {response.text}"
        
        challan = response.json().get("challan", {})
        assert challan.get("is_audit") == False, f"Challan without GST should have is_audit=False, got {challan.get('is_audit')}"
        print(f"✅ Challan without GST has is_audit=False: {challan.get('id')}")
    
    def test_challan_manual_is_audit_override(self, auth_token, test_data):
        """Challan can manually set is_audit regardless of GST"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        # Manually set is_audit=True even without GST
        challan_payload = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "vehicle_no": "MANUAL123",
            "gst_percent": 0,
            "gst_amount": 0,
            "grand_total": 1000.0,
            "is_audit": True,  # Manual override
            "line_items": [
                {"item_name": "Manual Test", "unit": "nos", "quantity": 10, "rate": 100, "amount": 1000}
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/challans", json=challan_payload, headers=headers)
        assert response.status_code == 200, f"Create challan failed: {response.text}"
        
        challan = response.json().get("challan", {})
        assert challan.get("is_audit") == True, f"Manual is_audit should be respected, got {challan.get('is_audit')}"
        print(f"✅ Manual is_audit override works: {challan.get('id')}")


class TestBillAuditToggle:
    """Test bill is_audit field - should be true if GST > 0"""
    
    def test_bill_with_gst_has_is_audit_true(self, auth_token, test_data):
        """Bill with GST% > 0 should have is_audit=True"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        bill_payload = {
            "bill_date": datetime.now().strftime("%Y-%m-%d"),
            "bill_type": "supplier_bill",
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "subtotal": 1000.0,
            "gst_percent": 18.0,  # GST > 0 should trigger is_audit=True
            "gst_amount": 180.0,
            "total_amount": 1180.0,
            "grand_total": 1180.0,
            "line_items": [
                {"item_name": "Test Material", "unit": "bag", "quantity": 10, "rate": 100, "amount": 1000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1000}
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/bills", json=bill_payload, headers=headers)
        assert response.status_code == 200, f"Create bill failed: {response.text}"
        
        bill = response.json().get("bill", {})
        assert bill.get("is_audit") == True, f"Bill with GST should have is_audit=True, got {bill.get('is_audit')}"
        print(f"✅ Bill with GST has is_audit=True: {bill.get('id')}")
    
    def test_bill_without_gst_default_is_audit_false(self, auth_token, test_data):
        """Bill without GST should have is_audit=False by default"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        bill_payload = {
            "bill_date": datetime.now().strftime("%Y-%m-%d"),
            "bill_type": "supplier_bill",
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "subtotal": 1000.0,
            "gst_percent": 0,
            "gst_amount": 0,
            "total_amount": 1000.0,
            "grand_total": 1000.0,
            "line_items": [
                {"item_name": "No GST Material", "unit": "cft", "quantity": 10, "rate": 100, "amount": 1000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1000}
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/bills", json=bill_payload, headers=headers)
        assert response.status_code == 200, f"Create bill failed: {response.text}"
        
        bill = response.json().get("bill", {})
        assert bill.get("is_audit") == False, f"Bill without GST should have is_audit=False, got {bill.get('is_audit')}"
        print(f"✅ Bill without GST has is_audit=False: {bill.get('id')}")


class TestPaymentAuditStatus:
    """Test payment is_audit field - should be based on is_cash (ACCOUNT=audit, CASH=non-audit)"""
    
    def test_account_payment_is_audit_true(self, auth_token, test_data):
        """Payment via bank account should have is_audit=True"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        # First get a bank account
        banks_resp = requests.get(f"{BASE_URL}/api/bank-accounts", headers=headers)
        banks = banks_resp.json().get("bank_accounts", banks_resp.json().get("accounts", []))
        if not banks:
            pytest.skip("No bank accounts available for testing")
        
        bank_id = banks[0]["id"]
        
        payment_payload = {
            "payment_date": datetime.now().strftime("%Y-%m-%d"),
            "payment_type": "supplier_payment",
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "bank_account_id": bank_id,
            "is_cash": False,  # Account payment
            "amount": 5000.0,
            "reference_no": "NEFT12345"
        }
        
        response = requests.post(f"{BASE_URL}/api/payments", json=payment_payload, headers=headers)
        assert response.status_code == 200, f"Create payment failed: {response.text}"
        
        payment = response.json().get("payment", {})
        assert payment.get("is_cash") == False, f"Payment should have is_cash=False"
        assert payment.get("is_audit") == True, f"Account payment should have is_audit=True, got {payment.get('is_audit')}"
        print(f"✅ Account payment has is_audit=True: {payment.get('id')}")
    
    def test_cash_payment_is_audit_false(self, auth_token, test_data):
        """Cash payment should have is_audit=False"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        payment_payload = {
            "payment_date": datetime.now().strftime("%Y-%m-%d"),
            "payment_type": "supplier_payment",
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "is_cash": True,  # Cash payment
            "amount": 2000.0
        }
        
        response = requests.post(f"{BASE_URL}/api/payments", json=payment_payload, headers=headers)
        assert response.status_code == 200, f"Create payment failed: {response.text}"
        
        payment = response.json().get("payment", {})
        assert payment.get("is_cash") == True, f"Payment should have is_cash=True"
        assert payment.get("is_audit") == False, f"Cash payment should have is_audit=False, got {payment.get('is_audit')}"
        print(f"✅ Cash payment has is_audit=False: {payment.get('id')}")


class TestConvertChallanToBillInheritAudit:
    """Test that converting challan to bill inherits is_audit from source challan"""
    
    def test_convert_audit_challan_to_bill_inherits_audit(self, auth_token, test_data):
        """Bill from audit challan should inherit is_audit=True"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        # Create a challan with is_audit=True (with GST)
        challan_payload = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "vehicle_no": "CONVERT01",
            "gst_percent": 18.0,
            "gst_amount": 180.0,
            "grand_total": 1180.0,
            "line_items": [
                {"item_name": "Convert Test GST", "unit": "bag", "quantity": 10, "rate": 100, "amount": 1000}
            ]
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/challans", json=challan_payload, headers=headers)
        assert create_resp.status_code == 200, f"Create challan failed: {create_resp.text}"
        
        challan = create_resp.json().get("challan", {})
        challan_id = challan.get("id")
        assert challan.get("is_audit") == True, "Source challan should have is_audit=True"
        
        # Convert to bill
        convert_resp = requests.post(f"{BASE_URL}/api/challans/{challan_id}/convert-to-bill", headers=headers)
        assert convert_resp.status_code == 200, f"Convert to bill failed: {convert_resp.text}"
        
        bill = convert_resp.json().get("bill", {})
        assert bill.get("is_audit") == True, f"Converted bill should inherit is_audit=True from challan, got {bill.get('is_audit')}"
        print(f"✅ Audit challan converted to audit bill: {bill.get('id')}")
    
    def test_convert_non_audit_challan_to_bill_inherits_non_audit(self, auth_token, test_data):
        """Bill from non-audit challan should inherit is_audit=False"""
        headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
        
        # Create a challan with is_audit=False (no GST)
        challan_payload = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": test_data["site_id"],
            "party_id": test_data["party_id"],
            "party_type": "supplier",
            "vehicle_no": "CONVERT02",
            "gst_percent": 0,
            "gst_amount": 0,
            "grand_total": 1000.0,
            "line_items": [
                {"item_name": "Convert Test NoGST", "unit": "nos", "quantity": 10, "rate": 100, "amount": 1000}
            ]
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/challans", json=challan_payload, headers=headers)
        assert create_resp.status_code == 200, f"Create challan failed: {create_resp.text}"
        
        challan = create_resp.json().get("challan", {})
        challan_id = challan.get("id")
        assert challan.get("is_audit") == False, "Source challan should have is_audit=False"
        
        # Convert to bill
        convert_resp = requests.post(f"{BASE_URL}/api/challans/{challan_id}/convert-to-bill", headers=headers)
        assert convert_resp.status_code == 200, f"Convert to bill failed: {convert_resp.text}"
        
        bill = convert_resp.json().get("bill", {})
        assert bill.get("is_audit") == False, f"Converted bill should inherit is_audit=False from challan, got {bill.get('is_audit')}"
        print(f"✅ Non-audit challan converted to non-audit bill: {bill.get('id')}")


class TestPageURLs:
    """Test that all deep URLs return 200 and are accessible"""
    
    @pytest.mark.parametrize("path", [
        "/settings/masters",
        "/settings/projects",
        "/settings/mappings",
        "/challans/new",
        "/bills/new",
        "/payments/new",
        "/dashboard"
    ])
    def test_frontend_urls_accessible(self, path):
        """Test frontend URLs return 200"""
        response = requests.get(f"{BASE_URL}{path}", allow_redirects=True)
        # Frontend SPA should return 200 for any route (React router handles it)
        assert response.status_code == 200, f"URL {path} returned {response.status_code}"
        # Check that it returns HTML (not 404 error page)
        assert "<html" in response.text.lower() or "<!doctype" in response.text.lower(), f"URL {path} did not return HTML"
        print(f"✅ URL {path} accessible: status {response.status_code}")
