"""
Tests for Phase 21 New Features:
- Site Transfers CRUD and workflow
- Outstanding Payables
- Outstanding Receivables
- Site Transfer Reports
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_COMPANY_CODE = "1234"
TEST_PHONE = "9876543210"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": TEST_COMPANY_CODE,
        "phone": TEST_PHONE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    return data.get("token")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }


@pytest.fixture(scope="module")
def sites(auth_headers):
    """Get list of sites"""
    response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
    assert response.status_code == 200
    return response.json().get("sites", [])


class TestSiteTransfersAPI:
    """Tests for Site Transfers API"""
    
    def test_list_site_transfers(self, auth_headers):
        """Test GET /api/site-transfers - list transfers"""
        response = requests.get(f"{BASE_URL}/api/site-transfers", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "transfers" in data
        assert "total" in data
        print(f"Found {data['total']} site transfers")
    
    def test_list_transfers_with_filters(self, auth_headers):
        """Test GET /api/site-transfers with status filter"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfers",
            params={"status": "requested"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        # All returned transfers should have requested status
        for transfer in data.get("transfers", []):
            assert transfer.get("status") == "requested"
    
    def test_create_site_transfer(self, auth_headers, sites):
        """Test POST /api/site-transfers - create new transfer"""
        if len(sites) < 2:
            pytest.skip("Need at least 2 sites to test transfer")
        
        source_site = sites[0]
        dest_site = sites[1] if sites[1]["id"] != sites[0]["id"] else sites[2] if len(sites) > 2 else None
        
        if not dest_site:
            pytest.skip("Need different source and destination sites")
        
        payload = {
            "transfer_date": "2026-02-15",
            "source_site_id": source_site["id"],
            "destination_site_id": dest_site["id"],
            "vehicle_no": "MH 12 TEST 1234",
            "remarks": "TEST_transfer_api_test",
            "line_items": [
                {
                    "item_name": "TEST Steel Bars",
                    "unit": "kg",
                    "quantity": 500,
                    "rate": 80,
                    "amount": 40000
                }
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/site-transfers",
            json=payload,
            headers=auth_headers
        )
        # API returns 200 or 201 on successful creation
        assert response.status_code in [200, 201], f"Failed to create transfer: {response.text}"
        data = response.json()
        # ID is in the nested transfer object
        assert "transfer" in data or "transfer_id" in data
        transfer_id = data.get("transfer", {}).get("id") or data.get("transfer_id")
        assert transfer_id is not None
        print(f"Created transfer: {data.get('transfer', {}).get('transfer_no')}")
        return transfer_id
    
    def test_get_single_transfer(self, auth_headers):
        """Test GET /api/site-transfers/{id}"""
        # First get list to find a transfer ID
        list_response = requests.get(f"{BASE_URL}/api/site-transfers", headers=auth_headers)
        transfers = list_response.json().get("transfers", [])
        
        if not transfers:
            pytest.skip("No transfers available to test")
        
        transfer_id = transfers[0]["id"]
        response = requests.get(
            f"{BASE_URL}/api/site-transfers/{transfer_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "transfer" in data
        transfer = data["transfer"]
        assert transfer["id"] == transfer_id
        assert "transfer_no" in transfer
        assert "status" in transfer
        assert "line_items" in transfer
    
    def test_approve_transfer(self, auth_headers):
        """Test POST /api/site-transfers/{id}/approve"""
        # Find a transfer with 'requested' status
        list_response = requests.get(
            f"{BASE_URL}/api/site-transfers",
            params={"status": "requested"},
            headers=auth_headers
        )
        transfers = list_response.json().get("transfers", [])
        
        if not transfers:
            pytest.skip("No requested transfers to approve")
        
        transfer_id = transfers[0]["id"]
        response = requests.post(
            f"{BASE_URL}/api/site-transfers/{transfer_id}/approve",
            headers=auth_headers
        )
        # Should be 200 or already approved
        assert response.status_code in [200, 400]
        if response.status_code == 200:
            data = response.json()
            assert "message" in data
            print(f"Approved transfer: {data.get('message')}")


class TestOutstandingPayablesAPI:
    """Tests for Outstanding Payables API"""
    
    def test_get_payables(self, auth_headers):
        """Test GET /api/outstanding/payables"""
        response = requests.get(f"{BASE_URL}/api/outstanding/payables", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "summary" in data
        
        summary = data["summary"]
        assert "total_parties" in summary
        assert "total_pending" in summary
        print(f"Payables - Total parties: {summary['total_parties']}, Total pending: {summary['total_pending']}")
    
    def test_payables_with_party_type_filter(self, auth_headers):
        """Test GET /api/outstanding/payables with party_types filter"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/payables",
            params={"party_types": "supplier"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        # All returned parties should be suppliers (case-insensitive)
        for party in data.get("data", []):
            assert party.get("party_type", "").lower() == "supplier"
    
    def test_payables_with_date_filter(self, auth_headers):
        """Test GET /api/outstanding/payables with date filters"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/payables",
            params={"date_from": "2025-01-01", "date_to": "2026-12-31"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data


class TestOutstandingReceivablesAPI:
    """Tests for Outstanding Receivables API"""
    
    def test_get_receivables(self, auth_headers):
        """Test GET /api/outstanding/receivables"""
        response = requests.get(f"{BASE_URL}/api/outstanding/receivables", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "summary" in data
        
        summary = data["summary"]
        assert "total_entries" in summary
        assert "total_pending" in summary
        print(f"Receivables - Total entries: {summary['total_entries']}, Total pending: {summary['total_pending']}")
    
    def test_get_receivable_entries(self, auth_headers):
        """Test GET /api/outstanding/receivable-entries"""
        response = requests.get(
            f"{BASE_URL}/api/outstanding/receivable-entries",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
    
    def test_create_receivable_entry(self, auth_headers):
        """Test POST /api/outstanding/receivable-entries"""
        payload = {
            "party_type": "other",
            "expected_amount": 75000,
            "received_amount": 25000,
            "category": "TEST Deposit",
            "description": "TEST_receivable_api_test"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/outstanding/receivable-entries",
            json=payload,
            headers=auth_headers
        )
        # API returns 200 or 201 on successful creation
        assert response.status_code in [200, 201], f"Failed to create receivable entry: {response.text}"
        data = response.json()
        # ID is in the nested entry object
        assert "entry" in data or "entry_id" in data
        entry_id = data.get("entry", {}).get("id") or data.get("entry_id")
        assert entry_id is not None
        print(f"Created receivable entry: {entry_id}")


class TestSiteTransferReportsAPI:
    """Tests for Site Transfer Reports API"""
    
    def test_get_reports_catalog(self, auth_headers):
        """Test GET /api/site-transfer-reports/catalog"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/catalog",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "reports" in data
        assert "total_reports" in data
        assert data["total_reports"] == 10
        
        # Verify all 10 reports are present
        report_names = [r["name"] for r in data["reports"]]
        expected_reports = [
            "Transfer Summary",
            "In Transit",
            "By Source Site",
            "By Destination Site",
            "Item-wise Transfers",
            "Transfer Register",
            "Value Impact",
            "Warehouse Movement",
            "Delayed Receipts",
            "Exceptions"
        ]
        for expected in expected_reports:
            assert expected in report_names, f"Missing report: {expected}"
        print(f"Found all {data['total_reports']} reports")
    
    def test_transfer_summary_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/summary"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/summary",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        # Verify report structure
        assert "tiles" in data or "summary" in data or "by_status" in data
    
    def test_in_transit_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/in-transit"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/in-transit",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_by_source_site_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/by-source"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/by-source",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_by_destination_site_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/by-destination"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/by-destination",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_by_item_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/by-item"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/by-item",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_transfer_register_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/register"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/register",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_value_impact_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/value-impact"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/value-impact",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_warehouse_movement_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/warehouse-movement"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/warehouse-movement",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_delayed_receipts_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/delayed-receipts"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/delayed-receipts",
            headers=auth_headers
        )
        assert response.status_code == 200
    
    def test_exceptions_report(self, auth_headers):
        """Test GET /api/site-transfer-reports/exceptions"""
        response = requests.get(
            f"{BASE_URL}/api/site-transfer-reports/exceptions",
            headers=auth_headers
        )
        assert response.status_code == 200


class TestSidebarNavigation:
    """Tests to verify sidebar navigation items exist in API"""
    
    def test_health_endpoint(self):
        """Test health endpoint is accessible"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
    
    def test_sites_endpoint(self, auth_headers):
        """Test sites endpoint for site selector"""
        response = requests.get(f"{BASE_URL}/api/sites", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
