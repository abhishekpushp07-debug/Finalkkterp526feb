"""
Test Suite: Salary Entry Module & Outstanding Payables BG Charges
Features tested:
- Salary Entry CRUD (create, list, filters)
- Site Resolution (staff_assigned vs office_default)
- Duplicate salary prevention
- Outstanding Payables with BG Charges
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestSalaryModule:
    """Salary Entry Module Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get token"""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        data = login_resp.json()
        self.token = data["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user = data["user"]
    
    # === SALARY ENTRY LISTING ===
    
    def test_list_salary_entries_basic(self):
        """Test listing salary entries returns correct structure"""
        resp = requests.get(f"{BASE_URL}/api/salary/entries", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
        assert "total" in data
        assert "page" in data
        assert "pages" in data
        print(f"PASS: Found {data['total']} salary entries")
    
    def test_list_salary_entries_with_month_filter(self):
        """Test filtering salary entries by month"""
        resp = requests.get(f"{BASE_URL}/api/salary/entries?salary_month=2026-02", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        for entry in data["entries"]:
            assert entry["salary_month"] == "2026-02"
        print(f"PASS: Month filter works, found {len(data['entries'])} entries for 2026-02")
    
    def test_salary_entry_structure(self):
        """Test salary entry has all required fields"""
        resp = requests.get(f"{BASE_URL}/api/salary/entries", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        if data["entries"]:
            entry = data["entries"][0]
            required_fields = ["id", "salary_no", "staff_party_id", "staff_name", 
                             "salary_month", "amount", "site_id", "site_name",
                             "site_resolution", "payment_date", "payment_mode"]
            for field in required_fields:
                assert field in entry, f"Missing field: {field}"
        print("PASS: Salary entry structure is correct")
    
    # === SITE RESOLUTION ===
    
    def test_site_resolution_staff_assigned(self):
        """Test site resolution for staff with assigned site (Manoj Joshi - NH48)"""
        # Manoj Joshi has assigned_site_id set to NH48
        staff_id = "387cb7d2-96e8-4b21-ab4b-1498ed32f3c3"
        resp = requests.get(f"{BASE_URL}/api/salary/site-resolution/{staff_id}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["source"] == "staff_assigned"
        assert data["site_name"] == "NH48 - Km 45 to 50"
        print(f"PASS: Site resolution = staff_assigned, site = {data['site_name']}")
    
    def test_site_resolution_office_default(self):
        """Test site resolution defaults to office for staff without assigned site"""
        # Suresh Joshi has no assigned_site_id
        staff_id = "d1f2b793-47a4-40e5-b9dc-72cd7d2d1980"
        resp = requests.get(f"{BASE_URL}/api/salary/site-resolution/{staff_id}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["source"] == "office_default"
        assert data["site_name"] == "OFFICE"
        print(f"PASS: Site resolution = office_default, site = {data['site_name']}")
    
    def test_site_resolution_invalid_staff(self):
        """Test site resolution for non-existent staff - should return empty"""
        resp = requests.get(f"{BASE_URL}/api/salary/site-resolution/invalid-id", headers=self.headers)
        # Should still return 200 but with office_default or none
        assert resp.status_code == 200
        data = resp.json()
        # If staff doesn't exist, should default to office
        assert "site_id" in data
        print(f"PASS: Invalid staff handled gracefully, source = {data.get('source')}")
    
    # === SALARY CREATION VALIDATION ===
    
    def test_create_salary_duplicate_prevention(self):
        """Test that duplicate salary for same staff+month is prevented"""
        # Manoj Joshi already has salary for 2026-02
        payload = {
            "staff_party_id": "387cb7d2-96e8-4b21-ab4b-1498ed32f3c3",
            "amount": 30000,
            "salary_month": "2026-02",
            "payment_date": "2026-02-28",
            "payment_mode": "bank"
        }
        resp = requests.post(f"{BASE_URL}/api/salary/entries", json=payload, headers=self.headers)
        assert resp.status_code == 400
        assert "already recorded" in resp.json()["detail"].lower()
        print("PASS: Duplicate salary prevention works")
    
    def test_create_salary_invalid_amount(self):
        """Test that zero/negative amount is rejected"""
        payload = {
            "staff_party_id": "0340bd36-a4e1-463a-afb1-f659c196398d",  # Ajay Joshi
            "amount": 0,
            "salary_month": "2026-03",
            "payment_date": "2026-03-01",
            "payment_mode": "bank"
        }
        resp = requests.post(f"{BASE_URL}/api/salary/entries", json=payload, headers=self.headers)
        assert resp.status_code == 400
        print("PASS: Zero amount validation works")
    
    def test_create_salary_invalid_party_type(self):
        """Test that non-staff party type is rejected"""
        # Get a supplier party
        parties_resp = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=self.headers)
        suppliers = parties_resp.json().get("parties", [])
        if suppliers:
            payload = {
                "staff_party_id": suppliers[0]["id"],
                "amount": 10000,
                "salary_month": "2026-03",
                "payment_date": "2026-03-01",
                "payment_mode": "bank"
            }
            resp = requests.post(f"{BASE_URL}/api/salary/entries", json=payload, headers=self.headers)
            assert resp.status_code == 400
            assert "staff" in resp.json()["detail"].lower()
            print("PASS: Non-staff party type rejection works")
        else:
            pytest.skip("No supplier parties available for test")
    
    def test_create_salary_new_month_success(self):
        """Test creating salary for new staff+month combination"""
        # Use Ajay Joshi (EMP003) for a new month
        staff_id = "0340bd36-a4e1-463a-afb1-f659c196398d"
        test_month = "2026-03"
        
        # First check if entry already exists
        check_resp = requests.get(
            f"{BASE_URL}/api/salary/entries?staff_party_id={staff_id}&salary_month={test_month}",
            headers=self.headers
        )
        existing = check_resp.json().get("entries", [])
        if existing:
            print(f"SKIP: Salary already exists for {test_month}")
            return
        
        payload = {
            "staff_party_id": staff_id,
            "amount": 22000,
            "salary_month": test_month,
            "payment_date": "2026-03-31",
            "payment_mode": "cash",
            "remarks": "Test salary entry"
        }
        resp = requests.post(f"{BASE_URL}/api/salary/entries", json=payload, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "entry" in data
        assert "payment_no" in data  # Also creates payment record
        assert data["entry"]["site_resolution"] in ["staff_assigned", "office_default"]
        print(f"PASS: Created salary entry {data['entry']['salary_no']} with resolution {data['entry']['site_resolution']}")


class TestOutstandingPayablesWithBGCharges:
    """Outstanding Payables with BG Charges Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get token"""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_outstanding_payables_basic(self):
        """Test outstanding payables returns correct structure"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "report_name" in data
        assert "summary" in data
        assert "by_type" in data
        assert "data" in data
        print(f"PASS: Outstanding payables loaded - {data['summary']['total_parties']} parties, {data['summary']['total_pending']} total")
    
    def test_outstanding_payables_includes_bg_charges(self):
        """Test that outstanding payables includes BG Charge entries"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        # Check by_type breakdown includes BG Charge
        bg_type = next((t for t in data["by_type"] if t["type"] == "BG Charge"), None)
        assert bg_type is not None, "BG Charge type should be in by_type breakdown"
        assert bg_type["count"] > 0, "Should have at least one BG Charge entry"
        print(f"PASS: BG Charges in summary - count: {bg_type['count']}, pending: {bg_type['pending']}")
    
    def test_outstanding_payables_bg_charge_filter(self):
        """Test filtering outstanding payables by bg_charge party type"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables?party_types=bg_charge", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        # All entries should be BG Charge type
        for entry in data["data"]:
            assert entry["party_type"] == "BG Charge", f"Expected BG Charge, got {entry['party_type']}"
            assert entry.get("source") == "bg_charge"
        print(f"PASS: BG Charge filter works - {len(data['data'])} entries")
    
    def test_outstanding_payables_bg_charge_structure(self):
        """Test BG Charge entries have correct structure"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables?party_types=bg_charge", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        if data["data"]:
            entry = data["data"][0]
            assert entry["party_id"].startswith("bg_"), "BG Charge party_id should start with 'bg_'"
            assert "BG Charges -" in entry["party_name"]
            assert "total_billed" in entry
            assert "total_paid" in entry
            assert "pending" in entry
            print(f"PASS: BG Charge structure correct - {entry['party_name']}")
    
    def test_outstanding_payables_supplier_filter(self):
        """Test filtering by supplier party type excludes BG Charges"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables?party_types=supplier", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        for entry in data["data"]:
            assert entry["party_type"] == "Supplier", f"Expected Supplier, got {entry['party_type']}"
        print(f"PASS: Supplier filter excludes BG Charges - {len(data['data'])} supplier entries")
    
    def test_outstanding_payables_by_type_breakdown(self):
        """Test by_type breakdown shows all party types"""
        resp = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        types_found = {t["type"] for t in data["by_type"]}
        print(f"Party types in outstanding payables: {types_found}")
        # Should have at least BG Charge type
        assert "BG Charge" in types_found
        print("PASS: by_type breakdown includes BG Charge")


class TestSalaryAPIAuth:
    """Test authentication for salary APIs"""
    
    def test_salary_entries_requires_auth(self):
        """Test that salary entries endpoint requires authentication"""
        resp = requests.get(f"{BASE_URL}/api/salary/entries")
        assert resp.status_code == 401 or resp.status_code == 403
        print("PASS: Salary entries requires auth")
    
    def test_site_resolution_requires_auth(self):
        """Test that site resolution endpoint requires authentication"""
        resp = requests.get(f"{BASE_URL}/api/salary/site-resolution/some-id")
        assert resp.status_code == 401 or resp.status_code == 403
        print("PASS: Site resolution requires auth")
    
    def test_salary_create_requires_auth(self):
        """Test that salary creation endpoint requires authentication"""
        resp = requests.post(f"{BASE_URL}/api/salary/entries", json={})
        assert resp.status_code == 401 or resp.status_code == 403
        print("PASS: Salary creation requires auth")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
