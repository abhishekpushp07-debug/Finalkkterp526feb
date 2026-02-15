"""
Backend API Tests for Iteration 3 Features:
- Dashboard Analytics API
- Items CRUD API
- Bank Accounts CRUD API
- Designations CRUD API
- Reports Excel Export API
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials
COMPANY_CODE = "1234"
PHONE = "9876543210"
PASSWORD = "password123"


class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["token"]
    
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["phone"] == PHONE


class TestDashboardAnalytics:
    """Dashboard Analytics API tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_dashboard_stats(self, auth_token):
        """Test dashboard stats endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "challans" in data
        assert "bills" in data
        assert "payments" in data
        assert "receipts" in data
        print(f"Dashboard stats: challans={data['challans']}, bills={data['bills']}")
    
    def test_dashboard_analytics(self, auth_token):
        """Test dashboard analytics endpoint with charts data"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/analytics",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        # Analytics should return monthly_trend, site_spending, party_distribution, expense_categories
        assert "monthly_trend" in data
        assert "site_spending" in data
        assert "party_distribution" in data
        assert "expense_categories" in data
        print(f"Analytics data: monthly_trend={len(data['monthly_trend'])} entries, site_spending={len(data['site_spending'])} sites")
    
    def test_dashboard_recent_activity(self, auth_token):
        """Test recent activity endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/recent-activity",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "activities" in data
        print(f"Recent activities: {len(data['activities'])} entries")


class TestItemsCRUD:
    """Items Master CRUD tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_get_items(self, auth_token):
        """Test get items list"""
        response = requests.get(
            f"{BASE_URL}/api/items",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) >= 15, "Should have at least 15 seeded items"
        print(f"Items count: {len(data['items'])}")
    
    def test_create_item(self, auth_token):
        """Test create new item"""
        item_data = {
            "name": "TEST_API_Sand Fine",
            "code": "TEST_SND001",
            "unit": "cum",
            "hsn_code": "25059000",
            "category": "Aggregates",
            "description": "Fine construction sand"
        }
        response = requests.post(
            f"{BASE_URL}/api/items",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=item_data
        )
        assert response.status_code == 200
        data = response.json()
        assert "item" in data
        assert data["item"]["name"] == item_data["name"]
        assert data["item"]["unit"] == item_data["unit"]
        print(f"Created item: {data['item']['name']} with id {data['item']['id']}")
        return data["item"]["id"]
    
    def test_update_item(self, auth_token):
        """Test update item"""
        # First create an item to update
        create_response = requests.post(
            f"{BASE_URL}/api/items",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": "TEST_API_Update_Item",
                "code": "TEST_UPD001",
                "unit": "nos",
                "category": "Other"
            }
        )
        assert create_response.status_code == 200
        item_id = create_response.json()["item"]["id"]
        
        # Update the item
        update_data = {
            "name": "TEST_API_Update_Item_Modified",
            "code": "TEST_UPD001",
            "unit": "kg",
            "hsn_code": "12345678",
            "category": "Steel"
        }
        response = requests.put(
            f"{BASE_URL}/api/items/{item_id}",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=update_data
        )
        assert response.status_code == 200
        print(f"Updated item {item_id}")
    
    def test_filter_items_by_category(self, auth_token):
        """Test filter items by category"""
        response = requests.get(
            f"{BASE_URL}/api/items?category=Cement",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        # All items should be in Cement category
        for item in data["items"]:
            assert item["category"] == "Cement"
        print(f"Filtered items in Cement category: {len(data['items'])}")


class TestBankAccountsCRUD:
    """Bank Accounts CRUD tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_get_bank_accounts(self, auth_token):
        """Test get bank accounts list"""
        response = requests.get(
            f"{BASE_URL}/api/bank-accounts",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "accounts" in data
        assert len(data["bank_accounts"]) >= 3, "Should have at least 3 seeded bank accounts"
        print(f"Bank accounts count: {len(data['bank_accounts'])}")
        # Verify bank account structure
        for bank in data["bank_accounts"]:
            assert "bank_name" in bank
            assert "account_no" in bank
            assert "ifsc_code" in bank
    
    def test_create_bank_account(self, auth_token):
        """Test create new bank account"""
        bank_data = {
            "bank_name": "TEST_API_Union Bank",
            "account_name": "Test Construction Account",
            "account_no": "9876543210001234",
            "ifsc_code": "UBIN0TEST01",
            "branch": "Test Branch",
            "opening_balance": 50000.00
        }
        response = requests.post(
            f"{BASE_URL}/api/bank-accounts",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=bank_data
        )
        assert response.status_code == 200
        data = response.json()
        assert "bank_account" in data
        assert data["bank_account"]["bank_name"] == bank_data["bank_name"]
        assert data["bank_account"]["account_no"] == bank_data["account_no"]
        print(f"Created bank account: {data['bank_account']['bank_name']} with id {data['bank_account']['id']}")
        return data["bank_account"]["id"]
    
    def test_update_bank_account(self, auth_token):
        """Test update bank account"""
        # First create a bank account to update
        create_response = requests.post(
            f"{BASE_URL}/api/bank-accounts",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "bank_name": "TEST_API_Update_Bank",
                "account_name": "Update Test Account",
                "account_no": "1111222233334444",
                "ifsc_code": "TEST0001234",
                "opening_balance": 10000.00
            }
        )
        assert create_response.status_code == 200
        account_id = create_response.json()["bank_account"]["id"]
        
        # Update the bank account
        update_data = {
            "bank_name": "TEST_API_Update_Bank_Modified",
            "account_name": "Update Test Account Modified",
            "account_no": "1111222233334444",
            "ifsc_code": "TEST0001234",
            "branch": "Updated Branch",
            "opening_balance": 25000.00
        }
        response = requests.put(
            f"{BASE_URL}/api/bank-accounts/{account_id}",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=update_data
        )
        assert response.status_code == 200
        print(f"Updated bank account {account_id}")


class TestDesignationsCRUD:
    """Designations Management CRUD tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_get_designations(self, auth_token):
        """Test get designations list"""
        response = requests.get(
            f"{BASE_URL}/api/designations",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "designations" in data
        assert len(data["designations"]) >= 7, "Should have at least 7 seeded designations"
        print(f"Designations count: {len(data['designations'])}")
        # Verify at least some have admin access
        admin_count = sum(1 for d in data["designations"] if d.get("is_admin"))
        print(f"Admin designations: {admin_count}")
    
    def test_get_permissions(self, auth_token):
        """Test get permissions list"""
        response = requests.get(
            f"{BASE_URL}/api/permissions",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "permissions" in data
        assert len(data["permissions"]) > 0, "Should have permissions defined"
        print(f"Permissions count: {len(data['permissions'])}")
    
    def test_create_designation(self, auth_token):
        """Test create new designation"""
        desig_data = {
            "name": "TEST_API_Accountant",
            "description": "API Test Accountant Role",
            "is_admin": False,
            "permissions": ["bill_view", "payment_view", "expense_view", "receipt_view"]
        }
        response = requests.post(
            f"{BASE_URL}/api/designations",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=desig_data
        )
        assert response.status_code == 200
        data = response.json()
        assert "designation" in data
        assert data["designation"]["name"] == desig_data["name"]
        assert data["designation"]["is_admin"] == False
        print(f"Created designation: {data['designation']['name']} with id {data['designation']['id']}")
        return data["designation"]["id"]
    
    def test_update_designation(self, auth_token):
        """Test update designation"""
        # First create a designation to update
        create_response = requests.post(
            f"{BASE_URL}/api/designations",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": "TEST_API_Update_Desig",
                "description": "Update Test",
                "is_admin": False,
                "permissions": []
            }
        )
        assert create_response.status_code == 200
        desig_id = create_response.json()["designation"]["id"]
        
        # Update the designation
        update_data = {
            "name": "TEST_API_Update_Desig_Modified",
            "description": "Updated Description",
            "is_admin": True,
            "permissions": ["challan_view", "challan_create"]
        }
        response = requests.put(
            f"{BASE_URL}/api/designations/{desig_id}",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=update_data
        )
        assert response.status_code == 200
        print(f"Updated designation {desig_id}")


class TestReportsExcelExport:
    """Reports Excel Export API tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_export_bill_register_excel(self, auth_token):
        """Test export bill register as Excel"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/excel?report_type=bill-register",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        # Check content type is Excel
        content_type = response.headers.get("content-type", "")
        assert "application/vnd.openxmlformats" in content_type or "application/octet-stream" in content_type
        # Check file has content
        assert len(response.content) > 0
        print(f"Bill Register Excel export size: {len(response.content)} bytes")
    
    def test_export_payment_register_excel(self, auth_token):
        """Test export payment register as Excel"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/excel?report_type=payment-register",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        content_type = response.headers.get("content-type", "")
        assert "application/vnd.openxmlformats" in content_type or "application/octet-stream" in content_type
        assert len(response.content) > 0
        print(f"Payment Register Excel export size: {len(response.content)} bytes")
    
    def test_export_dues_summary_excel(self, auth_token):
        """Test export dues summary as Excel"""
        response = requests.get(
            f"{BASE_URL}/api/reports/export/excel?report_type=dues-summary",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        content_type = response.headers.get("content-type", "")
        assert "application/vnd.openxmlformats" in content_type or "application/octet-stream" in content_type
        assert len(response.content) > 0
        print(f"Dues Summary Excel export size: {len(response.content)} bytes")


class TestReportsAPI:
    """Reports API tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE,
            "password": PASSWORD
        })
        return response.json()["token"]
    
    def test_dues_summary_report(self, auth_token):
        """Test dues summary report"""
        response = requests.get(
            f"{BASE_URL}/api/reports/dues-summary",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert r.status_code == 200
        assert "total_outstanding" in data
        print(f"Dues Summary: total_outstanding={data['total_outstanding']}, parties={len(data['data'])}")
    
    def test_bill_register_report(self, auth_token):
        """Test bill register report"""
        response = requests.get(
            f"{BASE_URL}/api/reports/bill-register",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert r.status_code == 200
        assert "count" in data
        assert "total_amount" in data
        print(f"Bill Register: count={data['count']}, total={data['total_amount']}")
    
    def test_payment_register_report(self, auth_token):
        """Test payment register report"""
        response = requests.get(
            f"{BASE_URL}/api/reports/payment-register",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert r.status_code == 200
        assert "count" in data
        assert "total_amount" in data
        print(f"Payment Register: count={data['count']}, total={data['total_amount']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
