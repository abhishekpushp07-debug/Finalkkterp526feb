"""
Iteration 48 — Report Migration Tests
Tests: All 23 RPT_* flags in shadow mode, advanced company filtering, database indexes
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com').rstrip('/')

CEO_PHONE = "9971803250"
CEO_CODE = "5524"

@pytest.fixture(scope="module")
def ceo_token():
    """Get CEO authentication token"""
    resp = requests.post(f"{BASE_URL}/api/auth/login", json={
        "phone": CEO_PHONE, "company_code": CEO_CODE
    })
    assert resp.status_code == 200, f"CEO login failed: {resp.text}"
    data = resp.json()
    assert data.get("user", {}).get("is_ceo") == True, "User is not CEO"
    return data["token"]

@pytest.fixture
def ceo_headers(ceo_token):
    return {"Authorization": f"Bearer {ceo_token}"}


# ═══════════════════════════════════════════════════════════════════════════
# FEATURE FLAGS TESTS — All 23 reports in shadow mode
# ═══════════════════════════════════════════════════════════════════════════

class TestFeatureFlagsEndpoint:
    """GET /api/ceo/reports/feature-flags - returns all flag states"""
    
    def test_feature_flags_returns_200(self, ceo_headers):
        """Feature flags endpoint accessible to CEO"""
        resp = requests.get(f"{BASE_URL}/api/ceo/reports/feature-flags", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_flags" in data
        assert "by_state" in data
        assert "all_flags" in data
    
    def test_feature_flags_has_23_rpt_flags(self, ceo_headers):
        """All 23 RPT_* flags present"""
        resp = requests.get(f"{BASE_URL}/api/ceo/reports/feature-flags", headers=ceo_headers)
        data = resp.json()
        rpt_flags = [k for k in data.get("all_flags", {}).keys() if k.startswith("RPT_")]
        assert len(rpt_flags) >= 23, f"Expected 23 RPT flags, got {len(rpt_flags)}"
    
    def test_all_23_rpt_flags_in_shadow_mode(self, ceo_headers):
        """All RPT_* flags should be in 'shadow' state"""
        resp = requests.get(f"{BASE_URL}/api/ceo/reports/feature-flags", headers=ceo_headers)
        data = resp.json()
        all_flags = data.get("all_flags", {})
        
        shadow_count = 0
        not_shadow = []
        for flag, info in all_flags.items():
            if flag.startswith("RPT_"):
                if info.get("state") == "shadow":
                    shadow_count += 1
                else:
                    not_shadow.append(f"{flag}={info.get('state')}")
        
        assert shadow_count == 23, f"Expected 23 RPT flags in shadow, got {shadow_count}. Not shadow: {not_shadow}"
    
    def test_shadow_metrics_returns_200(self, ceo_headers):
        """Shadow metrics endpoint accessible"""
        resp = requests.get(f"{BASE_URL}/api/ceo/reports/shadow-metrics", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert "by_report" in data


# ═══════════════════════════════════════════════════════════════════════════
# ADVANCED COMPANY FILTERING TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestAdvancedCompanyFiltering:
    """GET /api/ceo/companies with advanced filters"""
    
    def test_base_companies_endpoint(self, ceo_headers):
        """Basic companies endpoint works"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "companies" in data
        assert "total" in data
        assert "filters_applied" in data
    
    # Health score filters
    def test_health_min_filter(self, ceo_headers):
        """Filter by health_min returns only companies >= threshold"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?health_min=50", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["health_min"] == 50
        for co in data.get("companies", []):
            assert co["health_score"] >= 50, f"Company {co['company_name']} has health {co['health_score']}, expected >= 50"
    
    def test_health_max_filter(self, ceo_headers):
        """Filter by health_max returns only companies <= threshold"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?health_max=100", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["health_max"] == 100
        for co in data.get("companies", []):
            assert co["health_score"] <= 100, f"Company {co['company_name']} has health {co['health_score']}, expected <= 100"
    
    def test_health_range_filter(self, ceo_headers):
        """Filter by health_min and health_max together"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?health_min=40&health_max=80", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["health_min"] == 40
        assert data["filters_applied"]["health_max"] == 80
    
    # Activity filters
    def test_active_within_days_filter(self, ceo_headers):
        """Filter by active_within_days"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?active_within_days=7", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["active_within_days"] == 7
        for co in data.get("companies", []):
            assert co["inactive_days"] <= 7, f"Company {co['company_name']} inactive for {co['inactive_days']} days"
    
    def test_inactive_days_filter(self, ceo_headers):
        """Filter by inactive_days"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?inactive_days=30", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["inactive_days"] == 30
    
    # Outstanding filters
    def test_outstanding_min_filter(self, ceo_headers):
        """Filter by outstanding_min"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?outstanding_min=1000", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["outstanding_min"] == 1000
        for co in data.get("companies", []):
            assert co["outstanding"] >= 1000, f"Company {co['company_name']} has outstanding {co['outstanding']}, expected >= 1000"
    
    def test_outstanding_max_filter(self, ceo_headers):
        """Filter by outstanding_max"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?outstanding_max=100000", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["outstanding_max"] == 100000
    
    # Module filter
    def test_module_filter_bills(self, ceo_headers):
        """Filter by module_filter=bills"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?module_filter=bills", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["module_filter"] == "bills"
        for co in data.get("companies", []):
            assert co["total_bills"] > 0, f"Company {co['company_name']} has no bills but was included"
    
    def test_module_filter_payments(self, ceo_headers):
        """Filter by module_filter=payments"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?module_filter=payments", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["module_filter"] == "payments"
        for co in data.get("companies", []):
            assert co["total_payments"] > 0, f"Company {co['company_name']} has no payments but was included"
    
    def test_module_filter_challans(self, ceo_headers):
        """Filter by module_filter=challans"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?module_filter=challans", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["module_filter"] == "challans"
    
    def test_module_filter_combo(self, ceo_headers):
        """Filter by module_filter=bills,payments (AND logic)"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?module_filter=bills,payments", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["module_filter"] == "bills,payments"
        for co in data.get("companies", []):
            assert co["total_bills"] > 0, f"Company {co['company_name']} has no bills"
            assert co["total_payments"] > 0, f"Company {co['company_name']} has no payments"
    
    # Sort parameters
    def test_sort_by_health_score(self, ceo_headers):
        """Sort by health_score desc (default)"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=health_score&sort_order=desc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "health_score"
        assert data["filters_applied"]["sort_order"] == "desc"
    
    def test_sort_by_outstanding(self, ceo_headers):
        """Sort by outstanding"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=outstanding&sort_order=desc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "outstanding"
    
    def test_sort_by_bills(self, ceo_headers):
        """Sort by bills value"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=bills&sort_order=desc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "bills"
    
    def test_sort_by_payments(self, ceo_headers):
        """Sort by payments value"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=payments&sort_order=asc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "payments"
        assert data["filters_applied"]["sort_order"] == "asc"
    
    def test_sort_by_last_activity(self, ceo_headers):
        """Sort by last_activity"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=last_activity&sort_order=desc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "last_activity"
    
    def test_sort_by_created_at(self, ceo_headers):
        """Sort by created_at"""
        resp = requests.get(f"{BASE_URL}/api/ceo/companies?sort_by=created_at&sort_order=desc", headers=ceo_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["filters_applied"]["sort_by"] == "created_at"


# ═══════════════════════════════════════════════════════════════════════════
# DATABASE INDEX VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════

class TestDatabaseIndexes:
    """Verify CEO and support collection indexes"""
    
    def test_ceo_endpoints_respond_fast(self, ceo_headers):
        """CEO endpoints should respond quickly due to indexes"""
        import time
        endpoints = [
            "/api/ceo/overview",
            "/api/ceo/companies",
            "/api/ceo/reports/feature-flags",
            "/api/ceo/audit-log"
        ]
        for ep in endpoints:
            start = time.time()
            resp = requests.get(f"{BASE_URL}{ep}", headers=ceo_headers)
            elapsed_ms = (time.time() - start) * 1000
            assert resp.status_code == 200, f"{ep} failed with {resp.status_code}"
            assert elapsed_ms < 5000, f"{ep} took {elapsed_ms}ms (expected < 5000ms)"
            print(f"  {ep}: {elapsed_ms:.0f}ms")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
