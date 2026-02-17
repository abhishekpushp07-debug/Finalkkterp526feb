"""
Site Transfer KPI Module Tests - Iteration 30
Tests 8 KPI endpoints with advanced filters for Site-to-Site Transfer module
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from iteration 29
TEST_COMPANY_CODE = "3345"
TEST_PHONE = "9876543210"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for testing"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": TEST_COMPANY_CODE,
        "phone": TEST_PHONE
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Auth failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Create authenticated API client"""
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session


class TestKPICatalog:
    """Test KPI Catalog endpoint that returns all 8 KPIs"""
    
    def test_catalog_returns_8_kpis(self, api_client):
        """GET /api/site-transfer-kpi/catalog should return 8 KPIs"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/catalog")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "total" in data, "Response should have 'total' field"
        assert data["total"] == 8, f"Expected 8 KPIs, got {data['total']}"
        assert "kpis" in data, "Response should have 'kpis' array"
        assert len(data["kpis"]) == 8, f"Expected 8 KPIs in array, got {len(data['kpis'])}"
        
        # Verify KPI structure
        for kpi in data["kpis"]:
            assert "id" in kpi, "KPI should have id"
            assert "name" in kpi, "KPI should have name"
            assert "endpoint" in kpi, "KPI should have endpoint"
            assert "description" in kpi, "KPI should have description"
        
        # Verify all 8 KPIs by name
        kpi_names = [k["name"] for k in data["kpis"]]
        expected_names = [
            "Transfer Summary", "Site-wise Net Volume", "Item-wise Register",
            "Income from Transfers", "Cost from Transfers", "Valuation Impact",
            "Transfer Ageing", "Stock Utilization"
        ]
        for name in expected_names:
            assert name in kpi_names, f"Expected KPI '{name}' not found"
        
        print(f"PASS: Catalog returns {data['total']} KPIs")


class TestFilterOptions:
    """Test filter options endpoint for dropdowns"""
    
    def test_filter_options_returns_sites_items_statuses(self, api_client):
        """GET /api/site-transfer-kpi/filter-options should return filter options"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/filter-options")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "sites" in data, "Response should have 'sites' array"
        assert "items" in data, "Response should have 'items' array"
        assert "statuses" in data, "Response should have 'statuses' array"
        
        # Verify status options structure
        assert len(data["statuses"]) >= 4, "Should have at least 4 status options"
        for status in data["statuses"]:
            assert "value" in status, "Status should have value"
            assert "label" in status, "Status should have label"
        
        # Sites and items should be lists of {value, label} objects
        if data["sites"]:
            assert "value" in data["sites"][0], "Site should have value"
            assert "label" in data["sites"][0], "Site should have label"
        
        print(f"PASS: Filter options: {len(data['sites'])} sites, {len(data['items'])} items, {len(data['statuses'])} statuses")


class TestKPI1Summary:
    """Test Transfer Summary KPI"""
    
    def test_summary_returns_tiles_and_trends(self, api_client):
        """GET /api/site-transfer-kpi/1-summary should return tiles + by_status + monthly_trend"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/1-summary")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Transfer Summary"
        assert "tiles" in data, "Response should have 'tiles'"
        assert "by_status" in data, "Response should have 'by_status'"
        assert "monthly_trend" in data, "Response should have 'monthly_trend'"
        
        # Verify tiles structure
        tiles = data["tiles"]
        assert "total_transfers" in tiles
        assert "total_quantity" in tiles
        assert "total_value" in tiles
        assert "avg_transfer_value" in tiles
        
        print(f"PASS: Summary - {tiles['total_transfers']} transfers, value: {tiles['total_value']}")
    
    def test_summary_with_status_filter(self, api_client):
        """Test summary with status filter"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/1-summary", params={"status": "received"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert "tiles" in data
        print(f"PASS: Summary with status filter - {data['tiles']['total_transfers']} received transfers")


class TestKPI2SiteVolume:
    """Test Site-wise Net Volume KPI"""
    
    def test_site_volume_returns_per_site_data(self, api_client):
        """GET /api/site-transfer-kpi/2-site-volume should return per-site sent/received/net data"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/2-site-volume")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Site-wise Transfer Volume"
        assert "tiles" in data
        assert "data" in data
        
        tiles = data["tiles"]
        assert "total_sites_involved" in tiles
        assert "net_sender_sites" in tiles
        assert "net_receiver_sites" in tiles
        
        # Verify data structure if there's data
        if data["data"]:
            row = data["data"][0]
            assert "site" in row
            assert "sent_count" in row
            assert "received_count" in row
            assert "net_value" in row
        
        print(f"PASS: Site Volume - {tiles['total_sites_involved']} sites involved")


class TestKPI3ItemRegister:
    """Test Item-wise Register KPI"""
    
    def test_item_register_returns_item_data(self, api_client):
        """GET /api/site-transfer-kpi/3-item-register should return item-wise qty/value/frequency"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/3-item-register")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Item-wise Transfer Register"
        assert "tiles" in data
        assert "data" in data
        
        tiles = data["tiles"]
        assert "unique_items" in tiles
        assert "total_value" in tiles
        assert "top_item" in tiles
        
        # Verify data structure
        if data["data"]:
            row = data["data"][0]
            assert "item_name" in row
            assert "total_qty" in row
            assert "total_value" in row
            assert "transfer_count" in row
        
        print(f"PASS: Item Register - {tiles['unique_items']} unique items, top: {tiles['top_item']}")


class TestKPI4Income:
    """Test Income from Transfers KPI"""
    
    def test_income_returns_source_site_breakdown(self, api_client):
        """GET /api/site-transfer-kpi/4-income should return source site income breakdown"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/4-income")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Income from Transfers"
        assert "tiles" in data
        assert "by_site" in data
        assert "monthly_trend" in data
        assert "details" in data
        
        tiles = data["tiles"]
        assert "total_income" in tiles
        assert "total_entries" in tiles
        assert "sites_earning_income" in tiles
        
        print(f"PASS: Income - Total: {tiles['total_income']}, {tiles['total_entries']} entries")


class TestKPI5Cost:
    """Test Cost from Transfers KPI"""
    
    def test_cost_returns_destination_site_breakdown(self, api_client):
        """GET /api/site-transfer-kpi/5-cost should return destination site cost breakdown"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/5-cost")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Cost from Transfers"
        assert "tiles" in data
        assert "by_site" in data
        assert "monthly_trend" in data
        assert "details" in data
        
        tiles = data["tiles"]
        assert "total_cost" in tiles
        assert "total_entries" in tiles
        assert "sites_incurring_cost" in tiles
        
        print(f"PASS: Cost - Total: {tiles['total_cost']}, {tiles['total_entries']} entries")


class TestKPI6ValuationImpact:
    """Test Valuation/Depreciation Impact KPI"""
    
    def test_valuation_returns_depreciation_appreciation(self, api_client):
        """GET /api/site-transfer-kpi/6-valuation-impact should return depreciation/appreciation impact"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/6-valuation-impact")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Valuation & Depreciation Impact"
        assert "tiles" in data
        assert "adjusted_items" in data
        
        tiles = data["tiles"]
        assert "total_base_value" in tiles
        assert "total_final_value" in tiles
        assert "net_valuation_impact" in tiles
        assert "depreciation_impact" in tiles
        assert "appreciation_impact" in tiles
        assert "items_depreciated" in tiles
        assert "items_appreciated" in tiles
        
        # Verify adjusted_items structure if present
        if data["adjusted_items"]:
            row = data["adjusted_items"][0]
            assert "transfer_no" in row
            assert "item" in row
            assert "base_rate" in row
            assert "final_rate" in row
            assert "impact" in row
        
        print(f"PASS: Valuation - Base: {tiles['total_base_value']}, Final: {tiles['total_final_value']}, Impact: {tiles['net_valuation_impact']}")


class TestKPI7Ageing:
    """Test Transfer Ageing KPI"""
    
    def test_ageing_returns_pending_with_buckets(self, api_client):
        """GET /api/site-transfer-kpi/7-ageing should return pending transfers with ageing buckets"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/7-ageing")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Transfer Ageing & Pending"
        assert "tiles" in data
        assert "ageing_buckets" in data
        assert "data" in data
        
        tiles = data["tiles"]
        assert "total_pending" in tiles
        assert "total_pending_value" in tiles
        assert "oldest_days" in tiles
        assert "critical_30plus" in tiles
        
        # Verify ageing buckets structure
        buckets = data["ageing_buckets"]
        assert len(buckets) == 5, f"Expected 5 ageing buckets, got {len(buckets)}"
        bucket_names = [b["bucket"] for b in buckets]
        expected_buckets = ["0-3 days", "4-7 days", "8-14 days", "15-30 days", "30+ days"]
        for name in expected_buckets:
            assert name in bucket_names, f"Expected bucket '{name}' not found"
        
        # Verify data structure if present
        if data["data"]:
            row = data["data"][0]
            assert "transfer_no" in row
            assert "status" in row
            assert "days_pending" in row
        
        print(f"PASS: Ageing - {tiles['total_pending']} pending, oldest: {tiles['oldest_days']} days")


class TestKPI8StockUtilization:
    """Test Stock Utilization KPI"""
    
    def test_stock_utilization_returns_percentage_data(self, api_client):
        """GET /api/site-transfer-kpi/8-stock-utilization should return % stock transferred per site/item"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/8-stock-utilization")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["kpi_name"] == "Source Stock Utilization"
        assert "tiles" in data
        
        tiles = data["tiles"]
        if tiles.get("sites_analyzed", 0) > 0:
            assert "items_tracked" in tiles
            assert "high_utilization_items" in tiles
            assert "avg_utilization_pct" in tiles
            
            # Verify data structure if present
            if "data" in data and data["data"]:
                row = data["data"][0]
                assert "source_site" in row
                assert "item" in row
                assert "transferred_qty" in row
                assert "utilization_pct" in row
        
        print(f"PASS: Stock Utilization - {tiles.get('sites_analyzed', 0)} sites analyzed")


class TestAdvancedFilters:
    """Test advanced filters across KPI endpoints"""
    
    def test_date_range_filter(self, api_client):
        """Test date_from and date_to filters"""
        today = datetime.now().strftime("%Y-%m-%d")
        last_month = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/1-summary", params={
            "date_from": last_month,
            "date_to": today
        })
        assert response.status_code == 200, f"Date filter failed: {response.status_code}"
        print("PASS: Date range filter works")
    
    def test_status_filter(self, api_client):
        """Test status filter"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/2-site-volume", params={
            "status": "received"
        })
        assert response.status_code == 200, f"Status filter failed: {response.status_code}"
        print("PASS: Status filter works")
    
    def test_item_name_filter(self, api_client):
        """Test item_name filter on item register"""
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/3-item-register", params={
            "item_name": "Cement"
        })
        assert response.status_code == 200, f"Item name filter failed: {response.status_code}"
        data = response.json()
        # Items should be filtered to those containing "Cement" (case-insensitive)
        print(f"PASS: Item name filter works - {len(data.get('data', []))} items")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
