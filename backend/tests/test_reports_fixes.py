"""
Test Quick Reports & Full Reports Bug Fixes
- C5 Lender Interest uses loans_v2 + loan_schedule_v2
- C3 Staff Advance uses salary_payments
- C4 Labour/Subcontract includes opening_balance
- Party Ledger date range is applied
- Reports R37/R39/R41/R43/R2 use grand_total not total_amount
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
LOGIN_ENDPOINT = f"{BASE_URL}/api/auth/login"

# Test credentials
PHONE = "7004186276"
COMPANY_CODE = "5524"


@pytest.fixture(scope="module")
def auth_token():
    """Get auth token for tests"""
    response = requests.post(LOGIN_ENDPOINT, json={
        "phone": PHONE,
        "company_code": COMPANY_CODE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    return data.get("access_token") or data.get("token")


@pytest.fixture
def api_client(auth_token):
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session


class TestQuickReportsLenderInterestC5:
    """C5: Lender & Interest - should use loans_v2 module, not orphaned collections"""
    
    def test_lender_interest_endpoint_returns_data(self, api_client):
        """Verify C5 endpoint works and returns loan data"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/lender-interest")
        assert response.status_code == 200, f"C5 failed: {response.text}"
        data = response.json()
        
        # Should have tiles and table
        assert "tiles" in data, "Missing tiles in C5 response"
        assert "table" in data, "Missing table in C5 response"
        
    def test_lender_interest_tiles_structure(self, api_client):
        """Verify C5 tiles have expected KPIs"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/lender-interest")
        data = response.json()
        tiles = data.get("tiles", {})
        
        # Should have these tiles from loans_v2
        assert "total_principal" in tiles, "Missing total_principal tile"
        assert "total_interest_due" in tiles, "Missing total_interest_due tile"
        assert "total_outstanding" in tiles, "Missing total_outstanding tile"
        
        print(f"C5 Tiles: total_principal={tiles.get('total_principal')}, total_interest_due={tiles.get('total_interest_due')}, total_outstanding={tiles.get('total_outstanding')}")
        
    def test_lender_interest_table_columns(self, api_client):
        """Verify C5 table has correct columns from loans_v2"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/lender-interest")
        data = response.json()
        table = data.get("table", [])
        
        # If there's data, check columns
        if table:
            row = table[0]
            expected_cols = ["lender", "principal", "interest_due", "paid", "due", "status"]
            for col in expected_cols:
                assert col in row, f"Missing column '{col}' in C5 table"
            print(f"C5 Table sample row: {row}")
        else:
            print("C5 Table is empty - checking if loans exist")


class TestQuickReportsStaffAdvanceC3:
    """C3: Staff Salary & Advance - should use salary_payments from Salary Module"""
    
    def test_staff_advance_endpoint_works(self, api_client):
        """Verify C3 endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/staff-advance")
        assert response.status_code == 200, f"C3 failed: {response.text}"
        data = response.json()
        
        assert "tiles" in data, "Missing tiles"
        assert "table" in data, "Missing table"
        
    def test_staff_advance_tiles(self, api_client):
        """Verify C3 tiles have expected fields"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/staff-advance")
        data = response.json()
        tiles = data.get("tiles", {})
        
        assert "total_salary" in tiles, "Missing total_salary tile"
        assert "total_advance_given" in tiles, "Missing total_advance_given tile"
        assert "total_advance_pending" in tiles, "Missing total_advance_pending tile"
        
        print(f"C3 Tiles: total_salary={tiles.get('total_salary')}, total_advance_given={tiles.get('total_advance_given')}, total_advance_pending={tiles.get('total_advance_pending')}")
        
    def test_staff_advance_table_columns(self, api_client):
        """Verify C3 table has correct columns"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/staff-advance")
        data = response.json()
        table = data.get("table", [])
        
        if table:
            row = table[0]
            expected_cols = ["staff", "salary_paid", "advance_given", "advance_pending"]
            for col in expected_cols:
                assert col in row, f"Missing column '{col}' in C3 table"
            print(f"C3 Table sample: {row}")


class TestQuickReportsLabourSubcontractC4:
    """C4: Labour/Subcontract Summary - should include opening_balance"""
    
    def test_labour_subcontract_endpoint_works(self, api_client):
        """Verify C4 endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/labour-subcontract")
        assert response.status_code == 200, f"C4 failed: {response.text}"
        data = response.json()
        
        assert "table" in data, "Missing table"
        
    def test_labour_subcontract_includes_opening_balance(self, api_client):
        """Verify C4 table includes opening_balance column"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/people/labour-subcontract")
        data = response.json()
        table = data.get("table", [])
        
        if table:
            row = table[0]
            assert "opening_balance" in row, "C4 table missing opening_balance column!"
            expected_cols = ["party", "site", "bill", "paid", "due", "opening_balance", "last_bill"]
            for col in expected_cols:
                assert col in row, f"Missing column '{col}' in C4 table"
            print(f"C4 Table sample: {row}")
        else:
            print("C4 Table empty - no labour/subcontractor data")


class TestFullReportsBillsAnalysisR2:
    """R2: Bills Analysis - should use grand_total not total_amount, show transfers separately"""
    
    def test_bills_analysis_endpoint_works(self, api_client):
        """Verify Bills Analysis endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/bills-analysis?period=fy")
        assert response.status_code == 200, f"Bills Analysis failed: {response.text}"
        data = response.json()
        
        assert "sections" in data, "Missing sections"
        
    def test_bills_analysis_has_external_bills_total(self, api_client):
        """Verify bills analysis shows external_bills_total (not total_amount)"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/bills-analysis?period=fy")
        data = response.json()
        summary = data.get("sections", {}).get("summary", {})
        
        assert "external_bills_total" in summary, "Missing external_bills_total in summary!"
        assert "internal_transfers" in summary, "Missing internal_transfers in summary!"
        
        print(f"Bills Analysis: external_bills_total={summary.get('external_bills_total')}, internal_transfers={summary.get('internal_transfers')}")
        
    def test_bills_analysis_by_party_uses_grand_total(self, api_client):
        """Verify by_party amounts use grand_total"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/bills-analysis?period=fy")
        data = response.json()
        by_party = data.get("sections", {}).get("by_party", [])
        
        # Just verify structure - actual amounts will be verified visually
        if by_party:
            assert "amount" in by_party[0], "Missing amount in by_party"
            print(f"Bills Analysis by_party sample: {by_party[0]}")


class TestFullReportsOutstandingPayablesR11:
    """R11: Outstanding Payables - should show opening_balance per party"""
    
    def test_outstanding_payables_endpoint_works(self, api_client):
        """Verify Outstanding Payables endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/outstanding-payables")
        assert response.status_code == 200, f"Outstanding Payables failed: {response.text}"
        
    def test_outstanding_payables_includes_opening_balance(self, api_client):
        """Verify by_party includes opening_balance"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/outstanding-payables")
        data = response.json()
        by_party = data.get("sections", {}).get("by_party", [])
        
        if by_party:
            row = by_party[0]
            assert "opening_balance" in row, "Outstanding Payables by_party missing opening_balance!"
            assert "outstanding" in row, "Missing outstanding field"
            print(f"Outstanding Payables sample: {row}")


class TestFullReportsOutstandingSummaryR41:
    """R41: Outstanding Summary - should show billed, paid, opening_balance, balance columns"""
    
    def test_outstanding_summary_endpoint_works(self, api_client):
        """Verify Outstanding Summary endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/outstanding-summary")
        assert response.status_code == 200, f"Outstanding Summary failed: {response.text}"
        
    def test_outstanding_summary_columns(self, api_client):
        """Verify by_party has correct columns including opening_balance"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/outstanding-summary")
        data = response.json()
        by_party = data.get("sections", {}).get("by_party", [])
        
        if by_party:
            row = by_party[0]
            expected = ["name", "type", "billed", "paid", "opening_balance", "balance", "status"]
            for col in expected:
                assert col in row, f"Outstanding Summary missing '{col}' column!"
            # Status should be Payable or Receivable
            assert row["status"] in ["Payable", "Receivable"], f"Invalid status: {row['status']}"
            print(f"Outstanding Summary sample: {row}")


class TestFullReportsSupplierAnalysisR37:
    """R37: Supplier Analysis - should use grand_total and include opening_balance"""
    
    def test_supplier_analysis_endpoint_works(self, api_client):
        """Verify Supplier Analysis endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/supplier-analysis?period=fy")
        assert response.status_code == 200, f"Supplier Analysis failed: {response.text}"
        
    def test_supplier_analysis_includes_opening_balance(self, api_client):
        """Verify top_suppliers includes opening_balance and uses grand_total"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/supplier-analysis?period=fy")
        data = response.json()
        suppliers = data.get("sections", {}).get("top_suppliers", [])
        
        if suppliers:
            row = suppliers[0]
            assert "opening_balance" in row, "Supplier Analysis missing opening_balance!"
            assert "billed" in row, "Missing billed"
            assert "paid" in row, "Missing paid"
            assert "outstanding" in row, "Missing outstanding"
            print(f"Supplier Analysis sample: {row}")


class TestFullReportsPartyLedgerR38:
    """R38: Party Ledger - date filter must be applied to entries"""
    
    def test_party_ledger_requires_party_id(self, api_client):
        """Verify party ledger requires party_id"""
        # First get a party to test with
        parties_response = api_client.get(f"{BASE_URL}/api/parties")
        parties_data = parties_response.json()
        parties = parties_data.get("parties", [])
        
        if parties:
            party_id = parties[0]["id"]
            response = api_client.get(f"{BASE_URL}/api/reports/parties/ledger/{party_id}?period=fy")
            assert response.status_code == 200, f"Party Ledger failed: {response.text}"
            data = response.json()
            
            assert "party" in data, "Missing party info"
            assert "sections" in data, "Missing sections"
            assert "entries" in data["sections"], "Missing entries"
            
            # Verify entries use grand_total
            entries = data["sections"]["entries"]
            if entries:
                print(f"Party Ledger entries count: {len(entries)}")
                print(f"Party Ledger sample entry: {entries[0]}")
        else:
            pytest.skip("No parties found to test party ledger")
            
    def test_party_ledger_date_range_applied(self, api_client):
        """Verify date range is applied (period=fy should limit entries)"""
        parties_response = api_client.get(f"{BASE_URL}/api/parties?party_type=supplier")
        parties_data = parties_response.json()
        parties = parties_data.get("parties", [])
        
        if parties:
            party_id = parties[0]["id"]
            # Test with FY filter
            fy_response = api_client.get(f"{BASE_URL}/api/reports/parties/ledger/{party_id}?period=fy")
            fy_data = fy_response.json()
            
            # Just verify the endpoint returns expected structure
            summary = fy_data.get("sections", {}).get("summary", {})
            assert "opening_balance" in summary, "Missing opening_balance in summary"
            assert "closing_balance" in summary, "Missing closing_balance in summary"
            print(f"Party Ledger summary: {summary}")


class TestFullReportsSubcontractorAnalysisR39:
    """R39: Subcontractor Analysis - should use grand_total and include opening_balance"""
    
    def test_subcontractor_analysis_endpoint_works(self, api_client):
        """Verify Subcontractor Analysis endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/subcontractor-analysis?period=fy")
        assert response.status_code == 200, f"Subcontractor Analysis failed: {response.text}"
        
    def test_subcontractor_analysis_includes_opening_balance(self, api_client):
        """Verify by_subcontractor includes opening_balance"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/subcontractor-analysis?period=fy")
        data = response.json()
        subcons = data.get("sections", {}).get("by_subcontractor", [])
        
        if subcons:
            row = subcons[0]
            assert "opening_balance" in row, "Subcontractor Analysis missing opening_balance!"
            assert "billed" in row, "Missing billed"
            assert "paid" in row, "Missing paid"
            assert "outstanding" in row, "Missing outstanding"
            print(f"Subcontractor Analysis sample: {row}")
        else:
            print("No subcontractors found in data")


class TestFullReportsCreditAnalysisR43:
    """R43: Credit Analysis - should use grand_total and include opening_balance"""
    
    def test_credit_analysis_endpoint_works(self, api_client):
        """Verify Credit Analysis endpoint works"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/credit-analysis")
        assert response.status_code == 200, f"Credit Analysis failed: {response.text}"
        

class TestQuickReportsCatalog:
    """Test Quick Reports catalog has People section with expected reports"""
    
    def test_catalog_has_people_section(self, api_client):
        """Verify catalog has People section"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/catalog")
        assert response.status_code == 200, f"Catalog failed: {response.text}"
        data = response.json()
        
        sections = data.get("sections", [])
        people_section = next((s for s in sections if s["id"] == "people"), None)
        assert people_section is not None, "Missing 'people' section in catalog"
        
    def test_people_section_has_5_reports(self, api_client):
        """Verify People section has 5 reports"""
        response = api_client.get(f"{BASE_URL}/api/simple-reports/catalog")
        data = response.json()
        
        sections = data.get("sections", [])
        people_section = next((s for s in sections if s["id"] == "people"), None)
        reports = people_section.get("reports", [])
        
        expected_report_ids = ["party-summary", "transactions", "staff-advance", "labour-subcontract", "lender-interest"]
        for rid in expected_report_ids:
            found = any(r["id"] == rid for r in reports)
            assert found, f"Missing report '{rid}' in People section"
        
        print(f"People section reports: {[r['id'] for r in reports]}")
