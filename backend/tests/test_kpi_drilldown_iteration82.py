"""
Test KPI Drilldown APIs for Iteration 82 - Universal Drilldown Modal Testing
Tests the /api/simple-reports/kpi-drilldown endpoint with various drilldown types
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')
GOLDEN_COMPANY_CODE = "0001"
GOLDEN_PHONE = "9000000001"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for golden company"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": GOLDEN_COMPANY_CODE, "phone": GOLDEN_PHONE}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    assert "token" in data
    return data["token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Create headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestGoldenCompanyAuth:
    """Test authentication with golden company"""
    
    def test_login_golden_company(self):
        """Verify login works with golden company credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": GOLDEN_COMPANY_CODE, "phone": GOLDEN_PHONE}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["company"]["code"] == GOLDEN_COMPANY_CODE
        assert data["user"]["phone"] == GOLDEN_PHONE
        print(f"✓ Golden company login successful: {data['company']['name']}")


class TestDetailedAnalysisEndpoint:
    """Test /api/simple-reports/company/detailed-analysis endpoint"""
    
    def test_detailed_analysis_returns_kpis(self, auth_headers):
        """Verify detailed analysis returns KPIs with drilldown_type"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "kpis" in data
        kpis = data["kpis"]
        assert len(kpis) > 0
        print(f"✓ Found {len(kpis)} KPIs in detailed analysis")
        
        # Check that all KPIs have required fields
        for kpi in kpis:
            assert "no" in kpi, f"KPI missing 'no': {kpi}"
            assert "label" in kpi, f"KPI missing 'label': {kpi}"
            assert "drilldown_type" in kpi, f"KPI #{kpi['no']} {kpi['label']} missing 'drilldown_type'"
    
    def test_salary_kpis_have_cost_salary_drilldown(self, auth_headers):
        """Verify Total Salary Paid KPIs have cost_salary drilldown_type"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        data = response.json()
        salary_kpis = [k for k in data["kpis"] if "Salary Paid" in k["label"]]
        assert len(salary_kpis) > 0
        for kpi in salary_kpis:
            assert kpi["drilldown_type"] in ["cost_salary", "salary_all"], \
                f"KPI #{kpi['no']} {kpi['label']} has unexpected drilldown_type: {kpi['drilldown_type']}"
        print(f"✓ Salary KPIs have correct drilldown_type")
    
    def test_profit_kpis_have_profit_drilldown(self, auth_headers):
        """Verify Profit KPIs have profit_* drilldown_type"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        data = response.json()
        profit_kpis = [k for k in data["kpis"] if k["group"] == "Profit"]
        assert len(profit_kpis) > 0
        for kpi in profit_kpis:
            assert kpi["drilldown_type"].startswith("profit_"), \
                f"Profit KPI #{kpi['no']} {kpi['label']} has unexpected drilldown_type: {kpi['drilldown_type']}"
        print(f"✓ Profit KPIs have correct drilldown_type")


class TestCostSalaryDrilldown:
    """Test cost_salary drilldown type (Total Salary Paid KPI)"""
    
    def test_cost_salary_endpoint_returns_valid_response(self, auth_headers):
        """Verify cost_salary returns proper structure with groups"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_salary",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify config structure
        assert "config" in data
        config = data["config"]
        assert config["title"] == "Salary Payment Report — Staff-wise"
        assert config["gradient"] == ["#7c3aed", "#6d28d9"], f"Purple gradient expected"
        assert "search_placeholder" in config
        
        # Verify grand_totals
        assert "grand_totals" in data
        grand_totals = data["grand_totals"]
        assert len(grand_totals) == 3
        labels = [gt["label"] for gt in grand_totals]
        assert "Total Paid" in labels
        assert "Total Due" in labels
        assert "Staff" in labels
        
        # Verify columns
        assert "columns" in data
        columns = data["columns"]
        assert len(columns) > 0
        
        # Verify groups (should have 5 staff groups)
        assert "groups" in data
        groups = data["groups"]
        assert len(groups) == 5, f"Expected 5 staff groups, got {len(groups)}"
        
        # Verify each group has DUE status tag
        for group in groups:
            assert "status_label" in group
            assert group["status_label"] == "DUE", f"Group {group['label']} should have DUE status"
        
        print(f"✓ cost_salary returns {len(groups)} staff groups with DUE status tags")
    
    def test_cost_salary_groups_have_rows(self, auth_headers):
        """Verify each staff group has row details"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_salary",
            headers=auth_headers
        )
        data = response.json()
        for group in data["groups"]:
            assert "rows" in group, f"Group {group['label']} missing rows"
            assert len(group["rows"]) > 0, f"Group {group['label']} has no rows"
            row = group["rows"][0]
            assert "monthly_salary" in row
            assert "total_paid" in row
            assert "pending" in row
        print(f"✓ All staff groups have row details")


class TestProfitGrossDrilldown:
    """Test profit_gross drilldown type (Gross Profit KPI)"""
    
    def test_profit_gross_endpoint_returns_valid_response(self, auth_headers):
        """Verify profit_gross returns proper structure with site groups"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=profit_gross",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify config structure
        assert "config" in data
        config = data["config"]
        assert config["title"] == "Gross Profit — Site-wise P&L"
        assert config["gradient"] == ["#b45309", "#92400e"], f"Amber/orange gradient expected"
        
        # Verify groups (should have 2 site groups)
        assert "groups" in data
        groups = data["groups"]
        assert len(groups) == 2, f"Expected 2 site groups, got {len(groups)}"
        
        print(f"✓ profit_gross returns {len(groups)} site groups with amber gradient")
    
    def test_profit_gross_different_gradient_than_salary(self, auth_headers):
        """Verify profit_gross has different gradient than cost_salary"""
        salary_resp = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_salary",
            headers=auth_headers
        )
        profit_resp = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=profit_gross",
            headers=auth_headers
        )
        
        salary_gradient = salary_resp.json()["config"]["gradient"]
        profit_gradient = profit_resp.json()["config"]["gradient"]
        
        assert salary_gradient != profit_gradient, \
            f"Salary and Profit should have different gradients"
        print(f"✓ Salary gradient {salary_gradient} differs from Profit gradient {profit_gradient}")


class TestPaymentAllDrilldown:
    """Test payment_all drilldown type (Total Payments KPI)"""
    
    def test_payment_all_endpoint_returns_valid_response(self, auth_headers):
        """Verify payment_all returns proper structure"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=payment_all",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify config structure
        assert "config" in data
        config = data["config"]
        assert "All Payment Ledger" in config["title"]
        assert config["gradient"] == ["#0891b2", "#0e7490"], f"Teal gradient expected"
        
        # Verify groups structure (may be empty if no payments)
        assert "groups" in data
        
        print(f"✓ payment_all returns valid response with teal gradient")


class TestLegacyDrilldownTypes:
    """Test that legacy drilldown types exist and are correctly assigned to KPIs"""
    
    def test_supplier_aggregate_kpis_exist(self, auth_headers):
        """Verify KPIs with supplier_aggregate drilldown_type exist"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        data = response.json()
        supplier_kpis = [k for k in data["kpis"] if k["drilldown_type"] == "supplier_aggregate"]
        assert len(supplier_kpis) > 0, "No KPIs with supplier_aggregate drilldown_type"
        print(f"✓ Found {len(supplier_kpis)} KPIs with supplier_aggregate drilldown_type")
    
    def test_total_party_dues_kpi_exists(self, auth_headers):
        """Verify Total Dues KPI has total_party_dues drilldown_type"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        data = response.json()
        dues_kpis = [k for k in data["kpis"] if k["drilldown_type"] == "total_party_dues"]
        assert len(dues_kpis) > 0, "No KPIs with total_party_dues drilldown_type"
        print(f"✓ Found {len(dues_kpis)} KPIs with total_party_dues drilldown_type")
    
    def test_party_individual_aggregate_kpi_exists(self, auth_headers):
        """Verify KPIs with party_individual_aggregate drilldown_type exist"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=auth_headers
        )
        data = response.json()
        party_kpis = [k for k in data["kpis"] if k["drilldown_type"] == "party_individual_aggregate"]
        assert len(party_kpis) > 0, "No KPIs with party_individual_aggregate drilldown_type"
        print(f"✓ Found {len(party_kpis)} KPIs with party_individual_aggregate drilldown_type")


class TestDateFiltering:
    """Test date filtering in drilldown endpoint"""
    
    def test_date_filter_accepted(self, auth_headers):
        """Verify date_from and date_to params are accepted"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type=cost_salary&date_from=2024-01-01&date_to=2024-12-31",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify period is returned
        assert "period" in data
        period = data["period"]
        assert period["from"] == "2024-01-01"
        assert period["to"] == "2024-12-31"
        
        print(f"✓ Date filtering works correctly")


class TestDrilldownResponseStructure:
    """Test that all drilldown responses have correct structure"""
    
    DRILLDOWN_TYPES = [
        "cost_salary",
        "profit_gross",
        "payment_all",
        "revenue_gross",
        "cost_dk",
        "finance_fd",
    ]
    
    @pytest.mark.parametrize("drilldown_type", DRILLDOWN_TYPES)
    def test_drilldown_response_structure(self, auth_headers, drilldown_type):
        """Verify all drilldown types return correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown?type={drilldown_type}",
            headers=auth_headers
        )
        assert response.status_code == 200, f"{drilldown_type} returned {response.status_code}"
        data = response.json()
        
        # Required top-level keys
        assert "config" in data, f"{drilldown_type} missing config"
        assert "grand_totals" in data, f"{drilldown_type} missing grand_totals"
        assert "columns" in data, f"{drilldown_type} missing columns"
        assert "groups" in data, f"{drilldown_type} missing groups"
        assert "period" in data, f"{drilldown_type} missing period"
        assert "filters" in data, f"{drilldown_type} missing filters"
        
        # Config must have title and gradient
        assert "title" in data["config"], f"{drilldown_type} config missing title"
        assert "gradient" in data["config"], f"{drilldown_type} config missing gradient"
        assert len(data["config"]["gradient"]) == 2, f"{drilldown_type} gradient should have 2 colors"
        
        print(f"✓ {drilldown_type} has correct response structure")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
