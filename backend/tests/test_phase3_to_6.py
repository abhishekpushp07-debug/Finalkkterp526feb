"""
Test Phase 3-6 Features:
- Phase 3: Payment Type Master (configurable payment types)
- Phase 4: Pricing fields in challans/bills (discount, transport, labour, other charges, GST)
- Phase 5: Dynamic multi-select filtering
- Phase 6: 25 simple reports in 5 sections with section-specific filters
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "phone": "9876543210",
        "password": "password123",
        "company_code": "1234"
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json().get("token")

@pytest.fixture(scope="module")
def api_client(auth_token):
    """Authenticated requests session"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session

# ═══════════════════════════════════════════════════════════════
# PHASE 3: PAYMENT TYPE MASTER
# ═══════════════════════════════════════════════════════════════

class TestPaymentTypeMaster:
    """Phase 3: Payment Type Master CRUD"""
    
    def test_get_payment_types(self, api_client):
        """GET /api/payment-types should return payment types list"""
        response = api_client.get(f"{BASE_URL}/api/payment-types")
        assert response.status_code == 200
        data = response.json()
        assert "payment_types" in data
        print(f"✓ Found {len(data['payment_types'])} payment types")
    
    def test_seed_payment_types(self, api_client):
        """POST /api/payment-types/seed should seed default types"""
        response = api_client.post(f"{BASE_URL}/api/payment-types/seed")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Seed response: {data['message']}")
    
    def test_payment_types_have_17_seeded(self, api_client):
        """Should have 17 seeded payment types after seeding"""
        # First seed if needed
        api_client.post(f"{BASE_URL}/api/payment-types/seed")
        
        response = api_client.get(f"{BASE_URL}/api/payment-types")
        assert response.status_code == 200
        data = response.json()
        payment_types = data.get("payment_types", [])
        
        # Should have at least 17 payment types (seeded defaults)
        print(f"✓ Payment types count: {len(payment_types)}")
        assert len(payment_types) >= 17, f"Expected at least 17 payment types, got {len(payment_types)}"
        
        # Verify structure
        if payment_types:
            pt = payment_types[0]
            assert "name" in pt
            assert "code" in pt
            assert "applicable_party_types" in pt
            assert "is_active" in pt
    
    def test_create_payment_type(self, api_client):
        """POST /api/payment-types should create new payment type"""
        new_type = {
            "name": "TEST_Custom Payment",
            "code": "test_custom",
            "description": "Test custom payment type",
            "applicable_party_types": ["supplier", "other"],
            "is_active": True
        }
        response = api_client.post(f"{BASE_URL}/api/payment-types", json=new_type)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "payment_type" in data
        
        pt = data["payment_type"]
        assert pt["name"] == new_type["name"]
        assert pt["code"] == new_type["code"]
        print(f"✓ Created payment type: {pt['name']}")

# ═══════════════════════════════════════════════════════════════
# PHASE 4: PRICING FIELDS IN CHALLANS/BILLS
# ═══════════════════════════════════════════════════════════════

class TestPricingFieldsChallan:
    """Phase 4: Pricing fields in Challan model"""
    
    def test_get_sites_for_test(self, api_client):
        """Get active sites for testing"""
        response = api_client.get(f"{BASE_URL}/api/sites")
        assert response.status_code == 200
        data = response.json()
        sites = data.get("sites", [])
        assert len(sites) > 0, "Need at least one site"
        return sites[0]
    
    def test_get_suppliers_for_test(self, api_client):
        """Get suppliers for testing"""
        response = api_client.get(f"{BASE_URL}/api/parties?party_type=supplier")
        assert response.status_code == 200
        data = response.json()
        parties = data.get("parties", [])
        assert len(parties) > 0, "Need at least one supplier"
        return parties[0]
    
    def test_create_challan_with_pricing_fields(self, api_client):
        """POST /api/challans should accept pricing fields"""
        # Get required data
        sites_res = api_client.get(f"{BASE_URL}/api/sites")
        site = sites_res.json()["sites"][0]
        
        parties_res = api_client.get(f"{BASE_URL}/api/parties?party_type=supplier")
        parties = parties_res.json().get("parties", [])
        party_id = parties[0]["id"] if parties else None
        
        # Create challan with pricing breakdown
        challan_data = {
            "challan_date": "2026-01-15",
            "site_id": site["id"],
            "party_id": party_id,
            "party_type": "supplier",
            "vehicle_no": "TN 01 TEST 1234",
            "line_items": [
                {
                    "item_name": "TEST_Cement",
                    "unit": "bag",
                    "quantity": 100,
                    "rate": 350,
                    "amount": 35000
                }
            ],
            # Phase 4 pricing fields
            "discount_type": "percent",
            "discount_value": 5,
            "discount_amount": 1750,
            "transport_charge": 2000,
            "labour_charge": 1000,
            "other_charge": 500,
            "gst_percent": 18,
            "gst_amount": 6435,
            "grand_total": 42185,
            "remarks": "TEST challan with pricing"
        }
        
        response = api_client.post(f"{BASE_URL}/api/challans", json=challan_data)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "challan" in data
        challan = data["challan"]
        
        # Verify pricing fields were saved
        assert challan.get("discount_type") == "percent"
        assert challan.get("discount_value") == 5
        assert challan.get("transport_charge") == 2000
        assert challan.get("labour_charge") == 1000
        assert challan.get("other_charge") == 500
        assert challan.get("gst_percent") == 18
        print(f"✓ Created challan {challan.get('challan_no')} with pricing fields")
        
        return challan["id"]

class TestPricingFieldsBill:
    """Phase 4: Pricing fields in Bill model"""
    
    def test_create_bill_with_pricing_fields(self, api_client):
        """POST /api/bills should accept pricing fields"""
        # Get required data
        sites_res = api_client.get(f"{BASE_URL}/api/sites")
        site = sites_res.json()["sites"][0]
        
        parties_res = api_client.get(f"{BASE_URL}/api/parties?party_type=supplier")
        parties = parties_res.json().get("parties", [])
        party_id = parties[0]["id"] if parties else None
        
        if not party_id:
            pytest.skip("No supplier available")
        
        # Create bill with pricing breakdown
        bill_data = {
            "bill_date": "2026-01-15",
            "bill_type": "supplier_bill",
            "site_id": site["id"],
            "party_id": party_id,
            "party_type": "supplier",
            "line_items": [
                {
                    "item_name": "TEST_Steel Bars",
                    "unit": "kg",
                    "quantity": 500,
                    "rate": 60,
                    "amount": 30000,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 30000
                }
            ],
            "subtotal": 30000,
            # Phase 4 pricing fields
            "discount_type": "flat",
            "discount_value": 1500,
            "discount_amount": 1500,
            "transport_charge": 3000,
            "labour_charge": 2000,
            "other_charge": 1000,
            "gst_percent": 18,
            "gst_amount": 6030,
            "tax_amount": 6030,
            "total_amount": 30000,
            "grand_total": 40530,
            "remarks": "TEST bill with pricing"
        }
        
        response = api_client.post(f"{BASE_URL}/api/bills", json=bill_data)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "bill" in data
        bill = data["bill"]
        
        # Verify pricing fields
        assert bill.get("discount_type") == "flat"
        assert bill.get("discount_value") == 1500
        assert bill.get("transport_charge") == 3000
        assert bill.get("labour_charge") == 2000
        assert bill.get("other_charge") == 1000
        assert bill.get("gst_percent") == 18
        print(f"✓ Created bill {bill.get('bill_no')} with pricing fields")

# ═══════════════════════════════════════════════════════════════
# PHASE 5 & 6: SIMPLE REPORTS (25 reports in 5 sections)
# ═══════════════════════════════════════════════════════════════

class TestSimpleReportsCatalog:
    """Phase 5: Report catalog with 5 sections x 5 reports"""
    
    def test_catalog_returns_5_sections(self, api_client):
        """GET /api/simple-reports/catalog should return 5 sections"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/catalog")
        assert response.status_code == 200
        data = response.json()
        
        assert "sections" in data
        sections = data["sections"]
        assert len(sections) == 5, f"Expected 5 sections, got {len(sections)}"
        
        section_ids = [s["id"] for s in sections]
        assert "suppliers" in section_ids
        assert "sites" in section_ids
        assert "people" in section_ids
        assert "company" in section_ids
        assert "payments" in section_ids
        print(f"✓ Catalog has 5 sections: {section_ids}")
    
    def test_each_section_has_5_reports(self, api_client):
        """Each section should have exactly 5 reports"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/catalog")
        data = response.json()
        
        for section in data["sections"]:
            reports = section.get("reports", [])
            assert len(reports) == 5, f"Section {section['id']} has {len(reports)} reports, expected 5"
            print(f"✓ Section {section['name']}: {len(reports)} reports")

class TestSectionA_Suppliers:
    """Section A: Suppliers Reports (5 reports)"""
    
    def test_a1_supplier_due_summary(self, api_client):
        """GET /api/simple-reports/suppliers/due-summary returns tiles + table"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data, "Should have tiles"
        assert "table" in data, "Should have table"
        
        tiles = data["tiles"]
        assert "total_due" in tiles
        assert "total_bills" in tiles
        assert "total_paid" in tiles
        print(f"✓ Supplier Due Summary: {len(data['table'])} rows, total_due={tiles.get('total_due', 0)}")
    
    def test_a2_supplier_transactions(self, api_client):
        """GET /api/simple-reports/suppliers/transactions returns table"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/transactions")
        assert response.status_code == 200
        data = response.json()
        
        assert "table" in data
        print(f"✓ Supplier Transactions: {len(data['table'])} rows")
    
    def test_a3_supplier_item_spend(self, api_client):
        """GET /api/simple-reports/suppliers/item-spend"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/item-spend")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Supplier Item Spend: {len(data['table'])} rows")
    
    def test_a4_supplier_rate_compare(self, api_client):
        """GET /api/simple-reports/suppliers/rate-compare"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/rate-compare")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Supplier Rate Compare: {len(data['table'])} rows")
    
    def test_a5_supplier_unchecked(self, api_client):
        """GET /api/simple-reports/suppliers/unchecked returns unchecked items"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/unchecked")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Supplier Unchecked: {len(data['table'])} rows")

class TestSectionB_Sites:
    """Section B: Sites Reports (5 reports)"""
    
    def test_b1_site_money_snapshot(self, api_client):
        """GET /api/simple-reports/sites/money-snapshot returns tiles + table"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/sites/money-snapshot")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Site Money Snapshot: {len(data['table'])} rows")
    
    def test_b2_site_cost_split(self, api_client):
        """GET /api/simple-reports/sites/cost-split returns cost breakdown"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/sites/cost-split")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        
        if data["tiles"]:
            tiles = data["tiles"]
            assert "material" in tiles
            assert "labour" in tiles
            assert "subcontract" in tiles
        print(f"✓ Site Cost Split: {len(data['table'])} rows")
    
    def test_b3_site_material_summary(self, api_client):
        """GET /api/simple-reports/sites/material-summary"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/sites/material-summary")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Site Material Summary: {len(data['table'])} rows")
    
    def test_b4_site_due_snapshot(self, api_client):
        """GET /api/simple-reports/sites/due-snapshot"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/sites/due-snapshot")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Site Due Snapshot: {len(data['table'])} rows")
    
    def test_b5_site_unchecked_control(self, api_client):
        """GET /api/simple-reports/sites/unchecked-control"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/sites/unchecked-control")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Site Unchecked Control: {len(data['table'])} rows")

class TestSectionC_People:
    """Section C: People Reports (5 reports)"""
    
    def test_c1_party_summary(self, api_client):
        """GET /api/simple-reports/people/party-summary returns tiles + table"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/party-summary")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Party Summary: {len(data['table'])} rows")
    
    def test_c2_party_transactions(self, api_client):
        """GET /api/simple-reports/people/transactions"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/transactions")
        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data["sections"]
        print(f"✓ Party Transactions: {len(data['sections']['transactions'])} rows")
    
    def test_c3_staff_advance(self, api_client):
        """GET /api/simple-reports/people/staff-advance returns staff data"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/staff-advance")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Staff Advance: {len(data['table'])} rows")
    
    def test_c4_labour_subcontract(self, api_client):
        """GET /api/simple-reports/people/labour-subcontract"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/labour-subcontract")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Labour/Subcontract: {len(data['table'])} rows")
    
    def test_c5_lender_interest(self, api_client):
        """GET /api/simple-reports/people/lender-interest"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/lender-interest")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Lender Interest: {len(data['table'])} rows")

class TestSectionD_Company:
    """Section D: Company Reports (5 reports)"""
    
    def test_d1_company_money_summary(self, api_client):
        """GET /api/simple-reports/company/money-summary returns tiles + table"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/company/money-summary")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        
        tiles = data["tiles"]
        assert "total_received" in tiles
        assert "total_paid" in tiles
        print(f"✓ Company Money Summary: {len(data['table'])} rows")
    
    def test_d2_gross_profit(self, api_client):
        """GET /api/simple-reports/company/gross-profit returns site-wise GP"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/company/gross-profit")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        
        if data["tiles"]:
            assert "revenue" in data["tiles"]
            assert "direct_cost" in data["tiles"]
            assert "gross_profit" in data["tiles"]
        print(f"✓ Gross Profit: {len(data['table'])} rows")
    
    def test_d3_net_profit(self, api_client):
        """GET /api/simple-reports/company/net-profit"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/company/net-profit")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Net Profit: response OK")
    
    def test_d4_where_money_went(self, api_client):
        """GET /api/simple-reports/company/where-money-went"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/company/where-money-went")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Where Money Went: {len(data['table'])} rows")
    
    def test_d5_cashflow(self, api_client):
        """GET /api/simple-reports/company/cashflow"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/company/cashflow")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Cashflow: response OK")

class TestSectionE_Payments:
    """Section E: Payments Reports (5 reports)"""
    
    def test_e1_payment_summary(self, api_client):
        """GET /api/simple-reports/payments/summary returns tiles + table with unchecked"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/payments/summary")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiles" in data
        assert "table" in data
        
        if data["tiles"]:
            assert "total_paid" in data["tiles"]
            assert "unchecked_paid" in data["tiles"]
        print(f"✓ Payment Summary: {len(data['table'])} rows")
    
    def test_e2_payments_by_bank(self, api_client):
        """GET /api/simple-reports/payments/by-bank returns bank-wise breakdown"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/payments/by-bank")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Payments by Bank: {len(data['table'])} rows")
    
    def test_e3_payments_by_party_type(self, api_client):
        """GET /api/simple-reports/payments/by-party-type"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/payments/by-party-type")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        print(f"✓ Payments by Party Type: {len(data['table'])} rows")
    
    def test_e4_due_vs_paid(self, api_client):
        """GET /api/simple-reports/payments/due-vs-paid"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/payments/due-vs-paid")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "table" in data
        print(f"✓ Due vs Paid: {len(data['table'])} rows")
    
    def test_e5_recent_payments(self, api_client):
        """GET /api/simple-reports/payments/recent?limit=10 returns recent payments"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/payments/recent?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "table" in data
        assert len(data["table"]) <= 10, "Should respect limit parameter"
        print(f"✓ Recent Payments: {len(data['table'])} rows (limit=10)")

class TestMultiSelectFiltering:
    """Phase 5: Dynamic multi-select filtering"""
    
    def test_multi_site_filter(self, api_client):
        """Multi-select site filter works: site_ids=id1,id2"""
        # Get two site IDs
        sites_res = api_client.get(f"{BASE_URL}/api/sites")
        sites = sites_res.json().get("sites", [])
        
        if len(sites) < 2:
            pytest.skip("Need at least 2 sites for multi-select test")
        
        site_ids = f"{sites[0]['id']},{sites[1]['id']}"
        
        # Test with supplier due summary
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary?site_ids={site_ids}")
        assert response.status_code == 200
        print(f"✓ Multi-site filter works: site_ids={site_ids[:40]}...")
    
    def test_date_range_filter(self, api_client):
        """Date range filter works"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary?date_from=2025-01-01&date_to=2026-12-31")
        assert response.status_code == 200
        print(f"✓ Date range filter works")
    
    def test_checked_status_filter(self, api_client):
        """Checked status filter works"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary?checked=unchecked")
        assert response.status_code == 200
        print(f"✓ Checked status filter works")
    
    def test_combined_filters(self, api_client):
        """Combined filters work together"""
        sites_res = api_client.get(f"{BASE_URL}/api/sites")
        sites = sites_res.json().get("sites", [])
        
        if not sites:
            pytest.skip("No sites available")
        
        site_id = sites[0]["id"]
        
        response = api_client.get(
            f"{BASE_URL}/api/simple-reports/suppliers/due-summary"
            f"?site_ids={site_id}&date_from=2025-01-01&checked=all"
        )
        assert response.status_code == 200
        print(f"✓ Combined filters work")

# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════

class TestHealthCheck:
    """Basic health check"""
    
    def test_health_endpoint(self):
        """GET /health should return OK"""
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        print("✓ Health check OK")
    
    def test_login_works(self):
        """Login should work with test credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": "9876543210",
            "password": "password123",
            "company_code": "1234"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        print("✓ Login works")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
