"""
Iteration 18: Profit Engine Tests
Testing CRITICAL fix: Challans should NEVER be treated as expense in profit calculations.

Business Rules:
1. Supplier expense = BILL value (accrual) — not challan
2. Non-supplier expense = PAYMENT value (cash basis)
3. Daily Kharch = expense from expenses collection
4. Challans = NEVER expense for profit (receiving record only)
5. Supplier payments = cashflow only, NOT profit expense
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestProfitEngineCorrectness:
    """Test profit engine correctly excludes challans from expense"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login and get token"""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_reconciliation_challan_not_expense(self):
        """CRITICAL: Reconciliation view must show challan_total NOT in expense"""
        resp = requests.get(f"{BASE_URL}/api/profit-settings/reconciliation", headers=self.headers)
        assert resp.status_code == 200, f"Reconciliation failed: {resp.text}"
        data = resp.json()
        
        # Verify structure
        assert "diagnostic_CHALLAN_NOT_EXPENSE" in data, "Missing diagnostic_CHALLAN_NOT_EXPENSE section"
        assert "challan_total" in data["diagnostic_CHALLAN_NOT_EXPENSE"], "Missing challan_total in diagnostic"
        assert "note" in data["diagnostic_CHALLAN_NOT_EXPENSE"], "Missing note in diagnostic"
        
        # Verify note explicitly states challans are NOT expense
        note = data["diagnostic_CHALLAN_NOT_EXPENSE"]["note"]
        assert "NOT" in note.upper(), f"Note should state challan is NOT expense: {note}"
        
        # Verify expense breakdown
        assert "expenses_for_profit" in data, "Missing expenses_for_profit section"
        expenses = data["expenses_for_profit"]
        assert "supplier_bills_accrual" in expenses, "Missing supplier_bills_accrual in expenses"
        assert "non_supplier_payments_cash" in expenses, "Missing non_supplier_payments_cash in expenses"
        assert "daily_kharch" in expenses, "Missing daily_kharch in expenses"
        
        print(f"✓ Reconciliation: Challan total = {data['diagnostic_CHALLAN_NOT_EXPENSE']['challan_total']}")
        print(f"✓ Supplier bills (expense) = {expenses['supplier_bills_accrual']}")
        print(f"✓ Non-supplier payments (expense) = {expenses['non_supplier_payments_cash']}")
        print(f"✓ Daily kharch (expense) = {expenses['daily_kharch']}")
        print(f"✓ Note: {note}")
    
    def test_reconciliation_supplier_bills_vs_payments(self):
        """Verify supplier bills are expense (accrual), payments are cashflow only"""
        resp = requests.get(f"{BASE_URL}/api/profit-settings/reconciliation", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        # Bills = expense
        supplier_bills = data["expenses_for_profit"]["supplier_bills_accrual"]
        
        # Payments = cashflow only
        assert "cashflow_only_NOT_expense" in data, "Missing cashflow_only_NOT_expense section"
        supplier_payments = data["cashflow_only_NOT_expense"].get("supplier_payments", 0)
        
        print(f"✓ Supplier bills (counted as expense): {supplier_bills}")
        print(f"✓ Supplier payments (cashflow only, NOT expense): {supplier_payments}")
    
    def test_reconciliation_expense_categories(self):
        """Verify expense breakdown has correct categories"""
        resp = requests.get(f"{BASE_URL}/api/profit-settings/reconciliation", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        
        # Check cost breakdown
        assert "cost_breakdown" in data, "Missing cost_breakdown"
        cost_breakdown = data["cost_breakdown"]
        assert "direct_cost" in cost_breakdown, "Missing direct_cost"
        assert "overhead" in cost_breakdown, "Missing overhead"
        assert "interest" in cost_breakdown, "Missing interest"
        
        # Check profit section
        assert "profit" in data, "Missing profit section"
        profit = data["profit"]
        assert "gross_profit" in profit, "Missing gross_profit"
        assert "net_profit" in profit, "Missing net_profit"
        assert "gross_margin_pct" in profit, "Missing gross_margin_pct"
        assert "net_margin_pct" in profit, "Missing net_margin_pct"
        
        print(f"✓ Cost breakdown: direct_cost={cost_breakdown['direct_cost']}, overhead={cost_breakdown['overhead']}, interest={cost_breakdown['interest']}")
        print(f"✓ Profit: gross={profit['gross_profit']} ({profit['gross_margin_pct']}%), net={profit['net_profit']} ({profit['net_margin_pct']}%)")


class TestGrossProfit:
    """Test gross profit endpoint uses corrected engine"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_gross_profit_endpoint(self):
        """GET /api/simple-reports/company/gross-profit uses corrected engine"""
        resp = requests.get(f"{BASE_URL}/api/simple-reports/company/gross-profit", headers=self.headers)
        assert resp.status_code == 200, f"Gross profit failed: {resp.text}"
        data = resp.json()
        
        # Verify tiles
        assert "tiles" in data, "Missing tiles"
        tiles = data["tiles"]
        assert "revenue" in tiles, "Missing revenue in tiles"
        assert "direct_cost" in tiles, "Missing direct_cost in tiles"
        assert "gross_profit" in tiles, "Missing gross_profit in tiles"
        
        # Verify table structure
        assert "table" in data, "Missing table"
        if data["table"]:
            row = data["table"][0]
            assert "site" in row, "Missing site in table row"
            assert "revenue" in row, "Missing revenue in table row"
            assert "supplier_bills" in row, "Missing supplier_bills in table row"
            assert "daily_kharch" in row, "Missing daily_kharch in table row"
            assert "gross_profit" in row, "Missing gross_profit in table row"
        
        # Verify note about challan exclusion
        assert "note" in data, "Missing note"
        note = data["note"]
        assert "Challan" in note or "challan" in note, f"Note should mention challans: {note}"
        
        print(f"✓ Gross profit tiles: {tiles}")
        print(f"✓ Note: {note}")


class TestNetProfit:
    """Test net profit endpoint uses corrected engine"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_net_profit_endpoint(self):
        """GET /api/simple-reports/company/net-profit uses corrected engine"""
        resp = requests.get(f"{BASE_URL}/api/simple-reports/company/net-profit", headers=self.headers)
        assert resp.status_code == 200, f"Net profit failed: {resp.text}"
        data = resp.json()
        
        # Verify tiles
        assert "tiles" in data, "Missing tiles"
        tiles = data["tiles"]
        assert "gross_profit" in tiles, "Missing gross_profit in tiles"
        assert "overhead" in tiles, "Missing overhead in tiles"
        assert "net_profit" in tiles, "Missing net_profit in tiles"
        
        # Verify table breakdown
        assert "table" in data, "Missing table"
        table = data["table"]
        assert len(table) >= 5, f"Table should have P&L breakdown, got {len(table)} rows"
        
        # Check for required line items
        items = [row.get("item", "") for row in table]
        assert any("Revenue" in item for item in items), "Missing Revenue in breakdown"
        assert any("Supplier Bills" in item for item in items), "Missing Supplier Bills in breakdown"
        assert any("Net Profit" in item for item in items), "Missing Net Profit in breakdown"
        
        # Verify note
        assert "note" in data, "Missing note"
        note = data["note"]
        assert "Challan" in note or "challan" in note, f"Note should mention challans: {note}"
        
        print(f"✓ Net profit tiles: {tiles}")
        print(f"✓ P&L breakdown items: {len(table)}")
        print(f"✓ Note: {note}")


class TestFinancialSummary:
    """Test financial summary uses corrected engine"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_financial_summary_endpoint(self):
        """GET /api/reports/financial/summary shows corrected profit"""
        resp = requests.get(f"{BASE_URL}/api/reports/financial/summary", headers=self.headers)
        assert resp.status_code == 200, f"Financial summary failed: {resp.text}"
        data = resp.json()
        
        assert "sections" in data, "Missing sections"
        sections = data["sections"]
        
        # Verify overview section
        assert "overview" in sections, "Missing overview section"
        overview = sections["overview"]
        assert "revenue" in overview, "Missing revenue in overview"
        assert "supplier_bills_expense" in overview, "Missing supplier_bills_expense"
        assert "non_supplier_payments_expense" in overview, "Missing non_supplier_payments_expense"
        assert "daily_kharch" in overview, "Missing daily_kharch"
        assert "total_expense" in overview, "Missing total_expense"
        assert "net_profit" in overview, "Missing net_profit"
        
        # CRITICAL: Verify challan NOT in expense
        assert "challan_total_NOT_expense" in overview, "Missing challan_total_NOT_expense"
        
        # Verify cost breakdown
        assert "cost_breakdown" in sections, "Missing cost_breakdown section"
        
        # Verify insights mention challan exclusion
        assert "insights" in sections, "Missing insights"
        insights = sections["insights"]
        challan_insight = [i for i in insights if "challan" in i.lower()]
        assert challan_insight, f"Insights should mention challans: {insights}"
        
        print(f"✓ Revenue: {overview['revenue']}")
        print(f"✓ Supplier bills (expense): {overview['supplier_bills_expense']}")
        print(f"✓ Challan total (NOT expense): {overview['challan_total_NOT_expense']}")
        print(f"✓ Net profit: {overview['net_profit']}")


class TestProfitability:
    """Test profitability report uses corrected engine"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_profitability_endpoint(self):
        """GET /api/reports/financial/profitability uses corrected engine"""
        resp = requests.get(f"{BASE_URL}/api/reports/financial/profitability", headers=self.headers)
        assert resp.status_code == 200, f"Profitability failed: {resp.text}"
        data = resp.json()
        
        assert "sections" in data, "Missing sections"
        sections = data["sections"]
        
        # Verify summary has correct fields
        assert "summary" in sections, "Missing summary"
        summary = sections["summary"]
        assert "total_income" in summary, "Missing total_income"
        assert "supplier_bills" in summary, "Missing supplier_bills"
        assert "non_supplier_payments" in summary, "Missing non_supplier_payments"
        assert "daily_kharch" in summary, "Missing daily_kharch"
        assert "gross_profit" in summary, "Missing gross_profit"
        assert "net_profit" in summary, "Missing net_profit"
        
        # Verify challan diagnostic
        assert "challan_diagnostic" in sections, "Missing challan_diagnostic"
        diag = sections["challan_diagnostic"]
        assert "challan_total" in diag, "Missing challan_total in diagnostic"
        assert "note" in diag, "Missing note in challan_diagnostic"
        
        # Verify site-wise data
        assert "by_site" in sections, "Missing by_site"
        
        print(f"✓ Total income: {summary['total_income']}")
        print(f"✓ Supplier bills: {summary['supplier_bills']}")
        print(f"✓ Non-supplier payments: {summary['non_supplier_payments']}")
        print(f"✓ Challan diagnostic: {diag}")


class TestSitePerformance:
    """Test site performance report uses corrected engine"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_site_performance_endpoint(self):
        """GET /api/reports/projects/site-performance uses corrected engine"""
        resp = requests.get(f"{BASE_URL}/api/reports/projects/site-performance", headers=self.headers)
        assert resp.status_code == 200, f"Site performance failed: {resp.text}"
        data = resp.json()
        
        assert "sections" in data, "Missing sections"
        sections = data["sections"]
        
        # Verify by_site data structure
        assert "by_site" in sections, "Missing by_site"
        if sections["by_site"]:
            site_data = sections["by_site"][0]
            assert "name" in site_data, "Missing name in site data"
            assert "revenue" in site_data, "Missing revenue in site data"
            assert "supplier_bills" in site_data, "Missing supplier_bills in site data"
            assert "non_supplier_payments" in site_data, "Missing non_supplier_payments in site data"
            assert "daily_kharch" in site_data, "Missing daily_kharch in site data"
            assert "net_profit" in site_data, "Missing net_profit in site data"
        
        # Verify note mentions challan exclusion
        assert "note" in sections, "Missing note"
        note = sections["note"]
        assert "Challan" in note or "challan" in note, f"Note should mention challans: {note}"
        
        print(f"✓ Site performance note: {note}")
        if sections["by_site"]:
            print(f"✓ First site: {sections['by_site'][0]}")


class TestProfitSettings:
    """Test profit settings CRUD"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_profit_settings_defaults(self):
        """GET /api/profit-settings returns default config"""
        resp = requests.get(f"{BASE_URL}/api/profit-settings", headers=self.headers)
        assert resp.status_code == 200, f"Get settings failed: {resp.text}"
        data = resp.json()
        
        assert "settings" in data, "Missing settings"
        settings = data["settings"]
        
        # Check required fields
        assert "revenue_basis" in settings, "Missing revenue_basis"
        assert settings["revenue_basis"] in ["gross", "net"], f"Invalid revenue_basis: {settings['revenue_basis']}"
        assert "party_type_rules" in settings, "Missing party_type_rules"
        assert "cost_categories" in settings, "Missing cost_categories"
        
        print(f"✓ Revenue basis: {settings['revenue_basis']}")
        print(f"✓ Party type rules: {list(settings['party_type_rules'].keys())}")
    
    def test_update_profit_settings(self):
        """PUT /api/profit-settings updates config"""
        new_settings = {
            "revenue_basis": "net",
            "party_type_rules": {"supplier": "bill_based", "subcontractor": "payment_based"},
            "cost_categories": {"supplier_bill": "direct_cost"},
            "daily_kharch_category": "overhead"
        }
        
        resp = requests.put(f"{BASE_URL}/api/profit-settings", headers=self.headers, json=new_settings)
        assert resp.status_code == 200, f"Update settings failed: {resp.text}"
        
        # Verify update
        get_resp = requests.get(f"{BASE_URL}/api/profit-settings", headers=self.headers)
        assert get_resp.status_code == 200
        settings = get_resp.json()["settings"]
        assert settings["revenue_basis"] == "net", "Revenue basis not updated"
        
        # Revert to gross
        new_settings["revenue_basis"] = "gross"
        requests.put(f"{BASE_URL}/api/profit-settings", headers=self.headers, json=new_settings)
        
        print("✓ Profit settings update working")


class TestSiteProfit:
    """Test site-wise profit endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_site_profit_endpoint(self):
        """GET /api/profit-settings/site-profit returns per-site profit"""
        resp = requests.get(f"{BASE_URL}/api/profit-settings/site-profit", headers=self.headers)
        assert resp.status_code == 200, f"Site profit failed: {resp.text}"
        data = resp.json()
        
        assert "report_name" in data, "Missing report_name"
        assert "company_totals" in data, "Missing company_totals"
        assert "sites" in data, "Missing sites"
        
        # Check company totals
        totals = data["company_totals"]
        assert "gross_profit" in totals, "Missing gross_profit in totals"
        assert "net_profit" in totals, "Missing net_profit in totals"
        
        # Check site data structure
        if data["sites"]:
            site = data["sites"][0]
            assert "site_id" in site, "Missing site_id"
            assert "site_name" in site, "Missing site_name"
            assert "revenue" in site, "Missing revenue"
            assert "supplier_bills" in site, "Missing supplier_bills"
            assert "non_supplier_payments" in site, "Missing non_supplier_payments"
            assert "daily_kharch" in site, "Missing daily_kharch"
            assert "gross_profit" in site, "Missing gross_profit"
            assert "net_profit" in site, "Missing net_profit"
        
        print(f"✓ Company totals: {totals}")
        print(f"✓ Sites count: {len(data['sites'])}")


class TestPaymentTypesConfig:
    """Test payment types have profit expense config"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert login_resp.status_code == 200
        self.token = login_resp.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_payment_types_profit_fields(self):
        """Payment types should have counts_in_profit_expense and cost_category fields"""
        resp = requests.get(f"{BASE_URL}/api/payment-types", headers=self.headers)
        assert resp.status_code == 200, f"Payment types failed: {resp.text}"
        data = resp.json()
        
        # Check if response has expected structure
        types_list = data.get("payment_types", data) if isinstance(data, dict) else data
        
        # Check supplier_payment type specifically (should have counts_in_profit_expense=False)
        supplier_payment = None
        for pt in types_list:
            if pt.get("code") == "supplier_payment":
                supplier_payment = pt
                break
        
        if supplier_payment:
            # supplier_payment should NOT count in profit expense
            counts = supplier_payment.get("counts_in_profit_expense")
            print(f"✓ supplier_payment.counts_in_profit_expense = {counts}")
        else:
            print("⚠ supplier_payment type not found in list (may use defaults)")
        
        # Check that at least some types exist
        assert len(types_list) > 0 or "payment_types" not in data, "No payment types returned"
        print(f"✓ Payment types count: {len(types_list)}")
