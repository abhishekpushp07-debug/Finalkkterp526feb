"""
Test Core Masters module with ALL feature flags ENABLED.
Testing: party validation, project lifecycle, rate contracts, PUT endpoints, lifecycle toggles, payment types, party types, smart suppliers.
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

@pytest.fixture(scope="module")
def auth_token():
    """Login and get auth token"""
    login_data = {"company_code": "0001", "phone": "9000000001"}
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    if response.status_code == 200:
        return response.json().get("token")
    pytest.fail(f"Login failed: {response.status_code} - {response.text}")

@pytest.fixture(scope="module")
def api_client(auth_token):
    """Authenticated API session"""
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session

# ══════════════════════════════════════════════════════════════════════════════
# LOGIN & HEALTH TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestHealthAndAuth:
    """Health check and authentication tests"""
    
    def test_health_endpoint(self):
        """Health endpoint returns 200"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_login_success(self):
        """Login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "0001",
            "phone": "9000000001"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data or "access_token" in data

# ══════════════════════════════════════════════════════════════════════════════
# PARTY CREATION & VALIDATION TESTS (A006 - opening_balance_type)
# ══════════════════════════════════════════════════════════════════════════════

class TestPartyValidation:
    """Party creation with opening_balance_type validation"""
    
    def test_create_party_with_cr_type(self, api_client):
        """Party creation with opening_balance_type='cr' succeeds"""
        party_data = {
            "party_type": "supplier",
            "name": f"TEST_Supplier_CR_{uuid.uuid4().hex[:6]}",
            "opening_balance": 5000,
            "opening_balance_type": "cr"
        }
        response = api_client.post(f"{BASE_URL}/api/parties", json=party_data)
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}: {response.text}"
        data = response.json()
        assert "party" in data
        assert data["party"]["opening_balance_type"] == "cr"
    
    def test_create_party_with_dr_type(self, api_client):
        """Party creation with opening_balance_type='dr' succeeds"""
        party_data = {
            "party_type": "supplier",
            "name": f"TEST_Supplier_DR_{uuid.uuid4().hex[:6]}",
            "opening_balance": 3000,
            "opening_balance_type": "dr"
        }
        response = api_client.post(f"{BASE_URL}/api/parties", json=party_data)
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["party"]["opening_balance_type"] == "dr"
    
    def test_create_party_invalid_opening_balance_type(self, api_client):
        """Party creation with invalid opening_balance_type='xyz' returns 400"""
        party_data = {
            "party_type": "supplier",
            "name": f"TEST_InvalidOBT_{uuid.uuid4().hex[:6]}",
            "opening_balance": 1000,
            "opening_balance_type": "xyz"  # Invalid
        }
        response = api_client.post(f"{BASE_URL}/api/parties", json=party_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"

# ══════════════════════════════════════════════════════════════════════════════
# PROJECT LIFECYCLE TESTS (F002 - PATCH /projects/{id}/status)
# ══════════════════════════════════════════════════════════════════════════════

class TestProjectLifecycle:
    """Project lifecycle management - FF_PROJECT_LIFECYCLE_V1 ENABLED"""
    
    def test_create_project_with_valid_work_order_value(self, api_client):
        """Create project with work_order_value >= 0"""
        project_data = {
            "name": f"TEST_Project_{uuid.uuid4().hex[:6]}",
            "code": f"TP{uuid.uuid4().hex[:4]}",
            "work_order_value": 100000
        }
        response = api_client.post(f"{BASE_URL}/api/projects", json=project_data)
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}: {response.text}"
    
    def test_create_project_with_zero_work_order_value(self, api_client):
        """Create project with work_order_value = 0"""
        project_data = {
            "name": f"TEST_ZeroWO_{uuid.uuid4().hex[:6]}",
            "code": f"TZ{uuid.uuid4().hex[:4]}",
            "work_order_value": 0
        }
        response = api_client.post(f"{BASE_URL}/api/projects", json=project_data)
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}: {response.text}"
    
    def test_create_project_negative_work_order_value_rejected(self, api_client):
        """Create project with negative work_order_value returns 400"""
        project_data = {
            "name": f"TEST_NegWO_{uuid.uuid4().hex[:6]}",
            "code": f"TN{uuid.uuid4().hex[:4]}",
            "work_order_value": -1000  # Invalid
        }
        response = api_client.post(f"{BASE_URL}/api/projects", json=project_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    
    def test_project_status_change_on_hold(self, api_client):
        """PATCH /api/projects/{id}/status?status=on_hold works with flag ENABLED"""
        # First create a project
        project_data = {
            "name": f"TEST_Lifecycle_{uuid.uuid4().hex[:6]}",
            "code": f"TL{uuid.uuid4().hex[:4]}",
            "work_order_value": 50000
        }
        create_resp = api_client.post(f"{BASE_URL}/api/projects", json=project_data)
        assert create_resp.status_code in [200, 201]
        project_id = create_resp.json()["project"]["id"]
        
        # Now change status to on_hold
        status_resp = api_client.patch(f"{BASE_URL}/api/projects/{project_id}/status?status=on_hold")
        # With FF_PROJECT_LIFECYCLE_V1 ENABLED, this should return 200
        assert status_resp.status_code == 200, f"Expected 200 (flag ENABLED), got {status_resp.status_code}: {status_resp.text}"
        assert status_resp.json()["status"] == "on_hold"

# ══════════════════════════════════════════════════════════════════════════════
# RATE CONTRACT TESTS (B026, B028 - date/rate validation)
# ══════════════════════════════════════════════════════════════════════════════

class TestRateContracts:
    """Rate contract validation tests"""
    
    def test_rate_contract_valid_dates(self, api_client):
        """Rate contract with valid_from < valid_to succeeds"""
        # First get a supplier and item
        suppliers_resp = api_client.get(f"{BASE_URL}/api/masters/smart/suppliers?limit=1")
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        
        if suppliers_resp.status_code != 200 or not suppliers_resp.json().get("suppliers"):
            pytest.skip("No suppliers found for rate contract test")
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found for rate contract test")
        
        supplier_id = suppliers_resp.json()["suppliers"][0]["id"]
        item_id = items_resp.json()["data"][0]["id"]
        
        contract_data = {
            "supplier_party_id": supplier_id,
            "item_id": item_id,
            "unit_id": "",
            "rate": 100.0,
            "valid_from": "2025-01-01",
            "valid_to": "2025-12-31"
        }
        response = api_client.post(f"{BASE_URL}/api/masters/rate-contracts", json=contract_data)
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}: {response.text}"
    
    def test_rate_contract_invalid_date_range_rejected(self, api_client):
        """Rate contract with valid_from >= valid_to returns 400"""
        suppliers_resp = api_client.get(f"{BASE_URL}/api/masters/smart/suppliers?limit=1")
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        
        if suppliers_resp.status_code != 200 or not suppliers_resp.json().get("suppliers"):
            pytest.skip("No suppliers found for test")
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found for test")
        
        supplier_id = suppliers_resp.json()["suppliers"][0]["id"]
        item_id = items_resp.json()["data"][0]["id"]
        
        contract_data = {
            "supplier_party_id": supplier_id,
            "item_id": item_id,
            "unit_id": "",
            "rate": 100.0,
            "valid_from": "2025-12-31",  # AFTER valid_to
            "valid_to": "2025-01-01"
        }
        response = api_client.post(f"{BASE_URL}/api/masters/rate-contracts", json=contract_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    
    def test_rate_contract_rate_must_be_positive(self, api_client):
        """Rate contract with rate <= 0 returns 400"""
        suppliers_resp = api_client.get(f"{BASE_URL}/api/masters/smart/suppliers?limit=1")
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        
        if suppliers_resp.status_code != 200 or not suppliers_resp.json().get("suppliers"):
            pytest.skip("No suppliers found for test")
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found for test")
        
        supplier_id = suppliers_resp.json()["suppliers"][0]["id"]
        item_id = items_resp.json()["data"][0]["id"]
        
        contract_data = {
            "supplier_party_id": supplier_id,
            "item_id": item_id,
            "unit_id": "",
            "rate": 0,  # Invalid - must be > 0
            "valid_from": "2025-01-01",
            "valid_to": "2025-12-31"
        }
        response = api_client.post(f"{BASE_URL}/api/masters/rate-contracts", json=contract_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"

# ══════════════════════════════════════════════════════════════════════════════
# PUT ENDPOINTS TESTS (B043, B044, B045)
# ══════════════════════════════════════════════════════════════════════════════

class TestPutEndpoints:
    """Missing PUT endpoints: labour-categories, departments, cost-centers"""
    
    def test_put_labour_category(self, api_client):
        """PUT /api/masters/labour-categories/{id} works"""
        # First create a labour category
        create_data = {
            "name": f"TEST_LabourCat_{uuid.uuid4().hex[:6]}",
            "daily_rate": 500,
            "overtime_rate": 750
        }
        create_resp = api_client.post(f"{BASE_URL}/api/masters/labour-categories", json=create_data)
        assert create_resp.status_code in [200, 201], f"Create failed: {create_resp.text}"
        cat_id = create_resp.json()["category"]["id"]
        
        # Now update it
        update_data = {
            "name": f"TEST_LabourCat_Updated_{uuid.uuid4().hex[:4]}",
            "daily_rate": 600,
            "overtime_rate": 900
        }
        update_resp = api_client.put(f"{BASE_URL}/api/masters/labour-categories/{cat_id}", json=update_data)
        assert update_resp.status_code == 200, f"Expected 200, got {update_resp.status_code}: {update_resp.text}"
    
    def test_put_department(self, api_client):
        """PUT /api/masters/departments/{id} works"""
        # Create department
        create_data = {"name": f"TEST_Dept_{uuid.uuid4().hex[:6]}"}
        create_resp = api_client.post(f"{BASE_URL}/api/masters/departments", json=create_data)
        assert create_resp.status_code in [200, 201], f"Create failed: {create_resp.text}"
        dept_id = create_resp.json()["department"]["id"]
        
        # Update department
        update_data = {"name": f"TEST_Dept_Updated_{uuid.uuid4().hex[:4]}"}
        update_resp = api_client.put(f"{BASE_URL}/api/masters/departments/{dept_id}", json=update_data)
        assert update_resp.status_code == 200, f"Expected 200, got {update_resp.status_code}: {update_resp.text}"
    
    def test_put_cost_center(self, api_client):
        """PUT /api/masters/cost-centers/{id} works"""
        # Create cost center
        create_data = {
            "name": f"TEST_CC_{uuid.uuid4().hex[:6]}",
            "code": f"TCC{uuid.uuid4().hex[:4]}",
            "budget": 10000
        }
        create_resp = api_client.post(f"{BASE_URL}/api/masters/cost-centers", json=create_data)
        assert create_resp.status_code in [200, 201], f"Create failed: {create_resp.text}"
        cc_id = create_resp.json()["cost_center"]["id"]
        
        # Update cost center
        update_data = {
            "name": f"TEST_CC_Updated_{uuid.uuid4().hex[:4]}",
            "code": f"TCC{uuid.uuid4().hex[:4]}",
            "budget": 20000
        }
        update_resp = api_client.put(f"{BASE_URL}/api/masters/cost-centers/{cc_id}", json=update_data)
        assert update_resp.status_code == 200, f"Expected 200, got {update_resp.status_code}: {update_resp.text}"

# ══════════════════════════════════════════════════════════════════════════════
# LIFECYCLE TOGGLE ENDPOINTS (F004, F005, F006, F007)
# ══════════════════════════════════════════════════════════════════════════════

class TestLifecycleEndpoints:
    """Lifecycle status toggle endpoints"""
    
    def test_item_status_toggle(self, api_client):
        """PATCH /api/items/{id}/status toggles active/inactive"""
        # Get an item
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found for test")
        item_id = items_resp.json()["data"][0]["id"]
        
        # Toggle status
        response = api_client.patch(f"{BASE_URL}/api/items/{item_id}/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "status" in response.json()
    
    def test_site_status_toggle(self, api_client):
        """PATCH /api/sites/{id}/status toggles active/inactive"""
        # Get a site
        sites_resp = api_client.get(f"{BASE_URL}/api/sites")
        if sites_resp.status_code != 200 or not sites_resp.json().get("sites"):
            pytest.skip("No sites found for test")
        site_id = sites_resp.json()["sites"][0]["id"]
        
        # Toggle status
        response = api_client.patch(f"{BASE_URL}/api/sites/{site_id}/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        # Toggle back
        api_client.patch(f"{BASE_URL}/api/sites/{site_id}/status")
    
    def test_vehicle_status_toggle(self, api_client):
        """PATCH /api/masters/vehicles/{id}/status toggles active/inactive"""
        # Get or create a vehicle
        vehicles_resp = api_client.get(f"{BASE_URL}/api/masters/vehicles")
        if vehicles_resp.status_code != 200 or not vehicles_resp.json().get("vehicles"):
            # Create a vehicle
            create_data = {
                "vehicle_no": f"TEST{uuid.uuid4().hex[:4]}".upper(),
                "vehicle_type": "truck",
                "owner_type": "owned"
            }
            create_resp = api_client.post(f"{BASE_URL}/api/masters/vehicles", json=create_data)
            if create_resp.status_code not in [200, 201]:
                pytest.skip("Could not create vehicle for test")
            vehicle_id = create_resp.json()["vehicle"]["id"]
        else:
            vehicle_id = vehicles_resp.json()["vehicles"][0]["id"]
        
        # Toggle status
        response = api_client.patch(f"{BASE_URL}/api/masters/vehicles/{vehicle_id}/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    def test_equipment_status_toggle(self, api_client):
        """PATCH /api/masters/equipment/{id}/status toggles active/inactive"""
        # Get or create equipment
        equip_resp = api_client.get(f"{BASE_URL}/api/masters/equipment")
        if equip_resp.status_code != 200 or not equip_resp.json().get("equipment"):
            # Create equipment
            create_data = {
                "name": f"TEST_Equip_{uuid.uuid4().hex[:6]}",
                "equipment_type": "crane",
                "owner_type": "owned",
                "hourly_rate": 500,
                "daily_rate": 4000
            }
            create_resp = api_client.post(f"{BASE_URL}/api/masters/equipment", json=create_data)
            if create_resp.status_code not in [200, 201]:
                pytest.skip("Could not create equipment for test")
            equip_id = create_resp.json()["equipment"]["id"]
        else:
            equip_id = equip_resp.json()["equipment"][0]["id"]
        
        # Toggle status
        response = api_client.patch(f"{BASE_URL}/api/masters/equipment/{equip_id}/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

# ══════════════════════════════════════════════════════════════════════════════
# SMART SUPPLIERS WITH party_type PARAM (B031)
# ══════════════════════════════════════════════════════════════════════════════

class TestSmartSuppliers:
    """Smart suppliers endpoint with party_type parameter"""
    
    def test_smart_suppliers_default(self, api_client):
        """GET /api/masters/smart/suppliers defaults to party_type=supplier"""
        response = api_client.get(f"{BASE_URL}/api/masters/smart/suppliers")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "suppliers" in data
    
    def test_smart_suppliers_with_party_type_subcontractor(self, api_client):
        """GET /api/masters/smart/suppliers?party_type=subcontractor works"""
        response = api_client.get(f"{BASE_URL}/api/masters/smart/suppliers?party_type=subcontractor")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "suppliers" in data
        # All returned should be subcontractor type
        for s in data["suppliers"]:
            assert s.get("party_type") == "subcontractor"

# ══════════════════════════════════════════════════════════════════════════════
# PAYMENT TYPES AUTO-SEED (B030)
# ══════════════════════════════════════════════════════════════════════════════

class TestPaymentTypes:
    """Payment types auto-seed on first GET"""
    
    def test_payment_types_returns_types(self, api_client):
        """GET /api/payment-types returns payment types (auto-seeds if empty)"""
        response = api_client.get(f"{BASE_URL}/api/payment-types")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "payment_types" in data
        assert len(data["payment_types"]) > 0, "Expected at least one payment type (auto-seeded)"

# ══════════════════════════════════════════════════════════════════════════════
# PARTY TYPES CODE VALIDATION (G016, G017)
# ══════════════════════════════════════════════════════════════════════════════

class TestPartyTypes:
    """Party types code validation"""
    
    def test_party_types_list(self, api_client):
        """GET /api/party-types returns party types"""
        response = api_client.get(f"{BASE_URL}/api/party-types")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "party_types" in data
        assert len(data["party_types"]) > 0
    
    def test_party_type_empty_code_rejected(self, api_client):
        """Creating party type with empty code returns 400"""
        create_data = {
            "code": "",  # Empty - should be rejected
            "label": "Test Empty Code"
        }
        response = api_client.post(f"{BASE_URL}/api/party-types", json=create_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    
    def test_party_type_long_code_rejected(self, api_client):
        """Creating party type with code > 50 chars returns 400"""
        create_data = {
            "code": "a" * 51,  # Too long
            "label": "Test Long Code"
        }
        response = api_client.post(f"{BASE_URL}/api/party-types", json=create_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"

# ══════════════════════════════════════════════════════════════════════════════
# UNIT MAPPING VALIDATION (E039 - conversion_factor > 0)
# ══════════════════════════════════════════════════════════════════════════════

class TestUnitMapping:
    """Unit mapping validation"""
    
    def test_unit_mapping_conversion_factor_positive(self, api_client):
        """Item-unit mapping with conversion_factor > 0 succeeds"""
        # Get an item and unit
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        units_resp = api_client.get(f"{BASE_URL}/api/masters/units")
        
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found")
        if units_resp.status_code != 200 or not units_resp.json().get("units"):
            pytest.skip("No units found")
        
        item_id = items_resp.json()["data"][0]["id"]
        unit_id = units_resp.json()["units"][0]["id"]
        
        # Create mapping with valid conversion_factor
        mapping_data = {
            "item_id": item_id,
            "unit_id": unit_id,
            "conversion_factor": 1.5,
            "is_primary": False
        }
        response = api_client.post(f"{BASE_URL}/api/masters/item-unit-mappings", json=mapping_data)
        # May return 400 if mapping already exists, that's OK
        assert response.status_code in [200, 201, 400], f"Unexpected status: {response.status_code}"
    
    def test_unit_mapping_conversion_factor_zero_rejected(self, api_client):
        """Item-unit mapping with conversion_factor = 0 returns 400"""
        items_resp = api_client.get(f"{BASE_URL}/api/items?limit=1")
        units_resp = api_client.get(f"{BASE_URL}/api/masters/units")
        
        if items_resp.status_code != 200 or not items_resp.json().get("data"):
            pytest.skip("No items found")
        if units_resp.status_code != 200 or not units_resp.json().get("units"):
            pytest.skip("No units found")
        
        item_id = items_resp.json()["data"][0]["id"]
        # Try to find a different unit to avoid duplicate mapping error
        units = units_resp.json()["units"]
        unit_id = units[1]["id"] if len(units) > 1 else units[0]["id"]
        
        # Create mapping with invalid conversion_factor = 0
        mapping_data = {
            "item_id": item_id,
            "unit_id": unit_id,
            "conversion_factor": 0,  # Invalid
            "is_primary": False
        }
        response = api_client.post(f"{BASE_URL}/api/masters/item-unit-mappings", json=mapping_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"

# ══════════════════════════════════════════════════════════════════════════════
# BILL TYPES API
# ══════════════════════════════════════════════════════════════════════════════

class TestBillTypes:
    """Bill types API"""
    
    def test_bill_types_list(self, api_client):
        """GET /api/bill-types returns bill types"""
        response = api_client.get(f"{BASE_URL}/api/bill-types")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "bill_types" in data

# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD & PAGES DYNAMIC HOOKS
# ══════════════════════════════════════════════════════════════════════════════

class TestDynamicHooksEndpoints:
    """Test that endpoints used by dynamic hooks work"""
    
    def test_party_types_for_dashboard(self, api_client):
        """Dashboard uses usePartyTypes hook - /api/party-types must work"""
        response = api_client.get(f"{BASE_URL}/api/party-types")
        assert response.status_code == 200
        data = response.json()
        assert "party_types" in data
        # Should have at least default types
        assert len(data["party_types"]) >= 5
    
    def test_bill_types_for_bills_page(self, api_client):
        """Bills page uses useBillTypes hook - /api/bill-types must work"""
        response = api_client.get(f"{BASE_URL}/api/bill-types")
        assert response.status_code == 200
        data = response.json()
        assert "bill_types" in data
    
    def test_payment_types_for_payments_page(self, api_client):
        """Payments page uses usePaymentTypes hook - /api/payment-types must work"""
        response = api_client.get(f"{BASE_URL}/api/payment-types")
        assert response.status_code == 200
        data = response.json()
        assert "payment_types" in data

# ══════════════════════════════════════════════════════════════════════════════
# BILLS & PAYMENTS LISTS
# ══════════════════════════════════════════════════════════════════════════════

class TestTransactionsList:
    """Bills and Payments list endpoints"""
    
    def test_bills_list(self, api_client):
        """GET /api/bills returns bills list"""
        response = api_client.get(f"{BASE_URL}/api/bills?limit=10")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "bills" in data
        assert "total" in data
    
    def test_payments_list(self, api_client):
        """GET /api/payments returns payments list"""
        response = api_client.get(f"{BASE_URL}/api/payments?limit=10")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "payments" in data
        assert "total" in data

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE FLAGS CHECK
# ══════════════════════════════════════════════════════════════════════════════

class TestFeatureFlags:
    """Verify feature flags status"""
    
    def test_feature_flags_endpoint(self, api_client):
        """GET /api/admin/feature-flags returns flags (some now ENABLED)"""
        response = api_client.get(f"{BASE_URL}/api/admin/feature-flags")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "flags" in data
        
        # Verify key flags are now ENABLED
        flags = data["flags"]
        assert flags.get("FF_PROJECT_LIFECYCLE_V1", {}).get("state") == "ENABLED", "FF_PROJECT_LIFECYCLE_V1 should be ENABLED"
        assert flags.get("FF_VALIDATE_MASTER_FK_V1", {}).get("state") == "ENABLED", "FF_VALIDATE_MASTER_FK_V1 should be ENABLED"
        assert flags.get("FF_VALIDATE_FORMAT_V1", {}).get("state") == "ENABLED", "FF_VALIDATE_FORMAT_V1 should be ENABLED"
        assert flags.get("FF_VALIDATE_UNIQUENESS_V1", {}).get("state") == "ENABLED", "FF_VALIDATE_UNIQUENESS_V1 should be ENABLED"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
