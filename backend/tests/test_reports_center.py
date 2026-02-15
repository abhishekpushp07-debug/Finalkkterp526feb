"""
Test suite for Reports Center - 60 Comprehensive Reports
Tests all 5 sections: Financial, Inventory, Projects, Parties, Operations
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials
TEST_PHONE = "9876543210"
TEST_PASSWORD = "password123"
TEST_COMPANY_CODE = "1234"


class TestReportsCenterAuth:
    """Authentication setup for Reports Center tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": TEST_PHONE,
            "password": TEST_PASSWORD,
            "company_code": TEST_COMPANY_CODE
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "token" in data, "Token not in response"
        return data["token"]
    
    @pytest.fixture(scope="class")
    def api_client(self, auth_token):
        """Session with auth header"""
        session = requests.Session()
        session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Bearer {auth_token}"
        })
        return session


class TestReportsCatalog(TestReportsCenterAuth):
    """Test catalog endpoint - Report #0: Catalog"""
    
    def test_catalog_returns_60_reports(self, api_client):
        """Verify catalog returns all 60 reports in 5 sections"""
        response = api_client.get(f"{BASE_URL}/api/reports/catalog")
        assert response.status_code == 200, f"Catalog failed: {response.text}"
        
        data = response.json()
        assert "total_reports" in data
        assert data["total_reports"] == 60, f"Expected 60 reports, got {data['total_reports']}"
        
        assert "sections" in data
        assert len(data["sections"]) == 5, f"Expected 5 sections, got {len(data['sections'])}"
        
        # Verify each section has 12 reports
        section_ids = []
        for section in data["sections"]:
            section_ids.append(section["id"])
            assert len(section["reports"]) == 12, f"Section {section['id']} has {len(section['reports'])} reports, expected 12"
            
        # Verify section IDs
        expected_sections = ["financial", "inventory", "projects", "parties", "operations"]
        assert section_ids == expected_sections, f"Section IDs mismatch: {section_ids}"
        
        print(f"PASS: Catalog returns {data['total_reports']} reports in {len(data['sections'])} sections")


class TestFinancialReports(TestReportsCenterAuth):
    """Test Financial Reports (Reports #1-12)"""
    
    def test_report_1_financial_summary(self, api_client):
        """Report #1: Financial Summary Dashboard"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/summary", params={"period": "fy"})
        assert response.status_code == 200, f"Financial summary failed: {response.text}"
        
        data = response.json()
        assert "report_name" in data
        assert data["report_name"] == "Financial Summary Dashboard"
        assert "sections" in data
        
        # Verify key sections exist
        sections = data["sections"]
        assert "overview" in sections, "Missing overview section"
        assert "cash_flow" in sections, "Missing cash_flow section"
        assert "receivables" in sections, "Missing receivables section"
        assert "payables" in sections, "Missing payables section"
        assert "site_wise_pnl" in sections, "Missing site_wise_pnl section"
        assert "monthly_trend" in sections, "Missing monthly_trend section"
        assert "key_ratios" in sections, "Missing key_ratios section"
        
        # Verify overview has required fields
        overview = sections["overview"]
        assert "total_income" in overview
        assert "total_bills" in overview
        assert "total_expenses" in overview
        assert "gross_profit" in overview
        
        print(f"PASS: Financial Summary - Income: {overview.get('total_income', 0)}, Expenses: {overview.get('total_bills', 0)}")
    
    def test_report_2_bills_analysis(self, api_client):
        """Report #2: Bills Analysis"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/bills-analysis", params={"period": "fy"})
        assert response.status_code == 200, f"Bills analysis failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Bills Analysis Report"
        sections = data["sections"]
        
        assert "summary" in sections
        assert "by_type" in sections
        assert "by_party" in sections
        assert "by_site" in sections
        
        summary = sections["summary"]
        assert "total_bills" in summary
        assert "total_amount" in summary
        
        print(f"PASS: Bills Analysis - {summary.get('total_bills', 0)} bills worth {summary.get('total_amount', 0)}")
    
    def test_report_3_payments_analysis(self, api_client):
        """Report #3: Payments Analysis"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/payments-analysis", params={"period": "fy"})
        assert response.status_code == 200, f"Payments analysis failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Payments Analysis Report"
        sections = data["sections"]
        
        assert "summary" in sections
        assert "by_type" in sections
        assert "by_mode" in sections
        assert "by_party" in sections
        
        summary = sections["summary"]
        assert "total_payments" in summary
        assert "total_amount" in summary
        
        print(f"PASS: Payments Analysis - {summary.get('total_payments', 0)} payments worth {summary.get('total_amount', 0)}")
    
    def test_report_4_receipts_analysis(self, api_client):
        """Report #4: Government Receipts Analysis"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/receipts-analysis", params={"period": "fy"})
        assert response.status_code == 200, f"Receipts analysis failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Government Receipts Analysis"
        sections = data["sections"]
        
        assert "summary" in sections
        assert "deductions" in sections
        
        summary = sections["summary"]
        assert "total_receipts" in summary
        assert "gross_amount" in summary
        assert "net_amount" in summary
        
        deductions = sections["deductions"]
        assert "tds" in deductions
        assert "retention" in deductions
        
        print(f"PASS: Receipts Analysis - {summary.get('total_receipts', 0)} receipts, Net: {summary.get('net_amount', 0)}")
    
    def test_report_11_outstanding_payables(self, api_client):
        """Report #11: Outstanding Payables"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/outstanding-payables")
        assert response.status_code == 200, f"Outstanding payables failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Outstanding Payables"
        sections = data["sections"]
        
        assert "summary" in sections
        assert "by_party" in sections
        
        summary = sections["summary"]
        assert "total_parties" in summary
        assert "total_outstanding" in summary
        
        print(f"PASS: Outstanding Payables - {summary.get('total_parties', 0)} parties, Outstanding: {summary.get('total_outstanding', 0)}")


class TestInventoryReports(TestReportsCenterAuth):
    """Test Inventory Reports (Reports #13-24)"""
    
    def test_report_13_stock_summary(self, api_client):
        """Report #13: Stock Summary"""
        response = api_client.get(f"{BASE_URL}/api/reports/inventory/stock-summary")
        assert response.status_code == 200, f"Stock summary failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Stock Summary Report"
        sections = data["sections"]
        
        assert "overview" in sections
        assert "by_site" in sections
        
        overview = sections["overview"]
        assert "total_items" in overview
        assert "total_value" in overview
        
        print(f"PASS: Stock Summary - {overview.get('total_items', 0)} items, Value: {overview.get('total_value', 0)}")
    
    def test_report_14_movement_summary(self, api_client):
        """Report #14: Stock Movement Summary"""
        response = api_client.get(f"{BASE_URL}/api/reports/inventory/movement-summary", params={"period": "month"})
        assert response.status_code == 200, f"Movement summary failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Stock Movement Summary"
        
        print(f"PASS: Stock Movement Summary loaded")


class TestProjectReports(TestReportsCenterAuth):
    """Test Project & Site Reports (Reports #25-36)"""
    
    def test_report_25_project_overview(self, api_client):
        """Report #25: Project Overview Dashboard"""
        response = api_client.get(f"{BASE_URL}/api/reports/projects/overview")
        assert response.status_code == 200, f"Project overview failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Project Overview Dashboard"
        sections = data["sections"]
        
        assert "summary" in sections
        assert "projects" in sections
        
        summary = sections["summary"]
        assert "total_projects" in summary
        assert "active_sites" in summary
        
        print(f"PASS: Project Overview - {summary.get('total_projects', 0)} projects, {summary.get('active_sites', 0)} sites")


class TestPartyReports(TestReportsCenterAuth):
    """Test Party & Vendor Reports (Reports #37-48)"""
    
    def test_report_37_supplier_analysis(self, api_client):
        """Report #37: Supplier Analysis"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/supplier-analysis", params={"period": "fy"})
        assert response.status_code == 200, f"Supplier analysis failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Supplier Analysis"
        
        print(f"PASS: Supplier Analysis loaded")
    
    def test_report_41_outstanding_summary(self, api_client):
        """Report #41: Outstanding Summary"""
        response = api_client.get(f"{BASE_URL}/api/reports/parties/outstanding-summary")
        assert response.status_code == 200, f"Outstanding summary failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Outstanding Summary"
        
        print(f"PASS: Outstanding Summary loaded")


class TestOperationsReports(TestReportsCenterAuth):
    """Test Operations & Compliance Reports (Reports #49-60)"""
    
    def test_report_49_challan_register(self, api_client):
        """Report #49: Challan Register"""
        response = api_client.get(f"{BASE_URL}/api/reports/operations/challan-register", params={"period": "fy"})
        assert response.status_code == 200, f"Challan register failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Challan Register"
        sections = data["sections"]
        
        assert "summary" in sections
        
        summary = sections["summary"]
        assert "total_challans" in summary
        
        print(f"PASS: Challan Register - {summary.get('total_challans', 0)} challans")
    
    def test_report_50_checking_status(self, api_client):
        """Report #50: Checking Status"""
        response = api_client.get(f"{BASE_URL}/api/reports/operations/checking-status")
        assert response.status_code == 200, f"Checking status failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "Checking Status Report"
        sections = data["sections"]
        
        assert "by_type" in sections
        
        # Verify document types are present (can be dict or list)
        by_type = sections["by_type"]
        if isinstance(by_type, dict):
            # Document types tracked as a dictionary
            expected_types = ["challans", "bills", "payments", "expenses"]
            for doc_type in expected_types:
                assert doc_type in by_type, f"Missing document type: {doc_type}"
            print(f"PASS: Checking Status - {len(by_type)} document types tracked: {list(by_type.keys())}")
        else:
            print(f"PASS: Checking Status - {len(by_type)} document types tracked")
    
    def test_report_58_kpi_dashboard(self, api_client):
        """Report #58: KPI Dashboard"""
        response = api_client.get(f"{BASE_URL}/api/reports/operations/kpi-dashboard")
        assert response.status_code == 200, f"KPI dashboard failed: {response.text}"
        
        data = response.json()
        assert data["report_name"] == "KPI Dashboard"
        sections = data["sections"]
        
        assert "financial_kpis" in sections
        assert "operational_kpis" in sections
        
        print(f"PASS: KPI Dashboard loaded")


class TestReportFilters(TestReportsCenterAuth):
    """Test report filter parameters"""
    
    def test_period_filter_fy(self, api_client):
        """Test Financial Year period filter"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/summary", params={"period": "fy"})
        assert response.status_code == 200
        data = response.json()
        assert "period" in data
        assert "from" in data["period"]
        assert "to" in data["period"]
        print(f"PASS: FY filter works - {data['period']['from']} to {data['period']['to']}")
    
    def test_period_filter_month(self, api_client):
        """Test Month period filter"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/summary", params={"period": "month"})
        assert response.status_code == 200
        print("PASS: Month filter works")
    
    def test_period_filter_quarter(self, api_client):
        """Test Quarter period filter"""
        response = api_client.get(f"{BASE_URL}/api/reports/financial/summary", params={"period": "quarter"})
        assert response.status_code == 200
        print("PASS: Quarter filter works")


class TestReportExport(TestReportsCenterAuth):
    """Test report export functionality"""
    
    def test_export_excel(self, api_client):
        """Test Excel export"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/export/financial/bills-analysis",
            params={"format": "excel", "period": "fy"}
        )
        assert response.status_code == 200, f"Excel export failed: {response.text}"
        
        # Check content type for Excel
        content_type = response.headers.get("content-type", "")
        assert "application" in content_type or "spreadsheet" in content_type or "octet-stream" in content_type
        
        # Verify we got binary data
        assert len(response.content) > 0, "Export returned empty content"
        
        print(f"PASS: Excel export - {len(response.content)} bytes")
    
    def test_export_pdf(self, api_client):
        """Test PDF export"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/export/financial/payments-analysis",
            params={"format": "pdf", "period": "fy"}
        )
        assert response.status_code == 200, f"PDF export failed: {response.text}"
        
        # Verify we got binary data
        assert len(response.content) > 0, "Export returned empty content"
        
        print(f"PASS: PDF export - {len(response.content)} bytes")


class TestAuthRequirements(TestReportsCenterAuth):
    """Test that reports require authentication"""
    
    def test_catalog_requires_auth(self):
        """Catalog should require authentication"""
        response = requests.get(f"{BASE_URL}/api/reports/catalog")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Catalog requires authentication")
    
    def test_report_requires_auth(self):
        """Individual reports should require authentication"""
        response = requests.get(f"{BASE_URL}/api/reports/financial/summary")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Reports require authentication")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
