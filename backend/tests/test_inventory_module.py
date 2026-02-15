"""
Comprehensive tests for Inventory Management Module
Tests: GRN, Consumption, Transfer, Adjustment, Dashboard, Stock, Stock Ledger

Test data: Uses seeded data with 80 bags OPC Cement @ site NH48-Km 45 to 50
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials
COMPANY_CODE = "1234"
PHONE = "9876543210"
PASSWORD = "password123"


class TestInventoryBackend:
    """Test suite for Inventory Module API endpoints"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        self.token = data["token"]
        self.headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        
        # Get reference data
        sites_res = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        self.sites = sites_res.json().get("sites", [])
        
        items_res = requests.get(f"{BASE_URL}/api/items", headers=self.headers)
        self.items = items_res.json().get("items", [])
        
        # Find specific site and item for testing
        self.nh48_site = next((s for s in self.sites if "NH48 - Km 45" in s.get("name", "")), self.sites[0] if self.sites else None)
        self.metro_site = next((s for s in self.sites if "Metro Station" in s.get("name", "")), self.sites[1] if len(self.sites) > 1 else None)
        self.cement_item = next((i for i in self.items if "Cement" in i.get("name", "")), self.items[0] if self.items else None)
        
    # ============ Login Tests ============
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert data["user"]["name"] == "Rajesh Sharma"
        print("Login successful with user: Rajesh Sharma")

    # ============ Inventory Dashboard Tests ============
    def test_inventory_dashboard(self):
        """Test GET /api/inventory/dashboard returns sites summary with total_value"""
        response = requests.get(f"{BASE_URL}/api/inventory/dashboard", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Dashboard should have required fields
        assert "sites" in data
        assert "total_items" in data
        assert "total_value" in data
        assert "total_qty" in data
        assert "recent_transactions" in data
        
        # Check site summary structure
        if data["sites"]:
            site = data["sites"][0]
            assert "site_id" in site
            assert "site_name" in site
            assert "item_count" in site
            assert "total_value" in site
            
        print(f"Dashboard: {data['total_items']} items, total value: {data['total_value']}, qty: {data['total_qty']}")

    def test_inventory_dashboard_with_site_filter(self):
        """Test inventory dashboard filtered by site_id"""
        if not self.nh48_site:
            pytest.skip("No test site available")
            
        response = requests.get(
            f"{BASE_URL}/api/inventory/dashboard?site_id={self.nh48_site['id']}", 
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data
        print(f"Dashboard with site filter: {len(data.get('sites', []))} sites")

    # ============ Current Stock Tests ============
    def test_inventory_stock(self):
        """Test GET /api/inventory/stock returns current stock with qty, avg_rate, value"""
        response = requests.get(f"{BASE_URL}/api/inventory/stock", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "stocks" in data
        assert "total" in data
        
        # Check stock item structure
        if data["stocks"]:
            stock = data["stocks"][0]
            assert "item_id" in stock
            assert "item_name" in stock
            assert "site_id" in stock
            assert "quantity" in stock
            assert "avg_rate" in stock
            assert "value" in stock
            assert "unit" in stock
            print(f"Stock: {stock['item_name']} - {stock['quantity']} {stock['unit']} @ avg rate {stock['avg_rate']}")
        
        print(f"Total stock entries: {data['total']}")

    def test_inventory_stock_site_filter(self):
        """Test stock filtered by site"""
        if not self.nh48_site:
            pytest.skip("No test site available")
            
        response = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}", 
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # All returned stocks should be for the specified site
        for stock in data["stocks"]:
            assert stock["site_id"] == self.nh48_site["id"]
        print(f"Site filtered stock: {len(data['stocks'])} items at {self.nh48_site['name']}")

    # ============ GRN (Goods Received Note) Tests ============
    def test_create_grn(self):
        """Test POST /api/inventory/grn creates stock transaction and updates inventory_stock"""
        if not self.nh48_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        # Get initial stock for cement at site
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        initial_qty = 0
        if stock_before["stocks"]:
            initial_qty = stock_before["stocks"][0].get("quantity", 0)
        
        # Create GRN: OPC Cement 100 bags @ 400
        grn_data = {
            "grn_date": "2026-01-17",
            "site_id": self.nh48_site["id"],
            "party_id": None,
            "vehicle_no": "DL01TEST1234",
            "remarks": "TEST_GRN for testing",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 100,
                "rate": 400,
                "amount": 40000
            }]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/grn", json=grn_data, headers=self.headers)
        assert response.status_code == 200, f"GRN creation failed: {response.text}"
        data = response.json()
        
        assert "grn" in data
        grn = data["grn"]
        assert "txn_no" in grn
        assert grn["txn_type"] == "grn_receive"
        assert grn["checked_status"] == "unchecked"
        assert grn["site_id"] == self.nh48_site["id"]
        
        # Verify stock was updated
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        
        assert stock_after["stocks"], "Stock should exist after GRN"
        new_qty = stock_after["stocks"][0]["quantity"]
        assert new_qty == initial_qty + 100, f"Stock should increase by 100, was {initial_qty}, now {new_qty}"
        
        print(f"GRN created: {grn['txn_no']} - Stock updated from {initial_qty} to {new_qty}")
        
        # Store for cleanup
        self.test_grn_id = grn["id"]

    def test_grn_validation_no_site(self):
        """Test GRN creation fails without site"""
        grn_data = {
            "grn_date": "2026-01-17",
            "site_id": "",
            "items": [{"item_name": "Test", "quantity": 10, "rate": 100}]
        }
        response = requests.post(f"{BASE_URL}/api/inventory/grn", json=grn_data, headers=self.headers)
        assert response.status_code in [400, 404, 422], "Should fail without valid site"

    # ============ Consumption Tests ============
    def test_create_consumption(self):
        """Test POST /api/inventory/consumption creates outbound transaction"""
        if not self.nh48_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        # Get initial stock
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        
        if not stock_before["stocks"] or stock_before["stocks"][0]["quantity"] < 30:
            pytest.skip("Not enough stock for consumption test")
        
        initial_qty = stock_before["stocks"][0]["quantity"]
        
        # Create consumption: 30 bags of cement with work description
        consumption_data = {
            "consumption_date": "2026-01-17",
            "site_id": self.nh48_site["id"],
            "issued_to": "Test Worker",
            "work_description": "TEST_Consumption for foundation work",
            "remarks": "Test consumption entry",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 30,
                "purpose": "Foundation"
            }]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/consumption", json=consumption_data, headers=self.headers)
        assert response.status_code == 200, f"Consumption failed: {response.text}"
        data = response.json()
        
        assert "consumption" in data
        consumption = data["consumption"]
        assert "txn_no" in consumption
        assert consumption["txn_type"] == "consumption"
        assert consumption["checked_status"] == "unchecked"
        
        # Verify stock decreased
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        
        new_qty = stock_after["stocks"][0]["quantity"]
        assert new_qty == initial_qty - 30, f"Stock should decrease by 30, was {initial_qty}, now {new_qty}"
        
        print(f"Consumption: {consumption['txn_no']} - Stock {initial_qty} -> {new_qty} (-30)")

    # ============ Transfer Tests ============
    def test_create_transfer(self):
        """Test POST /api/inventory/transfer creates pending transfer"""
        if not self.nh48_site or not self.metro_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        if self.nh48_site["id"] == self.metro_site["id"]:
            pytest.skip("Need different sites for transfer")
        
        transfer_data = {
            "transfer_date": "2026-01-17",
            "from_site_id": self.nh48_site["id"],
            "to_site_id": self.metro_site["id"],
            "remarks": "TEST_Transfer between sites",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 10
            }]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/transfer", json=transfer_data, headers=self.headers)
        assert response.status_code == 200, f"Transfer creation failed: {response.text}"
        data = response.json()
        
        assert "transfer" in data
        transfer = data["transfer"]
        assert "transfer_no" in transfer
        assert transfer["status"] == "pending", "New transfer should be pending"
        assert transfer["from_site_id"] == self.nh48_site["id"]
        assert transfer["to_site_id"] == self.metro_site["id"]
        
        print(f"Transfer created: {transfer['transfer_no']} (status: {transfer['status']})")
        
        # Store for approval test
        self.test_transfer_id = transfer["id"]
        return transfer

    def test_transfer_same_site_fails(self):
        """Test transfer to same site fails"""
        if not self.nh48_site:
            pytest.skip("No test site available")
        
        transfer_data = {
            "transfer_date": "2026-01-17",
            "from_site_id": self.nh48_site["id"],
            "to_site_id": self.nh48_site["id"],  # Same site
            "items": [{"item_name": "Test", "quantity": 10}]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/transfer", json=transfer_data, headers=self.headers)
        assert response.status_code == 400, "Should fail for same site transfer"
        print("Transfer to same site correctly rejected")

    def test_approve_transfer(self):
        """Test POST /api/inventory/transfer/{id}/approve deducts from source and adds to destination"""
        if not self.nh48_site or not self.metro_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        # First create a transfer
        transfer_data = {
            "transfer_date": "2026-01-17",
            "from_site_id": self.nh48_site["id"],
            "to_site_id": self.metro_site["id"],
            "remarks": "TEST_Transfer for approval test",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 5
            }]
        }
        
        create_response = requests.post(f"{BASE_URL}/api/inventory/transfer", json=transfer_data, headers=self.headers)
        assert create_response.status_code == 200
        transfer = create_response.json()["transfer"]
        transfer_id = transfer["id"]
        
        # Get stock before approval
        source_stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        source_qty_before = source_stock_before["stocks"][0]["quantity"] if source_stock_before["stocks"] else 0
        
        dest_stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.metro_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        dest_qty_before = dest_stock_before["stocks"][0]["quantity"] if dest_stock_before["stocks"] else 0
        
        # Approve the transfer
        approve_response = requests.post(
            f"{BASE_URL}/api/inventory/transfer/{transfer_id}/approve", 
            headers=self.headers
        )
        assert approve_response.status_code == 200, f"Approval failed: {approve_response.text}"
        
        # Verify source stock decreased
        source_stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        source_qty_after = source_stock_after["stocks"][0]["quantity"]
        assert source_qty_after == source_qty_before - 5, "Source should decrease by 5"
        
        # Verify destination stock increased
        dest_stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.metro_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        dest_qty_after = dest_stock_after["stocks"][0]["quantity"] if dest_stock_after["stocks"] else 0
        assert dest_qty_after == dest_qty_before + 5, "Destination should increase by 5"
        
        print(f"Transfer approved: Source {source_qty_before}->{source_qty_after}, Dest {dest_qty_before}->{dest_qty_after}")

    def test_get_transfers(self):
        """Test GET /api/inventory/transfers returns list"""
        response = requests.get(f"{BASE_URL}/api/inventory/transfers", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "transfers" in data
        print(f"Total transfers: {len(data['transfers'])}")

    # ============ Adjustment Tests ============
    def test_create_adjustment_increase(self):
        """Test POST /api/inventory/adjustment with type=increase"""
        if not self.nh48_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        # Get initial stock
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        initial_qty = stock_before["stocks"][0]["quantity"] if stock_before["stocks"] else 0
        
        # Create increase adjustment
        adjustment_data = {
            "adjustment_date": "2026-01-17",
            "site_id": self.nh48_site["id"],
            "adjustment_type": "increase",
            "remarks": "TEST_Adjustment increase - found extra stock",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 20,
                "reason": "Physical count discrepancy"
            }]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/adjustment", json=adjustment_data, headers=self.headers)
        assert response.status_code == 200, f"Adjustment failed: {response.text}"
        data = response.json()
        
        assert "adjustment" in data
        adjustment = data["adjustment"]
        assert "txn_no" in adjustment
        assert adjustment["txn_type"] == "adjustment_plus"
        
        # Verify stock increased
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        new_qty = stock_after["stocks"][0]["quantity"]
        assert new_qty == initial_qty + 20, f"Stock should increase by 20"
        
        print(f"Adjustment (increase): {adjustment['txn_no']} - Stock {initial_qty} -> {new_qty}")

    def test_create_adjustment_decrease(self):
        """Test POST /api/inventory/adjustment with type=decrease"""
        if not self.nh48_site or not self.cement_item:
            pytest.skip("Required test data not available")
        
        # Get initial stock
        stock_before = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        
        if not stock_before["stocks"] or stock_before["stocks"][0]["quantity"] < 10:
            pytest.skip("Not enough stock for decrease test")
            
        initial_qty = stock_before["stocks"][0]["quantity"]
        
        # Create decrease adjustment
        adjustment_data = {
            "adjustment_date": "2026-01-17",
            "site_id": self.nh48_site["id"],
            "adjustment_type": "decrease",
            "remarks": "TEST_Adjustment decrease - shortage found",
            "items": [{
                "item_id": self.cement_item["id"],
                "item_name": self.cement_item["name"],
                "unit": self.cement_item["unit"],
                "quantity": 10,
                "reason": "Damaged stock removed"
            }]
        }
        
        response = requests.post(f"{BASE_URL}/api/inventory/adjustment", json=adjustment_data, headers=self.headers)
        assert response.status_code == 200
        adjustment = response.json()["adjustment"]
        assert adjustment["txn_type"] == "adjustment_minus"
        
        # Verify stock decreased
        stock_after = requests.get(
            f"{BASE_URL}/api/inventory/stock?site_id={self.nh48_site['id']}&item_id={self.cement_item['id']}", 
            headers=self.headers
        ).json()
        new_qty = stock_after["stocks"][0]["quantity"]
        assert new_qty == initial_qty - 10
        
        print(f"Adjustment (decrease): {adjustment['txn_no']} - Stock {initial_qty} -> {new_qty}")

    # ============ Stock Ledger Tests ============
    def test_stock_ledger(self):
        """Test GET /api/inventory/stock-ledger/{item_id} returns movement history"""
        if not self.cement_item:
            pytest.skip("No test item available")
        
        response = requests.get(
            f"{BASE_URL}/api/inventory/stock-ledger/{self.cement_item['id']}", 
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "item" in data
        assert "entries" in data
        assert "closing_qty" in data
        
        # Check entry structure
        if data["entries"]:
            entry = data["entries"][0]
            assert "date" in entry
            assert "txn_type" in entry
            assert "txn_no" in entry
            assert "inbound" in entry or "outbound" in entry
            assert "balance" in entry
        
        print(f"Stock ledger for {self.cement_item['name']}: {len(data['entries'])} entries, closing: {data['closing_qty']}")

    def test_stock_ledger_with_site_filter(self):
        """Test stock ledger filtered by site"""
        if not self.cement_item or not self.nh48_site:
            pytest.skip("Required test data not available")
        
        response = requests.get(
            f"{BASE_URL}/api/inventory/stock-ledger/{self.cement_item['id']}?site_id={self.nh48_site['id']}", 
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        print(f"Site-filtered ledger: {len(data['entries'])} entries")

    # ============ Transactions List Test ============
    def test_get_transactions(self):
        """Test GET /api/inventory/transactions returns all stock movements"""
        response = requests.get(f"{BASE_URL}/api/inventory/transactions", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "transactions" in data
        assert "total" in data
        
        if data["transactions"]:
            txn = data["transactions"][0]
            assert "txn_no" in txn
            assert "txn_type" in txn
            assert "site_id" in txn
            assert "checked_status" in txn
        
        print(f"Total transactions: {data['total']}")

    # ============ Dashboard Updated Stats Test ============
    def test_dashboard_updated_after_transactions(self):
        """Verify dashboard reflects updated stats after GRN, consumption, etc."""
        response = requests.get(f"{BASE_URL}/api/inventory/dashboard", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify dashboard has meaningful data after our test transactions
        assert data["total_items"] > 0, "Should have items in dashboard"
        assert data["total_value"] > 0, "Should have stock value"
        
        print(f"Final dashboard: {data['total_items']} items, value: {data['total_value']}, qty: {data['total_qty']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
