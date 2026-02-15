"""
Comprehensive backend edge-case and validation tests
"""
import requests
import os
import pytest

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

def get_auth_headers():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "1234", "phone": "9876543210", "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['token']}"}

@pytest.fixture(scope="module")
def headers():
    return get_auth_headers()

# ===== Auth Edge Cases =====
class TestAuthEdgeCases:
    def test_login_wrong_code(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "9999", "phone": "9876543210", "password": "password123"})
        assert r.status_code == 401

    def test_login_wrong_password(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "1234", "phone": "9876543210", "password": "wrongpass"})
        assert r.status_code == 401

    def test_login_wrong_phone(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "1234", "phone": "0000000000", "password": "password123"})
        assert r.status_code == 401

    def test_no_auth_header(self):
        r = requests.get(f"{BASE_URL}/api/challans")
        assert r.status_code == 401

    def test_invalid_token(self):
        r = requests.get(f"{BASE_URL}/api/challans", headers={"Authorization": "Bearer invalid_token"})
        assert r.status_code == 401

    def test_auth_me(self, headers):
        r = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        assert r.status_code == 200
        assert r.json()["user"]["name"] == "Rajesh Sharma"

# ===== Validation Tests =====
class TestValidation:
    def test_create_bill_no_site(self, headers):
        r = requests.post(f"{BASE_URL}/api/bills", headers=headers, json={
            "bill_date": "2026-02-15", "bill_type": "supplier_bill", "site_id": "nonexistent",
            "party_id": "x", "party_type": "supplier", "line_items": [], "subtotal": 0, "tax_amount": 0, "total_amount": 0
        })
        assert r.status_code == 404

    def test_create_payment_no_bank_for_non_cash(self, headers):
        sites = requests.get(f"{BASE_URL}/api/sites", headers=headers).json()["sites"]
        parties = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers).json()["parties"]
        r = requests.post(f"{BASE_URL}/api/payments", headers=headers, json={
            "payment_date": "2026-02-15", "payment_type": "supplier_payment",
            "site_id": sites[0]["id"], "party_id": parties[0]["id"], "party_type": "supplier",
            "is_cash": False, "amount": 1000
        })
        assert r.status_code == 400
        assert "Bank account" in r.json()["detail"]

    def test_create_challan_nonexistent_site(self, headers):
        r = requests.post(f"{BASE_URL}/api/challans", headers=headers, json={
            "challan_date": "2026-02-15", "site_id": "nonexistent", "party_type": "supplier", "line_items": []
        })
        assert r.status_code == 404

    def test_convert_already_converted_challan(self, headers):
        challans = requests.get(f"{BASE_URL}/api/challans?status=converted&limit=1", headers=headers).json()["challans"]
        if challans:
            r = requests.post(f"{BASE_URL}/api/challans/{challans[0]['id']}/convert-to-bill", headers=headers)
            assert r.status_code == 400

    def test_create_loan_no_lender(self, headers):
        r = requests.post(f"{BASE_URL}/api/loans", headers=headers, json={
            "lender_party_id": "", "principal_amount": 100000, "interest_rate": 12, "start_date": "2026-01-01"
        })
        assert r.status_code == 400

    def test_get_nonexistent_challan(self, headers):
        r = requests.get(f"{BASE_URL}/api/challans/nonexistent-id", headers=headers)
        assert r.status_code == 404

    def test_get_nonexistent_bill(self, headers):
        r = requests.get(f"{BASE_URL}/api/bills/nonexistent-id", headers=headers)
        assert r.status_code == 404

    def test_get_nonexistent_expense(self, headers):
        r = requests.get(f"{BASE_URL}/api/expenses/nonexistent-id", headers=headers)
        assert r.status_code == 404

    def test_update_nonexistent_expense(self, headers):
        r = requests.put(f"{BASE_URL}/api/expenses/nonexistent-id", headers=headers, json={
            "expense_date": "2026-02-15", "site_id": "x", "category": "Test", "description": "test", "amount": 100
        })
        assert r.status_code == 404

# ===== Data Integrity Tests =====
class TestDataIntegrity:
    def test_challan_detail_has_all_fields(self, headers):
        challans = requests.get(f"{BASE_URL}/api/challans?limit=1", headers=headers).json()["challans"]
        assert len(challans) > 0
        detail = requests.get(f"{BASE_URL}/api/challans/{challans[0]['id']}", headers=headers).json()["challan"]
        assert "challan_no" in detail
        assert "challan_date" in detail
        assert "site_id" in detail
        assert "site_name" in detail
        assert "line_items" in detail
        assert "total_amount" in detail
        assert "status" in detail
        assert "checked_status" in detail

    def test_bill_detail_has_all_fields(self, headers):
        bills = requests.get(f"{BASE_URL}/api/bills?limit=1", headers=headers).json()["bills"]
        assert len(bills) > 0
        detail = requests.get(f"{BASE_URL}/api/bills/{bills[0]['id']}", headers=headers).json()["bill"]
        assert "bill_no" in detail
        assert "bill_date" in detail
        assert "bill_type" in detail
        assert "site_name" in detail
        assert "party_name" in detail
        assert "line_items" in detail
        assert "subtotal" in detail
        assert "tax_amount" in detail
        assert "total_amount" in detail

    def test_payment_detail_has_all_fields(self, headers):
        payments = requests.get(f"{BASE_URL}/api/payments?limit=1", headers=headers).json()["payments"]
        assert len(payments) > 0
        detail = requests.get(f"{BASE_URL}/api/payments/{payments[0]['id']}", headers=headers).json()["payment"]
        assert "payment_no" in detail
        assert "payment_date" in detail
        assert "amount" in detail
        assert "site_name" in detail
        assert "party_name" in detail

    def test_ledger_has_correct_structure(self, headers):
        parties = requests.get(f"{BASE_URL}/api/parties?party_type=supplier", headers=headers).json()["parties"]
        assert len(parties) > 0
        ledger = requests.get(f"{BASE_URL}/api/ledgers/{parties[0]['id']}", headers=headers).json()
        assert "party" in ledger
        assert "entries" in ledger
        assert "summary" in ledger
        assert "opening_balance" in ledger["summary"]
        assert "closing_balance" in ledger["summary"]
        assert "total_debit" in ledger["summary"]
        assert "total_credit" in ledger["summary"]

    def test_dashboard_stats_structure(self, headers):
        stats = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers).json()
        assert "challans" in stats
        assert "bills" in stats
        assert "payments" in stats
        assert "total_unchecked" in stats
        assert stats["challans"]["total"] >= 0
        assert stats["bills"]["total_amount"] >= 0

    def test_dashboard_analytics_structure(self, headers):
        analytics = requests.get(f"{BASE_URL}/api/dashboard/analytics", headers=headers).json()
        assert "site_spending" in analytics
        assert "monthly_trend" in analytics
        assert "expense_categories" in analytics
        assert "party_distribution" in analytics
        assert len(analytics["monthly_trend"]) == 6

# ===== Report Tests =====
class TestReportEndpoints:
    def test_all_report_types(self, headers):
        endpoints = [
            "/api/reports/dues-summary",
            "/api/reports/bill-register",
            "/api/reports/payment-register",
            "/api/reports/expense-register",
            "/api/reports/site-profit",
            "/api/reports/party-outstanding",
            "/api/reports/bank-book",
            "/api/reports/checking-summary",
            "/api/reports/challan-register",
        ]
        for ep in endpoints:
            r = requests.get(f"{BASE_URL}{ep}", headers=headers)
            assert r.status_code == 200, f"Failed: {ep} returned {r.status_code}"
            assert r.status_code == 200, f"Failed {ep}: {r.status_code}"

    def test_excel_export_all_types(self, headers):
        for rt in ["bill-register", "payment-register", "dues-summary"]:
            r = requests.get(f"{BASE_URL}/api/reports/export/excel?report_type={rt}", headers=headers)
            assert r.status_code == 200, f"Excel export failed for {rt}"
            assert "spreadsheet" in r.headers.get("content-type", "")

    def test_pdf_export_all_types(self, headers):
        for rt in ["bill-register", "payment-register", "dues-summary"]:
            r = requests.get(f"{BASE_URL}/api/reports/export/pdf?report_type={rt}", headers=headers)
            assert r.status_code == 200, f"PDF export failed for {rt}"
            assert "pdf" in r.headers.get("content-type", "")

# ===== CRUD Completeness =====
class TestCRUDCompleteness:
    def test_checking_verify_flow(self, headers):
        entries = requests.get(f"{BASE_URL}/api/checking/pending", headers=headers).json()["entries"]
        if entries:
            entry = entries[0]
            r = requests.post(f"{BASE_URL}/api/checking/{entry['_module']}/{entry['id']}/verify", headers=headers, json={
                "checked_status": "checked", "comment": "Test verification"
            })
            assert r.status_code == 200

    def test_challan_approve_flow(self, headers):
        challans = requests.get(f"{BASE_URL}/api/challans?status=submitted&limit=1", headers=headers).json()["challans"]
        if challans:
            r = requests.post(f"{BASE_URL}/api/challans/{challans[0]['id']}/approve", headers=headers)
            assert r.status_code == 200

    def test_pagination_works(self, headers):
        r = requests.get(f"{BASE_URL}/api/challans?page=1&limit=5", headers=headers).json()
        assert "challans" in r
        assert "total" in r
        assert "pages" in r
        assert r["limit"] == 5

    def test_filters_work(self, headers):
        r = requests.get(f"{BASE_URL}/api/bills?checked_status=unchecked", headers=headers).json()
        for b in r["bills"]:
            assert b["checked_status"] == "unchecked"

    def test_health_check(self):
        r = requests.get(f"{BASE_URL}/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"
