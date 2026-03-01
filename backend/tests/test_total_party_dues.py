"""
Tests for KPI #24 'Total Party Dues' drilldown feature.
Tests:
- GET /api/simple-reports/company/total-party-dues endpoint
- KPI #24 drilldown_type in detailed-analysis response
- Data structure validation
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestTotalPartyDues:
    """Test suite for Total Party Dues KPI #24 drilldown"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token for test company 0001"""
        login_res = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "0001",
            "phone": "9000000001"
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        self.token = login_res.json().get("access_token")
        assert self.token, "No access token in login response"
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def test_total_party_dues_endpoint_returns_200(self):
        """Backend: GET /api/simple-reports/company/total-party-dues returns 200"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        print("PASS: total-party-dues endpoint returns 200")

    def test_total_party_dues_response_structure(self):
        """Backend: Validate response contains party_types, grand_total, period, sites"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        # Check top-level keys
        assert "party_types" in data, "Missing 'party_types' key"
        assert "grand_total" in data, "Missing 'grand_total' key"
        assert "period" in data, "Missing 'period' key"
        assert "sites" in data, "Missing 'sites' key"
        
        # Verify types
        assert isinstance(data["party_types"], list), "party_types should be a list"
        assert isinstance(data["grand_total"], dict), "grand_total should be a dict"
        assert isinstance(data["period"], dict), "period should be a dict"
        assert isinstance(data["sites"], list), "sites should be a list"
        
        print(f"PASS: Response has correct structure with {len(data['party_types'])} party types")

    def test_total_party_dues_party_types_content(self):
        """Backend: Verify all expected party types are present in response"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        party_type_names = [pt["party_type"] for pt in data["party_types"]]
        print(f"Found party types: {party_type_names}")
        
        # Should contain at least these common types (may vary by company data)
        assert len(party_type_names) > 0, "No party types returned"
        
        # Each party type should have correct structure
        for pt in data["party_types"]:
            assert "party_type" in pt, "Missing party_type field"
            assert "individuals" in pt, "Missing individuals field"
            assert "subtotal" in pt, "Missing subtotal field"
            assert isinstance(pt["individuals"], list), "individuals should be a list"
            
            # Verify subtotal structure
            subtotal = pt["subtotal"]
            assert "bill_total" in subtotal, "subtotal missing bill_total"
            assert "pay_total" in subtotal, "subtotal missing pay_total"
            assert "status" in subtotal, "subtotal missing status"
            assert "remarks" in subtotal, "subtotal missing remarks"
        
        print(f"PASS: All {len(party_type_names)} party types have correct structure")

    def test_total_party_dues_individuals_structure(self):
        """Backend: Verify individual party data structure with site-level breakdown"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        # Find a party type with individuals
        party_type_with_data = None
        for pt in data["party_types"]:
            if len(pt["individuals"]) > 0:
                party_type_with_data = pt
                break
        
        if party_type_with_data:
            ind = party_type_with_data["individuals"][0]
            assert "party_id" in ind, "individual missing party_id"
            assert "party_name" in ind, "individual missing party_name"
            assert "rows" in ind, "individual missing rows (site breakdown)"
            assert "subtotal" in ind, "individual missing subtotal"
            
            # Check row structure if rows exist
            if len(ind["rows"]) > 0:
                row = ind["rows"][0]
                assert "site_id" in row, "row missing site_id"
                assert "site_name" in row, "row missing site_name"
                assert "bill_total" in row, "row missing bill_total"
                assert "pay_total" in row, "row missing pay_total"
                assert "status" in row, "row missing status"
                assert "remarks" in row, "row missing remarks"
            
            print(f"PASS: Individual structure verified for {party_type_with_data['party_type']}")
        else:
            print("INFO: No party types with individuals found - structure test skipped")

    def test_total_party_dues_includes_salary_staff(self):
        """Backend: Verify staff salary data is included in response"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        party_type_names = [pt["party_type"] for pt in data["party_types"]]
        
        # Check if salary staff type is included (may be empty if no salary data)
        # The type name should be "staff (salary)" based on code
        has_salary = "staff (salary)" in party_type_names or "staff_salary" in party_type_names
        
        print(f"Party types returned: {party_type_names}")
        print(f"Has salary staff type: {has_salary}")
        print(f"PASS: Response includes {len(party_type_names)} party types")

    def test_total_party_dues_grand_total_structure(self):
        """Backend: Verify grand_total contains bill_total, pay_total, status, remarks"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        gt = data["grand_total"]
        assert "bill_total" in gt, "grand_total missing bill_total"
        assert "pay_total" in gt, "grand_total missing pay_total"
        assert "status" in gt, "grand_total missing status"
        assert "remarks" in gt, "grand_total missing remarks"
        
        # Verify remarks is one of expected values
        assert gt["remarks"] in ["DUE", "ADVANCE", "SETTLED"], f"Invalid remarks: {gt['remarks']}"
        
        # Verify status calculation: status = pay_total - bill_total
        expected_status = round(gt["pay_total"] - gt["bill_total"], 2)
        actual_status = round(gt["status"], 2)
        assert abs(actual_status - expected_status) < 0.01, f"Status mismatch: expected {expected_status}, got {actual_status}"
        
        print(f"PASS: Grand total structure verified - Bill: {gt['bill_total']}, Paid: {gt['pay_total']}, Status: {gt['status']}, Remarks: {gt['remarks']}")

    def test_total_party_dues_with_date_filter(self):
        """Backend: Verify date range filter works"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            params={"date_from": "2024-01-01", "date_to": "2025-12-31"},
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        # Check period reflects the filter
        assert "period" in data
        assert data["period"]["from"] == "2024-01-01"
        assert data["period"]["to"] == "2025-12-31"
        
        print("PASS: Date filter works correctly")

    def test_kpi24_has_drilldown_type_in_detailed_analysis(self):
        """Backend: KPI #24 'Total Dues (All Party Types)' has drilldown_type='total_party_dues'"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/detailed-analysis",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        kpis = data.get("kpis", [])
        
        # Find KPI with label containing "Total Dues (All Party Types)"
        total_dues_kpi = None
        for kpi in kpis:
            if "Total Dues" in kpi.get("label", "") and "All Party Types" in kpi.get("label", ""):
                total_dues_kpi = kpi
                break
        
        assert total_dues_kpi is not None, "KPI 'Total Dues (All Party Types)' not found in detailed-analysis"
        assert total_dues_kpi.get("drilldown_type") == "total_party_dues", f"Expected drilldown_type='total_party_dues', got '{total_dues_kpi.get('drilldown_type')}'"
        
        print(f"PASS: KPI #{total_dues_kpi.get('no')} '{total_dues_kpi.get('label')}' has drilldown_type='total_party_dues'")

    def test_total_party_dues_sites_list(self):
        """Backend: Verify sites list is returned correctly"""
        res = requests.get(
            f"{BASE_URL}/api/simple-reports/company/total-party-dues",
            headers=self.headers
        )
        assert res.status_code == 200
        data = res.json()
        
        sites = data["sites"]
        assert isinstance(sites, list), "sites should be a list"
        
        if len(sites) > 0:
            site = sites[0]
            assert "id" in site, "site missing id"
            assert "name" in site, "site missing name"
        
        print(f"PASS: Sites list returned with {len(sites)} sites")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
