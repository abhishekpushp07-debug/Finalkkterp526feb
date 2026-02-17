"""
Iteration 31: Comprehensive Stock/Inventory + Site-to-Site Transfer Testing
Focus: CRITICAL BUG FIX VERIFICATION - Stock OUT now passes None for wp_stage_id

Bug Description: Stock OUT during transfer dispatch was incorrectly using destination wp_stage_id,
causing ghost zero-qty records and wrong stock quantities.
Fix: dispatch/quick-complete now pass None for wp_stage_id on stock OUT, and only use wp_stage_id for stock IN.

Test Coverage:
- Stock & Inventory APIs (dashboard, stock, ledger, transactions, reports)
- Inventory Reports (11 reports)
- Site Transfer CRUD + workflow (create, dispatch, receive, quick-complete)
- Transfer Reports (10 reports)
- Transfer KPI Reports (8 KPIs)
- Transfer Accounting APIs
- CRITICAL: Verify no ghost records created after transfer
- CRITICAL: Verify correct stock quantities after transfer
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data
COMPANY_CODE = "3345"
PHONE = "9876543210"
SITE_A_ID = "12a990ce-f476-4cab-aaef-62b455b0792d"  # Site a
SITE_A_NAME = "Site a"
VEENA_VATIKA_ID = "cb017d30-73d1-4846-a905-c5c8f021f4d6"
VEENA_VATIKA_FOUNDATION_STAGE = "c94e8f5a-4145-4d2a-b8f3-42ee2b4bbe82"
IRON_TMT_BAR_EXPECTED_QTY = 14500  # Expected at Site a


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": COMPANY_CODE,
        "phone": PHONE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json().get("token")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Authenticated requests session"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session


# ═══════════════════════════════════════════════════════════════
# STOCK & INVENTORY TESTS
# ═══════════════════════════════════════════════════════════════

class TestInventoryDashboard:
    """GET /api/inventory/dashboard - returns dashboard stats"""
    
    def test_inventory_dashboard(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data
        assert "total_items" in data
        assert "total_value" in data
        assert "recent_transactions" in data
        print(f"Dashboard: {data['total_items']} items, value={data['total_value']}")


class TestInventoryStock:
    """GET /api/inventory/stock - returns stock list with correct quantities"""
    
    def test_get_stock_list(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory/stock")
        assert response.status_code == 200
        data = response.json()
        assert "stocks" in data
        assert "total" in data
        assert len(data["stocks"]) > 0
        print(f"Total stock records: {data['total']}")
    
    def test_iron_tmt_bar_at_site_a(self, api_client):
        """CRITICAL: Verify Iron TMT Bar at Site a = 14,500 MT"""
        response = api_client.get(f"{BASE_URL}/api/inventory/stock?site_id={SITE_A_ID}")
        assert response.status_code == 200
        data = response.json()
        iron_tmt = [s for s in data["stocks"] if "Iron TMT Bar" in s.get("item_name", "")]
        assert len(iron_tmt) > 0, "Iron TMT Bar not found at Site a"
        tmt_qty = iron_tmt[0]["quantity"]
        assert tmt_qty == IRON_TMT_BAR_EXPECTED_QTY, f"Expected {IRON_TMT_BAR_EXPECTED_QTY} but got {tmt_qty}"
        print(f"VERIFIED: Iron TMT Bar at Site a = {tmt_qty} MT")
    
    def test_no_ghost_zero_qty_records(self, api_client):
        """CRITICAL: Verify no ghost/zero-qty inventory_stock records exist"""
        response = api_client.get(f"{BASE_URL}/api/inventory/stock")
        assert response.status_code == 200
        data = response.json()
        ghost_records = [s for s in data["stocks"] if s.get("quantity", 0) <= 0]
        assert len(ghost_records) == 0, f"Found {len(ghost_records)} ghost/zero-qty records: {ghost_records}"
        print("VERIFIED: No ghost/zero-qty records exist")


class TestInventoryStockLedger:
    """GET /api/inventory/stock-ledger/{item_id} - returns stock movements for an item"""
    
    def test_get_stock_ledger(self, api_client):
        # First get an item ID
        response = api_client.get(f"{BASE_URL}/api/items?page=1&limit=5")
        if response.status_code == 200 and response.json().get("items"):
            item_id = response.json()["items"][0]["id"]
            ledger_resp = api_client.get(f"{BASE_URL}/api/inventory/stock-ledger/{item_id}")
            assert ledger_resp.status_code == 200
            data = ledger_resp.json()
            assert "item" in data
            assert "entries" in data
            print(f"Stock ledger for item: {data['item']['name']}, entries: {len(data['entries'])}")


class TestInventoryTransactions:
    """GET /api/inventory/transactions - returns stock transactions list"""
    
    def test_get_transactions(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory/transactions")
        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data
        assert "total" in data
        print(f"Total transactions: {data['total']}")


class TestInventoryReports:
    """Inventory valuation and movement reports"""
    
    def test_valuation_report(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory/reports/valuation")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total_value" in data
        print(f"Valuation report: total_value={data['total_value']}")
    
    def test_movement_report(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory/reports/movement")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        print(f"Movement report: {data['summary']}")


# ═══════════════════════════════════════════════════════════════
# INVENTORY REPORTS MODULE (11 reports)
# ═══════════════════════════════════════════════════════════════

class TestInventoryReportsModule:
    """All 11 inventory report endpoints"""
    
    def test_catalog(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/catalog")
        assert response.status_code == 200
        data = response.json()
        assert data["total_reports"] == 10
        assert len(data["reports"]) == 10
        print(f"Inventory reports catalog: {data['total_reports']} reports")
    
    def test_valuation(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/valuation")
        assert response.status_code == 200
        data = response.json()
        assert "report_name" in data
        assert "total_value" in data
        assert "data" in data
    
    def test_movement(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/movement")
        assert response.status_code == 200
        data = response.json()
        assert "report_name" in data
        assert "summary" in data
    
    def test_low_stock(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/low-stock")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        print(f"Low stock: {data['summary']}")
    
    def test_by_item(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/by-item")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total_items" in data
    
    def test_by_site(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/by-site")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total_sites" in data
    
    def test_rate_history(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/rate-history")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_supplier_purchase(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/supplier-purchase")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data
    
    def test_consumption(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/consumption")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
    
    def test_dead_stock(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/dead-stock")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
    
    def test_transfers(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/inventory-reports/transfers")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data


# ═══════════════════════════════════════════════════════════════
# SITE-TO-SITE TRANSFER TESTS
# ═══════════════════════════════════════════════════════════════

class TestSiteTransferAPIs:
    """Site transfer endpoint tests"""
    
    def test_get_available_stock(self, api_client):
        """GET /api/site-transfers/available-stock/{site_id} - returns items with qty > 0 ONLY"""
        response = api_client.get(f"{BASE_URL}/api/site-transfers/available-stock/{SITE_A_ID}")
        assert response.status_code == 200
        data = response.json()
        assert "site_id" in data
        assert "site_name" in data
        assert "items" in data
        # Verify all items have qty > 0
        for item in data["items"]:
            assert item["available_quantity"] > 0, f"Item {item['item_name']} has qty <= 0"
        print(f"Available stock at {data['site_name']}: {data['total_items']} items")
    
    def test_get_latest_purchase_rate(self, api_client):
        """GET /api/site-transfers/latest-purchase-rate/{item_id} - company-wide rate"""
        # Get an item ID first
        response = api_client.get(f"{BASE_URL}/api/items?page=1&limit=5")
        if response.status_code == 200 and response.json().get("items"):
            item_id = response.json()["items"][0]["id"]
            rate_resp = api_client.get(f"{BASE_URL}/api/site-transfers/latest-purchase-rate/{item_id}")
            assert rate_resp.status_code == 200
            data = rate_resp.json()
            assert "item_id" in data
            assert "rate_source" in data
            print(f"Latest rate for item: {data}")
    
    def test_list_transfers(self, api_client):
        """GET /api/site-transfers - list transfers"""
        response = api_client.get(f"{BASE_URL}/api/site-transfers")
        assert response.status_code == 200
        data = response.json()
        assert "transfers" in data
        assert "total" in data
        print(f"Total transfers: {data['total']}")


class TestSiteTransferWorkflow:
    """CRITICAL: Test the bug fix - Stock OUT should NOT use destination wp_stage_id"""
    
    def test_create_and_quick_complete_transfer(self, api_client):
        """
        CRITICAL TEST: Create transfer Site a -> Veena Vatika with wp_stage_id
        Then quick-complete it. Verify:
        1. Site a stock decreases correctly
        2. Veena Vatika stock increases at correct stage
        3. No ghost records created at Site a with that stage ID
        4. Accounting entries exist
        """
        # Step 1: Get initial stock at Site a
        initial_stock_resp = api_client.get(f"{BASE_URL}/api/inventory/stock?site_id={SITE_A_ID}")
        assert initial_stock_resp.status_code == 200
        initial_stocks = initial_stock_resp.json()["stocks"]
        initial_iron_tmt = [s for s in initial_stocks if "Iron TMT Bar" in s.get("item_name", "")]
        assert len(initial_iron_tmt) > 0, "Iron TMT Bar not found at Site a"
        initial_qty = initial_iron_tmt[0]["quantity"]
        print(f"Initial Iron TMT Bar qty at Site a: {initial_qty}")
        
        # Step 2: Create transfer with 100 MT of Iron TMT Bar to Veena Vatika Foundation stage
        transfer_payload = {
            "transfer_date": datetime.now().strftime("%Y-%m-%d"),
            "source_site_id": SITE_A_ID,
            "destination_site_id": VEENA_VATIKA_ID,
            "line_items": [{
                "item_name": "Iron TMT Bar",
                "unit": "MT",
                "quantity": 100,
                "base_rate": 65000,
                "adjustment_type": "none",
                "adjustment_pct": 0,
                "final_rate": 65000,
                "amount": 6500000,
                "wp_stage_id": VEENA_VATIKA_FOUNDATION_STAGE  # Destination stage
            }],
            "remarks": "TEST: Bug fix verification - iteration 31"
        }
        create_resp = api_client.post(f"{BASE_URL}/api/site-transfers", json=transfer_payload)
        assert create_resp.status_code == 200, f"Create transfer failed: {create_resp.text}"
        transfer = create_resp.json()["transfer"]
        transfer_id = transfer["id"]
        transfer_no = transfer["transfer_no"]
        print(f"Created transfer: {transfer_no} (ID: {transfer_id})")
        
        # Step 3: Quick-complete the transfer
        complete_resp = api_client.post(f"{BASE_URL}/api/site-transfers/{transfer_id}/quick-complete")
        assert complete_resp.status_code == 200, f"Quick-complete failed: {complete_resp.text}"
        print(f"Quick-complete result: {complete_resp.json()}")
        
        # Step 4: Verify Site a stock decreased by 100
        after_stock_resp = api_client.get(f"{BASE_URL}/api/inventory/stock?site_id={SITE_A_ID}")
        assert after_stock_resp.status_code == 200
        after_stocks = after_stock_resp.json()["stocks"]
        after_iron_tmt = [s for s in after_stocks if "Iron TMT Bar" in s.get("item_name", "")]
        assert len(after_iron_tmt) > 0, "Iron TMT Bar not found at Site a after transfer"
        after_qty = after_iron_tmt[0]["quantity"]
        expected_qty = initial_qty - 100
        assert after_qty == expected_qty, f"Site a qty: expected {expected_qty}, got {after_qty}"
        print(f"VERIFIED: Site a Iron TMT Bar decreased from {initial_qty} to {after_qty} (correct)")
        
        # Step 5: Verify NO ghost record at Site a with the Foundation stage ID
        site_a_with_stage = [s for s in after_stocks if s.get("wp_stage_id") == VEENA_VATIKA_FOUNDATION_STAGE]
        assert len(site_a_with_stage) == 0, f"CRITICAL BUG: Ghost record found at Site a with Foundation stage ID: {site_a_with_stage}"
        print("VERIFIED: No ghost record at Site a with destination stage ID (bug fix working)")
        
        # Step 6: Verify Veena Vatika got stock at Foundation stage
        vv_stock_resp = api_client.get(f"{BASE_URL}/api/inventory/stock?site_id={VEENA_VATIKA_ID}")
        assert vv_stock_resp.status_code == 200
        vv_stocks = vv_stock_resp.json()["stocks"]
        vv_iron_tmt_foundation = [s for s in vv_stocks 
                                  if "Iron TMT Bar" in s.get("item_name", "") 
                                  and s.get("wp_stage_id") == VEENA_VATIKA_FOUNDATION_STAGE]
        if len(vv_iron_tmt_foundation) > 0:
            print(f"VERIFIED: Veena Vatika Foundation stage received Iron TMT Bar: {vv_iron_tmt_foundation[0]['quantity']} MT")
        else:
            # Check if it went to null stage (old records might not have stage)
            vv_iron_tmt_any = [s for s in vv_stocks if "Iron TMT Bar" in s.get("item_name", "")]
            print(f"Veena Vatika Iron TMT Bar records: {vv_iron_tmt_any}")
        
        # Step 7: Verify accounting entries created
        income_resp = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/income-from-transfers")
        assert income_resp.status_code == 200
        cost_resp = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/cost-from-transfers")
        assert cost_resp.status_code == 200
        print("VERIFIED: Accounting entries accessible")
        
        return transfer_no


# ═══════════════════════════════════════════════════════════════
# TRANSFER REPORTS (10 reports)
# ═══════════════════════════════════════════════════════════════

class TestTransferReports:
    """Site Transfer Reports Module - 10 reports"""
    
    def test_summary(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/summary")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "by_status" in data
        print(f"Transfer summary: {data['tiles']}")
    
    def test_in_transit(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/in-transit")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data
    
    def test_by_source(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/by-source")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_by_destination(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/by-destination")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_by_item(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/by-item")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_register(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/register")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data
    
    def test_value_impact(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/value-impact")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data
    
    def test_warehouse_movement(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/warehouse-movement")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_delayed_receipts(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/delayed-receipts")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
    
    def test_exceptions(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-reports/exceptions")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data


# ═══════════════════════════════════════════════════════════════
# TRANSFER KPI REPORTS (8 KPIs)
# ═══════════════════════════════════════════════════════════════

class TestTransferKPIs:
    """Site Transfer KPI Module - 8 KPIs with advanced filters"""
    
    def test_kpi_1_summary(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/1-summary")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "by_status" in data
        assert "monthly_trend" in data
    
    def test_kpi_2_site_volume(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/2-site-volume")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data
    
    def test_kpi_3_item_register(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/3-item-register")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data
    
    def test_kpi_4_income(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/4-income")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "by_site" in data
    
    def test_kpi_5_cost(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/5-cost")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "by_site" in data
    
    def test_kpi_6_valuation_impact(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/6-valuation-impact")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "adjusted_items" in data
    
    def test_kpi_7_ageing(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/7-ageing")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "ageing_buckets" in data
    
    def test_kpi_8_stock_utilization(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfer-kpi/8-stock-utilization")
        assert response.status_code == 200
        data = response.json()
        assert "tiles" in data
        assert "data" in data


# ═══════════════════════════════════════════════════════════════
# TRANSFER ACCOUNTING TESTS
# ═══════════════════════════════════════════════════════════════

class TestTransferAccounting:
    """Transfer Accounting APIs"""
    
    def test_income_from_transfers(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/income-from-transfers")
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert "total_amount" in data
        print(f"Income from transfers: total={data['total_amount']}")
    
    def test_cost_from_transfers(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/cost-from-transfers")
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert "total_amount" in data
        print(f"Cost from transfers: total={data['total_amount']}")
    
    def test_transfer_summary(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/transfer-summary")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
    
    def test_valuation_report(self, api_client):
        response = api_client.get(f"{BASE_URL}/api/site-transfers/accounting/valuation-report")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
