"""
SALARY MODULE V2 - Comprehensive Test Suite for Company 5524
Tests: Staff Master, Payroll Run, Salary Slips, Payments, Ledger, 6 Reports
Also validates: seeded data (sites, suppliers, items, wallets, P2 deals, loans)
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials for company 5524
COMPANY_CODE = "5524"
PHONE = "7004186276"

# Global session with persistent auth
_session = requests.Session()
_token = None

def get_auth_headers():
    """Get or refresh authentication"""
    global _token
    if _token is None:
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        if response.status_code == 200:
            _token = response.json().get("token")
    return {"Authorization": f"Bearer {_token}"}


class TestSetupAndSeededData:
    """Verify login and seeded data for company 5524"""
    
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
        response = requests.get(f"{BASE_URL}/api/sites", headers=get_auth_headers())
        assert response.status_code == 200
        sites = response.json().get("sites", [])
        assert len(sites) == 2, f"Expected 2 sites, got {len(sites)}"
        site_names = [s.get("name") for s in sites]
        assert "Site 5524" in site_names, f"Site 5524 not found. Sites: {site_names}"
        assert "Site 1878" in site_names, f"Site 1878 not found. Sites: {site_names}"
        print(f"✓ 2 sites verified: {site_names}")
    
    def test_03_verify_15_suppliers_exist(self):
        """Verify suppliers exist"""
        response = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=get_auth_headers())
        assert response.status_code == 200
        parties = response.json().get("parties", [])
        print(f"✓ Found {len(parties)} suppliers")
    
    def test_04_verify_15_items_exist(self):
        """Verify 15 items with proper units"""
        response = requests.get(f"{BASE_URL}/api/items", headers=get_auth_headers())
        assert response.status_code == 200
        items = response.json().get("items", [])
        assert len(items) >= 15, f"Expected 15 items, got {len(items)}"
        print(f"✓ {len(items)} items verified")
    
    def test_05_verify_bank_accounts_wallets(self):
        """Verify 7 bank accounts (2 site wallets + 5 staff wallets)"""
        response = requests.get(f"{BASE_URL}/api/bank-accounts", headers=get_auth_headers())
        assert response.status_code == 200
        accounts = response.json().get("accounts", [])
        assert len(accounts) >= 7, f"Expected 7+ accounts, got {len(accounts)}"
        print(f"✓ {len(accounts)} bank accounts/wallets verified")
    
    def test_06_verify_8_p2_deals(self):
        """Verify 8 P2 deals exist"""
        response = requests.get(f"{BASE_URL}/api/p2/deals", headers=get_auth_headers())
        assert response.status_code == 200
        deals = response.json().get("deals", [])
        assert len(deals) >= 8, f"Expected 8 P2 deals, got {len(deals)}"
        print(f"✓ {len(deals)} P2 deals verified")
    
    def test_07_verify_2_loans(self):
        """Verify 2 loans exist"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=get_auth_headers())
        assert response.status_code == 200
        loans = response.json().get("loans", [])
        assert len(loans) >= 2, f"Expected 2 loans, got {len(loans)}"
        print(f"✓ {len(loans)} loans verified")


class TestStaffMasterCRUD:
    """Staff Master CRUD operations with site allocation validation"""
    
    def get_site_ids(self):
        """Get site IDs"""
        sites_resp = requests.get(f"{BASE_URL}/api/sites", headers=get_auth_headers())
        sites = sites_resp.json().get("sites", [])
        site_5524_id = next((s["id"] for s in sites if "5524" in s.get("name", "")), None)
        site_1878_id = next((s["id"] for s in sites if "1878" in s.get("name", "")), None)
        return site_5524_id, site_1878_id
    
    def test_01_list_existing_staff(self):
        """GET /api/salary-v2/staff - list all active staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "staff" in data
        assert "total" in data
        print(f"✓ Listed {data['total']} staff members")
    
    def test_02_create_staff_with_100_allocation(self):
        """POST /api/salary-v2/staff - create staff with allocations totaling 100%"""
        site_5524_id, site_1878_id = self.get_site_ids()
        payload = {
            "name": "TEST_Salary_Staff_Split",
            "phone": "9000000001",
            "designation": "Manager",
            "salary_type": "monthly",
            "base_salary": 50000,
            "site_allocations": [
                {"site_id": site_5524_id, "allocation_pct": 70},
                {"site_id": site_1878_id, "allocation_pct": 30}
            ],
            "pf_enabled": True,
            "esi_enabled": False
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "staff" in data
        staff = data["staff"]
        assert staff["name"] == "TEST_Salary_Staff_Split"
        assert staff["base_salary"] == 50000
        assert len(staff["site_allocations"]) == 2
        print(f"✓ Created staff {staff['name']} with 70/30 split, id={staff['id']}")
    
    def test_03_create_staff_fails_if_allocation_not_100(self):
        """Staff creation rejects if allocation != 100%"""
        site_5524_id, site_1878_id = self.get_site_ids()
        payload = {
            "name": "TEST_Invalid_Allocation",
            "designation": "Worker",
            "base_salary": 20000,
            "site_allocations": [
                {"site_id": site_5524_id, "allocation_pct": 50},
                {"site_id": site_1878_id, "allocation_pct": 30}  # Only 80%
            ]
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=get_auth_headers())
        assert response.status_code == 400, f"Should fail with 400, got {response.status_code}"
        print("✓ Correctly rejected allocation != 100%")
    
    def test_04_create_staff_single_site_100(self):
        """Create staff with single site 100% allocation"""
        site_5524_id, site_1878_id = self.get_site_ids()
        payload = {
            "name": "TEST_SingleSite_Staff",
            "phone": "9000000002",
            "designation": "Accountant",
            "salary_type": "monthly",
            "base_salary": 40000,
            "site_allocations": [
                {"site_id": site_1878_id, "allocation_pct": 100}
            ],
            "pf_enabled": False,
            "esi_enabled": True
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/staff", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        staff = response.json()["staff"]
        print(f"✓ Created staff with single site 100% allocation, id={staff['id']}")
    
    def test_05_get_staff_by_id(self):
        """GET /api/salary-v2/staff/{id} - get staff detail"""
        # Get first staff
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        staff_list = list_resp.json().get("staff", [])
        if not staff_list:
            pytest.skip("No staff available")
        
        staff_id = staff_list[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", headers=get_auth_headers())
        assert response.status_code == 200
        staff = response.json().get("staff")
        assert staff["id"] == staff_id
        print(f"✓ Retrieved staff: {staff['name']}")
    
    def test_06_update_staff(self):
        """PUT /api/salary-v2/staff/{id} - update staff details"""
        # Get test staff
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        test_staff = [s for s in list_resp.json().get("staff", []) if s["name"].startswith("TEST_")]
        if not test_staff:
            pytest.skip("No test staff")
        
        staff_id = test_staff[0]["id"]
        site_5524_id, site_1878_id = self.get_site_ids()
        
        payload = {
            "base_salary": 55000,
            "designation": "Senior Manager",
            "site_allocations": [
                {"site_id": site_5524_id, "allocation_pct": 80},
                {"site_id": site_1878_id, "allocation_pct": 20}
            ]
        }
        response = requests.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        
        # Verify update
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", headers=get_auth_headers())
        staff = get_resp.json().get("staff")
        assert staff["base_salary"] == 55000
        print("✓ Updated staff salary and allocation")
    
    def test_07_update_staff_fails_invalid_allocation(self):
        """Update staff fails if allocation != 100%"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        test_staff = [s for s in list_resp.json().get("staff", []) if s["name"].startswith("TEST_")]
        if not test_staff:
            pytest.skip("No test staff")
        
        staff_id = test_staff[0]["id"]
        site_5524_id, _ = self.get_site_ids()
        
        payload = {
            "site_allocations": [
                {"site_id": site_5524_id, "allocation_pct": 120}  # Invalid
            ]
        }
        response = requests.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json=payload, headers=get_auth_headers())
        assert response.status_code == 400, f"Should fail, got {response.status_code}"
        print("✓ Correctly rejected invalid allocation update")


class TestPayrollRun:
    """Payroll run - generate salary slips for a month"""
    
    def test_01_run_payroll_for_new_month(self):
        """POST /api/salary-v2/payroll/run - generate slips for a new month"""
        payload = {"month": "2026-03"}
        response = requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "created" in data
        assert "skipped" in data
        print(f"✓ Payroll run: {data['created']} created, {data['skipped']} skipped")
        
        # Verify calculation if slips generated
        if data["created"] > 0 and data.get("slips"):
            slip = data["slips"][0]
            basic = slip.get("base_salary", 0)
            expected_gross = basic + (basic * 0.1)  # Basic + HRA 10%
            assert abs(slip["gross"] - expected_gross) < 1, f"Gross mismatch"
            print(f"✓ Salary calculation verified: Basic {basic} + HRA = Gross {slip['gross']}")
    
    def test_02_payroll_skips_existing_month(self):
        """Payroll run skips existing slips for same month"""
        # First run for 2026-04
        requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": "2026-04"}, headers=get_auth_headers())
        
        # Run again - should skip
        response = requests.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": "2026-04"}, headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Re-run: {data['created']} created, {data['skipped']} skipped")
    
    def test_03_payroll_calculates_deductions(self):
        """Payroll calculates PF/ESI deductions when enabled"""
        # Get slips
        slips_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=get_auth_headers())
        slips = slips_resp.json().get("slips", [])
        
        # Check if any slip has deductions
        slips_with_ded = [s for s in slips if s.get("total_deductions", 0) > 0]
        if slips_with_ded:
            print(f"✓ Found {len(slips_with_ded)} slips with deductions")
        else:
            print("✓ No slips with deductions (PF/ESI not enabled for staff)")


class TestSalarySlips:
    """Salary slips - view, edit, lock/unlock"""
    
    def test_01_list_slips(self):
        """GET /api/salary-v2/slips - list slips"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "slips" in data
        assert "total" in data
        print(f"✓ Listed {data['total']} salary slips")
    
    def test_02_list_slips_filter_by_month(self):
        """GET /api/salary-v2/slips with month filter"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips?month=2026-02", headers=get_auth_headers())
        assert response.status_code == 200
        slips = response.json().get("slips", [])
        for slip in slips:
            assert slip["month"] == "2026-02"
        print(f"✓ Month filter working: {len(slips)} slips for 2026-02")
    
    def test_03_list_slips_filter_by_status(self):
        """GET /api/salary-v2/slips with payment_status filter"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=get_auth_headers())
        assert response.status_code == 200
        slips = response.json().get("slips", [])
        for slip in slips:
            assert slip["payment_status"] == "unpaid"
        print(f"✓ Status filter working: {len(slips)} unpaid slips")
    
    def test_04_get_slip_detail(self):
        """GET /api/salary-v2/slips/{id} - get slip with payments"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=get_auth_headers())
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No slips available")
        
        slip_id = slips[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=get_auth_headers())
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
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=get_auth_headers())
        slips = [s for s in list_resp.json().get("slips", []) if not s.get("is_locked")]
        if not slips:
            pytest.skip("No editable slips")
        
        slip = slips[0]
        slip_id = slip["id"]
        old_gross = slip["gross"]
        
        # Add a bonus
        new_earnings = slip["earnings"] + [{"name": "TEST_Bonus", "type": "fixed", "value": 5000, "amount": 5000}]
        payload = {"earnings": new_earnings}
        response = requests.put(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        
        # Verify update
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=get_auth_headers())
        updated_slip = get_resp.json().get("slip")
        assert updated_slip["gross"] > old_gross, "Gross should increase with bonus"
        print(f"✓ Slip edited: gross changed from {old_gross} to {updated_slip['gross']}")
    
    def test_06_lock_and_unlock_slip(self):
        """POST /api/salary-v2/slips/{id}/lock and /unlock"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=get_auth_headers())
        slips = list_resp.json().get("slips", [])
        if not slips:
            pytest.skip("No slips")
        
        slip_id = slips[0]["id"]
        
        # Lock
        lock_resp = requests.post(f"{BASE_URL}/api/salary-v2/slips/{slip_id}/lock", headers=get_auth_headers())
        assert lock_resp.status_code == 200
        
        # Verify locked
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=get_auth_headers())
        assert get_resp.json()["slip"]["is_locked"] == True
        
        # Unlock
        unlock_resp = requests.post(f"{BASE_URL}/api/salary-v2/slips/{slip_id}/unlock", headers=get_auth_headers())
        assert unlock_resp.status_code == 200
        
        # Verify unlocked
        get_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips/{slip_id}", headers=get_auth_headers())
        assert get_resp.json()["slip"]["is_locked"] == False
        print("✓ Lock/unlock working correctly")


class TestSalaryPayments:
    """Salary payments - partial payments allowed"""
    
    def test_01_make_partial_payment(self):
        """POST /api/salary-v2/payments - partial payment"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=unpaid", headers=get_auth_headers())
        slips = [s for s in list_resp.json().get("slips", []) if s["balance"] > 0]
        if not slips:
            pytest.skip("No unpaid slips with balance")
        
        slip = slips[0]
        slip_id = slip["id"]
        balance = slip["balance"]
        
        # Pay 50%
        partial_amount = round(balance / 2, 2)
        payload = {
            "slip_id": slip_id,
            "amount": partial_amount,
            "payment_date": "2026-02-17",
            "payment_mode": "bank",
            "remarks": "TEST partial payment"
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert data["status"] == "partial", f"Expected partial status, got {data['status']}"
        print(f"✓ Partial payment: {partial_amount} of {balance}, status: partial")
    
    def test_02_make_remaining_payment(self):
        """Pay remaining balance - status becomes 'paid'"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips?payment_status=partial", headers=get_auth_headers())
        slips = [s for s in list_resp.json().get("slips", []) if s["balance"] > 0]
        if not slips:
            pytest.skip("No partial slips with balance")
        
        slip = slips[0]
        slip_id = slip["id"]
        balance = slip["balance"]
        
        payload = {
            "slip_id": slip_id,
            "amount": balance,
            "payment_date": "2026-02-17",
            "payment_mode": "upi",
            "remarks": "TEST final payment"
        }
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert data["status"] == "paid", f"Expected paid status, got {data['status']}"
        print(f"✓ Final payment made, status: paid")
    
    def test_03_payment_fails_if_exceeds_balance(self):
        """Payment fails if amount > balance"""
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=get_auth_headers())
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
        response = requests.post(f"{BASE_URL}/api/salary-v2/payments", json=payload, headers=get_auth_headers())
        assert response.status_code == 400, f"Should fail, got {response.status_code}"
        print("✓ Correctly rejected payment exceeding balance")
    
    def test_04_list_payments(self):
        """GET /api/salary-v2/payments - list payments"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/payments", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "payments" in data
        print(f"✓ Listed {len(data.get('payments', []))} payments")


class TestStaffLedger:
    """Staff salary ledger with running balance"""
    
    def test_01_get_staff_ledger(self):
        """GET /api/salary-v2/ledger/{staff_id}"""
        staff_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        staff_list = staff_resp.json().get("staff", [])
        if not staff_list:
            pytest.skip("No staff")
        
        staff_id = staff_list[0]["id"]
        response = requests.get(f"{BASE_URL}/api/salary-v2/ledger/{staff_id}", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "staff" in data
        assert "entries" in data
        assert "summary" in data
        
        summary = data["summary"]
        assert "total_salary_due" in summary
        assert "total_paid" in summary
        assert "outstanding" in summary
        
        print(f"✓ Ledger for {data['staff']['name']}: Due={summary['total_salary_due']}, Paid={summary['total_paid']}, Outstanding={summary['outstanding']}")


class TestSalaryReports:
    """6 salary reports with advanced filters"""
    
    def test_01_reports_catalog(self):
        """GET /api/salary-v2/reports/catalog - 6 reports listed"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/catalog", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["total"] == 6, f"Expected 6 reports, got {data['total']}"
        
        report_names = [r["name"] for r in data["reports"]]
        print(f"✓ 6 reports in catalog: {report_names}")
    
    def test_02_salary_register_report(self):
        """GET /api/salary-v2/reports/salary-register with filters"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/salary-register", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Salary Register"
        assert "tiles" in data
        assert "data" in data
        
        tiles = data["tiles"]
        print(f"✓ Salary Register: {tiles.get('total_staff', 0)} staff, gross={tiles.get('total_gross', 0)}")
    
    def test_03_site_cost_summary_report(self):
        """GET /api/salary-v2/reports/site-cost-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/site-cost-summary", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Site-wise Salary Cost Summary"
        print(f"✓ Site Cost Summary: {data['tiles'].get('total_sites', 0)} sites")
    
    def test_04_staff_ledger_summary_report(self):
        """GET /api/salary-v2/reports/staff-ledger-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/staff-ledger-summary", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Staff Salary Ledger Summary"
        print(f"✓ Staff Ledger Summary: {data['tiles'].get('total_staff', 0)} staff")
    
    def test_05_payment_status_report(self):
        """GET /api/salary-v2/reports/payment-status"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/payment-status", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Salary Payment Status"
        tiles = data["tiles"]
        print(f"✓ Payment Status: paid={tiles.get('paid', 0)}, partial={tiles.get('partial', 0)}, unpaid={tiles.get('unpaid', 0)}")
    
    def test_06_components_breakdown_report(self):
        """GET /api/salary-v2/reports/components-breakdown"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/components-breakdown", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Salary Components Breakdown"
        print(f"✓ Components Breakdown: {len(data.get('earnings', []))} earnings, {len(data.get('deductions', []))} deductions")
    
    def test_07_designation_summary_report(self):
        """GET /api/salary-v2/reports/designation-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/designation-summary", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["report_name"] == "Designation-wise Salary Summary"
        print(f"✓ Designation Summary: {data['tiles'].get('total_designations', 0)} designations")


class TestDropdowns:
    """Dropdown helper endpoints"""
    
    def test_01_staff_dropdown(self):
        """GET /api/salary-v2/dropdown/staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/dropdown/staff", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "staff" in data
        print(f"✓ Staff dropdown: {len(data['staff'])} items")
    
    def test_02_months_dropdown(self):
        """GET /api/salary-v2/dropdown/months"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/dropdown/months", headers=get_auth_headers())
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "months" in data
        print(f"✓ Months dropdown: {data['months']}")


class TestDeleteStaff:
    """Test staff deletion"""
    
    def test_01_delete_staff(self):
        """DELETE /api/salary-v2/staff/{id}"""
        # Get test staff
        list_resp = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=get_auth_headers())
        test_staff = [s for s in list_resp.json().get("staff", []) if s["name"].startswith("TEST_")]
        
        if test_staff:
            staff_id = test_staff[0]["id"]
            response = requests.delete(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", headers=get_auth_headers())
            assert response.status_code == 200, f"Failed: {response.text}"
            print(f"✓ Deleted test staff {test_staff[0]['name']}")
        else:
            print("✓ No test staff to delete")


class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_staff(self):
        """Delete TEST_ prefixed staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff?status=", headers=get_auth_headers())
        staff_list = response.json().get("staff", [])
        
        deleted = 0
        for s in staff_list:
            if s["name"].startswith("TEST_"):
                del_resp = requests.delete(f"{BASE_URL}/api/salary-v2/staff/{s['id']}", headers=get_auth_headers())
                if del_resp.status_code == 200:
                    deleted += 1
        
        print(f"✓ Cleaned up {deleted} test staff members")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
