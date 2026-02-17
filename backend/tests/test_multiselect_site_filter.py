"""
Test MultiSelect Site Filter - Iteration 33
Tests that backend APIs accept comma-separated site_id for multi-site filtering
Also tests single site filtering for backwards compatibility
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestMultiSelectSiteFilter:
    """Test multi-site filtering on Bills, Challans, Payments, Expenses, GovtReceipts endpoints"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Login with company 5524, phone 7004186276"""
        response = requests.post(f"{BASE_URL}/api/auth/company-login", json={
            "company_code": "5524",
            "phone": "7004186276"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "No access_token in response"
        return data["access_token"]
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        """Auth headers for requests"""
        return {"Authorization": f"Bearer {auth_token}"}
    
    @pytest.fixture(scope="class")
    def site_ids(self, auth_headers):
        """Get all site IDs for company 5524"""
        response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        assert response.status_code == 200, f"Failed to get sites: {response.text}"
        sites = response.json().get("sites", [])
        assert len(sites) >= 2, "Need at least 2 sites for multi-select test"
        print(f"Found {len(sites)} sites: {[s['name'] for s in sites]}")
        return [s["id"] for s in sites]

    # ═══ BILLS ENDPOINT TESTS ═══
    
    def test_bills_no_filter_returns_all(self, auth_headers):
        """GET /api/bills without site_id returns all bills"""
        response = requests.get(f"{BASE_URL}/api/bills", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "bills" in data
        assert "total" in data
        print(f"Bills without filter: {data['total']} total")
        return data['total']
    
    def test_bills_single_site_filter(self, auth_headers, site_ids):
        """GET /api/bills with single site_id filters correctly"""
        single_site = site_ids[0]
        response = requests.get(f"{BASE_URL}/api/bills?site_id={single_site}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        bills = data.get("bills", [])
        # Verify all bills belong to the filtered site
        for bill in bills:
            assert bill.get("site_id") == single_site, f"Bill {bill.get('bill_no')} has wrong site_id"
        print(f"Bills for single site {single_site[:8]}...: {len(bills)} bills")
    
    def test_bills_multi_site_filter_comma_separated(self, auth_headers, site_ids):
        """GET /api/bills with comma-separated site_id filters correctly"""
        if len(site_ids) < 2:
            pytest.skip("Need 2+ sites for multi-select test")
        
        multi_sites = ",".join(site_ids[:2])  # First 2 sites
        response = requests.get(f"{BASE_URL}/api/bills?site_id={multi_sites}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        bills = data.get("bills", [])
        allowed_sites = set(site_ids[:2])
        # Verify all bills belong to one of the filtered sites
        for bill in bills:
            assert bill.get("site_id") in allowed_sites, f"Bill {bill.get('bill_no')} has unexpected site_id"
        print(f"Bills for {len(allowed_sites)} sites: {len(bills)} bills")

    # ═══ CHALLANS ENDPOINT TESTS ═══
    
    def test_challans_no_filter_returns_all(self, auth_headers):
        """GET /api/challans without site_id returns all challans"""
        response = requests.get(f"{BASE_URL}/api/challans", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "challans" in data
        print(f"Challans without filter: {data['total']} total")
    
    def test_challans_single_site_filter(self, auth_headers, site_ids):
        """GET /api/challans with single site_id filters correctly"""
        single_site = site_ids[0]
        response = requests.get(f"{BASE_URL}/api/challans?site_id={single_site}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        challans = data.get("challans", [])
        for challan in challans:
            assert challan.get("site_id") == single_site, f"Challan {challan.get('challan_no')} has wrong site_id"
        print(f"Challans for single site: {len(challans)} challans")
    
    def test_challans_multi_site_filter_comma_separated(self, auth_headers, site_ids):
        """GET /api/challans with comma-separated site_id filters correctly"""
        if len(site_ids) < 2:
            pytest.skip("Need 2+ sites for multi-select test")
        
        multi_sites = ",".join(site_ids[:2])
        response = requests.get(f"{BASE_URL}/api/challans?site_id={multi_sites}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        challans = data.get("challans", [])
        allowed_sites = set(site_ids[:2])
        for challan in challans:
            assert challan.get("site_id") in allowed_sites, f"Challan {challan.get('challan_no')} has unexpected site_id"
        print(f"Challans for {len(allowed_sites)} sites: {len(challans)} challans")

    # ═══ PAYMENTS ENDPOINT TESTS ═══
    
    def test_payments_no_filter_returns_all(self, auth_headers):
        """GET /api/payments without site_id returns all payments"""
        response = requests.get(f"{BASE_URL}/api/payments", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "payments" in data
        print(f"Payments without filter: {data['total']} total")
    
    def test_payments_single_site_filter(self, auth_headers, site_ids):
        """GET /api/payments with single site_id filters correctly"""
        single_site = site_ids[0]
        response = requests.get(f"{BASE_URL}/api/payments?site_id={single_site}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        payments = data.get("payments", [])
        for payment in payments:
            assert payment.get("site_id") == single_site, f"Payment {payment.get('payment_no')} has wrong site_id"
        print(f"Payments for single site: {len(payments)} payments")
    
    def test_payments_multi_site_filter_comma_separated(self, auth_headers, site_ids):
        """GET /api/payments with comma-separated site_id filters correctly"""
        if len(site_ids) < 2:
            pytest.skip("Need 2+ sites for multi-select test")
        
        multi_sites = ",".join(site_ids[:2])
        response = requests.get(f"{BASE_URL}/api/payments?site_id={multi_sites}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        payments = data.get("payments", [])
        allowed_sites = set(site_ids[:2])
        for payment in payments:
            assert payment.get("site_id") in allowed_sites, f"Payment {payment.get('payment_no')} has unexpected site_id"
        print(f"Payments for {len(allowed_sites)} sites: {len(payments)} payments")

    # ═══ EXPENSES ENDPOINT TESTS ═══
    
    def test_expenses_no_filter_returns_all(self, auth_headers):
        """GET /api/expenses without site_id returns all expenses"""
        response = requests.get(f"{BASE_URL}/api/expenses", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "expenses" in data
        print(f"Expenses without filter: {data['total']} total")
    
    def test_expenses_single_site_filter(self, auth_headers, site_ids):
        """GET /api/expenses with single site_id filters correctly"""
        single_site = site_ids[0]
        response = requests.get(f"{BASE_URL}/api/expenses?site_id={single_site}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        expenses = data.get("expenses", [])
        for expense in expenses:
            assert expense.get("site_id") == single_site, f"Expense {expense.get('expense_no')} has wrong site_id"
        print(f"Expenses for single site: {len(expenses)} expenses")
    
    def test_expenses_multi_site_filter_comma_separated(self, auth_headers, site_ids):
        """GET /api/expenses with comma-separated site_id filters correctly"""
        if len(site_ids) < 2:
            pytest.skip("Need 2+ sites for multi-select test")
        
        multi_sites = ",".join(site_ids[:2])
        response = requests.get(f"{BASE_URL}/api/expenses?site_id={multi_sites}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        expenses = data.get("expenses", [])
        allowed_sites = set(site_ids[:2])
        for expense in expenses:
            assert expense.get("site_id") in allowed_sites, f"Expense {expense.get('expense_no')} has unexpected site_id"
        print(f"Expenses for {len(allowed_sites)} sites: {len(expenses)} expenses")

    # ═══ GOVT RECEIPTS ENDPOINT TESTS ═══
    
    def test_govt_receipts_no_filter_returns_all(self, auth_headers):
        """GET /api/govt-receipts without site_id returns all receipts"""
        response = requests.get(f"{BASE_URL}/api/govt-receipts", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "receipts" in data
        print(f"Govt Receipts without filter: {data['total']} total")
    
    def test_govt_receipts_single_site_filter(self, auth_headers, site_ids):
        """GET /api/govt-receipts with single site_id filters correctly"""
        single_site = site_ids[0]
        response = requests.get(f"{BASE_URL}/api/govt-receipts?site_id={single_site}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        receipts = data.get("receipts", [])
        for receipt in receipts:
            assert receipt.get("site_id") == single_site, f"Receipt {receipt.get('receipt_no')} has wrong site_id"
        print(f"Govt Receipts for single site: {len(receipts)} receipts")
    
    def test_govt_receipts_multi_site_filter_comma_separated(self, auth_headers, site_ids):
        """GET /api/govt-receipts with comma-separated site_id filters correctly"""
        if len(site_ids) < 2:
            pytest.skip("Need 2+ sites for multi-select test")
        
        multi_sites = ",".join(site_ids[:2])
        response = requests.get(f"{BASE_URL}/api/govt-receipts?site_id={multi_sites}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        receipts = data.get("receipts", [])
        allowed_sites = set(site_ids[:2])
        for receipt in receipts:
            assert receipt.get("site_id") in allowed_sites, f"Receipt {receipt.get('receipt_no')} has unexpected site_id"
        print(f"Govt Receipts for {len(allowed_sites)} sites: {len(receipts)} receipts")

    # ═══ EDGE CASE TESTS ═══
    
    def test_empty_site_id_returns_all(self, auth_headers):
        """GET /api/bills with empty site_id returns all bills"""
        response = requests.get(f"{BASE_URL}/api/bills?site_id=", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        print(f"Bills with empty site_id: {data['total']} total")
    
    def test_invalid_site_id_returns_empty(self, auth_headers):
        """GET /api/bills with invalid site_id returns empty results"""
        response = requests.get(f"{BASE_URL}/api/bills?site_id=invalid-site-id-12345", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data.get("total", 0) == 0 or len(data.get("bills", [])) == 0, "Should return empty for invalid site"
        print(f"Bills with invalid site_id: {data.get('total', 0)} total (expected 0)")
    
    def test_mixed_valid_invalid_site_ids(self, auth_headers, site_ids):
        """GET /api/bills with mix of valid and invalid site_id still works"""
        mixed = f"{site_ids[0]},invalid-site-xyz"
        response = requests.get(f"{BASE_URL}/api/bills?site_id={mixed}", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        bills = data.get("bills", [])
        # Should only return bills for the valid site
        for bill in bills:
            assert bill.get("site_id") == site_ids[0], "Should only have bills from valid site"
        print(f"Bills with mixed valid/invalid: {len(bills)} bills")


class TestSalaryModuleNotAffected:
    """Verify salary module at /salary still works (no regressions)"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Login with company 5524, phone 7004186276"""
        response = requests.post(f"{BASE_URL}/api/auth/company-login", json={
            "company_code": "5524",
            "phone": "7004186276"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def auth_headers(self, auth_token):
        return {"Authorization": f"Bearer {auth_token}"}
    
    def test_salary_staff_list(self, auth_headers):
        """GET /api/salary-v2/staff works"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/staff", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "staff" in data
        print(f"Salary staff count: {len(data['staff'])}")
    
    def test_salary_slips_list(self, auth_headers):
        """GET /api/salary-v2/slips works"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/slips", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "slips" in data
        print(f"Salary slips count: {len(data['slips'])}")
    
    def test_salary_reports_catalog(self, auth_headers):
        """GET /api/salary-v2/reports/catalog works"""
        response = requests.get(f"{BASE_URL}/api/salary-v2/reports/catalog", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "reports" in data
        print(f"Salary reports count: {len(data['reports'])}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
