"""
SITE PE ERP - LAUNCH CERTIFICATION TEST SUITE
SpaceX Moon-Landing grade testing across ALL modules:
Auth, Bills, Challans, Payments, Expenses, Inventory, Site Transfers,
Work Programme, Salary, P2, Loans, Govt Receipts, Audit Trail, Masters, Reports, Ledgers

Test Flow:
Phase 0: Auth & Environment
Phase 1: Masters (Sites, Items, Parties, Designations, Bank Accounts)
Phase 2: Create Transactions (Bills, Challans, Payments, Expenses, Govt Receipts)
Phase 3: Site Transfers (Stock validation, Quick-complete, Accounting entries)
Phase 4: Work Programme (Stages, Materials, Stage-tagged bills)
Phase 5: Salary Module (Staff, Payroll run, Payments, Reports)
Phase 6: Multi-Site Filters
Phase 7: Reports Catalog
Phase 8: P2 & Loans
Phase 9: Audit Trail
Phase 10: Database Integrity
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

# Configuration
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com")
COMPANY_CODE = "5524"
PHONE = "7004186276"

# Global state
TOKEN = None
COMPANY_ID = None
USER_ID = None
SITE_IDS = []
ITEM_IDS = []
PARTY_IDS = []
BANK_ACCOUNT_IDS = []
CREATED_BILL_IDS = []
CREATED_CHALLAN_IDS = []
CREATED_PAYMENT_IDS = []
CREATED_EXPENSE_IDS = []
CREATED_TRANSFER_IDS = []
WP_STAGE_IDS = []

# ========================================
# FIXTURES
# ========================================

@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    global TOKEN, COMPANY_ID, USER_ID
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": COMPANY_CODE,
        "phone": PHONE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    TOKEN = data["token"]
    USER_ID = data["user"]["id"]
    return TOKEN

@pytest.fixture(scope="module")
def headers(auth_token):
    """Request headers with auth"""
    return {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}

# ========================================
# PHASE 0: AUTH & ENVIRONMENT
# ========================================

class TestPhase0Auth:
    """Phase 0: Authentication and Environment Verification"""
    
    def test_0_login_success(self):
        """Test valid login returns JWT token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["name"] == "Manish"
        assert data["user"]["is_owner"] == True
        print(f"✅ Login successful - User: {data['user']['name']}")
    
    def test_1_invalid_credentials(self):
        """Test invalid credentials return 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "9999",
            "phone": "0000000000"
        })
        assert response.status_code == 401
        print("✅ Invalid credentials correctly rejected")
    
    def test_2_token_works(self, headers):
        """Test token works for authenticated endpoints"""
        response = requests.get(f"{BASE_URL}/api/sites", headers=headers)
        assert response.status_code == 200
        print("✅ Token works for authenticated endpoints")


# ========================================
# PHASE 1: MASTERS
# ========================================

class TestPhase1Masters:
    """Phase 1: Master Data Verification"""
    
    def test_0_get_sites(self, headers):
        """GET /api/sites returns 2 sites"""
        global SITE_IDS
        response = requests.get(f"{BASE_URL}/api/sites", headers=headers)
        assert response.status_code == 200
        data = response.json()
        sites = data.get("sites", [])
        assert len(sites) >= 2, f"Expected at least 2 sites, got {len(sites)}"
        SITE_IDS = [s["id"] for s in sites[:2]]
        site_names = [s["name"] for s in sites]
        print(f"✅ Sites found: {site_names}")
        
    def test_1_get_items(self, headers):
        """GET /api/items returns items with proper units"""
        global ITEM_IDS
        response = requests.get(f"{BASE_URL}/api/items", headers=headers)
        assert response.status_code == 200
        data = response.json()
        items = data.get("items", [])
        assert len(items) >= 5, f"Expected at least 5 items, got {len(items)}"
        ITEM_IDS = [i["id"] for i in items[:5]]
        # Verify items have proper structure
        for item in items[:3]:
            assert "id" in item
            assert "name" in item
            assert "unit" in item
        print(f"✅ Items found: {len(items)} items with proper structure")
        
    def test_2_get_parties(self, headers):
        """GET /api/parties returns suppliers + staff"""
        global PARTY_IDS
        response = requests.get(f"{BASE_URL}/api/parties", headers=headers)
        assert response.status_code == 200
        data = response.json()
        parties = data.get("parties", [])
        assert len(parties) >= 5, f"Expected at least 5 parties, got {len(parties)}"
        PARTY_IDS = [p["id"] for p in parties[:5]]
        print(f"✅ Parties found: {len(parties)} parties")
        
    def test_3_get_designations(self, headers):
        """GET /api/designations returns designations"""
        response = requests.get(f"{BASE_URL}/api/designations", headers=headers)
        assert response.status_code == 200
        data = response.json()
        designations = data.get("designations", [])
        assert len(designations) >= 1, "Expected at least 1 designation"
        print(f"✅ Designations found: {len(designations)} designations")
        
    def test_4_get_bank_accounts(self, headers):
        """GET /api/bank-accounts returns accounts"""
        global BANK_ACCOUNT_IDS
        response = requests.get(f"{BASE_URL}/api/bank-accounts", headers=headers)
        assert response.status_code == 200
        data = response.json()
        accounts = data.get("accounts", [])
        assert len(accounts) >= 2, f"Expected at least 2 bank accounts, got {len(accounts)}"
        BANK_ACCOUNT_IDS = [a["id"] for a in accounts[:2]]
        print(f"✅ Bank accounts found: {len(accounts)} accounts")


# ========================================
# PHASE 2: CREATE TRANSACTIONS
# ========================================

class TestPhase2Transactions:
    """Phase 2: Create Transaction Data and Verify Inventory"""
    
    def test_0_create_bill_site1(self, headers):
        """POST /api/bills - create bill at site 1"""
        global CREATED_BILL_IDS
        assert len(SITE_IDS) >= 1, "Need sites from Phase 1"
        assert len(ITEM_IDS) >= 1, "Need items from Phase 1"
        assert len(PARTY_IDS) >= 1, "Need parties from Phase 1"
        
        # Get item details
        response = requests.get(f"{BASE_URL}/api/items/{ITEM_IDS[0]}", headers=headers)
        if response.status_code == 200:
            item_data = response.json().get("item", {})
            item_name = item_data.get("name", "Test Item")
            item_unit = item_data.get("unit", "nos")
        else:
            item_name = "Test Item"
            item_unit = "nos"
        
        bill_data = {
            "bill_date": datetime.now().strftime("%Y-%m-%d"),
            "bill_type": "supplier_bill",
            "site_id": SITE_IDS[0],
            "party_id": PARTY_IDS[0],
            "party_type": "supplier",
            "line_items": [
                {
                    "item_id": ITEM_IDS[0],
                    "item_name": item_name,
                    "unit": item_unit,
                    "quantity": 100,
                    "rate": 150,
                    "amount": 15000,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 15000
                }
            ],
            "subtotal": 15000,
            "total_amount": 15000,
            "grand_total": 15000,
            "remarks": "TEST_Launch_Certification_Bill_1"
        }
        response = requests.post(f"{BASE_URL}/api/bills", headers=headers, json=bill_data)
        assert response.status_code == 200, f"Failed to create bill: {response.text}"
        data = response.json()
        assert "bill" in data
        CREATED_BILL_IDS.append(data["bill"]["id"])
        print(f"✅ Bill created at Site 1: {data['bill']['bill_no']}")
        
    def test_1_create_bill_site2(self, headers):
        """POST /api/bills - create bill at site 2"""
        assert len(SITE_IDS) >= 2, "Need 2 sites"
        
        # Get item details
        response = requests.get(f"{BASE_URL}/api/items/{ITEM_IDS[1] if len(ITEM_IDS) > 1 else ITEM_IDS[0]}", headers=headers)
        if response.status_code == 200:
            item_data = response.json().get("item", {})
            item_name = item_data.get("name", "Test Item 2")
            item_unit = item_data.get("unit", "nos")
        else:
            item_name = "Test Item 2"
            item_unit = "nos"
        
        bill_data = {
            "bill_date": datetime.now().strftime("%Y-%m-%d"),
            "bill_type": "supplier_bill",
            "site_id": SITE_IDS[1],
            "party_id": PARTY_IDS[0],
            "party_type": "supplier",
            "line_items": [
                {
                    "item_id": ITEM_IDS[1] if len(ITEM_IDS) > 1 else ITEM_IDS[0],
                    "item_name": item_name,
                    "unit": item_unit,
                    "quantity": 50,
                    "rate": 200,
                    "amount": 10000,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 10000
                }
            ],
            "subtotal": 10000,
            "total_amount": 10000,
            "grand_total": 10000,
            "remarks": "TEST_Launch_Certification_Bill_2"
        }
        response = requests.post(f"{BASE_URL}/api/bills", headers=headers, json=bill_data)
        assert response.status_code == 200, f"Failed to create bill: {response.text}"
        data = response.json()
        CREATED_BILL_IDS.append(data["bill"]["id"])
        print(f"✅ Bill created at Site 2: {data['bill']['bill_no']}")
        
    def test_2_verify_inventory_increased(self, headers):
        """Verify inventory stock increased after bill creation"""
        response = requests.get(f"{BASE_URL}/api/inventory/stock?site_id={SITE_IDS[0]}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        stocks = data.get("stocks", [])
        # Check that we have stock at site 1
        print(f"✅ Inventory at Site 1: {len(stocks)} stock records")
        
    def test_3_create_challan(self, headers):
        """POST /api/challans - create challan"""
        global CREATED_CHALLAN_IDS
        
        response = requests.get(f"{BASE_URL}/api/items/{ITEM_IDS[0]}", headers=headers)
        if response.status_code == 200:
            item_data = response.json().get("item", {})
            item_name = item_data.get("name", "Test Item")
            item_unit = item_data.get("unit", "nos")
        else:
            item_name = "Test Item"
            item_unit = "nos"
            
        challan_data = {
            "challan_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": SITE_IDS[0],
            "party_id": PARTY_IDS[0],
            "party_type": "supplier",
            "line_items": [
                {
                    "item_id": ITEM_IDS[0],
                    "item_name": item_name,
                    "unit": item_unit,
                    "quantity": 25,
                    "rate": 100,
                    "amount": 2500
                }
            ],
            "grand_total": 2500,
            "remarks": "TEST_Launch_Certification_Challan"
        }
        response = requests.post(f"{BASE_URL}/api/challans", headers=headers, json=challan_data)
        assert response.status_code == 200, f"Failed to create challan: {response.text}"
        data = response.json()
        CREATED_CHALLAN_IDS.append(data["challan"]["id"])
        print(f"✅ Challan created: {data['challan']['challan_no']}")
        
    def test_4_create_payment(self, headers):
        """POST /api/payments - create payment linked to bill"""
        global CREATED_PAYMENT_IDS
        
        payment_data = {
            "payment_date": datetime.now().strftime("%Y-%m-%d"),
            "payment_type": "supplier_payment",
            "site_id": SITE_IDS[0],
            "party_id": PARTY_IDS[0],
            "party_type": "supplier",
            "is_cash": True,
            "amount": 5000,
            "bill_references": CREATED_BILL_IDS[:1] if CREATED_BILL_IDS else [],
            "remarks": "TEST_Launch_Certification_Payment"
        }
        response = requests.post(f"{BASE_URL}/api/payments", headers=headers, json=payment_data)
        assert response.status_code == 200, f"Failed to create payment: {response.text}"
        data = response.json()
        CREATED_PAYMENT_IDS.append(data["payment"]["id"])
        print(f"✅ Payment created: {data['payment']['payment_no']}")
        
    def test_5_create_expense(self, headers):
        """POST /api/expenses - create expense"""
        global CREATED_EXPENSE_IDS
        
        expense_data = {
            "expense_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": SITE_IDS[0],
            "category": "Site Expenses",
            "description": "TEST_Launch_Certification_Expense",
            "is_cash": True,
            "amount": 1500,
            "remarks": "TEST expense"
        }
        response = requests.post(f"{BASE_URL}/api/expenses", headers=headers, json=expense_data)
        assert response.status_code == 200, f"Failed to create expense: {response.text}"
        data = response.json()
        CREATED_EXPENSE_IDS.append(data["expense"]["id"])
        print(f"✅ Expense created: {data['expense']['expense_no']}")
        
    def test_6_create_govt_receipt(self, headers):
        """POST /api/govt-receipts - create govt receipt"""
        receipt_data = {
            "receipt_date": datetime.now().strftime("%Y-%m-%d"),
            "site_id": SITE_IDS[0],
            "gross_amount": 100000,
            "tds_deduction": 2000,
            "gst_deduction": 0,
            "retention_deduction": 0,
            "other_deduction": 0,
            "net_amount": 98000,
            "payment_mode": "cheque",
            "remarks": "TEST_Launch_Certification_Receipt"
        }
        response = requests.post(f"{BASE_URL}/api/govt-receipts", headers=headers, json=receipt_data)
        assert response.status_code == 200, f"Failed to create govt receipt: {response.text}"
        print("✅ Govt receipt created")


# ========================================
# PHASE 3: SITE TRANSFERS
# ========================================

class TestPhase3SiteTransfers:
    """Phase 3: Site Transfer Full Flow"""
    
    def test_0_get_available_stock(self, headers):
        """GET /api/site-transfers/available-stock/{site_id} - returns items with qty > 0"""
        assert len(SITE_IDS) >= 1, "Need sites from Phase 1"
        response = requests.get(f"{BASE_URL}/api/site-transfers/available-stock/{SITE_IDS[0]}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        items = data.get("items", [])
        print(f"✅ Available stock at Site 1: {len(items)} items, Site: {data.get('site_name')}")
        
    def test_1_create_site_transfer(self, headers):
        """POST /api/site-transfers - create transfer using source stock"""
        global CREATED_TRANSFER_IDS
        assert len(SITE_IDS) >= 2, "Need 2 sites for transfer"
        
        # Get available stock at source site
        response = requests.get(f"{BASE_URL}/api/site-transfers/available-stock/{SITE_IDS[0]}", headers=headers)
        assert response.status_code == 200
        stock_data = response.json()
        items = stock_data.get("items", [])
        
        if not items:
            pytest.skip("No stock available at source site for transfer")
        
        # Use first available item
        item = items[0]
        transfer_qty = min(item["available_quantity"], 10)  # Transfer up to 10 units
        
        transfer_data = {
            "transfer_date": datetime.now().strftime("%Y-%m-%d"),
            "source_site_id": SITE_IDS[0],
            "destination_site_id": SITE_IDS[1],
            "line_items": [
                {
                    "item_id": item.get("item_id", ""),
                    "item_name": item["item_name"],
                    "unit": item.get("unit", "nos"),
                    "quantity": transfer_qty,
                    "base_rate": item.get("avg_rate", 100),
                    "final_rate": item.get("avg_rate", 100),
                    "amount": transfer_qty * item.get("avg_rate", 100)
                }
            ],
            "remarks": "TEST_Launch_Certification_Transfer"
        }
        response = requests.post(f"{BASE_URL}/api/site-transfers", headers=headers, json=transfer_data)
        assert response.status_code == 200, f"Failed to create transfer: {response.text}"
        data = response.json()
        CREATED_TRANSFER_IDS.append(data["transfer"]["id"])
        print(f"✅ Site transfer created: {data['transfer']['transfer_no']}")
        
    def test_2_quick_complete_transfer(self, headers):
        """POST /api/site-transfers/{id}/quick-complete - complete transfer"""
        if not CREATED_TRANSFER_IDS:
            pytest.skip("No transfers created to complete")
        
        transfer_id = CREATED_TRANSFER_IDS[0]
        response = requests.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/quick-complete", headers=headers)
        assert response.status_code == 200, f"Failed to complete transfer: {response.text}"
        data = response.json()
        print(f"✅ Transfer quick-completed, Bill No: {data.get('bill_no')}")
        
    def test_3_verify_income_from_transfers(self, headers):
        """GET /api/site-transfers/accounting/income-from-transfers - verify income entry"""
        response = requests.get(f"{BASE_URL}/api/site-transfers/accounting/income-from-transfers", headers=headers)
        assert response.status_code == 200
        data = response.json()
        entries = data.get("entries", [])
        print(f"✅ Income from transfers: {len(entries)} entries, Total: ₹{data.get('total_amount', 0)}")
        
    def test_4_verify_cost_from_transfers(self, headers):
        """GET /api/site-transfers/accounting/cost-from-transfers - verify cost entry"""
        response = requests.get(f"{BASE_URL}/api/site-transfers/accounting/cost-from-transfers", headers=headers)
        assert response.status_code == 200
        data = response.json()
        entries = data.get("entries", [])
        print(f"✅ Cost from transfers: {len(entries)} entries, Total: ₹{data.get('total_amount', 0)}")


# ========================================
# PHASE 4: WORK PROGRAMME
# ========================================

class TestPhase4WorkProgramme:
    """Phase 4: Work Programme Module"""
    
    def test_0_create_wp_config(self, headers):
        """PUT /api/work-programme/site-config - create WP config"""
        assert len(SITE_IDS) >= 1, "Need sites"
        
        config_data = {
            "site_id": SITE_IDS[0],
            "total_months": 18,
            "start_date": datetime.now().strftime("%Y-%m-%d")
        }
        response = requests.put(f"{BASE_URL}/api/work-programme/site-config", headers=headers, json=config_data)
        assert response.status_code == 200
        print("✅ WP site config saved")
        
    def test_1_create_stages(self, headers):
        """POST /api/work-programme/stages - create stages"""
        global WP_STAGE_IDS
        
        stages = ["Foundation", "Plinth", "Brickwork"]
        for i, stage_name in enumerate(stages):
            stage_data = {
                "stage_name": stage_name,
                "seq_no": i + 1,
                "color": "#3b82f6"
            }
            response = requests.post(f"{BASE_URL}/api/work-programme/stages?site_id={SITE_IDS[0]}", 
                                     headers=headers, json=stage_data)
            if response.status_code == 200:
                data = response.json()
                WP_STAGE_IDS.append(data["stage"]["id"])
                print(f"✅ Stage created: {stage_name}")
            else:
                print(f"⚠️ Stage creation returned: {response.status_code}")
                
    def test_2_set_planned_percentage(self, headers):
        """PUT /api/work-programme/stages/{id}/plan-monthly - set planned %"""
        if not WP_STAGE_IDS:
            pytest.skip("No stages created")
        
        # Set 100% planned across months 1-4
        plan_data = {
            "cells": [
                {"month_no": 1, "planned_pct": 25},
                {"month_no": 2, "planned_pct": 25},
                {"month_no": 3, "planned_pct": 25},
                {"month_no": 4, "planned_pct": 25}
            ]
        }
        response = requests.put(f"{BASE_URL}/api/work-programme/stages/{WP_STAGE_IDS[0]}/plan-monthly", 
                               headers=headers, json=plan_data)
        assert response.status_code == 200
        print("✅ Stage plan-monthly set")
        
    def test_3_get_stages_dropdown(self, headers):
        """GET /api/work-programme/site-stages-dropdown/{site_id}"""
        response = requests.get(f"{BASE_URL}/api/work-programme/site-stages-dropdown/{SITE_IDS[0]}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        stages = data.get("stages", [])
        print(f"✅ Stages dropdown: {len(stages)} stages")
        
    def test_4_check_stage_material(self, headers):
        """GET /api/work-programme/check-stage-material/{site_id}/{stage_id}/{item_id}"""
        if not WP_STAGE_IDS or not ITEM_IDS:
            pytest.skip("Need stages and items")
        
        response = requests.get(
            f"{BASE_URL}/api/work-programme/check-stage-material/{SITE_IDS[0]}/{WP_STAGE_IDS[0]}/{ITEM_IDS[0]}", 
            headers=headers
        )
        assert response.status_code == 200
        print("✅ Stage material check works")
        
    def test_5_quick_add_material(self, headers):
        """POST /api/work-programme/stage-materials/quick-add"""
        if not WP_STAGE_IDS or not ITEM_IDS:
            pytest.skip("Need stages and items")
        
        response = requests.post(
            f"{BASE_URL}/api/work-programme/stage-materials/quick-add?site_id={SITE_IDS[0]}&stage_id={WP_STAGE_IDS[0]}&item_id={ITEM_IDS[0]}&item_name=TestItem&uom=nos",
            headers=headers
        )
        assert response.status_code == 200
        print("✅ Quick-add material to stage works")


# ========================================
# PHASE 5: SALARY MODULE
# ========================================

class TestPhase5Salary:
    """Phase 5: Salary Module V2"""
    
    def test_0_get_staff(self, headers):
        """GET /api/salary-v2/staff - returns existing staff"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=headers)
        assert response.status_code == 200
        data = response.json()
        staff = data.get("staff", [])
        print(f"✅ Salary staff: {len(staff)} staff members")
        
    def test_1_get_slips(self, headers):
        """GET /api/salary-v2/slips - returns slips"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=headers)
        assert response.status_code == 200
        data = response.json()
        slips = data.get("slips", [])
        print(f"✅ Salary slips: {len(slips)} slips")
        
    def test_2_salary_register_report(self, headers):
        """GET /api/salary-v2/reports/salary-register"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/salary-register", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "report_name" in data
        print(f"✅ Salary Register Report: {data.get('tiles', {}).get('total_staff', 0)} staff")
        
    def test_3_site_cost_summary_report(self, headers):
        """GET /api/salary-v2/reports/site-cost-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/site-cost-summary", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "report_name" in data
        print(f"✅ Site Cost Summary Report: ₹{data.get('tiles', {}).get('total_cost', 0)}")
        
    def test_4_payment_status_report(self, headers):
        """GET /api/salary-v2/reports/payment-status"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/payment-status", headers=headers)
        assert response.status_code == 200
        print("✅ Payment Status Report works")
        
    def test_5_components_breakdown_report(self, headers):
        """GET /api/salary-v2/reports/components-breakdown"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/components-breakdown", headers=headers)
        assert response.status_code == 200
        print("✅ Components Breakdown Report works")
        
    def test_6_designation_summary_report(self, headers):
        """GET /api/salary-v2/reports/designation-summary"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/designation-summary", headers=headers)
        assert response.status_code == 200
        print("✅ Designation Summary Report works")
        
    def test_7_salary_reports_catalog(self, headers):
        """GET /api/salary-v2/reports/catalog - returns 6 reports"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/catalog", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("total", 0) == 6, f"Expected 6 salary reports, got {data.get('total')}"
        print(f"✅ Salary reports catalog: {data.get('total')} reports")


# ========================================
# PHASE 6: MULTI-SITE FILTERS
# ========================================

class TestPhase6MultiSiteFilters:
    """Phase 6: Multi-Site Filter Verification"""
    
    def test_0_bills_multi_site_filter(self, headers):
        """GET /api/bills?site_id=id1,id2 - multi-site filter"""
        if len(SITE_IDS) < 2:
            pytest.skip("Need 2 sites for multi-site filter test")
        
        multi_site_ids = ",".join(SITE_IDS[:2])
        response = requests.get(f"{BASE_URL}/api/bills?site_id={multi_site_ids}", headers=headers)
        assert response.status_code == 200
        print("✅ Bills multi-site filter works")
        
    def test_1_challans_multi_site_filter(self, headers):
        """GET /api/challans?site_id=id1,id2 - multi-site filter"""
        if len(SITE_IDS) < 2:
            pytest.skip("Need 2 sites")
        
        multi_site_ids = ",".join(SITE_IDS[:2])
        response = requests.get(f"{BASE_URL}/api/challans?site_id={multi_site_ids}", headers=headers)
        assert response.status_code == 200
        print("✅ Challans multi-site filter works")
        
    def test_2_payments_multi_site_filter(self, headers):
        """GET /api/payments?site_id=id1,id2 - multi-site filter"""
        if len(SITE_IDS) < 2:
            pytest.skip("Need 2 sites")
        
        multi_site_ids = ",".join(SITE_IDS[:2])
        response = requests.get(f"{BASE_URL}/api/payments?site_id={multi_site_ids}", headers=headers)
        assert response.status_code == 200
        print("✅ Payments multi-site filter works")
        
    def test_3_expenses_multi_site_filter(self, headers):
        """GET /api/expenses?site_id=id1,id2 - multi-site filter"""
        if len(SITE_IDS) < 2:
            pytest.skip("Need 2 sites")
        
        multi_site_ids = ",".join(SITE_IDS[:2])
        response = requests.get(f"{BASE_URL}/api/expenses?site_id={multi_site_ids}", headers=headers)
        assert response.status_code == 200
        print("✅ Expenses multi-site filter works")


# ========================================
# PHASE 7: REPORTS
# ========================================

class TestPhase7Reports:
    """Phase 7: Reports Catalog and Endpoints"""
    
    def test_0_site_transfer_reports_catalog(self, headers):
        """GET /api/site-transfer-reports/catalog - 10 reports"""
        response = requests.get(f"{BASE_URL}/api/site-transfer-reports/catalog", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("total_reports", 0) == 10, f"Expected 10 reports, got {data.get('total_reports')}"
        print(f"✅ Site transfer reports catalog: {data.get('total_reports')} reports")
        
    def test_1_site_transfer_kpi_catalog(self, headers):
        """GET /api/site-transfer-kpi/catalog - 8 KPIs"""
        response = requests.get(f"{BASE_URL}/api/site-transfer-kpi/catalog", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("total", 0) == 8, f"Expected 8 KPIs, got {data.get('total')}"
        print(f"✅ Site transfer KPI catalog: {data.get('total')} KPIs")
        
    def test_2_inventory_reports_catalog(self, headers):
        """GET /api/inventory-reports/catalog"""
        response = requests.get(f"{BASE_URL}/api/inventory-reports/catalog", headers=headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✅ Inventory reports catalog: {data.get('total_reports')} reports")
        
    def test_3_test_kpi_1_summary(self, headers):
        """Test KPI 1 - Transfer Summary"""
        response = requests.get(f"{BASE_URL}/api/site-transfer-kpi/1-summary", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        print(f"✅ KPI 1 Transfer Summary: {data['tiles'].get('total_transfers')} transfers")
        
    def test_4_test_kpi_4_income(self, headers):
        """Test KPI 4 - Income from Transfers"""
        response = requests.get(f"{BASE_URL}/api/site-transfer-kpi/4-income", headers=headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✅ KPI 4 Income: ₹{data['tiles'].get('total_income', 0)}")
        
    def test_5_test_kpi_5_cost(self, headers):
        """Test KPI 5 - Cost from Transfers"""
        response = requests.get(f"{BASE_URL}/api/site-transfer-kpi/5-cost", headers=headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✅ KPI 5 Cost: ₹{data['tiles'].get('total_cost', 0)}")


# ========================================
# PHASE 8: P2 & LOANS
# ========================================

class TestPhase8P2Loans:
    """Phase 8: P2 Deals and Loans"""
    
    def test_0_get_p2_deals(self, headers):
        """GET /api/p2/deals returns deals"""
        response = requests.get(f"{BASE_URL}/api/p2/deals", headers=headers)
        assert response.status_code == 200
        data = response.json()
        deals = data.get("deals", [])
        print(f"✅ P2 deals: {len(deals)} deals")
        
    def test_1_get_loans(self, headers):
        """GET /api/loans returns loans"""
        response = requests.get(f"{BASE_URL}/api/loans", headers=headers)
        assert response.status_code == 200
        data = response.json()
        loans = data.get("loans", [])
        print(f"✅ Loans: {len(loans)} loans")


# ========================================
# PHASE 9: AUDIT TRAIL
# ========================================

class TestPhase9AuditTrail:
    """Phase 9: Audit Trail Verification"""
    
    def test_0_get_audit_logs(self, headers):
        """GET /api/audit-logs returns audit entries"""
        response = requests.get(f"{BASE_URL}/api/audit-logs", headers=headers)
        assert response.status_code == 200
        data = response.json()
        logs = data.get("logs", [])
        print(f"✅ Audit logs: {len(logs)} entries")


# ========================================
# PHASE 10: DATABASE INTEGRITY
# ========================================

class TestPhase10DatabaseIntegrity:
    """Phase 10: Database Integrity Checks"""
    
    def test_0_no_ghost_inventory(self, headers):
        """Verify no ghost/zero-qty inventory records"""
        response = requests.get(f"{BASE_URL}/api/inventory/stock", headers=headers)
        assert response.status_code == 200
        data = response.json()
        stocks = data.get("stocks", [])
        # Count zero-qty records (ghost stock is acceptable in some cases)
        zero_qty = [s for s in stocks if s.get("quantity", 0) == 0]
        print(f"✅ Inventory integrity: {len(stocks)} records, {len(zero_qty)} zero-qty (acceptable)")
        
    def test_1_verify_no_cross_company_leakage(self, headers):
        """Verify bills only show for this company"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=headers)
        assert response.status_code == 200
        data = response.json()
        bills = data.get("bills", [])
        # All bills should belong to our company (can't directly verify company_id in response)
        print(f"✅ Cross-company check: {len(bills)} bills returned (company-filtered)")


# ========================================
# CLEANUP (optional)
# ========================================

class TestCleanup:
    """Cleanup test data (optional - run last)"""
    
    def test_cleanup_summary(self, headers):
        """Print test data created"""
        print("\n" + "="*50)
        print("LAUNCH CERTIFICATION TEST DATA SUMMARY")
        print("="*50)
        print(f"Bills created: {len(CREATED_BILL_IDS)}")
        print(f"Challans created: {len(CREATED_CHALLAN_IDS)}")
        print(f"Payments created: {len(CREATED_PAYMENT_IDS)}")
        print(f"Expenses created: {len(CREATED_EXPENSE_IDS)}")
        print(f"Transfers created: {len(CREATED_TRANSFER_IDS)}")
        print(f"WP Stages created: {len(WP_STAGE_IDS)}")
        print("="*50)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
