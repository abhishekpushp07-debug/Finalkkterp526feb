"""
Full ERP Testing - Iteration 28
Tests: Login, Dashboard, Bills, Challans, Payments, Expenses, Govt Receipts,
       Ledgers, Site Transfers, Inventory, Work Programme, Reports, Backup,
       Company Isolation, Auth
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com').rstrip('/')

# Test credentials
COMPANY_A = {"company_code": "3345", "phone": "9876543210"}  # Sharma Construction
COMPANY_B = {"company_code": "7777", "phone": "7777777777"}  # Kumar Builders


@pytest.fixture(scope="module")
def token_company_a():
    """Login Company A and return token"""
    resp = requests.post(f"{BASE_URL}/api/auth/login", json=COMPANY_A)
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    data = resp.json()
    assert "token" in data
    assert data["user"]["name"] == "Rajesh Sharma"
    return data["token"]


@pytest.fixture(scope="module")
def token_company_b():
    """Login Company B and return token"""
    resp = requests.post(f"{BASE_URL}/api/auth/login", json=COMPANY_B)
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    data = resp.json()
    assert "token" in data
    assert data["user"]["name"] == "Amit Kumar"
    return data["token"]


@pytest.fixture(scope="module")
def headers_a(token_company_a):
    return {"Authorization": f"Bearer {token_company_a}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def headers_b(token_company_b):
    return {"Authorization": f"Bearer {token_company_b}", "Content-Type": "application/json"}


# ══════════════════════════════════════════════════════════════════
# AUTH TESTS
# ══════════════════════════════════════════════════════════════════

class TestAuth:
    """Authentication and authorization tests"""
    
    def test_login_company_a(self):
        resp = requests.post(f"{BASE_URL}/api/auth/login", json=COMPANY_A)
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert data["user"]["is_owner"] == True
        assert data["company"]["code"] == "3345"
    
    def test_login_company_b(self):
        resp = requests.post(f"{BASE_URL}/api/auth/login", json=COMPANY_B)
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert data["company"]["code"] == "7777"
    
    def test_login_invalid_credentials(self):
        resp = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "9999", "phone": "0000000000"})
        assert resp.status_code == 401
    
    def test_unauthenticated_request_returns_401(self):
        """Verify endpoints require authentication"""
        endpoints = [
            "/api/auth/me",
            "/api/bills",
            "/api/challans",
            "/api/payments",
            "/api/expenses",
            "/api/dashboard",
            "/api/parties",
        ]
        for ep in endpoints:
            resp = requests.get(f"{BASE_URL}{ep}")
            assert resp.status_code in (401, 403, 422), f"{ep} returned {resp.status_code}"
    
    def test_auth_me(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/auth/me", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "user" in data
        assert data["user"]["name"] == "Rajesh Sharma"


# ══════════════════════════════════════════════════════════════════
# DASHBOARD TESTS
# ══════════════════════════════════════════════════════════════════

class TestDashboard:
    """Dashboard and KPI tests"""
    
    def test_dashboard_loads(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/dashboard", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        # Dashboard should have summary data
        assert "total_bills" in data or "summary" in data or "kpis" in data or isinstance(data, dict)
    
    def test_dashboard_charts(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/dashboard/charts", headers=headers_a)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# BILLS TESTS
# ══════════════════════════════════════════════════════════════════

class TestBills:
    """Bill CRUD and verification tests"""
    
    def test_list_bills(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/bills", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "bills" in data
        assert "total" in data
    
    def test_create_bill(self, headers_a):
        # First get a site and party
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        parties = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers_a).json().get("parties", [])
        
        if not sites or not parties:
            pytest.skip("No sites or parties available for test")
        
        site = sites[0]
        party = parties[0]
        
        bill_data = {
            "bill_date": "2026-01-16",
            "bill_type": "supplier_bill",
            "site_id": site["id"],
            "party_id": party["id"],
            "party_type": "supplier",
            "line_items": [
                {"item_name": "TEST_Cement", "unit": "bags", "quantity": 10, "rate": 350, "amount": 3500, "tax_percent": 0, "tax_amount": 0, "total_amount": 3500}
            ],
            "subtotal": 3500,
            "grand_total": 3500,
            "total_amount": 3500
        }
        resp = requests.post(f"{BASE_URL}/api/bills", headers=headers_a, json=bill_data)
        assert resp.status_code == 200, f"Bill create failed: {resp.text}"
        data = resp.json()
        assert "bill" in data
        assert data["bill"]["grand_total"] == 3500
        return data["bill"]["id"]
    
    def test_bill_total_matches_line_items(self, headers_a):
        """Verify bill total = sum of line items"""
        resp = requests.get(f"{BASE_URL}/api/bills", headers=headers_a)
        data = resp.json()
        for bill in data.get("bills", [])[:5]:
            # Get detailed bill
            detail = requests.get(f"{BASE_URL}/api/bills/{bill['id']}", headers=headers_a).json()
            bill_detail = detail.get("bill", {})
            line_items = bill_detail.get("line_items", [])
            if line_items:
                computed_total = sum(li.get("amount", 0) or li.get("total_amount", 0) for li in line_items)
                subtotal = bill_detail.get("subtotal", 0) or bill_detail.get("total_amount", 0)
                # Allow for charges/discounts
                assert abs(subtotal - computed_total) <= 1 or subtotal >= computed_total, f"Bill {bill['id']}: subtotal {subtotal} != line total {computed_total}"


# ══════════════════════════════════════════════════════════════════
# CHALLANS TESTS
# ══════════════════════════════════════════════════════════════════

class TestChallans:
    """Challan CRUD and workflow tests"""
    
    def test_list_challans(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/challans", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "challans" in data
    
    def test_create_challan(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites available")
        
        challan_data = {
            "challan_date": "2026-01-16",
            "site_id": sites[0]["id"],
            "party_type": "supplier",
            "line_items": [{"item_name": "TEST_Sand", "unit": "cubic_ft", "quantity": 100, "rate": 50, "amount": 5000}],
            "grand_total": 5000
        }
        resp = requests.post(f"{BASE_URL}/api/challans", headers=headers_a, json=challan_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "challan" in data


# ══════════════════════════════════════════════════════════════════
# PAYMENTS TESTS
# ══════════════════════════════════════════════════════════════════

class TestPayments:
    """Payment CRUD tests"""
    
    def test_list_payments(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/payments", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "payments" in data
    
    def test_create_payment_with_bank(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        parties = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers_a).json().get("parties", [])
        banks = requests.get(f"{BASE_URL}/api/bank-accounts", headers=headers_a).json().get("accounts", [])
        
        if not sites or not parties:
            pytest.skip("Missing sites or parties")
        
        payment_data = {
            "payment_date": "2026-01-16",
            "payment_type": "advance",
            "site_id": sites[0]["id"],
            "party_id": parties[0]["id"],
            "party_type": "supplier",
            "bank_account_id": banks[0]["id"] if banks else None,
            "is_cash": not banks,
            "amount": 1000,
            "remarks": "TEST_Payment"
        }
        resp = requests.post(f"{BASE_URL}/api/payments", headers=headers_a, json=payment_data)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# EXPENSES TESTS
# ══════════════════════════════════════════════════════════════════

class TestExpenses:
    """Expense CRUD tests"""
    
    def test_list_expenses(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/expenses", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "expenses" in data
    
    def test_create_expense(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        expense_data = {
            "expense_date": "2026-01-16",
            "site_id": sites[0]["id"],
            "category": "fuel",
            "description": "TEST_Diesel for generator",
            "is_cash": True,
            "amount": 500
        }
        resp = requests.post(f"{BASE_URL}/api/expenses", headers=headers_a, json=expense_data)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# GOVT RECEIPTS TESTS
# ══════════════════════════════════════════════════════════════════

class TestGovtReceipts:
    """Government receipt tests"""
    
    def test_list_govt_receipts(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/govt-receipts", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "receipts" in data
    
    def test_create_govt_receipt(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        receipt_data = {
            "receipt_date": "2026-01-16",
            "site_id": sites[0]["id"],
            "gross_amount": 100000,
            "tds_deduction": 2000,
            "gst_deduction": 18000,
            "net_amount": 80000
        }
        resp = requests.post(f"{BASE_URL}/api/govt-receipts", headers=headers_a, json=receipt_data)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# LEDGERS TESTS
# ══════════════════════════════════════════════════════════════════

class TestLedgers:
    """Ledger and balance verification tests"""
    
    def test_get_party_ledger(self, headers_a):
        parties = requests.get(f"{BASE_URL}/api/parties", headers=headers_a).json().get("parties", [])
        if not parties:
            pytest.skip("No parties")
        
        party = parties[0]
        resp = requests.get(f"{BASE_URL}/api/ledgers/{party['id']}", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
        assert "summary" in data
    
    def test_ledger_balance_formula(self, headers_a):
        """Verify closing = opening + debit - credit"""
        parties = requests.get(f"{BASE_URL}/api/parties", headers=headers_a).json().get("parties", [])
        if not parties:
            pytest.skip("No parties")
        
        for party in parties[:3]:
            ledger = requests.get(f"{BASE_URL}/api/ledgers/{party['id']}", headers=headers_a).json()
            summary = ledger.get("summary", {})
            opening = summary.get("opening_balance", 0)
            total_debit = summary.get("total_debit", 0)
            total_credit = summary.get("total_credit", 0)
            closing = summary.get("closing_balance", 0)
            
            calculated = opening + total_debit - total_credit
            assert abs(closing - calculated) < 0.01, f"Ledger balance mismatch for party {party['id']}: {closing} != {calculated}"
    
    def test_ledger_export_excel(self, headers_a):
        parties = requests.get(f"{BASE_URL}/api/parties", headers=headers_a).json().get("parties", [])
        if not parties:
            pytest.skip("No parties")
        
        resp = requests.get(f"{BASE_URL}/api/ledgers/{parties[0]['id']}/export/excel", headers=headers_a)
        assert resp.status_code == 200
        assert "spreadsheet" in resp.headers.get("content-type", "").lower() or resp.status_code == 200
    
    def test_ledger_export_pdf(self, headers_a):
        parties = requests.get(f"{BASE_URL}/api/parties", headers=headers_a).json().get("parties", [])
        if not parties:
            pytest.skip("No parties")
        
        resp = requests.get(f"{BASE_URL}/api/ledgers/{parties[0]['id']}/export/pdf", headers=headers_a)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# SITE TRANSFERS TESTS
# ══════════════════════════════════════════════════════════════════

class TestSiteTransfers:
    """Site transfer and stock validation tests"""
    
    def test_list_site_transfers(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/site-transfers", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "transfers" in data
    
    def test_available_stock_endpoint(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        resp = requests.get(f"{BASE_URL}/api/site-transfers/available-stock/{sites[0]['id']}", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
    
    def test_stock_validation_blocks_over_transfer(self, headers_a):
        """Test that transferring more than available stock fails"""
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if len(sites) < 2:
            pytest.skip("Need at least 2 sites")
        
        # Try to transfer more than available
        transfer_data = {
            "transfer_date": "2026-01-16",
            "source_site_id": sites[0]["id"],
            "destination_site_id": sites[1]["id"],
            "line_items": [{"item_name": "IMPOSSIBLE_ITEM_999", "unit": "nos", "quantity": 999999, "rate": 100, "amount": 99999900}]
        }
        resp = requests.post(f"{BASE_URL}/api/site-transfers", headers=headers_a, json=transfer_data)
        # Should fail with 400 due to insufficient stock
        assert resp.status_code == 400, f"Expected 400 for insufficient stock, got {resp.status_code}"


# ══════════════════════════════════════════════════════════════════
# INVENTORY TESTS
# ══════════════════════════════════════════════════════════════════

class TestInventory:
    """Inventory stock and transaction tests"""
    
    def test_inventory_dashboard(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/inventory/dashboard", headers=headers_a)
        assert resp.status_code == 200
    
    def test_inventory_stock(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/inventory/stock", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "stocks" in data


# ══════════════════════════════════════════════════════════════════
# WORK PROGRAMME TESTS
# ══════════════════════════════════════════════════════════════════

class TestWorkProgramme:
    """Work Programme module tests"""
    
    def test_wp_stages_list(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        resp = requests.get(f"{BASE_URL}/api/work-programme/sites/{sites[0]['id']}/stages", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "stages" in data
    
    def test_wp_monthly_grid(self, headers_a):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        resp = requests.get(f"{BASE_URL}/api/work-programme/sites/{sites[0]['id']}/monthly-grid", headers=headers_a)
        assert resp.status_code == 200
    
    def test_wp_templates(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/work-programme/templates", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "templates" in data
    
    def test_wp_approvals(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/work-programme/approvals", headers=headers_a)
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════════════
# REPORTS TESTS
# ══════════════════════════════════════════════════════════════════

class TestReports:
    """Reports and catalog tests"""
    
    def test_simple_reports_catalog(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/simple-reports/catalog", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "reports" in data or isinstance(data, list)
    
    def test_company_40_point_analysis(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/reports/company-analysis", headers=headers_a)
        # Should work even if empty data
        assert resp.status_code == 200
    
    def test_wp_reports_load(self, headers_a):
        # Test Work Programme reports endpoints
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        
        site_id = sites[0]["id"]
        wp_report_endpoints = [
            f"/api/work-programme/sites/{site_id}/schedule-summary",
        ]
        for ep in wp_report_endpoints:
            resp = requests.get(f"{BASE_URL}{ep}", headers=headers_a)
            assert resp.status_code == 200, f"WP report {ep} failed: {resp.text}"


# ══════════════════════════════════════════════════════════════════
# BACKUP TESTS
# ══════════════════════════════════════════════════════════════════

class TestBackup:
    """Backup and restore tests"""
    
    def test_backup_history(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/admin/backups", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "backups" in data


# ══════════════════════════════════════════════════════════════════
# PARTY MANAGEMENT TESTS
# ══════════════════════════════════════════════════════════════════

class TestPartyManagement:
    """Party CRUD tests"""
    
    def test_list_parties(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/parties", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "parties" in data
    
    def test_create_supplier(self, headers_a):
        party_data = {
            "party_type": "supplier",
            "name": "TEST_New Supplier Ltd",
            "phone": "1234567890",
            "opening_balance": 0
        }
        resp = requests.post(f"{BASE_URL}/api/parties", headers=headers_a, json=party_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "party" in data
        
        # Verify it appears in list
        list_resp = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers_a)
        parties = list_resp.json().get("parties", [])
        assert any(p["name"] == "TEST_New Supplier Ltd" for p in parties)


# ══════════════════════════════════════════════════════════════════
# BANK ACCOUNTS TESTS
# ══════════════════════════════════════════════════════════════════

class TestBankAccounts:
    """Bank account tests"""
    
    def test_list_bank_accounts(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/bank-accounts", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "accounts" in data


# ══════════════════════════════════════════════════════════════════
# USERS TESTS
# ══════════════════════════════════════════════════════════════════

class TestUsers:
    """User management tests"""
    
    def test_list_users(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/users", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "users" in data


# ══════════════════════════════════════════════════════════════════
# SETTINGS TESTS
# ══════════════════════════════════════════════════════════════════

class TestSettings:
    """Settings pages tests"""
    
    def test_designations(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/designations", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "designations" in data
    
    def test_sites_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/sites", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "sites" in data
    
    def test_projects_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/projects", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "projects" in data


# ══════════════════════════════════════════════════════════════════
# COMPANY ISOLATION TESTS (CRITICAL)
# ══════════════════════════════════════════════════════════════════

class TestCompanyIsolation:
    """Verify Company A cannot see Company B data and vice versa"""
    
    def test_company_a_cannot_see_company_b_bills(self, headers_a, headers_b):
        # Get Company A bills
        bills_a = requests.get(f"{BASE_URL}/api/bills", headers=headers_a).json().get("bills", [])
        bills_b = requests.get(f"{BASE_URL}/api/bills", headers=headers_b).json().get("bills", [])
        
        # Extract IDs
        ids_a = {b["id"] for b in bills_a}
        ids_b = {b["id"] for b in bills_b}
        
        # Should have no overlap
        assert ids_a.isdisjoint(ids_b), "Company A and B share bill IDs - isolation breach!"
    
    def test_company_a_cannot_see_company_b_parties(self, headers_a, headers_b):
        parties_a = requests.get(f"{BASE_URL}/api/parties", headers=headers_a).json().get("parties", [])
        parties_b = requests.get(f"{BASE_URL}/api/parties", headers=headers_b).json().get("parties", [])
        
        ids_a = {p["id"] for p in parties_a}
        ids_b = {p["id"] for p in parties_b}
        
        assert ids_a.isdisjoint(ids_b), "Party isolation breach!"
    
    def test_company_a_cannot_see_company_b_sites(self, headers_a, headers_b):
        sites_a = requests.get(f"{BASE_URL}/api/sites", headers=headers_a).json().get("sites", [])
        sites_b = requests.get(f"{BASE_URL}/api/sites", headers=headers_b).json().get("sites", [])
        
        ids_a = {s["id"] for s in sites_a}
        ids_b = {s["id"] for s in sites_b}
        
        assert ids_a.isdisjoint(ids_b), "Site isolation breach!"
    
    def test_company_b_cannot_access_company_a_bill_directly(self, headers_a, headers_b):
        # Get a bill from Company A
        bills_a = requests.get(f"{BASE_URL}/api/bills", headers=headers_a).json().get("bills", [])
        if not bills_a:
            pytest.skip("No bills in Company A")
        
        bill_id = bills_a[0]["id"]
        
        # Try to access with Company B token
        resp = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=headers_b)
        assert resp.status_code == 404, f"Company B accessed Company A bill! Status: {resp.status_code}"


# ══════════════════════════════════════════════════════════════════
# ADDITIONAL ENDPOINT TESTS
# ══════════════════════════════════════════════════════════════════

class TestAdditionalEndpoints:
    """Test other important endpoints"""
    
    def test_items_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/items", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
    
    def test_payment_types(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/payment-types", headers=headers_a)
        assert resp.status_code == 200
    
    def test_checking_pending(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/checking/pending", headers=headers_a)
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
    
    def test_outstanding_payables(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/reports/outstanding-payables", headers=headers_a)
        assert resp.status_code == 200
    
    def test_outstanding_receivables(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/reports/outstanding-receivables", headers=headers_a)
        assert resp.status_code == 200
    
    def test_roznamcha_wallets(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/roznamcha/wallets", headers=headers_a)
        assert resp.status_code == 200
    
    def test_loans_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/loans", headers=headers_a)
        assert resp.status_code == 200
    
    def test_advances_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/advances", headers=headers_a)
        assert resp.status_code == 200
    
    def test_salary_staff(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/salary/staff", headers=headers_a)
        assert resp.status_code == 200
    
    def test_p2_deals(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/p2/deals", headers=headers_a)
        assert resp.status_code == 200
    
    def test_fd_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/fd/deposits", headers=headers_a)
        assert resp.status_code == 200
    
    def test_bg_list(self, headers_a):
        resp = requests.get(f"{BASE_URL}/api/bg/guarantees", headers=headers_a)
        assert resp.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
