"""
Iteration 15 Tests - Testing 4 NEW features:
1. Bill Form - Enhanced pricing fields (discount_type, discount_value, transport, labour, other, gst_percent)
2. Payment Types API - GET /api/payment-types returns configurable types
3. Reports Hub - /api catalogs return all 105 reports
4. Universal Export - POST /api/export/report (Excel/PDF)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication for tests"""
    token = None
    
    @classmethod
    def get_token(cls):
        if cls.token:
            return cls.token
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        if response.status_code == 200:
            cls.token = response.json().get("token")
        return cls.token

@pytest.fixture(scope="module")
def auth_headers():
    """Auth headers fixture"""
    token = TestAuth.get_token()
    if not token:
        pytest.skip("Authentication failed")
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ═══════════════════════════════════════════════════════
# FEATURE 1: Payment Types API
# ═══════════════════════════════════════════════════════

class TestPaymentTypesAPI:
    """Test configurable payment types endpoint"""
    
    def test_get_payment_types_returns_list(self, auth_headers):
        """GET /api/payment-types should return 17+ payment types"""
        response = requests.get(f"{BASE_URL}/api/payment-types", headers=auth_headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "payment_types" in data, "Response should have payment_types key"
        
        types = data["payment_types"]
        assert isinstance(types, list), "payment_types should be a list"
        assert len(types) >= 17, f"Expected at least 17 payment types, got {len(types)}"
    
    def test_payment_type_has_required_fields(self, auth_headers):
        """Each payment type should have code, name, applicable_party_types"""
        response = requests.get(f"{BASE_URL}/api/payment-types", headers=auth_headers)
        assert response.status_code == 200
        
        types = response.json()["payment_types"]
        if len(types) > 0:
            pt = types[0]
            assert "code" in pt, "Payment type should have 'code'"
            assert "name" in pt, "Payment type should have 'name'"
            assert "applicable_party_types" in pt, "Payment type should have 'applicable_party_types'"
            assert "is_active" in pt, "Payment type should have 'is_active'"
    
    def test_payment_type_codes_exist(self, auth_headers):
        """Core payment types should exist"""
        response = requests.get(f"{BASE_URL}/api/payment-types", headers=auth_headers)
        assert response.status_code == 200
        
        types = response.json()["payment_types"]
        codes = {pt["code"] for pt in types}
        
        # Check core types exist
        expected_codes = {"supplier_payment", "subcontractor_payment", "labour_payment", "staff_salary"}
        for code in expected_codes:
            assert code in codes, f"Expected payment type '{code}' to exist"


# ═══════════════════════════════════════════════════════
# FEATURE 2: Reports Hub Catalogs
# ═══════════════════════════════════════════════════════

class TestReportsCatalogs:
    """Test all 4 report catalogs that Reports Hub aggregates"""
    
    def test_simple_reports_catalog_returns_25(self, auth_headers):
        """GET /api/simple-reports/catalog should return ~25 quick reports"""
        response = requests.get(f"{BASE_URL}/api/simple-reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "sections" in data, "Should have sections key"
        
        # Count total reports across sections
        total_reports = sum(len(sec.get("reports", [])) for sec in data["sections"])
        assert total_reports >= 20, f"Expected ~25 quick reports, got {total_reports}"
    
    def test_comprehensive_reports_catalog_returns_60(self, auth_headers):
        """GET /api/reports/catalog should return ~60 full reports"""
        response = requests.get(f"{BASE_URL}/api/reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "sections" in data, "Should have sections key"
        
        # Count total reports across sections
        total_reports = sum(len(sec.get("reports", [])) for sec in data["sections"])
        assert total_reports >= 50, f"Expected ~60 full reports, got {total_reports}"
    
    def test_expense_reports_catalog_returns_10(self, auth_headers):
        """GET /api/expense-reports/catalog should return 10 expense reports"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "reports" in data, "Should have reports key"
        
        reports = data["reports"]
        assert len(reports) >= 10, f"Expected 10 expense reports, got {len(reports)}"
    
    def test_inventory_reports_catalog_returns_10(self, auth_headers):
        """GET /api/inventory-reports/catalog should return 10 inventory reports"""
        response = requests.get(f"{BASE_URL}/api/inventory-reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "reports" in data, "Should have reports key"
        
        reports = data["reports"]
        assert len(reports) >= 10, f"Expected 10 inventory reports, got {len(reports)}"
    
    def test_total_reports_is_105(self, auth_headers):
        """Total across all 4 catalogs should be ~105 reports"""
        simple_resp = requests.get(f"{BASE_URL}/api/simple-reports/catalog", headers=auth_headers)
        comp_resp = requests.get(f"{BASE_URL}/api/reports/catalog", headers=auth_headers)
        expense_resp = requests.get(f"{BASE_URL}/api/expense-reports/catalog", headers=auth_headers)
        inv_resp = requests.get(f"{BASE_URL}/api/inventory-reports/catalog", headers=auth_headers)
        
        simple_count = sum(len(s.get("reports", [])) for s in simple_resp.json().get("sections", []))
        comp_count = sum(len(s.get("reports", [])) for s in comp_resp.json().get("sections", []))
        expense_count = len(expense_resp.json().get("reports", []))
        inv_count = len(inv_resp.json().get("reports", []))
        
        total = simple_count + comp_count + expense_count + inv_count
        print(f"Total reports: Simple={simple_count}, Full={comp_count}, Expense={expense_count}, Inventory={inv_count}, TOTAL={total}")
        
        assert total >= 95, f"Expected ~105 total reports, got {total}"


# ═══════════════════════════════════════════════════════
# FEATURE 3: Universal Export API
# ═══════════════════════════════════════════════════════

class TestUniversalExport:
    """Test POST /api/export/report for Excel and PDF"""
    
    def test_export_excel_returns_200(self, auth_headers):
        """POST /api/export/report with format=excel should return .xlsx"""
        payload = {
            "report_name": "Test Report",
            "data": {
                "summary": {"total": 100, "count": 5},
                "items": [{"name": "Item A", "value": 50}, {"name": "Item B", "value": 50}]
            },
            "format": "excel"
        }
        response = requests.post(f"{BASE_URL}/api/export/report", json=payload, headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "application/vnd.openxmlformats" in response.headers.get("Content-Type", ""), "Should return Excel MIME type"
        assert "Content-Disposition" in response.headers, "Should have Content-Disposition header"
        assert ".xlsx" in response.headers.get("Content-Disposition", ""), "Filename should be .xlsx"
    
    def test_export_pdf_returns_200(self, auth_headers):
        """POST /api/export/report with format=pdf should return .pdf"""
        payload = {
            "report_name": "Test Report",
            "data": {
                "summary": {"total": 100, "count": 5},
                "items": [{"name": "Item A", "value": 50}, {"name": "Item B", "value": 50}]
            },
            "format": "pdf"
        }
        response = requests.post(f"{BASE_URL}/api/export/report", json=payload, headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "application/pdf" in response.headers.get("Content-Type", ""), "Should return PDF MIME type"
        assert "Content-Disposition" in response.headers, "Should have Content-Disposition header"
        assert ".pdf" in response.headers.get("Content-Disposition", ""), "Filename should be .pdf"
    
    def test_export_with_complex_data(self, auth_headers):
        """Export should handle complex nested data"""
        payload = {
            "report_name": "Complex Report",
            "data": {
                "summary": {"total_amount": 50000, "total_items": 100},
                "by_category": [
                    {"category": "Cat A", "amount": 20000, "count": 40},
                    {"category": "Cat B", "amount": 30000, "count": 60}
                ],
                "by_site": [
                    {"site_name": "Site 1", "value": 15000},
                    {"site_name": "Site 2", "value": 35000}
                ]
            },
            "format": "excel"
        }
        response = requests.post(f"{BASE_URL}/api/export/report", json=payload, headers=auth_headers)
        assert response.status_code == 200, f"Complex export failed: {response.text}"


# ═══════════════════════════════════════════════════════
# FEATURE 4: Bill Form Enhanced Pricing
# ═══════════════════════════════════════════════════════

class TestBillEnhancedPricing:
    """Test bill creation with enhanced pricing fields"""
    
    @pytest.fixture
    def test_site_and_party(self, auth_headers):
        """Get or create test site and party"""
        # Get sites
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        sites = sites_resp.json().get("sites", [])
        if not sites:
            pytest.skip("No sites available for testing")
        site_id = sites[0]["id"]
        
        # Get parties
        parties_resp = requests.get(f"{BASE_URL}/api/parties", headers=auth_headers, params={"party_type": "supplier"})
        parties = parties_resp.json().get("parties", [])
        if not parties:
            pytest.skip("No suppliers available for testing")
        party_id = parties[0]["id"]
        
        return {"site_id": site_id, "party_id": party_id}
    
    def test_create_bill_with_all_pricing_fields(self, auth_headers, test_site_and_party):
        """Create bill with discount_type, discount_value, transport, labour, other, gst_percent"""
        payload = {
            "bill_date": "2025-01-15",
            "bill_type": "supplier_bill",
            "site_id": test_site_and_party["site_id"],
            "party_id": test_site_and_party["party_id"],
            "party_type": "supplier",
            "line_items": [
                {"item_name": "Test Material", "unit": "nos", "quantity": 10, "rate": 100, "amount": 1000, "tax_percent": 5, "tax_amount": 50, "total_amount": 1050}
            ],
            "subtotal": 1000,
            "discount_type": "percent",
            "discount_value": 10,
            "discount_amount": 100,
            "transport_charge": 200,
            "labour_charge": 150,
            "other_charge": 50,
            "gst_percent": 18,
            "gst_amount": 234,
            "tax_amount": 284,
            "total_amount": 1534,
            "grand_total": 1534,
            "remarks": "TEST_Bill with enhanced pricing"
        }
        
        response = requests.post(f"{BASE_URL}/api/bills", json=payload, headers=auth_headers)
        assert response.status_code == 200, f"Failed to create bill: {response.text}"
        
        data = response.json()
        assert "bill" in data, "Response should have bill key"
        
        bill = data["bill"]
        # Verify enhanced pricing fields are saved
        assert bill.get("discount_type") == "percent", f"discount_type not saved: {bill.get('discount_type')}"
        assert bill.get("discount_value") == 10, f"discount_value not saved: {bill.get('discount_value')}"
        assert bill.get("transport_charge") == 200, f"transport_charge not saved: {bill.get('transport_charge')}"
        assert bill.get("labour_charge") == 150, f"labour_charge not saved: {bill.get('labour_charge')}"
        assert bill.get("other_charge") == 50, f"other_charge not saved: {bill.get('other_charge')}"
        assert bill.get("gst_percent") == 18, f"gst_percent not saved: {bill.get('gst_percent')}"
        
        return bill["id"]
    
    def test_get_bill_returns_pricing_fields(self, auth_headers, test_site_and_party):
        """GET bill should return enhanced pricing fields"""
        # First create a bill
        payload = {
            "bill_date": "2025-01-15",
            "bill_type": "supplier_bill",
            "site_id": test_site_and_party["site_id"],
            "party_id": test_site_and_party["party_id"],
            "party_type": "supplier",
            "line_items": [
                {"item_name": "Test Material 2", "unit": "nos", "quantity": 5, "rate": 200, "amount": 1000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1000}
            ],
            "subtotal": 1000,
            "discount_type": "flat",
            "discount_value": 50,
            "discount_amount": 50,
            "transport_charge": 100,
            "labour_charge": 0,
            "other_charge": 25,
            "gst_percent": 12,
            "gst_amount": 129,
            "total_amount": 1204,
            "grand_total": 1204,
            "remarks": "TEST_Bill for GET test"
        }
        
        create_resp = requests.post(f"{BASE_URL}/api/bills", json=payload, headers=auth_headers)
        assert create_resp.status_code == 200
        bill_id = create_resp.json()["bill"]["id"]
        
        # Now GET the bill
        get_resp = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=auth_headers)
        assert get_resp.status_code == 200
        
        bill = get_resp.json()["bill"]
        assert bill.get("discount_type") == "flat", "discount_type should be flat"
        assert bill.get("discount_value") == 50, "discount_value should be 50"
        assert bill.get("transport_charge") == 100, "transport_charge should be 100"
        assert bill.get("gst_percent") == 12, "gst_percent should be 12"


# ═══════════════════════════════════════════════════════
# FEATURE 5: Challan Pricing (Regression)
# ═══════════════════════════════════════════════════════

class TestChallanPricing:
    """Regression: Challan pricing fields should still work"""
    
    @pytest.fixture
    def test_site(self, auth_headers):
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        sites = sites_resp.json().get("sites", [])
        if not sites:
            pytest.skip("No sites available")
        return sites[0]["id"]
    
    def test_create_challan_with_pricing(self, auth_headers, test_site):
        """Challan with discount, GST, transport should work"""
        payload = {
            "challan_date": "2025-01-15",
            "site_id": test_site,
            "party_type": "supplier",
            "vehicle_no": "KA01AB1234",
            "line_items": [
                {"item_name": "Cement", "unit": "bags", "quantity": 50, "rate": 350, "amount": 17500}
            ],
            "discount_type": "flat",
            "discount_value": 500,
            "discount_amount": 500,
            "transport_charge": 1000,
            "labour_charge": 500,
            "other_charge": 0,
            "gst_percent": 18,
            "gst_amount": 3330,
            "grand_total": 21830,
            "remarks": "TEST_Challan pricing regression"
        }
        
        response = requests.post(f"{BASE_URL}/api/challans", json=payload, headers=auth_headers)
        assert response.status_code == 200, f"Challan creation failed: {response.text}"
        
        challan = response.json()["challan"]
        assert challan.get("transport_charge") == 1000
        assert challan.get("gst_percent") == 18
        assert challan.get("grand_total") == 21830


# ═══════════════════════════════════════════════════════
# CLEANUP TEST DATA
# ═══════════════════════════════════════════════════════

class TestCleanup:
    """Clean up TEST_ prefixed data"""
    
    def test_cleanup_test_bills(self, auth_headers):
        """Delete test bills created during testing"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers, params={"limit": 100})
        if response.status_code == 200:
            bills = response.json().get("bills", [])
            test_bills = [b for b in bills if b.get("remarks", "").startswith("TEST_")]
            for bill in test_bills:
                requests.delete(f"{BASE_URL}/api/bills/{bill['id']}", headers=auth_headers)
            print(f"Cleaned up {len(test_bills)} test bills")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
