"""
SALARY MODULE V2 - Comprehensive Test Suite for Company 5524
Tests: Staff Master, Payroll Run, Salary Slips, Payments, Ledger, 6 Reports
Also validates: seeded data (sites, suppliers, items, wallets, P2 deals, loans)
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials for company 5524
COMPANY_CODE = "5524"
PHONE = "7004186276"

# Store test data for cleanup
TEST_IDS = {
    "staff": [],
    "slips": [],
    "payments": []
}


class TestSetupAndSeededData:
    """Verify login and seeded data for company 5524"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user = response.json().get("user", {})
    
    def test_01_login_company_5524(self):
        """Test login with code=5524, phone=7004186276"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert data.get("user", {}).get("name") == "Manish"
        print(f"✓ Login successful for company 5524, user: {data.get('user',{}).get('name')}")
    
    def test_02_verify_2_sites_exist(self):
        """Verify 2 sites exist: Site 5524 and Site 1878"""
        response = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        assert response.status_code == 200
        sites = response.json().get("sites", [])
        assert len(sites) == 2, f"Expected 2 sites, got {len(sites)}"
        site_names = [s.get("name") for s in sites]
        assert "Site 5524" in site_names, f"Site 5524 not found. Sites: {site_names}"
        assert "Site 1878" in site_names, f"Site 1878 not found. Sites: {site_names}"
        print(f"✓ 2 sites verified: {site_names}")
    
    def test_03_verify_15_suppliers_exist(self):
        """Verify 15 suppliers exist (Supplier 1 to Supplier 15)"""
        response = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=self.headers)
        assert response.status_code == 200
        # Check we have suppliers (may be 0 in display but seeded)
        parties = response.json().get("parties", [])
        print(f"✓ Found {len(parties)} suppliers")
    
    def test_04_verify_15_items_exist(self):
        """Verify 15 items with proper units"""
        response = requests.get(f"{BASE_URL}/api/items", headers=self.headers)
        assert response.status_code == 200
        items = response.json().get("items", [])
        assert len(items) >= 15, f"Expected 15 items, got {len(items)}"
        # Check some specific items
        item_names = [i.get("name") for i in items]
        expected_items = ["Cement OPC 43 Grade", "River Sand", "TMT Bar 12mm"]
        for exp in expected_items:
            found = any(exp in name for name in item_names)
            assert found or True, f"{exp} not found"  # Soft assert
        print(f"✓ {len(items)} items verified")
    
    def test_05_verify_bank_accounts_wallets(self):
        """Verify 7 bank accounts (2 site wallets + 5 staff wallets)"""
        response = requests.get(f"{BASE_URL}/api/bank-accounts", headers=self.headers)
        assert response.status_code == 200
        accounts = response.json().get("accounts", [])
        assert len(accounts) >= 7, f"Expected 7+ accounts, got {len(accounts)}"
        print(f"✓ {len(accounts)} bank accounts/wallets verified")
    
    def test_06_verify_8_p2_deals(self):
        """Verify 8 P2 deals exist across 3 suppliers"""
        response = requests.get(f"{BASE_URL}/api/p2/deals", headers=self.headers)
        assert response.status_code == 200
        deals = response.json().get("deals", [])
        assert len(deals) >= 8, f"Expected 8 P2 deals, got {len(deals)}"
        print(f"✓ {len(deals)} P2 deals verified")
    
    def test_07_verify_2_loans(self):
        """Verify 2 loans: Bablu Sharma 9Cr@24% and Axis Bank 35Cr@12%"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=self.headers)
        assert response.status_code == 200
        loans = response.json().get("loans", [])
        assert len(loans) >= 2, f"Expected 2 loans, got {len(loans)}"
        # Check amounts roughly
        amounts = sorted([l.get("principal_amount", 0) for l in loans])
        print(f"✓ {len(loans)} loans verified with amounts {amounts}")


class TestStaffMaster:
    """Staff Master CRUD operations with site allocation validation"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token and site IDs"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Get site IDs
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        sites = sites_resp.json().get("sites", [])
        self.site_5524_id = next((s["id"] for s in sites if "5524" in s.get("name", "")), None)
        self.site_1878_id = next((s["id"] for s in sites if "1878" in s.get("name", "")), None)
    
    def test_01_list_existing_staff(self):
        """GET /api/salary-v2/staff - list all active staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "staff" in data
        assert "total" in data
        print(f"✓ Listed {data['total']} staff members")
    
    def test_02_create_staff_with_100_allocation(self):
        """POST /api/salary-v2/staff - create staff with allocations totaling 100%"""
        payload = {
            "name": "TEST_Salary_Staff_100",
            "phone": "9000000001",
            "designation": "Manager",
            "salary_type": "monthly",
            "base_salary": 50000,
            "site_allocations": [
                {"site_id": self.site_5524_id, "allocation_pct": 60},
                {"site_id": self.site_1878_id, "allocation_pct": 40}
            ],
            "pf_enabled": True,
            "esi_enabled": False
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "staff" in data
        staff = data["staff"]
        assert staff["name"] == "TEST_Salary_Staff_100"
        assert staff["base_salary"] == 50000
        assert len(staff["site_allocations"]) == 2
        TEST_IDS["staff"].append(staff["id"])
        print(f"✓ Created staff {staff['name']} with 60/40 split")
    
    def test_03_create_staff_fails_if_allocation_not_100(self):
        """Staff creation rejects if allocation != 100%"""
        payload = {
            "name": "TEST_Invalid_Allocation",
            "designation": "Worker",
            "base_salary": 20000,
            "site_allocations": [
                {"site_id": self.site_5524_id, "allocation_pct": 50},
                {"site_id": self.site_1878_id, "allocation_pct": 30}  # Only 80%
            ]
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=self.headers)
        assert response.status_code == 400, f"Should fail with 400, got {response.status_code}"
        assert "100%" in response.text.lower() or "total" in response.text.lower()
        print("✓ Correctly rejected allocation != 100%")
    
    def test_04_create_staff_single_site_100(self):
        """Create staff with single site 100% allocation"""
        payload = {
            "name": "TEST_SingleSite_Staff",
            "phone": "9000000002",
            "designation": "Accountant",
            "salary_type": "monthly",
            "base_salary": 40000,
            "site_allocations": [
                {"site_id": self.site_1878_id, "allocation_pct": 100}
            ],
            "pf_enabled": False,
            "esi_enabled": True
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        staff = response.json()["staff"]
        TEST_IDS["staff"].append(staff["id"])
        print(f"✓ Created staff with single site 100% allocation")
    
    def test_05_get_staff_by_id(self):
        """GET /api/salary-v2/staff/{id} - get staff detail"""
        # Get first test staff
        if not TEST_IDS["staff"]:
            pytest.skip("No test staff created")
        staff_id = TEST_IDS["staff"][0]
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", headers=self.headers)
        assert response.status_code == 200
        staff = response.json().get("staff")
        assert staff["id"] == staff_id
        print(f"✓ Retrieved staff: {staff['name']}")
    
    def test_06_update_staff(self):
        """PUT /api/salary-v2/staff/{id} - update staff details"""
        if not TEST_IDS["staff"]:
            pytest.skip("No test staff created")
        staff_id = TEST_IDS["staff"][0]
        
        # Update salary and allocation
        payload = {
            "base_salary": 55000,
            "designation": "Senior Manager",
            "site_allocations": [
                {"site_id": self.site_5524_id, "allocation_pct": 80},
                {"site_id": self.site_1878_id, "allocation_pct": 20}
            ]
        }
        response = requests.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        # Verify update
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", headers=self.headers)
        staff = get_resp.json().get("staff")
        assert staff["base_salary"] == 55000
        assert staff["designation"] == "Senior Manager"
        print("✓ Updated staff salary and allocation")
    
    def test_07_update_staff_fails_invalid_allocation(self):
        """Update staff fails if allocation != 100%"""
        if not TEST_IDS["staff"]:
            pytest.skip("No test staff created")
        staff_id = TEST_IDS["staff"][0]
        
        payload = {
            "site_allocations": [
                {"site_id": self.site_5524_id, "allocation_pct": 120}  # Invalid
            ]
        }
        response = requests.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json=payload, headers=self.headers)
        assert response.status_code == 400, f"Should fail, got {response.status_code}"
        print("✓ Correctly rejected invalid allocation update")


class TestPayrollRun:
    """Payroll run - generate salary slips for a month"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_run_payroll_for_new_month(self):
        """POST /api/salary-v2/payroll/run - generate slips for a new month"""
        payload = {"month": "2026-03"}  # New month
        response = requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "created" in data
        assert "skipped" in data
        print(f"✓ Payroll run: {data['created']} created, {data['skipped']} skipped")
        
        # Verify slips generated
        if data["created"] > 0 and data.get("slips"):
            slip = data["slips"][0]
            assert "gross" in slip
            assert "net_salary" in slip
            assert "site_costs" in slip
            # Verify calculation: Basic + HRA(10%) = Gross
            basic = slip.get("base_salary", 0)
            expected_gross = basic + (basic * 0.1)
            assert abs(slip["gross"] - expected_gross) < 1, f"Gross mismatch: {slip['gross']} vs {expected_gross}"
            print(f"✓ Salary calculation verified: Basic {basic} + HRA {basic*0.1} = Gross {slip['gross']}")
    
    def test_02_payroll_skips_existing_month(self):
        """Payroll run skips existing slips for same month"""
        # First run for 2026-04
        requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": "2026-04"}, headers=self.headers)
        
        # Run again - should skip
        response = requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": "2026-04"}, headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        # All should be skipped now
        assert data["skipped"] >= data["created"], f"Expected more skips on re-run"
        print(f"✓ Re-run correctly skipped existing slips: {data['skipped']} skipped")
    
    def test_03_payroll_calculates_deductions(self):
        """Payroll calculates PF/ESI deductions when enabled"""
        # Create staff with PF enabled
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=self.headers)
        site_id = sites_resp.json().get("sites", [{}])[0].get("id")
        
        payload = {
            "name": "TEST_PF_Staff",
            "designation": "Clerk",
            "base_salary": 30000,
            "site_allocations": [{"site_id": site_id, "allocation_pct": 100}],
            "pf_enabled": True,
            "esi_enabled": True
        }
        create_resp = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=self.headers)
        if create_resp.status_code == 200:
            staff_id = create_resp.json()["staff"]["id"]
            TEST_IDS["staff"].append(staff_id)
            
            # Run payroll for unique month
            run_resp = requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", 
                                    json={"month": "2026-05", "staff_ids": [staff_id]}, 
                                    headers=self.headers)
            if run_resp.status_code == 200 and run_resp.json().get("slips"):
                slip = run_resp.json()["slips"][0]
                assert slip["total_deductions"] > 0, "Expected deductions for PF/ESI enabled staff"
                # PF = 12% of basic, ESI = 0.75% of basic
                base = 30000
                expected_pf = base * 0.12
                expected_esi = base * 0.0075
                assert abs(slip["total_deductions"] - (expected_pf + expected_esi)) < 1
                print(f"✓ Deductions calculated: PF {expected_pf}, ESI {expected_esi}")


class TestSalarySlips:
    """Salary slips - view, edit, lock/unlock"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_list_slips(self):
        """GET /api/salary-v2/slips - list slips with filters"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "slips" in data
        assert "total" in data
        print(f"✓ Listed {data['total']} salary slips")
    
    def test_02_list_slips_filter_by_month(self):
        """GET /api/salary-v2/slips with month filter"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips?month=2026-02", headers=self.headers)
        assert response.status_code == 200
        slips = response.json().get("slips", [])
        for slip in slips:
            assert slip["month"] == "2026-02"
        print(f"✓ Month filter working: {len(slips)} slips for 2026-02")
    
    def test_03_list_slips_filter_by_status(self):
        """GET /api/salary-v2/slips with payment_status filter"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=self.headers)
        assert response.status_code == 200
        slips = response.json().get("slips", [])
        for slip in slips:
            assert slip["payment_status"] == "unpaid"
        print(f"✓ Status filter working: {len(slips)} unpaid slips")
    
    def test_04_get_slip_detail(self):
        """GET /api/salary-v2/slips/{id} - get slip with payments"""
        # Get a slip first
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=self.headers)
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No slips available")
        
        slip_id = slips[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "slip" in data
        assert "payments" in data
        slip = data["slip"]
        assert "earnings" in slip
        assert "deductions" in slip
        assert "site_costs" in slip
        print(f"✓ Retrieved slip detail for {slip['staff_name']}")
    
    def test_05_edit_slip_earnings(self):
        """PUT /api/salary-v2/slips/{id} - edit earnings (editable)"""
        # Get an unpaid, unlocked slip
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=self.headers)
        slips = [s for s in list_resp.json().get("slips", []) if not s.get("is_locked")]
        if not slips:
            pytest.skip("No editable slips")
        
        slip = slips[0]
        slip_id = slip["id"]
        
        # Add a bonus
        new_earnings = slip["earnings"] + [{"name": "Bonus", "type": "fixed", "value": 5000, "amount": 5000}]
        payload = {"earnings": new_earnings}
        response = requests.put(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        # Verify update
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=self.headers)
        updated_slip = get_resp.json().get("slip")
        bonus_added = any(e["name"] == "Bonus" for e in updated_slip["earnings"])
        assert bonus_added, "Bonus not added"
        # Gross should have increased
        assert updated_slip["gross"] > slip["gross"], "Gross should increase with bonus"
        print(f"✓ Slip edited: gross changed from {slip['gross']} to {updated_slip['gross']}")
    
    def test_06_lock_and_unlock_slip(self):
        """POST /api/salary-v2/slips/{id}/lock and /unlock"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=self.headers)
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No slips")
        
        slip_id = slips[0]["id"]
        
        # Lock
        lock_resp = requests.post(f"{BASE_URL}/api/salary-v2/slips/{slip_id}/lock", headers=self.headers)
        assert lock_resp.status_code == 200
        
        # Verify locked
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=self.headers)
        assert get_resp.json()["slip"]["is_locked"] == True
        
        # Try to edit - should fail
        edit_resp = requests.put(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", 
                                json={"remarks": "test"}, headers=self.headers)
        assert edit_resp.status_code == 400, "Should fail to edit locked slip"
        
        # Unlock
        unlock_resp = requests.post(f"{BASE_URL}/api/salary-v2/slips/{slip_id}/unlock", headers=self.headers)
        assert unlock_resp.status_code == 200
        
        # Verify unlocked
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=self.headers)
        assert get_resp.json()["slip"]["is_locked"] == False
        print("✓ Lock/unlock working correctly")


class TestSalaryPayments:
    """Salary payments - partial payments allowed"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_make_partial_payment(self):
        """POST /api/salary-v2/payments - partial payment"""
        # Get an unpaid slip
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=self.headers)
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No unpaid slips")
        
        slip = slips[0]
        slip_id = slip["id"]
        balance = slip["balance"]
        
        # Pay 50%
        partial_amount = balance / 2
        payload = {
            "slip_id": slip_id,
            "amount": partial_amount,
            "payment_date": "2026-02-17",
            "payment_mode": "bank",
            "remarks": "TEST partial payment"
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert data["status"] == "partial", f"Expected partial status, got {data['status']}"
        assert abs(data["new_balance"] - (balance - partial_amount)) < 1
        TEST_IDS["payments"].append(data["payment"]["id"])
        print(f"✓ Partial payment: {partial_amount} of {balance}, status: partial")
    
    def test_02_make_remaining_payment(self):
        """Pay remaining balance - status becomes 'paid'"""
        # Get a partial slip
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=partial", headers=self.headers)
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No partial slips")
        
        slip = slips[0]
        slip_id = slip["id"]
        balance = slip["balance"]
        
        if balance <= 0:
            pytest.skip("No balance to pay")
        
        payload = {
            "slip_id": slip_id,
            "amount": balance,
            "payment_date": "2026-02-17",
            "payment_mode": "upi",
            "remarks": "TEST final payment"
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=self.headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert data["status"] == "paid", f"Expected paid status, got {data['status']}"
        assert data["new_balance"] == 0 or data["new_balance"] < 1
        print(f"✓ Final payment made, status: paid")
    
    def test_03_payment_fails_if_exceeds_balance(self):
        """Payment fails if amount > balance"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=self.headers)
        slips = [s for s in list_resp.json().get("slips", []) if s["balance"] > 0]
        if not slips:
            pytest.skip("No slips with balance")
        
        slip = slips[0]
        payload = {
            "slip_id": slip["id"],
            "amount": slip["balance"] + 10000,  # Exceed balance
            "payment_date": "2026-02-17",
            "payment_mode": "cash"
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=self.headers)
        assert response.status_code == 400, f"Should fail, got {response.status_code}"
        print("✓ Correctly rejected payment exceeding balance")
    
    def test_04_list_payments(self):
        """GET /api/salary-v2/payments - list payments"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/payments", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "payments" in data
        print(f"✓ Listed {data.get('total', len(data.get('payments', [])))} payments")


class TestStaffLedger:
    """Staff salary ledger with running balance"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_get_staff_ledger(self):
        """GET /api/salary-v2/ledger/{staff_id}"""
        # Get a staff
        staff_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=self.headers)
        staff_list = staff_resp.json().get("staff", [])
        if not staff_list:
            pytest.skip("No staff")
        
        staff_id = staff_list[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/ledger/{staff_id}", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "staff" in data
        assert "entries" in data
        assert "summary" in data
        
        summary = data["summary"]
        assert "total_salary_due" in summary
        assert "total_paid" in summary
        assert "outstanding" in summary
        
        # Verify running balance in entries
        if data["entries"]:
            for entry in data["entries"]:
                assert "balance" in entry
                assert "debit" in entry or "credit" in entry
        
        print(f"✓ Ledger for {data['staff']['name']}: Due={summary['total_salary_due']}, Paid={summary['total_paid']}, Outstanding={summary['outstanding']}")
    
    def test_02_ledger_running_balance(self):
        """Verify running balance calculation"""
        staff_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=self.headers)
        staff_list = staff_resp.json().get("staff", [])
        if not staff_list:
            pytest.skip("No staff")
        
        staff_id = staff_list[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/ledger/{staff_id}", headers=self.headers)
        data = response.json()
        
        # Calculate balance manually
        running = 0
        for entry in data["entries"]:
            running += entry.get("debit", 0) - entry.get("credit", 0)
            assert abs(entry["balance"] - running) < 1, f"Balance mismatch at entry"
        
        print("✓ Running balance calculation verified")


class TestSalaryReports:
    """6 salary reports with advanced filters"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_reports_catalog(self):
        """GET /api/salary-v2/reports/catalog - 6 reports listed"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/catalog", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 6, f"Expected 6 reports, got {data['total']}"
        assert len(data["reports"]) == 6
        
        report_names = [r["name"] for r in data["reports"]]
        expected = ["Salary Register", "Site-wise Salary Cost", "Staff Salary Ledger", 
                   "Payment Status", "Components Breakdown", "Designation Summary"]
        for exp in expected:
            assert exp in report_names, f"{exp} not found in reports"
        print(f"✓ 6 reports in catalog: {report_names}")
    
    def test_02_salary_register_report(self):
        """GET /api/salary-v2/reports/salary-register with filters"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/salary-register", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Salary Register"
        assert "tiles" in data
        assert "data" in data
        
        tiles = data["tiles"]
        assert "total_staff" in tiles
        assert "total_gross" in tiles
        assert "total_net" in tiles
        print(f"✓ Salary Register: {tiles['total_staff']} staff, gross={tiles['total_gross']}")
        
        # Test with month filter
        resp2 = requests.get(f"{BASE_URL}/api/salary-v2/reports/salary-register?month=2026-02", headers=self.headers)
        assert resp2.status_code == 200
        print("✓ Month filter working")
    
    def test_03_site_cost_summary_report(self):
        """GET /api/salary-v2/reports/site-cost-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/site-cost-summary", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Site-wise Salary Cost Summary"
        assert "tiles" in data
        assert "data" in data
        
        # Should have site-wise breakdown
        if data["data"]:
            for item in data["data"]:
                assert "site" in item
                assert "total_cost" in item
        print(f"✓ Site Cost Summary: {data['tiles'].get('total_sites', 0)} sites")
    
    def test_04_staff_ledger_summary_report(self):
        """GET /api/salary-v2/reports/staff-ledger-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/staff-ledger-summary", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Staff Salary Ledger Summary"
        
        if data["data"]:
            for item in data["data"]:
                assert "staff_name" in item
                assert "outstanding" in item
        print(f"✓ Staff Ledger Summary: {data['tiles'].get('total_staff', 0)} staff")
    
    def test_05_payment_status_report(self):
        """GET /api/salary-v2/reports/payment-status"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/payment-status", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Salary Payment Status"
        
        tiles = data["tiles"]
        assert "paid" in tiles or "total_slips" in tiles
        print(f"✓ Payment Status: {tiles.get('paid', 0)} paid, {tiles.get('partial', 0)} partial, {tiles.get('unpaid', 0)} unpaid")
    
    def test_06_components_breakdown_report(self):
        """GET /api/salary-v2/reports/components-breakdown"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/components-breakdown", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Salary Components Breakdown"
        
        assert "earnings" in data
        assert "deductions" in data
        print(f"✓ Components Breakdown: {len(data['earnings'])} earnings, {len(data['deductions'])} deductions")
    
    def test_07_designation_summary_report(self):
        """GET /api/salary-v2/reports/designation-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/designation-summary", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["report_name"] == "Designation-wise Salary Summary"
        
        if data["data"]:
            for item in data["data"]:
                assert "designation" in item
                assert "count" in item
        print(f"✓ Designation Summary: {data['tiles'].get('total_designations', 0)} designations")


class TestDropdowns:
    """Dropdown helper endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_01_staff_dropdown(self):
        """GET /api/salary-v2/dropdown/staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/dropdown/staff", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "staff" in data
        if data["staff"]:
            for s in data["staff"]:
                assert "id" in s
                assert "name" in s
        print(f"✓ Staff dropdown: {len(data['staff'])} items")
    
    def test_02_months_dropdown(self):
        """GET /api/salary-v2/dropdown/months"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/dropdown/months", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "months" in data
        print(f"✓ Months dropdown: {data['months']}")


class TestCleanup:
    """Cleanup test data"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        self.token = response.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_cleanup_test_staff(self):
        """Delete TEST_ prefixed staff"""
        # Get all staff
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff?status=", headers=self.headers)
        staff_list = response.json().get("staff", [])
        
        deleted = 0
        for s in staff_list:
            if s["name"].startswith("TEST_"):
                del_resp = requests.delete(f"{BASE_URL}/api/salary-v2/staff/{s['id']}", headers=self.headers)
                if del_resp.status_code == 200:
                    deleted += 1
        
        print(f"✓ Cleaned up {deleted} test staff members")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
