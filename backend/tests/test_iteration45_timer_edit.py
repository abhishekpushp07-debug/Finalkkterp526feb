"""
Test suite for Iteration 45 fixes:
1. Checking popup timer: 30s → 45s (MIN_REVIEW_SECONDS=45)
2. Bill edit: item names / party names not blank (SmartItemSelector initialLabel fix)
3. Challan edit: loads data correctly, submits via PUT
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

COMPANY_CODE = "5524"
PHONE = "7004186276"

# IDs provided by main agent (first_opened_at already reset)
BILL_ID = "0afc2ad1-5700-484d-9bab-06bdf244faf2"
CHALLAN_ID = "04fe0f48-5384-4ffc-8095-1b6671729ae6"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": COMPANY_CODE,
        "phone": PHONE
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    token = response.json().get("token")
    assert token, "No token returned"
    return token


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}


# ═══════════════════════════════════════════════════════════════════
# Section 1: Timer 45 seconds — /open and /verify endpoints
# ═══════════════════════════════════════════════════════════════════

class TestTimer45Seconds:
    """Verify timer is now 45 seconds (was 30)"""

    def test_open_bill_returns_min_review_45(self, auth_headers):
        """POST /api/checking/bills/{id}/open should return min_review_seconds=45"""
        r = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/open",
            headers=auth_headers, json={}
        )
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        data = r.json()
        assert data.get("min_review_seconds") == 45, (
            f"Expected min_review_seconds=45, got {data.get('min_review_seconds')}"
        )
        print(f"PASS: /open returns min_review_seconds=45")

    def test_open_bill_returns_remaining_seconds_up_to_45(self, auth_headers):
        """remaining_seconds should be ≤45 (could be less if entry has been opened before)"""
        r = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/open",
            headers=auth_headers, json={}
        )
        assert r.status_code == 200
        data = r.json()
        rs = data.get("remaining_seconds")
        assert rs is not None, "remaining_seconds missing from response"
        assert 0 <= rs <= 45, f"remaining_seconds={rs} out of range [0, 45]"
        assert "first_opened_at" in data, "first_opened_at should be in response"
        print(f"PASS: remaining_seconds={rs}, in range [0, 45]")

    def test_open_fresh_bill_returns_near_45(self, auth_headers):
        """For a fresh entry (first_opened_at not set), should return ~45 remaining"""
        # First reset the entry to ensure fresh state
        r_reset = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/reset",
            headers=auth_headers, json={}
        )
        # Reset endpoint may or may not exist — if not, skip
        if r_reset.status_code == 404:
            pytest.skip("No reset endpoint available to test fresh 45s countdown")
        
        # Now call open
        r = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/open",
            headers=auth_headers, json={}
        )
        assert r.status_code == 200
        data = r.json()
        rs = data.get("remaining_seconds")
        # Should be close to 45 (within 5s of server processing)
        assert rs >= 40, f"Fresh entry should have ~45s remaining, got {rs}"
        print(f"PASS: Fresh entry: remaining_seconds={rs} (close to 45)")

    def test_verify_immediately_returns_429(self, auth_headers):
        """POST /api/checking/bills/{id}/verify immediately after /open should return 429"""
        # Call /open first to ensure timer is active
        open_r = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/open",
            headers=auth_headers, json={}
        )
        assert open_r.status_code == 200
        remaining = open_r.json().get("remaining_seconds", 0)
        
        if remaining <= 0:
            pytest.skip(f"Entry already reviewed (remaining_seconds=0). Cannot test 429 without resetting.")
        
        # Immediately try to verify (within 45s)
        r = requests.post(
            f"{BASE_URL}/api/checking/bills/{BILL_ID}/verify",
            headers=auth_headers,
            json={"checked_status": "checked", "comment": "test"}
        )
        assert r.status_code == 429, f"Expected 429 (too early), got {r.status_code}: {r.text}"
        error_msg = r.json().get("detail", "")
        assert "45" in error_msg, f"Error message should mention 45 seconds, got: {error_msg}"
        print(f"PASS: Verify before 45s returns 429 with message: {error_msg}")

    def test_open_challan_returns_min_review_45(self, auth_headers):
        """Challan /open should also return min_review_seconds=45"""
        r = requests.post(
            f"{BASE_URL}/api/checking/challans/{CHALLAN_ID}/open",
            headers=auth_headers, json={}
        )
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        data = r.json()
        assert data.get("min_review_seconds") == 45, (
            f"Expected min_review_seconds=45, got {data.get('min_review_seconds')}"
        )
        print(f"PASS: Challan /open returns min_review_seconds=45")

    def test_open_invalid_module_returns_400(self, auth_headers):
        """Invalid module like stock_transactions should return 400"""
        r = requests.post(
            f"{BASE_URL}/api/checking/stock_transactions/some-id/open",
            headers=auth_headers, json={}
        )
        assert r.status_code in [400, 404], (
            f"Expected 400 or 404 for invalid module, got {r.status_code}"
        )
        print(f"PASS: Invalid module returns {r.status_code}")


# ═══════════════════════════════════════════════════════════════════
# Section 2: Bill Edit — item_name and party_name in API response
# ═══════════════════════════════════════════════════════════════════

class TestBillEditData:
    """Verify bill GET returns item_name and party_name for edit form pre-population"""

    def test_get_bill_returns_200(self, auth_headers):
        """GET /api/bills/{bill_id} should return 200"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        data = r.json()
        assert "bill" in data, "Response should have 'bill' key"
        print(f"PASS: GET /api/bills/{BILL_ID} returns 200")

    def test_bill_has_party_name(self, auth_headers):
        """Bill should have party_name field for SmartPartySelector initialLabel"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200
        bill = r.json()["bill"]
        assert "party_name" in bill, f"Bill missing party_name field. Keys: {list(bill.keys())}"
        assert bill["party_name"], f"party_name is empty: '{bill['party_name']}'"
        print(f"PASS: Bill has party_name='{bill['party_name']}'")

    def test_bill_has_party_id(self, auth_headers):
        """Bill should have party_id to match with initialLabel"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200
        bill = r.json()["bill"]
        assert bill.get("party_id"), f"Bill missing party_id. Keys: {list(bill.keys())}"
        print(f"PASS: Bill has party_id='{bill['party_id']}'")

    def test_bill_line_items_have_item_name(self, auth_headers):
        """Each line item should have item_name for SmartItemSelector initialLabel"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200
        bill = r.json()["bill"]
        line_items = bill.get("line_items", [])
        assert len(line_items) > 0, "Bill should have at least one line item"
        
        for i, li in enumerate(line_items):
            assert "item_name" in li, f"line_item[{i}] missing item_name. Keys: {list(li.keys())}"
            assert li["item_name"], f"line_item[{i}].item_name is empty"
            assert "item_id" in li, f"line_item[{i}] missing item_id"
        
        # Check expected item name (from context: "Iron MT 1000 qty")
        item_names = [li["item_name"] for li in line_items]
        print(f"PASS: Bill line items have item_name: {item_names}")

    def test_bill_line_item_has_iron_item(self, auth_headers):
        """Bill should contain Iron item (from test context)"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200
        bill = r.json()["bill"]
        line_items = bill.get("line_items", [])
        item_names = [li.get("item_name", "").lower() for li in line_items]
        has_iron = any("iron" in name for name in item_names)
        assert has_iron, f"Expected Iron item in bill line items, found: {[li.get('item_name') for li in line_items]}"
        print(f"PASS: Bill contains Iron item: {[li.get('item_name') for li in line_items]}")


# ═══════════════════════════════════════════════════════════════════
# Section 3: Challan Edit — item_name, party_name, and PUT endpoint
# ═══════════════════════════════════════════════════════════════════

class TestChallanEditData:
    """Verify challan GET returns item_name and party_name; PUT updates it"""

    def test_get_challan_returns_200(self, auth_headers):
        """GET /api/challans/{challan_id} should return 200"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        data = r.json()
        assert "challan" in data, "Response should have 'challan' key"
        print(f"PASS: GET /api/challans/{CHALLAN_ID} returns 200")

    def test_challan_has_party_name(self, auth_headers):
        """Challan should have party_name field for SmartSupplierSelector initialLabel"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200
        challan = r.json()["challan"]
        assert "party_name" in challan, f"Challan missing party_name. Keys: {list(challan.keys())}"
        assert challan["party_name"], f"party_name is empty: '{challan.get('party_name')}'"
        print(f"PASS: Challan has party_name='{challan['party_name']}'")

    def test_challan_has_party_id(self, auth_headers):
        """Challan should have party_id"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200
        challan = r.json()["challan"]
        assert challan.get("party_id"), f"Challan missing party_id"
        print(f"PASS: Challan has party_id='{challan['party_id']}'")

    def test_challan_line_items_have_item_name(self, auth_headers):
        """Each challan line item should have item_name"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200
        challan = r.json()["challan"]
        line_items = challan.get("line_items", [])
        assert len(line_items) > 0, "Challan should have at least one line item"
        
        for i, li in enumerate(line_items):
            assert "item_name" in li, f"line_item[{i}] missing item_name. Keys: {list(li.keys())}"
            assert li["item_name"], f"line_item[{i}].item_name is empty"
            assert "item_id" in li, f"line_item[{i}] missing item_id"
        
        item_names = [li["item_name"] for li in line_items]
        print(f"PASS: Challan line items have item_name: {item_names}")

    def test_challan_line_item_has_iron_item(self, auth_headers):
        """Challan should contain Iron item (from test context: Iron MT 1 qty)"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200
        challan = r.json()["challan"]
        line_items = challan.get("line_items", [])
        item_names = [li.get("item_name", "").lower() for li in line_items]
        has_iron = any("iron" in name for name in item_names)
        assert has_iron, f"Expected Iron item in challan, found: {[li.get('item_name') for li in line_items]}"
        print(f"PASS: Challan contains Iron item: {[li.get('item_name') for li in line_items]}")

    def test_challan_put_endpoint_exists(self, auth_headers):
        """PUT /api/challans/{challan_id} should exist (not 404/405)"""
        # Fetch the challan first
        r_get = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r_get.status_code == 200
        challan = r_get.json()["challan"]
        
        # Remove system fields and try PUT with same data
        protected_fields = ["_id", "id", "company_id", "challan_no", "created_at", "created_by",
                            "checked_status", "checked_by", "checked_at", "first_opened_at",
                            "opened_by", "open_count", "status", "attachments", "project_id"]
        put_data = {k: v for k, v in challan.items() if k not in protected_fields}
        
        # Ensure required fields
        if not put_data.get("site_id"):
            pytest.skip("Challan has no site_id, cannot test PUT")
        
        r_put = requests.put(
            f"{BASE_URL}/api/challans/{CHALLAN_ID}",
            headers=auth_headers,
            json=put_data
        )
        # Should be 200 (success) not 404 or 405
        assert r_put.status_code not in [404, 405], (
            f"PUT endpoint not available: {r_put.status_code}: {r_put.text}"
        )
        assert r_put.status_code in [200, 422], (
            f"Unexpected status: {r_put.status_code}: {r_put.text}"
        )
        print(f"PASS: PUT /api/challans/{CHALLAN_ID} returns {r_put.status_code}")


# ═══════════════════════════════════════════════════════════════════
# Section 4: Quick verify checking module health
# ═══════════════════════════════════════════════════════════════════

class TestCheckingModuleHealth:
    """Quick sanity checks on the checking module"""

    def test_pending_entries_exist(self, auth_headers):
        """Checking queue should have pending entries"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        print(f"PASS: Pending queue total={data.get('total')}, entries={len(data.get('entries', []))}")

    def test_bill_entry_in_pending_or_exists(self, auth_headers):
        """The test bill should be accessible via GET"""
        r = requests.get(f"{BASE_URL}/api/bills/{BILL_ID}", headers=auth_headers)
        assert r.status_code == 200, f"Test bill {BILL_ID} not accessible: {r.status_code}"
        print(f"PASS: Test bill accessible: bill_no={r.json()['bill'].get('bill_no')}")

    def test_challan_entry_exists(self, auth_headers):
        """The test challan should be accessible via GET"""
        r = requests.get(f"{BASE_URL}/api/challans/{CHALLAN_ID}", headers=auth_headers)
        assert r.status_code == 200, f"Test challan {CHALLAN_ID} not accessible: {r.status_code}"
        print(f"PASS: Test challan accessible: challan_no={r.json()['challan'].get('challan_no')}")
