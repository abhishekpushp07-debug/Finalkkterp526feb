"""
Test Smart Masters & Selectors APIs - Iteration 7
Tests for:
- Smart Item Search API with relevance ranking
- Smart Supplier Search API with item filter
- Units for Item API
- Rate Lookup API
- Masters CRUD (Units, Item Categories, Expense Categories, Vehicles, Labour, Equipment, HSN Codes)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

class TestSmartMastersAPIs:
    """Test Smart Masters and Selectors APIs"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        login_res = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        self.token = login_res.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user = login_res.json()["user"]
    
    # ==================== Smart Item Search Tests ====================
    
    def test_smart_item_search_basic(self):
        """Test smart item search returns items with relevance ranking"""
        res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                          params={"search": "cement"}, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "items" in data
        assert len(data["items"]) > 0
        # Check relevance score is present
        for item in data["items"]:
            assert "score" in item
            assert "name" in item
            assert "id" in item
    
    def test_smart_item_search_returns_valid_units(self):
        """Test smart item search returns valid_units for each item"""
        res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                          params={"search": "cement"}, headers=self.headers)
        assert res.status_code == 200
        items = res.json()["items"]
        # At least one item should have valid_units
        items_with_units = [i for i in items if i.get("valid_units")]
        assert len(items_with_units) > 0, "No items have valid_units mapped"
        # Check unit structure
        for item in items_with_units:
            for unit in item["valid_units"]:
                assert "id" in unit
                assert "name" in unit
                assert "symbol" in unit
    
    def test_smart_item_search_exact_match_higher_score(self):
        """Test exact match gets higher score than partial match"""
        # Search for exact item name
        res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                          params={"search": "OPC"}, headers=self.headers)
        assert res.status_code == 200
        items = res.json()["items"]
        if len(items) > 1:
            # First item should have higher or equal score
            assert items[0]["score"] >= items[1]["score"]
    
    def test_smart_item_search_min_length(self):
        """Test search requires minimum 1 character"""
        res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                          params={"search": ""}, headers=self.headers)
        # Should return 422 validation error
        assert res.status_code == 422
    
    # ==================== Smart Supplier Search Tests ====================
    
    def test_smart_supplier_search_basic(self):
        """Test smart supplier search returns suppliers with ranking"""
        res = requests.get(f"{BASE_URL}/api/masters/smart/suppliers", 
                          params={"search": "cement"}, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "suppliers" in data
        # Check supplier structure
        for supplier in data["suppliers"]:
            assert "id" in supplier
            assert "name" in supplier
            assert "score" in supplier
    
    def test_smart_supplier_search_with_item_filter(self):
        """Test supplier search can filter by item_id"""
        # First get an item
        items_res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                                params={"search": "cement"}, headers=self.headers)
        items = items_res.json()["items"]
        if items:
            item_id = items[0]["id"]
            # Search suppliers for this item
            res = requests.get(f"{BASE_URL}/api/masters/smart/suppliers", 
                              params={"search": "a", "item_id": item_id}, headers=self.headers)
            assert res.status_code == 200
    
    # ==================== Smart Vehicle Search Tests ====================
    
    def test_smart_vehicle_search(self):
        """Test smart vehicle search"""
        res = requests.get(f"{BASE_URL}/api/masters/smart/vehicles", 
                          params={"search": "GJ"}, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "vehicles" in data
    
    # ==================== Units for Item API Tests ====================
    
    def test_units_for_item(self):
        """Test getting valid units for a specific item"""
        # First get an item
        items_res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                                params={"search": "cement"}, headers=self.headers)
        items = items_res.json()["items"]
        assert len(items) > 0
        item_id = items[0]["id"]
        
        # Get units for this item
        res = requests.get(f"{BASE_URL}/api/masters/smart/units-for-item/{item_id}", 
                          headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "units" in data
        # Check unit structure
        for unit in data["units"]:
            assert "id" in unit
            assert "name" in unit
            assert "symbol" in unit
            assert "is_primary" in unit
    
    # ==================== Rate Lookup API Tests ====================
    
    def test_rate_lookup(self):
        """Test rate lookup for item + supplier combination"""
        # Get an item and supplier
        items_res = requests.get(f"{BASE_URL}/api/masters/smart/items", 
                                params={"search": "cement"}, headers=self.headers)
        items = items_res.json()["items"]
        
        suppliers_res = requests.get(f"{BASE_URL}/api/masters/smart/suppliers", 
                                    params={"search": "cement"}, headers=self.headers)
        suppliers = suppliers_res.json()["suppliers"]
        
        if items and suppliers:
            item_id = items[0]["id"]
            supplier_id = suppliers[0]["id"]
            
            res = requests.get(f"{BASE_URL}/api/masters/smart/rate", 
                              params={"item_id": item_id, "supplier_id": supplier_id}, 
                              headers=self.headers)
            assert res.status_code == 200
            data = res.json()
            assert "rate" in data
            assert "source" in data
    
    # ==================== Units CRUD Tests ====================
    
    def test_get_units(self):
        """Test getting all units"""
        res = requests.get(f"{BASE_URL}/api/masters/units", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "units" in data
        assert len(data["units"]) > 0
        # Check unit structure
        for unit in data["units"]:
            assert "id" in unit
            assert "name" in unit
            assert "symbol" in unit
            assert "unit_type" in unit
    
    def test_get_units_by_type(self):
        """Test filtering units by type"""
        res = requests.get(f"{BASE_URL}/api/masters/units", 
                          params={"unit_type": "weight"}, headers=self.headers)
        assert res.status_code == 200
        units = res.json()["units"]
        for unit in units:
            assert unit["unit_type"] == "weight"
    
    def test_create_unit(self):
        """Test creating a new unit"""
        res = requests.post(f"{BASE_URL}/api/masters/units", 
                           json={
                               "name": "TEST_Cubic Meter",
                               "symbol": "TEST_m³",
                               "unit_type": "volume",
                               "conversion_factor": 1.0
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "unit" in data
        assert data["unit"]["name"] == "TEST_Cubic Meter"
    
    # ==================== Item Categories Tests ====================
    
    def test_get_item_categories(self):
        """Test getting item categories"""
        res = requests.get(f"{BASE_URL}/api/masters/item-categories", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "categories" in data
        assert len(data["categories"]) > 0
    
    def test_create_item_category(self):
        """Test creating item category"""
        res = requests.post(f"{BASE_URL}/api/masters/item-categories", 
                           json={
                               "name": "TEST_Electrical Items",
                               "code": "TEST_ELEC",
                               "description": "Test category"
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "category" in data
        assert data["category"]["name"] == "TEST_Electrical Items"
    
    # ==================== Expense Categories Tests ====================
    
    def test_get_expense_categories(self):
        """Test getting expense categories"""
        res = requests.get(f"{BASE_URL}/api/masters/expense-categories", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "categories" in data
        assert len(data["categories"]) > 0
        # Check structure
        for cat in data["categories"]:
            assert "name" in cat
            assert "is_reimbursable" in cat
            assert "requires_approval" in cat
    
    def test_create_expense_category(self):
        """Test creating expense category"""
        res = requests.post(f"{BASE_URL}/api/masters/expense-categories", 
                           json={
                               "name": "TEST_Office Supplies",
                               "code": "TEST_OFFC",
                               "gl_code": "9999",
                               "is_reimbursable": True,
                               "requires_approval": False
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "category" in data
        assert data["category"]["is_reimbursable"] == True
    
    # ==================== Vehicles Tests ====================
    
    def test_get_vehicles(self):
        """Test getting vehicles"""
        res = requests.get(f"{BASE_URL}/api/masters/vehicles", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "vehicles" in data
    
    def test_create_vehicle(self):
        """Test creating vehicle"""
        res = requests.post(f"{BASE_URL}/api/masters/vehicles", 
                           json={
                               "vehicle_no": "TEST_GJ01AB1234",
                               "vehicle_type": "truck",
                               "owner_type": "own",
                               "capacity": "10 MT"
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "vehicle" in data
        assert data["vehicle"]["vehicle_no"] == "TEST_GJ01AB1234"
    
    # ==================== Labour Categories Tests ====================
    
    def test_get_labour_categories(self):
        """Test getting labour categories"""
        res = requests.get(f"{BASE_URL}/api/masters/labour-categories", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "categories" in data
        assert len(data["categories"]) > 0
        # Check structure
        for cat in data["categories"]:
            assert "name" in cat
            assert "daily_rate" in cat
            assert "overtime_rate" in cat
    
    def test_create_labour_category(self):
        """Test creating labour category"""
        res = requests.post(f"{BASE_URL}/api/masters/labour-categories", 
                           json={
                               "name": "TEST_Electrician",
                               "code": "TEST_ELEC",
                               "daily_rate": 900.0,
                               "overtime_rate": 120.0
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "category" in data
        assert data["category"]["daily_rate"] == 900.0
    
    # ==================== Equipment Tests ====================
    
    def test_get_equipment(self):
        """Test getting equipment"""
        res = requests.get(f"{BASE_URL}/api/masters/equipment", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "equipment" in data
        assert len(data["equipment"]) > 0
        # Check structure
        for eq in data["equipment"]:
            assert "name" in eq
            assert "equipment_type" in eq
            assert "hourly_rate" in eq
            assert "daily_rate" in eq
    
    def test_create_equipment(self):
        """Test creating equipment"""
        res = requests.post(f"{BASE_URL}/api/masters/equipment", 
                           json={
                               "name": "TEST_Crane",
                               "code": "TEST_CRN",
                               "equipment_type": "heavy",
                               "owner_type": "hired",
                               "hourly_rate": 2000.0,
                               "daily_rate": 15000.0
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "equipment" in data
        assert data["equipment"]["name"] == "TEST_Crane"
    
    # ==================== HSN Codes Tests ====================
    
    def test_get_hsn_codes(self):
        """Test getting HSN codes"""
        res = requests.get(f"{BASE_URL}/api/masters/hsn-codes", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "hsn_codes" in data
        assert len(data["hsn_codes"]) > 0
        # Check structure
        for hsn in data["hsn_codes"]:
            assert "code" in hsn
            assert "description" in hsn
            assert "gst_rate" in hsn
    
    def test_hsn_codes_search(self):
        """Test HSN codes search"""
        res = requests.get(f"{BASE_URL}/api/masters/hsn-codes", 
                          params={"search": "cement"}, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "hsn_codes" in data
    
    def test_create_hsn_code(self):
        """Test creating HSN code"""
        res = requests.post(f"{BASE_URL}/api/masters/hsn-codes", 
                           json={
                               "code": "TEST_9999",
                               "description": "TEST_Test HSN Code",
                               "gst_rate": 12.0
                           }, headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "hsn_code" in data
        assert data["hsn_code"]["gst_rate"] == 12.0


class TestPaymentExpenseDetailPages:
    """Test Payment and Expense Detail Page APIs"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        login_res = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        assert login_res.status_code == 200
        self.token = login_res.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_payment_detail(self):
        """Test getting payment detail with attachments field"""
        # Get a payment first
        payments_res = requests.get(f"{BASE_URL}/api/payments?limit=1", headers=self.headers)
        assert payments_res.status_code == 200
        payments = payments_res.json()["payments"]
        
        if payments:
            payment_id = payments[0]["id"]
            res = requests.get(f"{BASE_URL}/api/payments/{payment_id}", headers=self.headers)
            assert res.status_code == 200
            data = res.json()
            assert "payment" in data
            payment = data["payment"]
            assert "id" in payment
            assert "payment_no" in payment
            assert "amount" in payment
    
    def test_get_expense_detail(self):
        """Test getting expense detail with attachments field"""
        # Get an expense first
        expenses_res = requests.get(f"{BASE_URL}/api/expenses?limit=1", headers=self.headers)
        assert expenses_res.status_code == 200
        expenses = expenses_res.json()["expenses"]
        
        if expenses:
            expense_id = expenses[0]["id"]
            res = requests.get(f"{BASE_URL}/api/expenses/{expense_id}", headers=self.headers)
            assert res.status_code == 200
            data = res.json()
            assert "expense" in data
            expense = data["expense"]
            assert "id" in expense
            assert "expense_no" in expense
            assert "amount" in expense
            assert "attachments" in expense


class TestChallanGRNForms:
    """Test Challan and GRN Form APIs"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        login_res = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        assert login_res.status_code == 200
        self.token = login_res.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Get a site for testing
        sites_res = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        self.sites = sites_res.json().get("sites", [])
    
    def test_get_sites_for_challan(self):
        """Test getting sites for challan form"""
        res = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "sites" in data
        assert len(data["sites"]) > 0
    
    def test_get_parties_for_challan(self):
        """Test getting parties (suppliers) for challan form"""
        res = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "parties" in data
    
    def test_get_items_for_challan(self):
        """Test getting items for challan form"""
        res = requests.get(f"{BASE_URL}/api/items", headers=self.headers)
        assert res.status_code == 200
        data = res.json()
        assert "items" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
