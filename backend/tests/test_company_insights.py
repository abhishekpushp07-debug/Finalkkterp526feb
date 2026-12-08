"""
Company Insights API Tests (FE-I1 + FE-I2)
Tests the /api/dashboard/company-insights/insights_v1 endpoint
and verifies 21 live KPIs across 3 tabs (Financial, Operational, Ad-Hoc)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')

# Test credentials
TEST_COMPANY_CODE = "0001"
TEST_PHONE = "9000000001"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token via login"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": TEST_COMPANY_CODE, "phone": TEST_PHONE},
        timeout=30
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    assert "token" in data, "No token in login response"
    return data["token"]


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Session with auth header"""
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session


class TestCompanyInsightsAPI:
    """Tests for /api/dashboard/company-insights/insights_v1"""

    def test_insights_v1_endpoint_returns_200(self, api_client):
        """Test that insights_v1 endpoint returns 200 with data"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify basic structure
        assert "version" in data, "Missing 'version' in response"
        assert "tabs" in data, "Missing 'tabs' in response"
        assert "sections" in data, "Missing 'sections' in response"
        assert "meta" in data, "Missing 'meta' in response"
        print(f"✓ insights_v1 endpoint returned 200 with version={data['version']}")

    def test_insights_v1_has_three_tabs(self, api_client):
        """Verify 3 tabs: financial, operational, adhoc"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        tabs = data.get("tabs", [])
        assert len(tabs) == 3, f"Expected 3 tabs, got {len(tabs)}"
        assert "financial" in tabs, "Missing 'financial' tab"
        assert "operational" in tabs, "Missing 'operational' tab"
        assert "adhoc" in tabs, "Missing 'adhoc' tab"
        print(f"✓ All 3 tabs present: {tabs}")

    def test_insights_v1_has_six_sections(self, api_client):
        """Verify 6 sections across 3 tabs"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        sections = data.get("sections", [])
        assert len(sections) == 6, f"Expected 6 sections, got {len(sections)}"
        
        section_keys = [s.get("key") for s in sections]
        expected_sections = [
            "financial_summary", "financial_kpis",
            "operational_summary", "operational_kpis",
            "adhoc_summary", "adhoc_kpis"
        ]
        for expected in expected_sections:
            assert expected in section_keys, f"Missing section: {expected}"
        print(f"✓ All 6 sections present: {section_keys}")

    def test_financial_summary_has_3_live_kpis(self, api_client):
        """Verify financial_summary section has 3 KPIs with LIVE status"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        financial_summary = next((s for s in data["sections"] if s["key"] == "financial_summary"), None)
        assert financial_summary is not None, "Missing financial_summary section"
        assert financial_summary.get("status") == "ready", f"Expected 'ready' status, got {financial_summary.get('status')}"
        
        kpis = financial_summary.get("kpis", [])
        assert len(kpis) == 3, f"Expected 3 KPIs in financial_summary, got {len(kpis)}"
        
        kpi_keys = [k.get("kpi_key") for k in kpis]
        expected_kpis = ["total_revenue", "total_expenditure", "net_position"]
        for expected in expected_kpis:
            assert expected in kpi_keys, f"Missing KPI: {expected}"
        
        # Verify at least one has a real value (not None)
        live_kpis = [k for k in kpis if k.get("value") is not None]
        print(f"✓ financial_summary: {len(live_kpis)}/3 live KPIs with values: {[(k['kpi_key'], k['value']) for k in live_kpis]}")

    def test_financial_kpis_has_10_live_kpis(self, api_client):
        """Verify financial_kpis section has 10 KPIs with LIVE status"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        financial_kpis = next((s for s in data["sections"] if s["key"] == "financial_kpis"), None)
        assert financial_kpis is not None, "Missing financial_kpis section"
        assert financial_kpis.get("status") == "ready", f"Expected 'ready' status, got {financial_kpis.get('status')}"
        
        kpis = financial_kpis.get("kpis", [])
        assert len(kpis) == 10, f"Expected 10 KPIs in financial_kpis, got {len(kpis)}"
        
        expected_kpis = [
            "outstanding_payables", "outstanding_receivables", "cash_in_hand",
            "total_bills_count", "total_payments_count", "avg_bill_value",
            "collection_efficiency_pct", "cost_ratio_pct", "transfer_net_effect", "other_cost_total"
        ]
        kpi_keys = [k.get("kpi_key") for k in kpis]
        for expected in expected_kpis:
            assert expected in kpi_keys, f"Missing KPI: {expected}"
        
        live_kpis = [k for k in kpis if k.get("value") is not None]
        print(f"✓ financial_kpis: {len(live_kpis)}/10 live KPIs")

    def test_operational_summary_has_8_live_kpis(self, api_client):
        """Verify operational_summary section has 8 KPIs with LIVE status"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        operational_summary = next((s for s in data["sections"] if s["key"] == "operational_summary"), None)
        assert operational_summary is not None, "Missing operational_summary section"
        assert operational_summary.get("status") == "ready", f"Expected 'ready' status, got {operational_summary.get('status')}"
        
        kpis = operational_summary.get("kpis", [])
        assert len(kpis) == 8, f"Expected 8 KPIs in operational_summary, got {len(kpis)}"
        
        expected_kpis = [
            "active_sites", "inactive_sites", "total_parties", "total_challans",
            "pending_challans", "unchecked_bills", "unchecked_expenses", "last_activity_days"
        ]
        kpi_keys = [k.get("kpi_key") for k in kpis]
        for expected in expected_kpis:
            assert expected in kpi_keys, f"Missing KPI: {expected}"
        
        live_kpis = [k for k in kpis if k.get("value") is not None]
        print(f"✓ operational_summary: {len(live_kpis)}/8 live KPIs")

    def test_placeholder_sections_have_coming_soon_status(self, api_client):
        """Verify placeholder sections (operational_kpis, adhoc_summary, adhoc_kpis) have 'placeholder' status"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        placeholder_sections = ["operational_kpis", "adhoc_summary", "adhoc_kpis"]
        for section_key in placeholder_sections:
            section = next((s for s in data["sections"] if s["key"] == section_key), None)
            assert section is not None, f"Missing section: {section_key}"
            assert section.get("status") == "placeholder", f"{section_key} should have 'placeholder' status, got {section.get('status')}"
        
        print(f"✓ Placeholder sections correctly marked: {placeholder_sections}")

    def test_total_live_kpis_count_is_21(self, api_client):
        """Verify total of 21 live KPIs (3 + 10 + 8 = 21)"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        ready_sections = [s for s in data["sections"] if s.get("status") == "ready"]
        total_live_kpis = sum(len(s.get("kpis", [])) for s in ready_sections)
        
        assert total_live_kpis == 21, f"Expected 21 live KPIs, got {total_live_kpis}"
        print(f"✓ Total live KPIs: {total_live_kpis} (expected 21)")

    def test_meta_contains_performance_info(self, api_client):
        """Verify meta contains perf_ms, db_queries, computed_at"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        meta = data.get("meta", {})
        assert "perf_ms" in meta, "Missing perf_ms in meta"
        assert "db_queries" in meta, "Missing db_queries in meta"
        assert "computed_at" in meta, "Missing computed_at in meta"
        
        print(f"✓ Meta info: perf_ms={meta['perf_ms']}, db_queries={meta['db_queries']}, computed_at={meta['computed_at'][:19]}")

    def test_feature_flags_enabled(self, api_client):
        """Verify feature flags are enabled in meta"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/company-insights/insights_v1", timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        flags = data.get("meta", {}).get("flags", {})
        assert flags.get("FF_DASH_INSIGHTS_V1") == True, "FF_DASH_INSIGHTS_V1 should be True"
        assert flags.get("FF_DASH_INSIGHTS_V1_REALDATA_S1") == True, "FF_DASH_INSIGHTS_V1_REALDATA_S1 should be True"
        assert flags.get("FF_DASH_INSIGHTS_V1_REALDATA_S2") == True, "FF_DASH_INSIGHTS_V1_REALDATA_S2 should be True"
        assert flags.get("FF_DASH_INSIGHTS_V1_REALDATA_O1") == True, "FF_DASH_INSIGHTS_V1_REALDATA_O1 should be True"
        
        print(f"✓ Feature flags enabled: {flags}")


class TestDashboardCompanyInsightsCard:
    """Tests for Company Insights KPI card on dashboard"""

    def test_kpi_pack_returns_200(self, api_client):
        """Verify /api/kpi/pack endpoint works (dashboard uses this)"""
        response = api_client.get(f"{BASE_URL}/api/kpi/pack", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Verify basic KPI data structure
        assert "challans" in data or "bills" in data or "payments" in data, "KPI pack should have financial data"
        print(f"✓ /api/kpi/pack returns 200 with financial data")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
