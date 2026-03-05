"""
Iteration 81: Universal KPI Drilldown Tests
============================================
Tests the new universal drilldown endpoint /api/simple-reports/kpi-drilldown
for all 27 handler types. Verifies each returns correct structure without 500 errors.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
AUTH_TOKEN = None

# All 27 drilldown types from kpi_drilldown.py HANDLERS registry
DRILLDOWN_TYPES = [
    # Revenue (6)
    "revenue_gross",
    "revenue_retention",
    "revenue_net",
    "revenue_gst",
    "revenue_tds",
    "revenue_other_ded",
    # Cost (6)
    "cost_dk",
    "cost_wallet",
    "cost_salary",
    "cost_p2",
    "cost_other",
    "cost_total_expense",
    # Profit (4)
    "profit_gross",
    "profit_gross_pct",
    "profit_net",
    "profit_net_pct",
    # Payments (2)
    "payment_by_type",
    "payment_all",
    # Dues (1)
    "dues_by_type",
    # Finance (3)
    "finance_fd",
    "finance_bg",
    "finance_interest",
    # Analysis + Income + Materials
    "analysis_bill_pct",
    "income_total",
    "income_by_source",
    "material_rates",
    "salary_all",
]


@pytest.fixture(scope="module")
def auth_token():
    """Get auth token for testing"""
    global AUTH_TOKEN
    if AUTH_TOKEN:
        return AUTH_TOKEN
    
    login_response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": "TE5678", "phone": "+919999999999"}
    )
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    AUTH_TOKEN = login_response.json().get("token")
    assert AUTH_TOKEN, "No token returned from login"
    return AUTH_TOKEN


class TestUniversalDrilldownEndpoint:
    """Test the universal drilldown endpoint for all 27 types"""

    def test_endpoint_exists(self, auth_token):
        """Test that the endpoint exists and is accessible"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "revenue_gross"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        # Should not be 404
        assert response.status_code != 404, "Endpoint not found"
        # Should return JSON
        assert "application/json" in response.headers.get("content-type", "")

    @pytest.mark.parametrize("drilldown_type", DRILLDOWN_TYPES)
    def test_drilldown_type_returns_200(self, auth_token, drilldown_type):
        """Test each drilldown type returns 200 without 500 errors"""
        params = {"type": drilldown_type}
        
        # payment_by_type and dues_by_type need party_type param
        if drilldown_type == "payment_by_type":
            params["party_type"] = "supplier"
        elif drilldown_type == "dues_by_type":
            params["party_type"] = "supplier"
        
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params=params,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200, \
            f"Drilldown type '{drilldown_type}' returned {response.status_code}: {response.text[:500]}"
        
        data = response.json()
        assert "error" not in data or data.get("error") is None, \
            f"Drilldown type '{drilldown_type}' returned error: {data.get('error')}"

    @pytest.mark.parametrize("drilldown_type", DRILLDOWN_TYPES)
    def test_drilldown_structure_has_required_fields(self, auth_token, drilldown_type):
        """Test each drilldown type returns required structure fields"""
        params = {"type": drilldown_type}
        
        if drilldown_type == "payment_by_type":
            params["party_type"] = "supplier"
        elif drilldown_type == "dues_by_type":
            params["party_type"] = "supplier"
        
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params=params,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Required fields per the spec
        assert "config" in data, f"Missing 'config' in {drilldown_type}"
        assert "grand_totals" in data, f"Missing 'grand_totals' in {drilldown_type}"
        assert "columns" in data, f"Missing 'columns' in {drilldown_type}"
        assert "groups" in data, f"Missing 'groups' in {drilldown_type}"
        assert "period" in data, f"Missing 'period' in {drilldown_type}"
        assert "filters" in data, f"Missing 'filters' in {drilldown_type}"

    @pytest.mark.parametrize("drilldown_type", DRILLDOWN_TYPES)
    def test_drilldown_config_structure(self, auth_token, drilldown_type):
        """Test config field has required sub-fields"""
        params = {"type": drilldown_type}
        
        if drilldown_type == "payment_by_type":
            params["party_type"] = "supplier"
        elif drilldown_type == "dues_by_type":
            params["party_type"] = "supplier"
        
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params=params,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        config = response.json().get("config", {})
        
        assert "title" in config, f"Missing 'config.title' in {drilldown_type}"
        assert "gradient" in config, f"Missing 'config.gradient' in {drilldown_type}"
        assert isinstance(config["gradient"], list), f"config.gradient should be array in {drilldown_type}"
        assert len(config["gradient"]) >= 2, f"config.gradient should have at least 2 colors in {drilldown_type}"

    def test_invalid_type_returns_error(self, auth_token):
        """Test that invalid drilldown type returns error message"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "invalid_type_xyz"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        # Should return 200 with error message (not 500)
        assert response.status_code == 200
        data = response.json()
        assert "error" in data, "Should return error for invalid type"
        assert "Unknown drilldown type" in data["error"]


class TestInsightsAPIHasDrilldownTypes:
    """Test that the Insights API returns drilldown_type for all KPIs"""

    def test_insights_api_returns_kpis(self, auth_token):
        """Test insights API returns KPIs"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "kpis" in data
        assert len(data["kpis"]) > 0

    def test_all_kpis_have_drilldown_type(self, auth_token):
        """Test all KPIs have drilldown_type field set"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        kpis = response.json().get("kpis", [])
        
        missing_drilldown = []
        for kpi in kpis:
            if "drilldown_type" not in kpi or not kpi.get("drilldown_type"):
                missing_drilldown.append(kpi.get("no", "?"))
        
        assert len(missing_drilldown) == 0, \
            f"KPIs missing drilldown_type: {missing_drilldown}"

    def test_kpis_drilldown_types_are_valid(self, auth_token):
        """Test that all KPI drilldown_types are valid handler types"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        kpis = response.json().get("kpis", [])
        
        # Valid types include HANDLERS plus legacy modal types
        legacy_types = [
            "supplier_aggregate", "party_individual_aggregate",
            "concurrent_suppliers", "concurrent_parties",
            "loan_aggregate", "expense_aggregate", "total_party_dues"
        ]
        valid_types = set(DRILLDOWN_TYPES + legacy_types)
        
        invalid_types = []
        for kpi in kpis:
            dt = kpi.get("drilldown_type")
            if dt and dt not in valid_types:
                invalid_types.append((kpi.get("no"), dt))
        
        assert len(invalid_types) == 0, \
            f"KPIs with invalid drilldown_types: {invalid_types}"


class TestDrilldownDataIntegrity:
    """Test data integrity of drilldown responses"""

    def test_revenue_gross_data_structure(self, auth_token):
        """Test revenue_gross returns proper structure with rows"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "revenue_gross"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Check columns structure
        columns = data.get("columns", [])
        assert len(columns) > 0, "Should have columns"
        for col in columns:
            assert "key" in col, "Column missing 'key'"
            assert "label" in col, "Column missing 'label'"
            assert "type" in col, "Column missing 'type'"

    def test_cost_salary_data_structure(self, auth_token):
        """Test cost_salary returns proper structure"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "cost_salary"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["config"]["title"], "Should have title"
        assert "grand_totals" in data
        assert isinstance(data["grand_totals"], list)

    def test_profit_gross_data_structure(self, auth_token):
        """Test profit_gross returns site-wise breakdown"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "profit_gross"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Profit should have margin info
        assert "Gross Profit" in data["config"]["title"] or "P&L" in data["config"]["title"]

    def test_finance_fd_data_structure(self, auth_token):
        """Test finance_fd returns FD portfolio data"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "finance_fd"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "Fixed Deposit" in data["config"]["title"]

    def test_payment_by_type_with_supplier(self, auth_token):
        """Test payment_by_type with party_type=supplier"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "payment_by_type", "party_type": "supplier"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "Supplier" in data["config"]["title"] or "Payment" in data["config"]["title"]

    def test_dues_by_type_with_supplier(self, auth_token):
        """Test dues_by_type with party_type=supplier"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "dues_by_type", "party_type": "supplier"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "Outstanding" in data["config"]["title"] or "Ledger" in data["config"]["title"]


class TestDrilldownFilters:
    """Test drilldown endpoint filter parameters"""

    def test_date_filter_applied(self, auth_token):
        """Test date filters are applied"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={
                "type": "revenue_gross",
                "date_from": "2025-01-01",
                "date_to": "2025-12-31"
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Period should reflect the filters
        assert data["period"]["from"] == "2025-01-01"
        assert data["period"]["to"] == "2025-12-31"

    def test_filters_sites_returned(self, auth_token):
        """Test filters.sites is returned"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/kpi-drilldown",
            params={"type": "revenue_gross"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "filters" in data
        assert "sites" in data["filters"]
        assert isinstance(data["filters"]["sites"], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
