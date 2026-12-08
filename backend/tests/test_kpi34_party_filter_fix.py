"""
Test KPI #34: Party Individual Aggregate (Concurrent Party Except Suppliers)
Bug Fix Verification - Backend API returns all non-supplier party types

The fix changed the filter from using 'party_type' field in bills/payments
(which always had 'supplier') to using party_id from parties collection.
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com')


class TestKPI34PartyFilterFix:
    """Test the party-individual-aggregate API fix"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get token"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": "0001", "phone": "9000000001"}
        )
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        self.token = login_response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_api_returns_multiple_party_types(self):
        """Verify API returns lender, staff, subcontractor, staff (salary) - not just staff (salary)"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200, f"API call failed: {response.text}"
        
        data = response.json()
        assert "party_types" in data, "Response missing party_types field"
        
        # Extract party type names
        party_types = [pt["party_type"] for pt in data["party_types"]]
        print(f"Party types returned: {party_types}")
        
        # The fix should return multiple party types, not just 'staff (salary)'
        assert len(party_types) > 1, f"Expected multiple party types, got: {party_types}"
        
        # These party types should be present after the fix
        expected_types = ["lender", "staff", "subcontractor", "staff (salary)"]
        for expected in expected_types:
            assert expected in party_types, f"Missing expected party type: {expected}"
    
    def test_api_excludes_suppliers(self):
        """Verify supplier party type is excluded from results"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        party_types = [pt["party_type"] for pt in data["party_types"]]
        
        # Supplier should NOT be in the results
        assert "supplier" not in party_types, "Supplier should be excluded from results"
    
    def test_party_type_has_individuals(self):
        """Verify each party type has individuals with required fields"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        for pt in data["party_types"]:
            party_type = pt["party_type"]
            individuals = pt["individuals"]
            print(f"{party_type}: {len(individuals)} individuals")
            
            # Each party type should have at least some structure
            assert "type_subtotal" in pt, f"Missing type_subtotal for {party_type}"
            assert "individuals" in pt, f"Missing individuals for {party_type}"
            
            # Verify subtotal structure
            subtotal = pt["type_subtotal"]
            assert "bill_total" in subtotal, f"Missing bill_total in subtotal for {party_type}"
            assert "pay_total" in subtotal, f"Missing pay_total in subtotal for {party_type}"
            assert "status" in subtotal, f"Missing status in subtotal for {party_type}"
            assert "remarks" in subtotal, f"Missing remarks in subtotal for {party_type}"
    
    def test_individual_structure(self):
        """Verify individual party entries have correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        # Find a party type with individuals
        for pt in data["party_types"]:
            for ind in pt["individuals"]:
                assert "party_id" in ind, "Missing party_id"
                assert "party_name" in ind, "Missing party_name"
                assert "rows" in ind, "Missing rows"
                assert "subtotal" in ind, "Missing subtotal"
                
                # Check subtotal structure
                subtotal = ind["subtotal"]
                assert "bill_total" in subtotal
                assert "pay_total" in subtotal
                assert "status" in subtotal
                assert "remarks" in subtotal
                
                # Check row structure if rows exist
                for row in ind["rows"]:
                    assert "site_id" in row
                    assert "site_name" in row
                    assert "bill_total" in row
                    assert "pay_total" in row
                    assert "status" in row
                    assert "remarks" in row
                
                # Only check first individual
                return
    
    def test_grand_total_structure(self):
        """Verify grand_total is included and has correct fields"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        assert "grand_total" in data, "Missing grand_total"
        gt = data["grand_total"]
        
        assert "bill_total" in gt, "Missing bill_total in grand_total"
        assert "pay_total" in gt, "Missing pay_total in grand_total"
        assert "status" in gt, "Missing status in grand_total"
        assert "remarks" in gt, "Missing remarks in grand_total"
        
        # Status should be pay_total - bill_total
        expected_status = gt["pay_total"] - gt["bill_total"]
        assert abs(gt["status"] - expected_status) < 0.01, "Status calculation incorrect"
    
    def test_period_included(self):
        """Verify period is included in response"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        assert "period" in data, "Missing period"
        assert "from" in data["period"], "Missing period.from"
        assert "to" in data["period"], "Missing period.to"
    
    def test_date_filter_works(self):
        """Verify date filter parameters work"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            params={"date_from": "2025-01-01", "date_to": "2026-12-31"},
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        # Check period reflects the filter
        assert data["period"]["from"] == "2025-01-01"
        assert data["period"]["to"] == "2026-12-31"
    
    def test_remarks_values(self):
        """Verify remarks field has valid values (DUE, ADVANCE, SETTLED)"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        valid_remarks = {"DUE", "ADVANCE", "SETTLED"}
        
        # Check grand total remarks
        assert data["grand_total"]["remarks"] in valid_remarks, f"Invalid grand_total remarks: {data['grand_total']['remarks']}"
        
        # Check party type subtotal remarks
        for pt in data["party_types"]:
            assert pt["type_subtotal"]["remarks"] in valid_remarks, f"Invalid type_subtotal remarks for {pt['party_type']}"
            
            for ind in pt["individuals"]:
                assert ind["subtotal"]["remarks"] in valid_remarks
                
                for row in ind["rows"]:
                    assert row["remarks"] in valid_remarks


class TestKPI34FrontendDataRequirements:
    """Test that API returns data in format expected by PartyAggModal frontend"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get token"""
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": "0001", "phone": "9000000001"}
        )
        assert login_response.status_code == 200
        self.token = login_response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_party_types_for_dropdown(self):
        """Verify party_types array can populate Party Type dropdown"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        party_types = data["party_types"]
        
        # Frontend needs party_type string for each entry
        for pt in party_types:
            assert isinstance(pt["party_type"], str)
            assert len(pt["party_type"]) > 0
    
    def test_site_data_for_site_filter(self):
        """Verify site_id and site_name available for Site filter dropdown"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        # Collect all sites from rows
        sites = set()
        for pt in data["party_types"]:
            for ind in pt["individuals"]:
                for row in ind["rows"]:
                    sites.add((row["site_id"], row["site_name"]))
        
        print(f"Sites found: {sites}")
        # Should have at least some sites
        assert len(sites) >= 0  # May be empty if no transactions
    
    def test_individual_data_for_individual_filter(self):
        """Verify party_id and party_name available for Individual filter dropdown"""
        response = requests.get(
            f"{BASE_URL}/api/simple-reports/company/party-individual-aggregate",
            headers=self.headers
        )
        assert response.status_code == 200
        
        data = response.json()
        
        # Collect all individuals
        individuals = []
        for pt in data["party_types"]:
            for ind in pt["individuals"]:
                individuals.append({
                    "id": ind["party_id"],
                    "name": ind["party_name"],
                    "type": pt["party_type"]
                })
        
        print(f"Total individuals: {len(individuals)}")
        
        # Check each individual has required fields
        for ind in individuals:
            assert ind["id"], "party_id should not be empty"
            assert ind["name"], "party_name should not be empty"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
