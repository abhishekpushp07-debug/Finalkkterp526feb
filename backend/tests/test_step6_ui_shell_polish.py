"""
STEP 6: UI Shell Polish Testing
Tests for KPI cards, lazy-loaded charts, navigation, feature flags
"""
import pytest

# Old-era test (not the 26-step plan): it logs in to company 0001, which was hard-deleted in the owner-approved cleanup of 2026-11-14,
# and its failed logins trip the login limiter for every test that runs after it.
pytestmark = pytest.mark.skip(reason="legacy: test company 0001 was deleted on 2026-11-14 (owner-approved cleanup)")
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestStep6UIShellPolish:
    """Tests for Step 6: UI Shell Polish features"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "0001",
            "phone": "9000000001"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    # S6_7: Feature flags verification
    def test_feature_flags_ui_shell_v2_enabled(self):
        """Verify ui_shell_v2 feature flag is ENABLED"""
        response = requests.get(f"{BASE_URL}/api/admin/feature-flags")
        assert response.status_code == 200
        data = response.json()
        assert "flags" in data
        assert "ui_shell_v2" in data["flags"]
        assert data["flags"]["ui_shell_v2"]["state"] == "ENABLED", \
            f"Expected ui_shell_v2=ENABLED, got {data['flags']['ui_shell_v2']['state']}"
    
    def test_feature_flags_kpi_cache_enabled(self):
        """Verify kpi_cache feature flag is ENABLED"""
        response = requests.get(f"{BASE_URL}/api/admin/feature-flags")
        assert response.status_code == 200
        data = response.json()
        assert "kpi_cache" in data["flags"]
        assert data["flags"]["kpi_cache"]["state"] == "ENABLED", \
            f"Expected kpi_cache=ENABLED, got {data['flags']['kpi_cache']['state']}"
    
    # S6_8: KPI Pack endpoint tests
    def test_kpi_pack_returns_all_required_fields(self):
        """KPI pack should return challans, bills, payments, expenses, receipts, activities, charts data"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Required top-level fields
        required_fields = ['challans', 'bills', 'payments', 'expenses', 'receipts', 
                          'activities', 'site_spending', 'monthly_trend', 
                          'expense_categories', 'party_distribution', 'top_parties']
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
    
    # S6_4: Data correctness verification
    def test_kpi_pack_challans_count(self):
        """S6_4: Verify Challans total = 5"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["challans"]["total"] == 5, \
            f"Expected challans.total=5, got {data['challans']['total']}"
    
    def test_kpi_pack_bills_total(self):
        """S6_4: Verify Bills total_amount = 98200"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["bills"]["total_amount"] == 98200, \
            f"Expected bills.total_amount=98200, got {data['bills']['total_amount']}"
    
    def test_kpi_pack_payments_total(self):
        """S6_4: Verify Payments total_amount = 113656"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["payments"]["total_amount"] == 113656, \
            f"Expected payments.total_amount=113656, got {data['payments']['total_amount']}"
    
    def test_kpi_pack_expenses_total(self):
        """S6_4: Verify Expenses total_amount = 45350"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["expenses"]["total_amount"] == 45350, \
            f"Expected expenses.total_amount=45350, got {data['expenses']['total_amount']}"
    
    # S6_3: Top parties verification
    def test_kpi_pack_top_parties_present(self):
        """S6_3: Verify top_parties array has entries with name and amount"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["top_parties"]) > 0, "top_parties should have at least one entry"
        
        for party in data["top_parties"]:
            assert "name" in party, "Each top party should have a name"
            assert "amount" in party, "Each top party should have an amount"
            assert "bills" in party, "Each top party should have bills count"
    
    # S6_2: Charts data verification
    def test_kpi_pack_monthly_trend_structure(self):
        """S6_2: Monthly trend data for charts"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["monthly_trend"]) > 0, "monthly_trend should have data"
        
        for entry in data["monthly_trend"]:
            assert "month" in entry
            assert "bills" in entry
            assert "payments" in entry
            assert "receipts" in entry
    
    def test_kpi_pack_site_spending_structure(self):
        """S6_2: Site spending data for charts"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["site_spending"]) > 0, "site_spending should have data"
        
        for site in data["site_spending"]:
            assert "name" in site
            assert "bills" in site
            assert "payments" in site
    
    def test_kpi_pack_party_distribution_structure(self):
        """S6_2: Party distribution for Bills by Party Type chart"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["party_distribution"]) > 0, "party_distribution should have data"
        
        for entry in data["party_distribution"]:
            assert "name" in entry
            assert "value" in entry
    
    def test_kpi_pack_expense_categories_structure(self):
        """S6_2: Expense categories for chart"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["expense_categories"]) > 0, "expense_categories should have data"
        
        for entry in data["expense_categories"]:
            assert "name" in entry
            assert "value" in entry
    
    # S6_6: Recent Activity verification
    def test_kpi_pack_activities_structure(self):
        """S6_6: Recent activity entries with bills, challans, payments"""
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["activities"]) > 0, "activities should have entries"
        
        # Verify activity types present
        activity_types = set(a["type"] for a in data["activities"])
        # At least 2 types should be present (bills, payments, challans)
        assert len(activity_types) >= 2, f"Expected at least 2 activity types, got {activity_types}"
        
        for activity in data["activities"]:
            assert "type" in activity
            assert "id" in activity
            assert "title" in activity
    
    # Performance test
    def test_kpi_pack_response_time(self):
        """KPI pack should respond within 2 seconds"""
        import time
        start = time.time()
        response = requests.get(f"{BASE_URL}/api/kpi/pack", headers=self.headers)
        elapsed = time.time() - start
        
        assert response.status_code == 200
        assert elapsed < 2.0, f"KPI pack took {elapsed:.2f}s, expected < 2s"
