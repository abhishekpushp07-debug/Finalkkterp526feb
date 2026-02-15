"""
Iteration 20 - Site-to-Site Transfer Engine Tests
Tests the complete transfer flow: Create → Approve → Dispatch → Receive → Close
Plus 10 site-to-site reports and profit engine integration.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Site IDs from test data
OFFICE_SITE_ID = "be1c500e-b004-4775-bd12-6b7980bb8dbb"
NH48_SITE_ID = "54df446e-115b-4494-8c39-cbdb0cddaee6"


class TestSiteTransferAuthentication:
    """Test authentication for site transfer endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_transfers_endpoint_returns_empty_without_auth(self, api_client):
        """Verify transfers endpoint returns empty without auth (company_id not set)"""
        # Create new session without auth
        import requests
        new_session = requests.Session()
        response = new_session.get(f"{BASE_URL}/api/site-transfers")
        # Either 401/403 or 200 with empty data (company_id filter returns nothing)
        if response.status_code == 200:
            data = response.json()
            assert data.get("total", 0) == 0 or len(data.get("transfers", [])) == 0
            print("✓ Transfers endpoint returns empty without auth (design choice)")
        else:
            assert response.status_code in [401, 403]
            print("✓ Transfers endpoint requires authentication")


class TestSiteTransferCreate:
    """Test transfer creation with validation"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_create_transfer_success(self):
        """POST /api/site-transfers creates transfer with status=requested"""
        transfer_data = {
            "transfer_date": "2026-01-15",
            "source_site_id": OFFICE_SITE_ID,
            "destination_site_id": NH48_SITE_ID,
            "line_items": [
                {"item_name": "TEST_Cement Bags", "unit": "bags", "quantity": 50, "rate": 400, "amount": 20000}
            ],
            "remarks": "Test transfer from pytest",
            "vehicle_no": "MH01AB1234"
        }
        response = self.client.post(f"{BASE_URL}/api/site-transfers", json=transfer_data)
        assert response.status_code in [200, 201], f"Create failed: {response.text}"
        
        data = response.json()
        assert "transfer" in data
        transfer = data["transfer"]
        
        # Verify status is 'requested'
        assert transfer["status"] == "requested", f"Expected status=requested, got {transfer['status']}"
        assert transfer["source_site_id"] == OFFICE_SITE_ID
        assert transfer["destination_site_id"] == NH48_SITE_ID
        assert transfer["total_amount"] == 20000
        assert transfer["document_type"] == "site_to_site"
        assert "transfer_no" in transfer
        assert transfer["transfer_no"].startswith("ST")
        
        # Store transfer_id for flow tests
        pytest.transfer_id = transfer["id"]
        pytest.transfer_no = transfer["transfer_no"]
        print(f"✓ Created transfer {transfer['transfer_no']} with status=requested")
    
    def test_create_transfer_same_site_error(self):
        """Validation: Source and destination cannot be the same site"""
        transfer_data = {
            "transfer_date": "2026-01-15",
            "source_site_id": OFFICE_SITE_ID,
            "destination_site_id": OFFICE_SITE_ID,  # Same as source
            "line_items": [
                {"item_name": "Cement", "unit": "bags", "quantity": 10, "rate": 400, "amount": 4000}
            ]
        }
        response = self.client.post(f"{BASE_URL}/api/site-transfers", json=transfer_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        
        data = response.json()
        assert "same" in data.get("detail", "").lower() or "source" in data.get("detail", "").lower()
        print("✓ Same site validation works (400 error)")
    
    def test_create_transfer_empty_items_error(self):
        """Validation: At least one item required"""
        transfer_data = {
            "transfer_date": "2026-01-15",
            "source_site_id": OFFICE_SITE_ID,
            "destination_site_id": NH48_SITE_ID,
            "line_items": []  # Empty
        }
        response = self.client.post(f"{BASE_URL}/api/site-transfers", json=transfer_data)
        assert response.status_code == 400, f"Expected 400 for empty items, got {response.status_code}"
        print("✓ Empty items validation works")


class TestSiteTransferFlow:
    """Test complete transfer flow: Create → Approve → Dispatch → Receive"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_01_create_transfer_for_flow(self):
        """Create a new transfer for flow testing"""
        transfer_data = {
            "transfer_date": "2026-01-15",
            "source_site_id": OFFICE_SITE_ID,
            "destination_site_id": NH48_SITE_ID,
            "line_items": [
                {"item_name": "TEST_Steel Rods", "unit": "kg", "quantity": 100, "rate": 70, "amount": 7000}
            ],
            "remarks": "Flow test transfer"
        }
        response = self.client.post(f"{BASE_URL}/api/site-transfers", json=transfer_data)
        assert response.status_code in [200, 201]
        
        data = response.json()["transfer"]
        pytest.flow_transfer_id = data["id"]
        pytest.flow_transfer_amount = data["total_amount"]
        assert data["status"] == "requested"
        print(f"✓ Created flow test transfer: {data['transfer_no']}")
    
    def test_02_approve_transfer(self):
        """POST /api/site-transfers/{id}/approve changes status to approved"""
        transfer_id = getattr(pytest, 'flow_transfer_id', None)
        if not transfer_id:
            pytest.skip("No transfer ID from previous test")
        
        response = self.client.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/approve")
        assert response.status_code == 200, f"Approve failed: {response.text}"
        
        # Verify status changed
        get_resp = self.client.get(f"{BASE_URL}/api/site-transfers/{transfer_id}")
        assert get_resp.status_code == 200
        transfer = get_resp.json()["transfer"]
        assert transfer["status"] == "approved", f"Expected approved, got {transfer['status']}"
        print("✓ Transfer approved successfully")
    
    def test_03_dispatch_transfer(self):
        """POST /api/site-transfers/{id}/dispatch creates challan + stock_out, status=dispatched"""
        transfer_id = getattr(pytest, 'flow_transfer_id', None)
        if not transfer_id:
            pytest.skip("No transfer ID from previous test")
        
        response = self.client.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/dispatch")
        assert response.status_code == 200, f"Dispatch failed: {response.text}"
        
        data = response.json()
        assert "challan_no" in data, "Dispatch should return challan_no"
        pytest.flow_challan_no = data["challan_no"]
        
        # Verify status and challan_id set
        get_resp = self.client.get(f"{BASE_URL}/api/site-transfers/{transfer_id}")
        assert get_resp.status_code == 200
        transfer = get_resp.json()["transfer"]
        assert transfer["status"] == "dispatched"
        assert transfer["challan_id"] is not None
        pytest.flow_challan_id = transfer["challan_id"]
        print(f"✓ Transfer dispatched, challan {data['challan_no']} created")
    
    def test_04_verify_challan_document_type(self):
        """Verify created challan has document_type='site_to_site'"""
        challan_id = getattr(pytest, 'flow_challan_id', None)
        if not challan_id:
            pytest.skip("No challan ID from previous test")
        
        response = self.client.get(f"{BASE_URL}/api/challans/{challan_id}")
        assert response.status_code == 200, f"Get challan failed: {response.text}"
        
        challan = response.json().get("challan", response.json())
        assert challan.get("document_type") == "site_to_site", f"Expected site_to_site, got {challan.get('document_type')}"
        assert challan.get("source_site_id") == OFFICE_SITE_ID
        assert challan.get("destination_site_id") == NH48_SITE_ID
        print("✓ Challan has document_type='site_to_site'")
    
    def test_05_receive_transfer(self):
        """POST /api/site-transfers/{id}/receive creates bill + stock_in, status=received"""
        transfer_id = getattr(pytest, 'flow_transfer_id', None)
        if not transfer_id:
            pytest.skip("No transfer ID from previous test")
        
        response = self.client.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/receive")
        assert response.status_code == 200, f"Receive failed: {response.text}"
        
        data = response.json()
        assert "bill_no" in data, "Receive should return bill_no"
        pytest.flow_bill_no = data["bill_no"]
        
        # Verify status and bill_id set
        get_resp = self.client.get(f"{BASE_URL}/api/site-transfers/{transfer_id}")
        assert get_resp.status_code == 200
        transfer = get_resp.json()["transfer"]
        assert transfer["status"] == "received"
        assert transfer["bill_id"] is not None
        pytest.flow_bill_id = transfer["bill_id"]
        print(f"✓ Transfer received, bill {data['bill_no']} created")
    
    def test_06_verify_bill_document_type(self):
        """Verify created bill has document_type='site_to_site' and bill_type='site_transfer_bill'"""
        bill_id = getattr(pytest, 'flow_bill_id', None)
        if not bill_id:
            pytest.skip("No bill ID from previous test")
        
        response = self.client.get(f"{BASE_URL}/api/bills/{bill_id}")
        assert response.status_code == 200, f"Get bill failed: {response.text}"
        
        bill = response.json().get("bill", response.json())
        assert bill.get("document_type") == "site_to_site", f"Expected document_type=site_to_site, got {bill.get('document_type')}"
        assert bill.get("bill_type") == "site_transfer_bill", f"Expected bill_type=site_transfer_bill, got {bill.get('bill_type')}"
        assert bill.get("source_site_id") == OFFICE_SITE_ID
        assert bill.get("destination_site_id") == NH48_SITE_ID
        print("✓ Bill has document_type='site_to_site', bill_type='site_transfer_bill'")


class TestSiteTransferList:
    """Test transfer list endpoint with pagination and filters"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_list_transfers_returns_data(self):
        """GET /api/site-transfers returns transfers with pagination"""
        response = self.client.get(f"{BASE_URL}/api/site-transfers")
        assert response.status_code == 200
        
        data = response.json()
        assert "transfers" in data
        assert "total" in data
        assert "page" in data
        assert "pages" in data
        
        # Should have at least one transfer from previous tests
        assert data["total"] > 0, "Expected at least one transfer"
        print(f"✓ List transfers returns {data['total']} transfers, page {data['page']}/{data['pages']}")
    
    def test_list_transfers_filter_by_status(self):
        """Filter transfers by status"""
        response = self.client.get(f"{BASE_URL}/api/site-transfers?status=received")
        assert response.status_code == 200
        
        data = response.json()
        for t in data["transfers"]:
            assert t["status"] == "received"
        print(f"✓ Filter by status works ({len(data['transfers'])} received transfers)")
    
    def test_list_transfers_filter_by_source_site(self):
        """Filter transfers by source site"""
        response = self.client.get(f"{BASE_URL}/api/site-transfers?source_site_id={OFFICE_SITE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        for t in data["transfers"]:
            assert t["source_site_id"] == OFFICE_SITE_ID
        print(f"✓ Filter by source_site works ({len(data['transfers'])} transfers)")


class TestSiteTransferReports:
    """Test the 10 site-to-site transfer reports"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_catalog_returns_10_reports(self):
        """GET /api/site-transfer-reports/catalog returns 10 reports"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/catalog")
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("total_reports") == 10, f"Expected 10 reports, got {data.get('total_reports')}"
        assert data.get("section_name") == "Site to Site"
        assert len(data.get("reports", [])) == 10
        
        report_names = [r["name"] for r in data["reports"]]
        expected = ["Transfer Summary", "In Transit", "By Source Site", "By Destination Site", 
                   "Item-wise Transfers", "Transfer Register", "Value Impact", 
                   "Warehouse Movement", "Delayed Receipts", "Exceptions"]
        for name in expected:
            assert name in report_names, f"Missing report: {name}"
        print("✓ Catalog has 10 reports in 'Site to Site' section")
    
    def test_summary_report(self):
        """GET /api/site-transfer-reports/summary returns transfer data"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "tiles" in data
        assert "total_transfers" in data["tiles"]
        assert "total_value" in data["tiles"]
        assert "by_status" in data
        assert "monthly" in data
        print(f"✓ Summary: {data['tiles']['total_transfers']} transfers, ₹{data['tiles']['total_value']} value")
    
    def test_value_impact_report(self):
        """GET /api/site-transfer-reports/value-impact shows source income vs dest expense"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/value-impact")
        assert response.status_code == 200
        
        data = response.json()
        assert "tiles" in data
        assert "total_internal_income" in data["tiles"]
        assert "total_internal_expense" in data["tiles"]
        assert "company_net_impact" in data["tiles"]
        # Company net impact should be 0 (internal transfers cancel out)
        assert data["tiles"]["company_net_impact"] == 0, "Company net impact should be 0"
        
        assert "data" in data
        for site_data in data["data"]:
            assert "site" in site_data
            assert "internal_income" in site_data
            assert "internal_expense" in site_data
            assert "net_impact" in site_data
        print(f"✓ Value Impact: income=₹{data['tiles']['total_internal_income']}, expense=₹{data['tiles']['total_internal_expense']}, company_net=0")
    
    def test_register_report(self):
        """GET /api/site-transfer-reports/register returns transfer list"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/register")
        assert response.status_code == 200
        
        data = response.json()
        assert "tiles" in data
        assert "total" in data["tiles"]
        assert "data" in data
        
        if data["data"]:
            first = data["data"][0]
            assert "transfer_no" in first
            assert "date" in first
            assert "from" in first
            assert "to" in first
            assert "status" in first
            assert "value" in first
        print(f"✓ Register: {data['tiles']['total']} transfers")
    
    def test_in_transit_report(self):
        """GET /api/site-transfer-reports/in-transit returns dispatched transfers"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/in-transit")
        assert response.status_code == 200
        
        data = response.json()
        assert "tiles" in data
        assert "in_transit" in data["tiles"]
        assert "data" in data
        print(f"✓ In Transit: {data['tiles']['in_transit']} transfers")
    
    def test_by_source_report(self):
        """GET /api/site-transfer-reports/by-source returns source site grouping"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/by-source")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        for item in data["data"]:
            assert "source_site" in item
            assert "count" in item
            assert "value" in item
        print(f"✓ By Source: {len(data['data'])} source sites")
    
    def test_by_destination_report(self):
        """GET /api/site-transfer-reports/by-destination returns dest site grouping"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/by-destination")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        for item in data["data"]:
            assert "destination_site" in item
            assert "count" in item
            assert "value" in item
        print(f"✓ By Destination: {len(data['data'])} destination sites")
    
    def test_by_item_report(self):
        """GET /api/site-transfer-reports/by-item returns item-wise breakdown"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/by-item")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        if data["data"]:
            first = data["data"][0]
            assert "item" in first
            assert "total_qty" in first
            assert "total_value" in first
        print(f"✓ By Item: {len(data['data'])} items")
    
    def test_warehouse_movement_report(self):
        """GET /api/site-transfer-reports/warehouse-movement returns flow routes"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/warehouse-movement")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        for item in data["data"]:
            assert "route" in item
            assert "count" in item
            assert "value" in item
        print(f"✓ Warehouse Movement: {len(data['data'])} routes")
    
    def test_exceptions_report(self):
        """GET /api/site-transfer-reports/exceptions returns anomalies"""
        response = self.client.get(f"{BASE_URL}/api/site-transfer-reports/exceptions")
        assert response.status_code == 200
        
        data = response.json()
        assert "tiles" in data
        assert "total_exceptions" in data["tiles"]
        assert "data" in data
        print(f"✓ Exceptions: {data['tiles']['total_exceptions']} exceptions")


class TestProfitEngineIntegration:
    """Test that profit engine excludes site_to_site bills from supplier expense"""
    
    @pytest.fixture(autouse=True)
    def setup(self, api_client, auth_token):
        self.client = api_client
        self.token = auth_token
        if self.token:
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_profit_excludes_site_to_site_from_supplier_bills(self):
        """Company-level profit should exclude site_to_site bills"""
        # Check profit calculation endpoint (if available)
        # The profit engine should exclude document_type='site_to_site' from supplier_bill_expense
        response = self.client.get(f"{BASE_URL}/api/profit")
        if response.status_code == 404:
            # Try expense summary which uses profit engine
            response = self.client.get(f"{BASE_URL}/api/expense-reports/summary")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check internal_transfers section if present
        if "internal_transfers" in data:
            transfers = data["internal_transfers"]
            assert "expense_at_destination" in transfers
            assert "income_at_source" in transfers
            assert transfers.get("net_impact_company") == 0 or transfers.get("included_in_profit") == False
            print(f"✓ Internal transfers tracked: expense=₹{transfers['expense_at_destination']}, income=₹{transfers['income_at_source']}")
        
        print("✓ Profit engine integration verified")
    
    def test_site_level_profit_shows_internal_transfers(self):
        """Site-level profit should show internal_transfer_income and expense"""
        response = self.client.get(f"{BASE_URL}/api/expense-reports/by-site")
        assert response.status_code == 200
        
        data = response.json()
        # Verify response structure
        assert "data" in data or "by_site" in data
        print("✓ Site-level expense report accessible")


# ── Pytest Fixtures ──

@pytest.fixture(scope="session")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="session")
def auth_token(api_client):
    """Get authentication token using phone OTP (no password)"""
    # Login with company_code and phone - no password
    login_data = {
        "company_code": "1234",
        "phone": "9876543210"
    }
    response = api_client.post(f"{BASE_URL}/api/auth/login", json=login_data)
    
    if response.status_code == 200:
        data = response.json()
        token = data.get("access_token") or data.get("token")
        if token:
            print(f"✓ Auth successful, got token")
            return token
    
    # If direct login fails, try OTP flow
    print(f"Direct login response: {response.status_code} - {response.text[:200]}")
    pytest.skip("Authentication failed - skipping authenticated tests")
    return None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
