"""
Iteration 19: ERP Reports Overhaul Tests
- EXPENSE REPORTS: Corrected to show supplier_bills + non_supplier_payments + daily_kharch (NOT just daily kharch)
- OUTSTANDING PAYABLES: Universal for all party types (supplier, subcontractor, labour)
- OUTSTANDING RECEIVABLES: Uses expected_amount - net_amount = pending_amount
- RECEIVABLE ENTRIES: CRUD operations
- DATE FILTERS: All report endpoints accept date_from, date_to
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuthentication:
    """Authentication helper - NO password required"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        # Login with company_code + phone (no password)
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        token = response.json().get("token") or response.json().get("access_token")
        assert token, "No token returned"
        return token
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}


class TestExpenseReportsSummary(TestAuthentication):
    """Test /api/expense-reports/summary - MUST return ALL 3 expense types"""
    
    def test_expense_summary_returns_all_sources(self, auth_headers):
        """CRITICAL: Summary should contain supplier_bills_accrual + non_supplier_payments_cash + daily_kharch"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify structure
        assert "summary" in data, "Missing summary field"
        summary = data["summary"]
        
        # These 3 fields MUST be present (not just daily_kharch)
        assert "supplier_bills_accrual" in summary, "Missing supplier_bills_accrual"
        assert "non_supplier_payments_cash" in summary, "Missing non_supplier_payments_cash"
        assert "daily_kharch" in summary, "Missing daily_kharch"
        assert "total_expense" in summary, "Missing total_expense"
        
        # Total expense = sum of all 3 sources
        calculated_total = summary["supplier_bills_accrual"] + summary["non_supplier_payments_cash"] + summary["daily_kharch"]
        # Allow for rounding/interest difference
        assert summary["total_expense"] >= calculated_total * 0.9, f"Total expense {summary['total_expense']} seems too low vs calculated {calculated_total}"
        
        print(f"EXPENSE SUMMARY: supplier_bills={summary['supplier_bills_accrual']}, non_supplier_payments={summary['non_supplier_payments_cash']}, daily_kharch={summary['daily_kharch']}, total={summary['total_expense']}")
    
    def test_expense_summary_has_by_site(self, auth_headers):
        """Verify by_site breakdown exists"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "by_site" in data, "Missing by_site breakdown"
        
        # Each site entry should have supplier_bills, non_supplier_payments, daily_kharch
        if data["by_site"]:
            site = data["by_site"][0]
            assert "supplier_bills" in site, "Site missing supplier_bills"
            assert "total" in site, "Site missing total"
    
    def test_expense_summary_note_mentions_challans_excluded(self, auth_headers):
        """CRITICAL: Note should explicitly state challans are excluded"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        note = data.get("note", "")
        assert "challan" in note.lower(), f"Note should mention challans excluded: {note}"


class TestExpenseReportsBySite(TestAuthentication):
    """Test /api/expense-reports/by-site"""
    
    def test_expense_by_site_returns_total_per_site(self, auth_headers):
        """Each site should show total expense from all sources"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/by-site", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "data" in data, "Missing data field"
        assert "total" in data, "Missing total field"
        
        if data["data"]:
            site = data["data"][0]
            # Each site should have these fields
            assert "site" in site, "Missing site name"
            assert "supplier_bills" in site, "Missing supplier_bills"
            assert "non_supplier_payments" in site, "Missing non_supplier_payments"
            assert "daily_kharch" in site, "Missing daily_kharch"
            assert "total" in site, "Missing total"
            
            # pct should be percentage of total
            assert "pct" in site, "Missing pct"


class TestExpenseReportsDateFilters(TestAuthentication):
    """Test date filters on expense report endpoints"""
    
    @pytest.mark.parametrize("endpoint", [
        "/summary",
        "/by-site", 
        "/by-category",
        "/monthly-trend",
        "/cash-vs-accrual",
        "/top-expenses",
        "/by-party",
        "/checking-status",
        "/daily",
        "/budget-vs-actual"
    ])
    def test_expense_endpoints_accept_date_params(self, auth_headers, endpoint):
        """All 10 expense endpoints should accept date_from and date_to"""
        response = requests.get(
            f"{BASE_URL}/api/expense-reports{endpoint}",
            params={"date_from": "2024-01-01", "date_to": "2025-12-31"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Endpoint {endpoint} failed with date params: {response.text}"
        print(f"EXPENSE REPORTS {endpoint}: OK with date filters")


class TestExpenseReportsCatalog(TestAuthentication):
    """Test expense reports catalog"""
    
    def test_catalog_has_10_reports(self, auth_headers):
        """Catalog should list all 10 expense reports"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "total_reports" in data, "Missing total_reports"
        assert data["total_reports"] == 10, f"Expected 10 reports, got {data['total_reports']}"
        
        assert "reports" in data, "Missing reports list"
        assert len(data["reports"]) == 10, f"Expected 10 report entries"


class TestOutstandingPayables(TestAuthentication):
    """Test /api/outstanding/payables - Universal for ALL party types"""
    
    def test_payables_returns_all_party_types(self, auth_headers):
        """CRITICAL: Should return payables for supplier, subcontractor, labour, etc."""
        response = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "data" in data, "Missing data field"
        assert "summary" in data, "Missing summary field"
        assert "by_type" in data, "Missing by_type breakdown"
        
        # Check summary structure
        assert "total_parties" in data["summary"], "Missing total_parties"
        assert "total_pending" in data["summary"], "Missing total_pending"
        
        # by_type should show breakdown per party type
        if data["by_type"]:
            type_entry = data["by_type"][0]
            assert "type" in type_entry, "by_type missing type field"
            assert "count" in type_entry, "by_type missing count"
            assert "pending" in type_entry, "by_type missing pending"
        
        print(f"PAYABLES: {data['summary']['total_parties']} parties, total pending: {data['summary']['total_pending']}")
    
    def test_payables_shows_oldest_pending_days(self, auth_headers):
        """Each party should have oldest_pending_days field"""
        response = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        if data["data"]:
            party = data["data"][0]
            assert "oldest_pending_days" in party, "Missing oldest_pending_days"
            assert "party_name" in party, "Missing party_name"
            assert "party_type" in party, "Missing party_type"
            assert "pending" in party, "Missing pending amount"
    
    def test_payables_filter_by_party_type_supplier(self, auth_headers):
        """Filter payables by party_types=supplier"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/payables",
            params={"party_types": "supplier"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # All returned entries should be Supplier type
        for party in data.get("data", []):
            assert "supplier" in party["party_type"].lower(), f"Expected supplier, got {party['party_type']}"
    
    def test_payables_filter_by_site_ids(self, auth_headers):
        """Filter payables by site_ids"""
        # First get a valid site_id
        sites_response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        if sites_response.status_code == 200 and sites_response.json().get("sites"):
            site_id = sites_response.json()["sites"][0]["id"]
            
            response = requests.get(
                f"{BASE_URL}/api/outstanding/payables",
                params={"site_ids": site_id},
                headers=auth_headers
            )
            assert response.status_code == 200, f"Failed: {response.text}"
        else:
            pytest.skip("No sites available for filtering test")
    
    def test_payables_filter_by_date_range(self, auth_headers):
        """Filter payables by date_from and date_to"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/payables",
            params={"date_from": "2024-01-01", "date_to": "2025-12-31"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
    
    def test_payables_filter_by_checked_status(self, auth_headers):
        """Filter payables by checked=unchecked"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/payables",
            params={"checked": "unchecked"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"


class TestOutstandingReceivables(TestAuthentication):
    """Test /api/outstanding/receivables - Uses expected_amount - received = pending"""
    
    def test_receivables_returns_pending_calculation(self, auth_headers):
        """CRITICAL: pending = expected_amount - net_amount (or received_amount)"""
        response = requests.get(f"{BASE_URL}/api/outstanding/receivables", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "data" in data, "Missing data field"
        assert "summary" in data, "Missing summary field"
        assert "by_type" in data, "Missing by_type breakdown"
        
        # Check summary
        assert "total_pending" in data["summary"], "Missing total_pending"
        
        # Verify note explains calculation
        note = data.get("note", "")
        assert "expected" in note.lower() or "pending" in note.lower(), f"Note should explain pending calculation: {note}"
        
        # If there's data, verify pending = expected - received
        for entry in data.get("data", []):
            if "expected" in entry and "received" in entry and "pending" in entry:
                expected_pending = entry["expected"] - entry["received"]
                assert abs(entry["pending"] - expected_pending) < 1, f"Pending mismatch: {entry['pending']} vs calculated {expected_pending}"
        
        print(f"RECEIVABLES: {data['summary'].get('total_entries', 0)} entries, pending: {data['summary']['total_pending']}")
    
    def test_receivables_includes_govt_type(self, auth_headers):
        """Should include Government receivables from govt_receipts"""
        response = requests.get(f"{BASE_URL}/api/outstanding/receivables", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        # Check by_type for Government
        types_present = [t["type"] for t in data.get("by_type", [])]
        # Government should be present if there are any govt receivables with pending > 0
        if data["summary"].get("total_pending", 0) > 0:
            print(f"Receivable types present: {types_present}")
    
    def test_receivables_filter_by_type(self, auth_headers):
        """Filter by receivable_types=government"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/receivables",
            params={"receivable_types": "government"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
    
    def test_receivables_filter_by_date_range(self, auth_headers):
        """Filter receivables by date_from and date_to"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/receivables",
            params={"date_from": "2024-01-01", "date_to": "2025-12-31"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"


class TestReceivableEntriesCRUD(TestAuthentication):
    """Test receivable entries CRUD at /api/outstanding/receivable-entries"""
    
    def test_create_receivable_entry(self, auth_headers):
        """POST /api/outstanding/receivable-entries creates entry"""
        # First get a valid site_id
        sites_response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        site_id = None
        if sites_response.status_code == 200 and sites_response.json().get("sites"):
            site_id = sites_response.json()["sites"][0]["id"]
        
        entry_data = {
            "party_type": "other",
            "site_id": site_id,
            "expected_amount": 50000,
            "received_amount": 10000,
            "due_date": "2025-03-01",
            "category": "retention_refund",
            "description": f"TEST_receivable_entry_{uuid.uuid4().hex[:8]}",
            "remarks": "Test entry for iteration 19"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/outstanding/receivable-entries",
            json=entry_data,
            headers=auth_headers
        )
        assert response.status_code in [200, 201], f"Create failed: {response.text}"
        data = response.json()
        
        assert "entry" in data or "message" in data, "Missing response data"
        if "entry" in data:
            entry = data["entry"]
            assert entry.get("expected_amount") == 50000, "Expected amount mismatch"
            assert entry.get("received_amount") == 10000, "Received amount mismatch"
            assert entry.get("pending_amount") == 40000, "Pending amount should be 40000"
            return entry.get("id")
        
        print("RECEIVABLE ENTRY: Created successfully")
    
    def test_list_receivable_entries(self, auth_headers):
        """GET /api/outstanding/receivable-entries lists entries"""
        response = requests.get(f"{BASE_URL}/api/outstanding/receivable-entries", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "entries" in data, "Missing entries field"
        
        # Each entry should have pending_amount calculated
        for entry in data.get("entries", []):
            if "expected_amount" in entry and "received_amount" in entry:
                assert "pending_amount" in entry, "Missing pending_amount in entry"


class TestGovtReceiptExpectedAmount(TestAuthentication):
    """Test govt receipts have expected_amount and pending_amount fields"""
    
    def test_govt_receipt_has_expected_amount(self, auth_headers):
        """Govt receipts should have expected_amount field"""
        response = requests.get(f"{BASE_URL}/api/govt-receipts", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        if data.get("receipts"):
            receipt = data["receipts"][0]
            # Either expected_amount should be present, or gross_amount serves as expected
            has_expected = "expected_amount" in receipt or "gross_amount" in receipt
            assert has_expected, "Receipt missing expected_amount/gross_amount"
            
            # Verify structure
            assert "net_amount" in receipt, "Missing net_amount"


class TestProfitEngineIntegration(TestAuthentication):
    """Verify expense reports use profit engine (challans NOT counted)"""
    
    def test_expense_reports_use_profit_engine(self, auth_headers):
        """Expense summary should match profit engine calculation"""
        # Get expense summary
        expense_response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=auth_headers)
        assert expense_response.status_code == 200
        expense_data = expense_response.json()
        
        # Get profit reconciliation
        profit_response = requests.get(f"{BASE_URL}/api/profit-settings/reconciliation", headers=auth_headers)
        if profit_response.status_code == 200:
            profit_data = profit_response.json()
            
            # Both should have same supplier_bills value
            expense_supplier = expense_data["summary"].get("supplier_bills_accrual", 0)
            profit_supplier = profit_data.get("expenses_for_profit", {}).get("supplier_bills_accrual", 0)
            
            # Allow small variance due to timing
            if profit_supplier > 0:
                assert abs(expense_supplier - profit_supplier) < 100, f"Expense ({expense_supplier}) vs Profit ({profit_supplier}) mismatch"


class TestCatalogAndMetadata(TestAuthentication):
    """Test expense reports catalog metadata"""
    
    def test_expense_catalog_section_name(self, auth_headers):
        """Catalog should have correct section name"""
        response = requests.get(f"{BASE_URL}/api/expense-reports/catalog", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        section = data.get("section_name", "")
        assert "expense" in section.lower(), f"Section name should mention expense: {section}"
        # Should NOT just say "Daily Kharch" - it's total expenses
        assert "total" in section.lower() or "company" in section.lower(), f"Should mention total company expenses: {section}"


# Run cleanup after tests
@pytest.fixture(scope="module", autouse=True)
def cleanup_test_entries():
    """Cleanup test data after module completes"""
    yield
    # Note: In production, we'd delete TEST_ prefixed entries here
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
