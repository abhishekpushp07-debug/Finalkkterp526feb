"""
Test suite for Expense Reports (10) and Inventory Reports (10) - Iteration 14
Tests both catalog endpoints and individual report endpoints with filters
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication for subsequent tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token using phone+company_code login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": "1234",
            "phone": "9876543210",
            "password": "password123"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in login response"
        return data["token"]


class TestExpenseReportsCatalog(TestAuth):
    """Test Expense Reports Catalog - should return 10 reports"""
    
    def test_expense_catalog_returns_10_reports(self, auth_token):
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/catalog", headers=headers)
        
        assert response.status_code == 200, f"Catalog failed: {response.text}"
        data = response.json()
        
        # Verify structure
        assert "total_reports" in data, "Missing total_reports field"
        assert "reports" in data, "Missing reports field"
        assert data["total_reports"] == 10, f"Expected 10 reports, got {data['total_reports']}"
        assert len(data["reports"]) == 10, f"Expected 10 report items, got {len(data['reports'])}"
        
        # Verify each report has required fields
        for rpt in data["reports"]:
            assert "id" in rpt, "Report missing id"
            assert "name" in rpt, "Report missing name"
            assert "endpoint" in rpt, "Report missing endpoint"
            assert "description" in rpt, "Report missing description"
        
        print(f"✓ Expense catalog returns 10 reports: {[r['name'] for r in data['reports']]}")


class TestExpenseReportsEndpoints(TestAuth):
    """Test individual expense report endpoints"""
    
    def test_expense_summary(self, auth_token):
        """Report 1: Expense Summary"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=headers)
        
        assert response.status_code == 200, f"Summary failed: {response.text}"
        data = response.json()
        
        # Verify expected fields
        assert "report_name" in data, "Missing report_name"
        assert data["report_name"] == "Expense Summary"
        assert "summary" in data, "Missing summary object"
        assert "by_category" in data, "Missing by_category"
        assert "by_site" in data, "Missing by_site"
        
        # Verify summary structure
        summary = data["summary"]
        assert "total_expenses" in summary, "Missing total_expenses"
        assert "total_amount" in summary, "Missing total_amount"
        assert "avg_expense" in summary, "Missing avg_expense"
        assert "cash" in summary, "Missing cash"
        assert "bank" in summary, "Missing bank"
        
        print(f"✓ Expense Summary: {summary['total_expenses']} expenses, total amount: {summary['total_amount']}")
    
    def test_expense_by_category(self, auth_token):
        """Report 2: Category-wise Breakdown"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/by-category", headers=headers)
        
        assert response.status_code == 200, f"By-category failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Category-wise Expense Breakdown"
        assert "data" in data
        assert "total" in data
        
        print(f"✓ Expense by Category: {len(data['data'])} categories, total: {data['total']}")
    
    def test_expense_monthly_trend(self, auth_token):
        """Report 4: Monthly Trend"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/monthly-trend", headers=headers)
        
        assert response.status_code == 200, f"Monthly trend failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Monthly Expense Trend"
        assert "data" in data
        assert "total" in data
        
        print(f"✓ Monthly Trend: {len(data['data'])} months")
    
    def test_expense_top_expenses(self, auth_token):
        """Report 6: Top Expenses"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/top-expenses", headers=headers)
        
        assert response.status_code == 200, f"Top expenses failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Top Expenses"
        assert "data" in data
        
        print(f"✓ Top Expenses: {len(data['data'])} items")
    
    def test_expense_checking_status(self, auth_token):
        """Report 7: Checking Status"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/expense-reports/checking-status", headers=headers)
        
        assert response.status_code == 200, f"Checking status failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Expense Checking Status"
        assert "summary" in data
        
        summary = data["summary"]
        assert "checked" in summary
        assert "unchecked" in summary
        assert "verification_rate" in summary
        
        print(f"✓ Checking Status: {summary['checked']['count']} checked, {summary['unchecked']['count']} unchecked")
    
    def test_expense_with_filters(self, auth_token):
        """Test expense reports with date filters"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        params = {
            "date_from": "2024-01-01",
            "date_to": "2025-12-31"
        }
        response = requests.get(f"{BASE_URL}/api/expense-reports/summary", headers=headers, params=params)
        
        assert response.status_code == 200, f"Filtered summary failed: {response.text}"
        data = response.json()
        assert "summary" in data
        
        print(f"✓ Expense Summary with date filters works")


class TestInventoryReportsCatalog(TestAuth):
    """Test Inventory Reports Catalog - should return 10 reports"""
    
    def test_inventory_catalog_returns_10_reports(self, auth_token):
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/catalog", headers=headers)
        
        assert response.status_code == 200, f"Catalog failed: {response.text}"
        data = response.json()
        
        # Verify structure
        assert "total_reports" in data, "Missing total_reports field"
        assert "reports" in data, "Missing reports field"
        assert data["total_reports"] == 10, f"Expected 10 reports, got {data['total_reports']}"
        assert len(data["reports"]) == 10, f"Expected 10 report items, got {len(data['reports'])}"
        
        # Verify each report has required fields
        for rpt in data["reports"]:
            assert "id" in rpt, "Report missing id"
            assert "name" in rpt, "Report missing name"
            assert "endpoint" in rpt, "Report missing endpoint"
            assert "description" in rpt, "Report missing description"
        
        print(f"✓ Inventory catalog returns 10 reports: {[r['name'] for r in data['reports']]}")


class TestInventoryReportsEndpoints(TestAuth):
    """Test individual inventory report endpoints"""
    
    def test_stock_valuation(self, auth_token):
        """Report 1: Stock Valuation"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/valuation", headers=headers)
        
        assert response.status_code == 200, f"Valuation failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Stock Valuation Report"
        assert "total_value" in data
        assert "total_items" in data
        assert "data" in data
        
        print(f"✓ Stock Valuation: {data['total_items']} items, value: {data['total_value']}")
    
    def test_stock_movement(self, auth_token):
        """Report 2: Stock Movement"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/movement", headers=headers)
        
        assert response.status_code == 200, f"Movement failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Stock Movement Register"
        assert "summary" in data
        assert "data" in data
        
        summary = data["summary"]
        assert "total_txns" in summary
        assert "inbound" in summary
        assert "outbound" in summary
        
        print(f"✓ Stock Movement: {summary['total_txns']} transactions, inbound: {summary['inbound']}, outbound: {summary['outbound']}")
    
    def test_low_stock_alert(self, auth_token):
        """Report 3: Low Stock Alert"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/low-stock", headers=headers)
        
        assert response.status_code == 200, f"Low stock failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Low Stock Alert"
        assert "summary" in data
        assert "low_stock_items" in data
        
        summary = data["summary"]
        assert "total_items" in summary
        assert "low_stock" in summary
        assert "zero_stock" in summary
        
        print(f"✓ Low Stock Alert: {summary['low_stock']} low, {summary['zero_stock']} zero stock")
    
    def test_stock_by_item(self, auth_token):
        """Report 4: Item-wise Summary"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/by-item", headers=headers)
        
        assert response.status_code == 200, f"By-item failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert data["report_name"] == "Item-wise Stock Summary"
        assert "total_items" in data
        assert "total_value" in data
        assert "data" in data
        
        print(f"✓ Item-wise Summary: {data['total_items']} items, value: {data['total_value']}")
    
    def test_dead_stock(self, auth_token):
        """Report 9: Dead Stock"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/inventory-reports/dead-stock", headers=headers)
        
        assert response.status_code == 200, f"Dead stock failed: {response.text}"
        data = response.json()
        
        assert "report_name" in data
        assert "Dead Stock" in data["report_name"]
        assert "summary" in data
        assert "data" in data
        
        summary = data["summary"]
        assert "dead_items" in summary
        assert "dead_value" in summary
        
        print(f"✓ Dead Stock: {summary['dead_items']} items, value: {summary['dead_value']}")
    
    def test_inventory_with_filters(self, auth_token):
        """Test inventory reports with date filters"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        params = {
            "date_from": "2024-01-01",
            "date_to": "2025-12-31"
        }
        response = requests.get(f"{BASE_URL}/api/inventory-reports/movement", headers=headers, params=params)
        
        assert response.status_code == 200, f"Filtered movement failed: {response.text}"
        data = response.json()
        assert "summary" in data
        
        print(f"✓ Stock Movement with date filters works")


class TestAllReportEndpointsRespond(TestAuth):
    """Quick health check that ALL endpoints respond with 200"""
    
    def test_all_expense_endpoints(self, auth_token):
        """Test all 10 expense report endpoints"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        endpoints = [
            "/summary", "/by-category", "/by-site", "/monthly-trend",
            "/cash-vs-bank", "/top-expenses", "/checking-status",
            "/by-party", "/daily", "/budget-vs-actual"
        ]
        
        failed = []
        for ep in endpoints:
            response = requests.get(f"{BASE_URL}/api/expense-reports{ep}", headers=headers)
            if response.status_code != 200:
                failed.append(f"{ep}: {response.status_code}")
        
        assert len(failed) == 0, f"Failed expense endpoints: {failed}"
        print(f"✓ All 10 expense report endpoints return 200")
    
    def test_all_inventory_endpoints(self, auth_token):
        """Test all 10 inventory report endpoints"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        endpoints = [
            "/valuation", "/movement", "/low-stock", "/by-item",
            "/by-site", "/rate-history", "/supplier-purchase",
            "/consumption", "/dead-stock", "/transfers"
        ]
        
        failed = []
        for ep in endpoints:
            response = requests.get(f"{BASE_URL}/api/inventory-reports{ep}", headers=headers)
            if response.status_code != 200:
                failed.append(f"{ep}: {response.status_code}")
        
        assert len(failed) == 0, f"Failed inventory endpoints: {failed}"
        print(f"✓ All 10 inventory report endpoints return 200")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
