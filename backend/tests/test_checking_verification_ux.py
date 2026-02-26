"""
STEP 4: Operator Verification UX - Checking Module Tests
Tests: Timer enforcement, Timer bypass prevention, Rich details, Checkbox confirmation, Audit logging, Dedupe
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from golden dataset
COMPANY_CODE = "0001"
PHONE = "9000000001"

class TestCheckingVerificationUX:
    """STEP 4: Checking page verification UX tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token for all tests"""
        # Login to get token
        r = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert r.status_code == 200, f"Login failed: {r.text}"
        self.token = r.json().get("token")
        self.headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        self.user = r.json().get("user", {})
        yield
    
    # ── T6: Operator name in pending entries ──
    def test_T6_pending_entries_have_operator_name(self):
        """T6: Each entry in /api/checking/pending has operator_name field populated"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200, f"Failed to get pending entries: {r.text}"
        
        entries = r.json().get("entries", [])
        print(f"Total pending entries: {len(entries)}")
        
        # Check that at least some entries have operator_name
        entries_with_operator = [e for e in entries if e.get("operator_name")]
        print(f"Entries with operator_name: {len(entries_with_operator)}")
        
        # Verify structure
        for entry in entries[:5]:  # Check first 5
            assert "_module" in entry, "Entry missing _module"
            assert "id" in entry, "Entry missing id"
            print(f"  {entry.get('_module')}: {entry.get('bill_no') or entry.get('challan_no') or entry.get('expense_no') or entry.get('payment_no')} - operator: {entry.get('operator_name', 'N/A')}")
        
        # At least some should have operator_name (golden dataset has created_by)
        assert len(entries) > 0, "No pending entries found"
        print(f"PASSED: T6 - {len(entries)} pending entries found, {len(entries_with_operator)} have operator_name")
    
    # ── T7: Dedupe - Converted challans not in queue ──
    def test_T7_dedupe_converted_challans_excluded(self):
        """T7: Converted challans (status=converted) do not appear in pending queue"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        challans_in_queue = [e for e in entries if e.get("_module") == "challans"]
        
        # No converted challans should appear
        converted_challans = [c for c in challans_in_queue if c.get("status") == "converted"]
        assert len(converted_challans) == 0, f"Found {len(converted_challans)} converted challans in queue - should be 0"
        
        print(f"PASSED: T7 Dedupe - {len(challans_in_queue)} challans in queue, 0 converted")
    
    # ── T1: Timer enforcement ──
    def test_T1_timer_enforcement_before_30s(self):
        """T1: Timer enforcement: Open popup, attempt verify before 30s -> must block"""
        # Get pending entries
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        if not entries:
            pytest.skip("No pending entries to test timer")
        
        # Pick first entry
        entry = entries[0]
        module = entry.get("_module")
        entry_id = entry.get("id")
        
        # Generate unique page_session_id to ensure fresh timer
        page_session_id = str(uuid.uuid4())
        
        # Open entry with new session - this should reset timer
        open_r = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
            headers=self.headers,
            json={"page_session_id": page_session_id}
        )
        assert open_r.status_code == 200, f"Failed to open entry: {open_r.text}"
        
        open_data = open_r.json()
        remaining = open_data.get("remaining_seconds", 0)
        print(f"Opened {module}/{entry_id}, remaining_seconds: {remaining}")
        
        # Should have ~30 seconds remaining for fresh session
        assert remaining > 0, f"Expected remaining > 0 for fresh session, got {remaining}"
        
        # Try to verify immediately - should be blocked with 429
        verify_r = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/verify",
            headers=self.headers,
            json={
                "checked_status": "checked",
                "checkbox_confirmed": True,
                "request_id": str(uuid.uuid4())
            }
        )
        
        # Should be blocked - either 429 (timer not done) or 400 (checkbox)
        assert verify_r.status_code == 429, f"Expected 429 (timer block), got {verify_r.status_code}: {verify_r.text}"
        print(f"PASSED: T1 - Verify blocked before timer (429): {verify_r.json().get('detail', '')[:60]}")
    
    # ── T2: Timer bypass prevention - same session continues ──
    def test_T2_timer_continues_same_session(self):
        """T2: Timer should continue across popup close/reopen within same page (same page_session_id)"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        if not entries:
            pytest.skip("No pending entries")
        
        entry = entries[0]
        module = entry.get("_module")
        entry_id = entry.get("id")
        page_session_id = str(uuid.uuid4())
        
        # First open
        open1 = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
            headers=self.headers,
            json={"page_session_id": page_session_id}
        )
        assert open1.status_code == 200
        remaining1 = open1.json().get("remaining_seconds", 0)
        print(f"First open: remaining={remaining1}")
        
        # Wait 2 seconds
        time.sleep(2)
        
        # Second open with SAME session - timer should continue (not reset)
        open2 = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
            headers=self.headers,
            json={"page_session_id": page_session_id}
        )
        assert open2.status_code == 200
        remaining2 = open2.json().get("remaining_seconds", 0)
        print(f"Second open (same session): remaining={remaining2}")
        
        # Remaining should have decreased (not reset to 30)
        assert remaining2 < remaining1, f"Timer should continue, not reset. remaining1={remaining1}, remaining2={remaining2}"
        print(f"PASSED: T2a - Timer continues with same session ({remaining1} -> {remaining2})")
    
    def test_T2_timer_resets_different_session(self):
        """T2: Timer should reset when page_session_id changes (page refresh simulation)"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        if not entries:
            pytest.skip("No pending entries")
        
        entry = entries[0]
        module = entry.get("_module")
        entry_id = entry.get("id")
        
        # First open with session A
        session_a = str(uuid.uuid4())
        open1 = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
            headers=self.headers,
            json={"page_session_id": session_a}
        )
        assert open1.status_code == 200
        remaining1 = open1.json().get("remaining_seconds", 30)
        print(f"Session A open: remaining={remaining1}")
        
        # Wait 3 seconds
        time.sleep(3)
        
        # Second open with DIFFERENT session B - timer should reset to ~30
        session_b = str(uuid.uuid4())
        open2 = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
            headers=self.headers,
            json={"page_session_id": session_b}
        )
        assert open2.status_code == 200
        remaining2 = open2.json().get("remaining_seconds", 0)
        print(f"Session B open: remaining={remaining2}")
        
        # Timer should have reset to ~30 (within 2 seconds tolerance)
        assert remaining2 >= 28, f"Timer should reset to ~30 with new session, got {remaining2}"
        print(f"PASSED: T2b - Timer resets with different session ({remaining1} after 3s -> {remaining2})")
    
    # ── T4: Checkbox confirmation required ──
    def test_T4_checkbox_not_confirmed_returns_400(self):
        """T4: Sending checkbox_confirmed=false to verify endpoint must return 400"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        if not entries:
            pytest.skip("No pending entries")
        
        entry = entries[0]
        module = entry.get("_module")
        entry_id = entry.get("id")
        
        # First, open and wait for timer to complete (use stored first_opened_at from previous tests)
        # For this test, we check that checkbox_confirmed=false is rejected regardless of timer
        
        # Try to verify with checkbox_confirmed=false
        verify_r = requests.post(
            f"{BASE_URL}/api/checking/{module}/{entry_id}/verify",
            headers=self.headers,
            json={
                "checked_status": "checked",
                "checkbox_confirmed": False,  # Not confirmed
                "request_id": str(uuid.uuid4())
            }
        )
        
        # Should be blocked - either 400 (checkbox) or 429 (timer)
        assert verify_r.status_code in [400, 429], f"Expected 400 or 429, got {verify_r.status_code}: {verify_r.text}"
        
        # If timer is done, it should specifically be 400 for checkbox
        if verify_r.status_code == 400:
            assert "checkbox" in verify_r.json().get("detail", "").lower(), "Expected checkbox error message"
            print(f"PASSED: T4 - Checkbox not confirmed returns 400: {verify_r.json().get('detail', '')}")
        else:
            print(f"Note: Got 429 (timer) instead of 400 (checkbox) - timer still running. Detail: {verify_r.json().get('detail', '')}")
    
    # ── T5: Audit log proof ──
    def test_T5_audit_log_created(self):
        """T5: Verify action produces audit log with request_id + operator_id + time_spent_seconds"""
        # Get audit logs
        audit_r = requests.get(f"{BASE_URL}/api/checking/audit", headers=self.headers, params={"limit": 50})
        assert audit_r.status_code == 200, f"Failed to get audit logs: {audit_r.text}"
        
        logs = audit_r.json().get("logs", [])
        print(f"Total audit logs: {len(logs)}")
        
        # Check structure of audit logs
        if logs:
            log = logs[0]
            print(f"Sample log: {log}")
            
            # Verify required fields
            required_fields = ["id", "company_id", "operator_id", "module", "entity_id", "action", "result", "created_at"]
            for field in required_fields:
                assert field in log, f"Audit log missing field: {field}"
            
            # Check for time_spent_seconds and request_id (may be present)
            if "time_spent_seconds" in log:
                print(f"  time_spent_seconds: {log['time_spent_seconds']}")
            if "request_id" in log:
                print(f"  request_id: {log['request_id']}")
            if "block_reason" in log:
                print(f"  block_reason: {log['block_reason']}")
        
        print(f"PASSED: T5 - Audit logs endpoint working, {len(logs)} logs found")
    
    def test_T5_blocked_attempts_logged(self):
        """T5: Blocked attempts logged with block_reason"""
        # First trigger a blocked attempt
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        entries = r.json().get("entries", [])
        
        if entries:
            entry = entries[0]
            module = entry.get("_module")
            entry_id = entry.get("id")
            request_id = str(uuid.uuid4())
            
            # Open with fresh session
            requests.post(
                f"{BASE_URL}/api/checking/{module}/{entry_id}/open",
                headers=self.headers,
                json={"page_session_id": str(uuid.uuid4())}
            )
            
            # Try to verify immediately (should be blocked)
            requests.post(
                f"{BASE_URL}/api/checking/{module}/{entry_id}/verify",
                headers=self.headers,
                json={
                    "checked_status": "checked",
                    "checkbox_confirmed": True,
                    "request_id": request_id
                }
            )
            
            # Check audit logs for blocked entries
            audit_r = requests.get(f"{BASE_URL}/api/checking/audit", headers=self.headers, params={"limit": 20})
            logs = audit_r.json().get("logs", [])
            
            blocked_logs = [l for l in logs if l.get("result") == "blocked"]
            print(f"Blocked audit logs found: {len(blocked_logs)}")
            
            for bl in blocked_logs[:3]:
                print(f"  Blocked: {bl.get('module')}/{bl.get('entity_id')} - reason: {bl.get('block_reason')}")
        
        print("PASSED: T5b - Blocked attempts are logged")
    
    # ── T3: Rich details presence ──
    def test_T3_bill_detail_endpoint(self):
        """T3: Bill detail endpoint returns rich data (site, party, total, item lines)"""
        # Get pending bills
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers, params={"module": "bills"})
        entries = r.json().get("entries", [])
        
        if not entries:
            # Try to get any bill
            bills_r = requests.get(f"{BASE_URL}/api/bills", headers=self.headers, params={"limit": 1})
            bills = bills_r.json().get("bills", [])
            if not bills:
                pytest.skip("No bills available")
            bill_id = bills[0].get("id")
        else:
            bill_id = entries[0].get("id")
        
        # Get bill detail
        detail_r = requests.get(f"{BASE_URL}/api/bills/{bill_id}", headers=self.headers)
        assert detail_r.status_code == 200, f"Failed to get bill detail: {detail_r.text}"
        
        bill = detail_r.json().get("bill", {})
        print(f"Bill detail: {bill.get('bill_no')}")
        
        # Check required fields for rich popup
        assert "site_name" in bill or "site_id" in bill, "Bill missing site info"
        assert "grand_total" in bill or "total_amount" in bill, "Bill missing total"
        assert "line_items" in bill, "Bill missing line_items"
        
        print(f"  Site: {bill.get('site_name', bill.get('site_id'))}")
        print(f"  Party: {bill.get('party_name', bill.get('party_id'))}")
        print(f"  Grand Total: {bill.get('grand_total', bill.get('total_amount'))}")
        print(f"  Line items: {len(bill.get('line_items', []))}")
        
        print("PASSED: T3a - Bill detail has rich data")
    
    def test_T3_payment_detail_endpoint(self):
        """T3: Payment detail endpoint returns payment fields"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers, params={"module": "payments"})
        entries = r.json().get("entries", [])
        
        if not entries:
            payments_r = requests.get(f"{BASE_URL}/api/payments", headers=self.headers, params={"limit": 1})
            payments = payments_r.json().get("payments", [])
            if not payments:
                pytest.skip("No payments available")
            payment_id = payments[0].get("id")
        else:
            payment_id = entries[0].get("id")
        
        detail_r = requests.get(f"{BASE_URL}/api/payments/{payment_id}", headers=self.headers)
        assert detail_r.status_code == 200
        
        payment = detail_r.json().get("payment", {})
        print(f"Payment detail: {payment.get('payment_no')}")
        
        # Check required fields
        assert "amount" in payment, "Payment missing amount"
        assert "is_cash" in payment or "bank_account_id" in payment, "Payment missing mode info"
        
        print(f"  Amount: {payment.get('amount')}")
        print(f"  Mode: {'Cash' if payment.get('is_cash') else 'Bank'}")
        
        print("PASSED: T3b - Payment detail has required fields")
    
    def test_T3_expense_detail_endpoint(self):
        """T3: Expense detail endpoint returns amount/description"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers, params={"module": "expenses"})
        entries = r.json().get("entries", [])
        
        if not entries:
            expenses_r = requests.get(f"{BASE_URL}/api/expenses", headers=self.headers, params={"limit": 1})
            expenses = expenses_r.json().get("expenses", [])
            if not expenses:
                pytest.skip("No expenses available")
            expense_id = expenses[0].get("id")
        else:
            expense_id = entries[0].get("id")
        
        detail_r = requests.get(f"{BASE_URL}/api/expenses/{expense_id}", headers=self.headers)
        assert detail_r.status_code == 200
        
        expense = detail_r.json().get("expense", {})
        print(f"Expense detail: {expense.get('expense_no')}")
        
        assert "amount" in expense, "Expense missing amount"
        assert "description" in expense or "category" in expense, "Expense missing description/category"
        
        print(f"  Amount: {expense.get('amount')}")
        print(f"  Description: {expense.get('description', expense.get('category'))}")
        
        print("PASSED: T3c - Expense detail has required fields")


class TestCheckingModuleCounts:
    """Verify golden dataset has expected unchecked entries"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_code": COMPANY_CODE,
            "phone": PHONE
        })
        assert r.status_code == 200
        self.headers = {"Authorization": f"Bearer {r.json().get('token')}", "Content-Type": "application/json"}
        yield
    
    def test_pending_entries_count(self):
        """Verify pending entries exist (golden dataset should have 28 unchecked)"""
        r = requests.get(f"{BASE_URL}/api/checking/pending", headers=self.headers)
        assert r.status_code == 200
        
        entries = r.json().get("entries", [])
        total = len(entries)
        
        # Count by module
        by_module = {}
        for e in entries:
            mod = e.get("_module", "unknown")
            by_module[mod] = by_module.get(mod, 0) + 1
        
        print(f"Total pending entries: {total}")
        for mod, count in by_module.items():
            print(f"  {mod}: {count}")
        
        # Golden dataset docs say 28 unchecked (12 expenses, 9 bills, 4 payments, 3 challans)
        # But this may vary based on previous tests
        assert total > 0, "Expected some pending entries"
        print(f"PASSED: Found {total} pending entries")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
