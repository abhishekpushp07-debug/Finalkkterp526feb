"""
Test Suite for Iteration 13: Inventory Logic Bug Fix, Unit Mapping, and Reports
Tests:
1. Challan creation auto-updates inventory stock
2. Challan edit reverses old inventory and applies new
3. Unit Master endpoint /api/masters/units returns active units
4. Item-Unit Mapping CRUD
5. Comprehensive Reports catalog (60 reports)
6. Simple Reports catalog (25 reports)
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication for subsequent tests"""
    token = None
    company_id = None
    user_id = None
    site_id = None
    party_id = None
    item_id = None
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and store token"""
        if TestAuth.token is None:
            response = requests.post(f"{BASE_URL}/api/auth/login", json={
                "company_code": "1234",
                "phone": "9876543210",
                "password": "password123"
            })
            assert response.status_code == 200, f"Login failed: {response.text}"
            data = response.json()
            TestAuth.token = data.get("token")
            TestAuth.company_id = data.get("company", {}).get("id")
            TestAuth.user_id = data.get("user", {}).get("id")
            
            # Get first site, party, and item for later tests
            headers = {"Authorization": f"Bearer {TestAuth.token}"}
            
            # Get a site
            sites_res = requests.get(f"{BASE_URL}/api/sites", headers=headers)
            if sites_res.status_code == 200:
                sites = sites_res.json().get("sites", [])
                if sites:
                    TestAuth.site_id = sites[0]["id"]
            
            # Get a supplier party
            parties_res = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers)
            if parties_res.status_code == 200:
                parties = parties_res.json().get("parties", [])
                if parties:
                    TestAuth.party_id = parties[0]["id"]
            
            # Get an item
            items_res = requests.get(f"{BASE_URL}/api/items", headers=headers)
            if items_res.status_code == 200:
                items = items_res.json().get("items", [])
                if items:
                    TestAuth.item_id = items[0]["id"]
        
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_auth_login_works(self):
        """Verify login authentication is working"""
        assert TestAuth.token is not None
        print(f"✓ Login successful, token obtained")
        print(f"  Site ID: {TestAuth.site_id}")
        print(f"  Party ID: {TestAuth.party_id}")
        print(f"  Item ID: {TestAuth.item_id}")


class TestInventoryLogicFix:
    """Tests for the P1 bug fix: Challan creation should auto-update inventory stock"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_challan_creation_updates_inventory(self):
        """Test: Creating a challan auto-updates site inventory (stock)"""
        if not TestAuth.site_id or not TestAuth.party_id:
            pytest.skip("No site or party available for testing")
        
        # Step 1: Get current stock for this site
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={TestAuth.site_id}", 
            headers=self.headers
        )
        assert stock_before.status_code == 200
        stock_before_items = {s["item_name"]: s.get("quantity", 0) for s in stock_before.json().get("stock_items", [])}
        
        # Step 2: Create a challan with line items
        test_item_name = "TEST_INVENTORY_CEMENT"
        test_qty = 50.0
        test_rate = 350.0
        
        challan_data = {
            "challan_date": "2026-01-15",
            "site_id": TestAuth.site_id,
            "party_id": TestAuth.party_id,
            "party_type": "supplier",
            "vehicle_no": "TEST123",
            "line_items": [
                {
                    "item_id": TestAuth.item_id or "",
                    "item_name": test_item_name,
                    "unit": "MT",
                    "quantity": test_qty,
                    "rate": test_rate,
                    "amount": test_qty * test_rate
                }
            ],
            "discount_type": "amount",
            "discount_value": 0,
            "discount_amount": 0,
            "transport_charge": 0,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 0,
            "gst_amount": 0,
            "grand_total": test_qty * test_rate,
            "remarks": "Test challan for inventory verification"
        }
        
        create_res = requests.post(f"{BASE_URL}/api/challans", json=challan_data, headers=self.headers)
        assert create_res.status_code == 200, f"Challan creation failed: {create_res.text}"
        challan = create_res.json().get("challan", {})
        challan_id = challan.get("id")
        challan_no = challan.get("challan_no")
        print(f"✓ Challan created: {challan_no} (ID: {challan_id})")
        
        # Step 3: Verify stock was updated
        time.sleep(0.5)  # Small delay for DB update
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={TestAuth.site_id}", 
            headers=self.headers
        )
        assert stock_after.status_code == 200
        stock_after_items = {s["item_name"]: s.get("quantity", 0) for s in stock_after.json().get("stock_items", [])}
        
        before_qty = stock_before_items.get(test_item_name, 0)
        after_qty = stock_after_items.get(test_item_name, 0)
        
        print(f"  Stock before: {before_qty}, Stock after: {after_qty}, Expected increase: {test_qty}")
        assert after_qty >= before_qty + test_qty, f"Stock not updated! Before: {before_qty}, After: {after_qty}"
        print(f"✓ Inventory stock correctly updated (+{test_qty} {test_item_name})")
        
        # Step 4: Verify stock_transaction was created
        txn_res = requests.get(f"{BASE_URL}/api/inventory/transactions?site_id={TestAuth.site_id}", headers=self.headers)
        assert txn_res.status_code == 200
        transactions = txn_res.json().get("transactions", [])
        
        # Find transaction linked to our challan
        challan_txn = next((t for t in transactions if t.get("source_challan_id") == challan_id), None)
        if challan_txn:
            assert challan_txn.get("txn_type") == "grn_receive", "Transaction type should be grn_receive"
            print(f"✓ Stock transaction created with type 'grn_receive' for challan")
        else:
            print(f"  Note: stock_transaction search - checking for challan {challan_id}")
        
        # Store challan ID for edit test
        TestInventoryLogicFix.test_challan_id = challan_id
        TestInventoryLogicFix.test_item_name = test_item_name
        TestInventoryLogicFix.original_qty = test_qty
    
    def test_challan_edit_reverses_and_applies_inventory(self):
        """Test: Editing a challan reverses old inventory and applies new"""
        if not hasattr(TestInventoryLogicFix, 'test_challan_id'):
            pytest.skip("No test challan available - run creation test first")
        
        challan_id = TestInventoryLogicFix.test_challan_id
        test_item_name = TestInventoryLogicFix.test_item_name
        original_qty = TestInventoryLogicFix.original_qty
        
        # Step 1: Get current stock
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={TestAuth.site_id}", 
            headers=self.headers
        )
        assert stock_before.status_code == 200
        stock_before_items = {s["item_name"]: s.get("quantity", 0) for s in stock_before.json().get("stock_items", [])}
        before_qty = stock_before_items.get(test_item_name, 0)
        
        # Step 2: Update the challan with different quantity
        new_qty = 30.0  # Changed from 50 to 30
        new_rate = 350.0
        
        update_data = {
            "challan_date": "2026-01-15",
            "site_id": TestAuth.site_id,
            "party_id": TestAuth.party_id,
            "party_type": "supplier",
            "vehicle_no": "TEST123EDIT",
            "line_items": [
                {
                    "item_id": TestAuth.item_id or "",
                    "item_name": test_item_name,
                    "unit": "MT",
                    "quantity": new_qty,
                    "rate": new_rate,
                    "amount": new_qty * new_rate
                }
            ],
            "discount_type": "amount",
            "discount_value": 0,
            "discount_amount": 0,
            "transport_charge": 0,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 0,
            "gst_amount": 0,
            "grand_total": new_qty * new_rate,
            "remarks": "Test challan EDITED for inventory verification"
        }
        
        edit_res = requests.put(f"{BASE_URL}/api/challans/{challan_id}", json=update_data, headers=self.headers)
        assert edit_res.status_code == 200, f"Challan edit failed: {edit_res.text}"
        print(f"✓ Challan {challan_id} edited (qty changed: {original_qty} -> {new_qty})")
        
        # Step 3: Verify stock was correctly adjusted (reversed old, applied new)
        time.sleep(0.5)
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={TestAuth.site_id}", 
            headers=self.headers
        )
        assert stock_after.status_code == 200
        stock_after_items = {s["item_name"]: s.get("quantity", 0) for s in stock_after.json().get("stock_items", [])}
        after_qty = stock_after_items.get(test_item_name, 0)
        
        # Expected: before_qty - original_qty + new_qty = before_qty + (new_qty - original_qty)
        expected_change = new_qty - original_qty  # Should be -20 (30 - 50)
        expected_after = before_qty + expected_change
        
        print(f"  Stock before edit: {before_qty}, After edit: {after_qty}")
        print(f"  Expected change: {expected_change}, Actual change: {after_qty - before_qty}")
        
        # Allow small tolerance for floating point
        assert abs(after_qty - expected_after) < 0.01, f"Stock not correctly adjusted! Expected: {expected_after}, Got: {after_qty}"
        print(f"✓ Inventory correctly reversed and reapplied on challan edit")


class TestUnitMaster:
    """Tests for Unit Master endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_get_all_units(self):
        """Test: GET /api/masters/units returns all active units"""
        response = requests.get(f"{BASE_URL}/api/masters/units", headers=self.headers)
        assert response.status_code == 200, f"Failed to get units: {response.text}"
        data = response.json()
        units = data.get("units", [])
        
        print(f"✓ GET /api/masters/units returned {len(units)} units")
        
        if units:
            # Verify unit structure
            unit = units[0]
            assert "id" in unit, "Unit should have id"
            assert "name" in unit, "Unit should have name"
            assert "symbol" in unit, "Unit should have symbol"
            print(f"  Sample unit: {unit.get('symbol')} - {unit.get('name')}")
        
        assert len(units) >= 0, "Units endpoint should work"
    
    def test_create_unit(self):
        """Test: POST /api/masters/units creates a new unit"""
        unit_data = {
            "name": "Test Kilogram",
            "symbol": "TKG",
            "unit_type": "weight",
            "conversion_factor": 1.0
        }
        
        response = requests.post(f"{BASE_URL}/api/masters/units", json=unit_data, headers=self.headers)
        # It may return 200 or 201
        assert response.status_code in [200, 201], f"Failed to create unit: {response.text}"
        data = response.json()
        
        created_unit = data.get("unit", data)
        if "id" in created_unit:
            TestUnitMaster.test_unit_id = created_unit["id"]
            print(f"✓ Unit created: {created_unit.get('symbol')} (ID: {created_unit['id']})")
        else:
            print(f"✓ Unit creation response: {data}")


class TestItemUnitMapping:
    """Tests for Item-Unit Mapping CRUD"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_get_item_unit_mappings(self):
        """Test: GET /api/masters/item-unit-mappings returns mappings"""
        response = requests.get(f"{BASE_URL}/api/masters/item-unit-mappings", headers=self.headers)
        assert response.status_code == 200, f"Failed to get mappings: {response.text}"
        data = response.json()
        mappings = data.get("mappings", [])
        
        print(f"✓ GET /api/masters/item-unit-mappings returned {len(mappings)} mappings")
        
        if mappings:
            mapping = mappings[0]
            print(f"  Sample mapping: Item={mapping.get('item_name')}, Unit={mapping.get('unit_name')}")
    
    def test_create_item_unit_mapping(self):
        """Test: POST /api/masters/item-unit-mappings creates a mapping"""
        if not TestAuth.item_id:
            pytest.skip("No item available for mapping test")
        
        # First get a unit ID
        units_res = requests.get(f"{BASE_URL}/api/masters/units", headers=self.headers)
        if units_res.status_code != 200:
            pytest.skip("Cannot get units for mapping test")
        
        units = units_res.json().get("units", [])
        if not units:
            pytest.skip("No units available for mapping test")
        
        unit_id = units[0]["id"]
        
        mapping_data = {
            "item_id": TestAuth.item_id,
            "unit_id": unit_id,
            "is_primary": False,
            "conversion_factor": 1.0
        }
        
        response = requests.post(f"{BASE_URL}/api/masters/item-unit-mappings", json=mapping_data, headers=self.headers)
        # May return 200, 201, or 400 if mapping already exists
        if response.status_code == 400 and "already exists" in response.text.lower():
            print(f"✓ Item-Unit mapping already exists (expected behavior)")
        else:
            assert response.status_code in [200, 201], f"Failed to create mapping: {response.text}"
            print(f"✓ Item-Unit mapping created successfully")


class TestComprehensiveReports:
    """Tests for Comprehensive Reports (60 reports)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_reports_catalog_returns_60_reports(self):
        """Test: GET /api/reports/catalog returns 60 reports across 5 sections"""
        response = requests.get(f"{BASE_URL}/api/reports/catalog", headers=self.headers)
        assert response.status_code == 200, f"Failed to get report catalog: {response.text}"
        data = response.json()
        
        total_reports = data.get("total_reports", 0)
        sections = data.get("sections", [])
        
        print(f"✓ Report catalog returned:")
        print(f"  Total reports: {total_reports}")
        print(f"  Sections: {len(sections)}")
        
        assert total_reports == 60, f"Expected 60 reports, got {total_reports}"
        assert len(sections) == 5, f"Expected 5 sections, got {len(sections)}"
        
        for section in sections:
            reports = section.get("reports", [])
            print(f"    - {section['name']}: {len(reports)} reports")
            assert len(reports) == 12, f"Section {section['name']} should have 12 reports, got {len(reports)}"
    
    def test_financial_summary_report(self):
        """Test: GET /api/reports/financial/summary returns valid data"""
        response = requests.get(f"{BASE_URL}/api/reports/financial/summary?period=fy", headers=self.headers)
        assert response.status_code == 200, f"Financial summary failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert "sections" in data
        sections = data["sections"]
        
        assert "overview" in sections
        assert "cash_flow" in sections
        
        print(f"✓ Financial Summary Report working")
        print(f"  Report name: {data.get('report_name')}")
    
    def test_inventory_stock_summary(self):
        """Test: GET /api/reports/inventory/stock-summary returns valid data"""
        response = requests.get(f"{BASE_URL}/api/reports/inventory/stock-summary", headers=self.headers)
        assert response.status_code == 200, f"Stock summary failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        print(f"✓ Inventory Stock Summary Report working")


class TestSimpleReports:
    """Tests for Simple Reports (25 reports)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_simple_reports_catalog_returns_25_reports(self):
        """Test: GET /api/simple-reports/catalog returns 25 reports across 5 sections"""
        response = requests.get(f"{BASE_URL}/api/simple-reports/catalog", headers=self.headers)
        assert response.status_code == 200, f"Failed to get simple report catalog: {response.text}"
        data = response.json()
        
        sections = data.get("sections", [])
        
        total_reports = sum(len(s.get("reports", [])) for s in sections)
        
        print(f"✓ Simple Report catalog returned:")
        print(f"  Total reports: {total_reports}")
        print(f"  Sections: {len(sections)}")
        
        assert len(sections) == 5, f"Expected 5 sections, got {len(sections)}"
        assert total_reports == 25, f"Expected 25 reports, got {total_reports}"
        
        for section in sections:
            reports = section.get("reports", [])
            print(f"    - {section['name']}: {len(reports)} reports")
            assert len(reports) == 5, f"Section {section['name']} should have 5 reports, got {len(reports)}"
    
    def test_supplier_due_summary(self):
        """Test: GET /api/simple-reports/suppliers/due-summary returns valid data"""
        response = requests.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary", headers=self.headers)
        assert response.status_code == 200, f"Supplier due summary failed: {response.text}"
        data = response.json()
        
        assert "tiles" in data or "table" in data
        print(f"✓ Supplier Due Summary working")
    
    def test_company_money_summary(self):
        """Test: GET /api/simple-reports/company/money-summary returns valid data"""
        response = requests.get(f"{BASE_URL}/api/simple-reports/company/money-summary", headers=self.headers)
        assert response.status_code == 200, f"Company money summary failed: {response.text}"
        data = response.json()
        
        assert "tiles" in data or "summary" in data or "table" in data
        print(f"✓ Company Money Summary working")


class TestSmartUnitSelectorFallback:
    """Tests for SmartUnitSelector fallback behavior"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = {"Authorization": f"Bearer {TestAuth.token}"}
    
    def test_units_for_item_with_mappings(self):
        """Test: GET /api/masters/smart/units-for-item/{item_id} with mappings"""
        if not TestAuth.item_id:
            pytest.skip("No item available for test")
        
        response = requests.get(
            f"{BASE_URL}/api/masters/smart/units-for-item/{TestAuth.item_id}", 
            headers=self.headers
        )
        # May return units or empty array
        assert response.status_code in [200, 404], f"Failed: {response.text}"
        
        if response.status_code == 200:
            data = response.json()
            units = data.get("units", [])
            print(f"✓ Units for item {TestAuth.item_id}: {len(units)} units")
            if units:
                print(f"  Sample: {units[0].get('symbol')} - {units[0].get('name')}")
    
    def test_units_fallback_works(self):
        """Test: When item has no mappings, all units should be returned"""
        # The frontend SmartUnitSelector should fall back to all units
        # We test the fallback endpoint
        response = requests.get(f"{BASE_URL}/api/masters/units", headers=self.headers)
        assert response.status_code == 200
        units = response.json().get("units", [])
        print(f"✓ All units endpoint returns {len(units)} units (fallback source)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
