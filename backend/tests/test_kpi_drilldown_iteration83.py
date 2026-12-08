"""
Iteration 83: KPI Drilldown Modal Testing
==========================================
Tests the personality-driven KPI drilldown modals on Company Insights page.
Each KPI category has a unique modal design:
- Cost (cost_dk, cost_salary): colored category cards
- Payment (payment_all): party-wise ledger
- Profit (profit_gross): site-wise P&L cards
- Cost Total (cost_total_expense): 3-tier breakdown

Golden seed company (code: 0001) has data for bills, payments, expenses, salary 
but NOT for govt_receipts, roznamcha_expenses, FDs, other_income.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com').rstrip('/')

class TestKPIDrilldownAPI:
    """Tests for /api/simple-reports/kpi-drilldown endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Login with golden seed credentials and get token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "0001",
            "phone": "9000000001"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in login response"
        return data["token"]
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        """Get authorization headers"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    # === COST GROUP DRILLDOWNS ===
    
    def test_cost_dk_drilldown(self, auth_headers):
        """Test Daily Kharch expense drilldown - KPI #10"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_dk",
            headers=auth_headers
        )
        assert response.status_code == 200, f"cost_dk failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "config" in data
        assert data["config"]["title"] == "Daily Kharch Expense Book"
        assert "gradient" in data["config"]
        assert data["config"]["gradient"] == ["#ea580c", "#c2410c"]  # Orange gradient
        
        assert "grand_totals" in data
        assert "columns" in data
        assert "groups" in data
        assert "period" in data
        
        # Verify columns for expense book
        col_keys = [c["key"] for c in data["columns"]]
        assert "date" in col_keys
        assert "description" in col_keys
        assert "amount" in col_keys
        
        print(f"cost_dk: {len(data['groups'])} categories, total entries: {sum(len(g.get('rows', [])) for g in data['groups'])}")
    
    def test_cost_salary_drilldown(self, auth_headers):
        """Test Salary payment drilldown - KPI #12 - staff cards with DUE/SETTLED"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_salary",
            headers=auth_headers
        )
        assert response.status_code == 200, f"cost_salary failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "config" in data
        assert data["config"]["title"] == "Salary Payment Report — Staff-wise"
        assert "gradient" in data["config"]
        assert data["config"]["gradient"] == ["#7c3aed", "#6d28d9"]  # Purple gradient
        
        assert "grand_totals" in data
        assert "groups" in data
        
        # Each group should have status_label (DUE or SETTLED)
        for group in data["groups"]:
            assert "status_label" in group, f"Group {group.get('label')} missing status_label"
            assert group["status_label"] in ["DUE", "SETTLED", "ADVANCE"], f"Unexpected status: {group.get('status_label')}"
        
        print(f"cost_salary: {len(data['groups'])} staff members")
    
    def test_cost_total_expense_drilldown(self, auth_headers):
        """Test Complete Expense Statement - KPI #15 - 3-tier breakdown"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_total_expense",
            headers=auth_headers
        )
        assert response.status_code == 200, f"cost_total_expense failed: {response.text}"
        data = response.json()
        
        assert "config" in data
        assert data["config"]["title"] == "Complete Expense Statement"
        
        # Should have 3 tiers: Bills, Non-Supplier Payments, Other Cost
        assert len(data["groups"]) == 3, f"Expected 3 tiers, got {len(data['groups'])}"
        tier_labels = [g["label"] for g in data["groups"]]
        assert "Supplier Bills (excl. Transfer)" in tier_labels
        assert "Non-Supplier Payments" in tier_labels
        assert "Other Cost to Company" in tier_labels
        
        print(f"cost_total_expense: 3 tiers - {[g['subtotals'] for g in data['groups']]}")
    
    # === PAYMENT GROUP DRILLDOWNS ===
    
    def test_payment_all_drilldown(self, auth_headers):
        """Test All Payment Ledger - KPI #8 - party-wise ledger"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=payment_all",
            headers=auth_headers
        )
        assert response.status_code == 200, f"payment_all failed: {response.text}"
        data = response.json()
        
        assert "config" in data
        # payment_all uses the generic payment_by_type handler with party_type=None
        assert "gradient" in data["config"]
        assert data["config"]["gradient"] == ["#0891b2", "#0e7490"]  # Teal/Cyan gradient
        
        assert "grand_totals" in data
        assert "columns" in data
        
        # Verify payment columns
        col_keys = [c["key"] for c in data["columns"]]
        assert "date" in col_keys
        assert "amount" in col_keys
        assert "mode" in col_keys
        
        print(f"payment_all: {len(data['groups'])} parties, total payments: {data['grand_totals'][1]['value'] if len(data['grand_totals']) > 1 else 0}")
    
    # === PROFIT GROUP DRILLDOWNS ===
    
    def test_profit_gross_drilldown(self, auth_headers):
        """Test Gross Profit - KPI #16 - site-wise P&L with PROFIT/LOSS tags"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=profit_gross",
            headers=auth_headers
        )
        assert response.status_code == 200, f"profit_gross failed: {response.text}"
        data = response.json()
        
        assert "config" in data
        assert data["config"]["title"] == "Gross Profit — Site-wise P&L"
        assert data["config"]["gradient"] == ["#b45309", "#92400e"]  # Amber gradient
        
        assert "grand_totals" in data
        assert "groups" in data
        
        # Each site should have PROFIT or LOSS status
        for group in data["groups"]:
            assert "status_label" in group
            assert group["status_label"] in ["PROFIT", "LOSS"]
            
            # Verify P&L columns in rows
            if group["rows"]:
                row = group["rows"][0]
                assert "eff_revenue" in row
                assert "bills" in row
                assert "gp" in row
                assert "margin" in row
        
        print(f"profit_gross: {len(data['groups'])} sites")
    
    # === DATE FILTER TESTS ===
    
    def test_drilldown_with_date_filter(self, auth_headers):
        """Test that date filters are applied correctly"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_dk&date_from=2024-01-01&date_to=2024-12-31",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify period is set
        assert data["period"]["from"] == "2024-01-01"
        assert data["period"]["to"] == "2024-12-31"
        
        print(f"Date filtered cost_dk: {len(data['groups'])} categories")
    
    # === REVENUE DRILLDOWNS (expect empty since govt_receipts is empty) ===
    
    def test_revenue_gross_drilldown_empty(self, auth_headers):
        """Test Revenue Gross - should return empty for golden seed (no govt_receipts)"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=revenue_gross",
            headers=auth_headers
        )
        assert response.status_code == 200, f"revenue_gross failed: {response.text}"
        data = response.json()
        
        assert "config" in data
        assert data["config"]["title"] == "Receipt Ledger — Gross Govt Receipts"
        # May have 0 groups since golden seed has no govt_receipts
        print(f"revenue_gross: {len(data['groups'])} groups (expected 0 for golden seed)")
    
    # === FINANCE DRILLDOWNS (expect empty for golden seed) ===
    
    def test_finance_fd_drilldown_empty(self, auth_headers):
        """Test Finance FD - should return empty for golden seed (no FDs)"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=finance_fd",
            headers=auth_headers
        )
        assert response.status_code == 200, f"finance_fd failed: {response.text}"
        data = response.json()
        
        assert "config" in data
        assert data["config"]["title"] == "Fixed Deposit Portfolio"
        print(f"finance_fd: {len(data['groups'])} FDs (expected 0 for golden seed)")
    
    # === VERIFY ALL REGISTERED DRILLDOWN TYPES ===
    
    @pytest.mark.parametrize("drilldown_type", [
        "cost_dk", "cost_wallet", "cost_salary", "cost_p2", "cost_other", "cost_total_expense",
        "profit_gross", "profit_gross_pct", "profit_net", "profit_net_pct",
        "payment_by_type", "payment_all",
        "dues_by_type",
        "finance_fd", "finance_bg", "finance_interest",
        "revenue_gross", "revenue_retention", "revenue_net",
        "revenue_gst", "revenue_tds", "revenue_other_ded",
        "analysis_bill_pct", "income_total", "income_by_source", "material_rates",
        "salary_all"
    ])
    def test_all_drilldown_types_return_200(self, auth_headers, drilldown_type):
        """Verify all registered drilldown types return 200 status"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type={drilldown_type}",
            headers=auth_headers
        )
        assert response.status_code == 200, f"{drilldown_type} failed with status {response.status_code}: {response.text}"
        data = response.json()
        
        # All responses should have standard structure
        assert "config" in data, f"{drilldown_type} missing config"
        assert "grand_totals" in data, f"{drilldown_type} missing grand_totals"
        assert "columns" in data, f"{drilldown_type} missing columns"
        assert "groups" in data, f"{drilldown_type} missing groups"
        assert "period" in data, f"{drilldown_type} missing period"
        
        print(f"{drilldown_type}: OK - {len(data['groups'])} groups")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
