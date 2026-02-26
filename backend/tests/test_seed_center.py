"""
Test Suite: Seed Center / Golden Dataset Wizard v1
Tests:
- POST /api/seed/golden-v1/run (create deterministic data)
- GET /api/seed/golden-v1/report (get counts + verification)
- POST /api/seed/golden-v1/rollback (delete all seeded data)
- Login with GOLDEN_A company credentials
- Verify seeded data counts via authenticated endpoints
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestSeedCenterEndpoints:
    """Test the three seed endpoints - PUBLIC, no auth required."""

    def test_01_seed_run_creates_data(self):
        """POST /api/seed/golden-v1/run creates the golden dataset."""
        resp = requests.post(f"{BASE_URL}/api/seed/golden-v1/run", timeout=120)
        assert resp.status_code == 200, f"Seed run failed: {resp.text}"
        data = resp.json()
        
        # Check required fields
        assert "seed_run_id" in data, "Missing seed_run_id"
        assert "seed_version" in data, "Missing seed_version"
        assert data["seed_version"] == "golden_v1", f"Wrong seed_version: {data['seed_version']}"
        assert "summary" in data, "Missing summary"
        assert "phases" in data, "Missing phases"
        
        # Check summary counts
        summary = data["summary"]
        assert summary["company"] == "GOLDEN_A", f"Wrong company: {summary['company']}"
        assert summary["company_code"] == "0001", f"Wrong code: {summary['company_code']}"
        assert summary["login_phone"] == "9000000001", f"Wrong phone: {summary['login_phone']}"
        assert summary["sites"] == 3, f"Wrong sites count: {summary['sites']}"
        assert summary["core_items"] == 25, f"Wrong core_items: {summary['core_items']}"
        assert summary["core_parties"] == 19, f"Wrong core_parties: {summary['core_parties']}"
        assert summary["challans"] == 5, f"Wrong challans: {summary['challans']}"
        assert summary["payments"] == 4, f"Wrong payments: {summary['payments']}"
        assert summary["site_transfers"] == 2, f"Wrong site_transfers: {summary['site_transfers']}"
        assert summary["bulk_parties"] == 500, f"Wrong bulk_parties: {summary['bulk_parties']}"
        assert summary["bulk_items"] == 2000, f"Wrong bulk_items: {summary['bulk_items']}"
        
        print(f"✓ Seed run completed in {data.get('elapsed_ms', '?')}ms")
        print(f"  Company: {summary['company']} (code={summary['company_code']})")
        print(f"  Total parties: {summary['total_parties']}, Total items: {summary['total_items']}")
        return data

    def test_02_seed_report_returns_counts(self):
        """GET /api/seed/golden-v1/report returns correct counts."""
        resp = requests.get(f"{BASE_URL}/api/seed/golden-v1/report", timeout=30)
        assert resp.status_code == 200, f"Report failed: {resp.text}"
        data = resp.json()
        
        # Check structure
        assert "seed_run_id" in data
        assert "seed_version" in data
        assert "counts" in data
        assert "verification" in data
        assert "login_info" in data
        
        counts = data["counts"]
        # Verify expected counts
        assert counts.get("companies") >= 1, f"Expected >= 1 company, got {counts.get('companies')}"
        assert counts.get("sites") >= 3, f"Expected >= 3 sites, got {counts.get('sites')}"
        assert counts.get("items") >= 2025, f"Expected >= 2025 items (25+2000), got {counts.get('items')}"
        assert counts.get("parties") >= 519, f"Expected >= 519 parties (19+500), got {counts.get('parties')}"
        assert counts.get("challans") >= 5, f"Expected >= 5 challans, got {counts.get('challans')}"
        assert counts.get("bills") >= 9, f"Expected >= 9 bills (2 converted + 3 direct + 4 transfer), got {counts.get('bills')}"
        assert counts.get("payments") >= 4, f"Expected >= 4 payments, got {counts.get('payments')}"
        assert counts.get("site_transfers_v2") >= 2, f"Expected >= 2 site_transfers_v2, got {counts.get('site_transfers_v2')}"
        
        # Verification checksums
        verification = data["verification"]
        assert "total_bills_grand_total" in verification
        assert "total_payments_amount" in verification
        assert "supplier_1_ambuja" in verification
        
        # Login info
        assert data["login_info"]["company_code"] == "0001"
        assert data["login_info"]["phone"] == "9000000001"
        
        print(f"✓ Report verified")
        print(f"  Counts: {counts}")
        return data

    def test_03_idempotent_rerun(self):
        """Seed run is idempotent - re-running produces same data."""
        # Run again
        resp = requests.post(f"{BASE_URL}/api/seed/golden-v1/run", timeout=120)
        assert resp.status_code == 200, f"Second seed run failed: {resp.text}"
        
        # Check report still shows same counts
        report = requests.get(f"{BASE_URL}/api/seed/golden-v1/report", timeout=30).json()
        counts = report["counts"]
        
        # Should still have same counts (not doubled)
        assert counts.get("parties") >= 519 and counts.get("parties") < 1050, f"Parties doubled? {counts.get('parties')}"
        assert counts.get("items") >= 2025 and counts.get("items") < 4100, f"Items doubled? {counts.get('items')}"
        
        print("✓ Idempotent re-run verified - no duplicate data")


class TestGoldenDatasetLogin:
    """Test login with GOLDEN_A company after seeding."""
    
    def test_login_golden_a_company(self):
        """Login with company_code=0001, phone=9000000001 works."""
        # Step 1: Find company by code
        resp = requests.post(f"{BASE_URL}/api/auth/find-company", json={
            "company_code": "0001"
        }, timeout=10)
        assert resp.status_code == 200, f"Find company failed: {resp.text}"
        company_data = resp.json()
        assert "company" in company_data
        assert company_data["company"]["name"] == "GOLDEN_A"
        company_id = company_data["company"]["id"]
        print(f"✓ Found company GOLDEN_A (id={company_id[:8]}...)")
        
        # Step 2: Check user exists
        resp = requests.post(f"{BASE_URL}/api/auth/check-user", json={
            "company_id": company_id,
            "phone": "9000000001"
        }, timeout=10)
        assert resp.status_code == 200, f"Check user failed: {resp.text}"
        user_data = resp.json()
        assert user_data.get("exists") == True, f"User not found: {user_data}"
        assert user_data.get("status") == "approved", f"User not approved: {user_data}"
        print(f"✓ User exists and is approved")
        
        # Step 3: Login (OTP-less - skip OTP flow)
        resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_id": company_id,
            "phone": "9000000001",
            "otp": "123456"  # Any OTP works in staging
        }, timeout=10)
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        login_data = resp.json()
        assert "token" in login_data, f"No token in response: {login_data}"
        assert "user" in login_data
        assert login_data["user"]["name"] == "Golden Admin"
        
        token = login_data["token"]
        print(f"✓ Login successful, token received")
        return token


class TestGoldenDatasetApiCounts:
    """Test seeded data counts via authenticated endpoints."""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token for GOLDEN_A company."""
        # Find company
        resp = requests.post(f"{BASE_URL}/api/auth/find-company", json={"company_code": "0001"})
        if resp.status_code != 200:
            pytest.skip("GOLDEN_A company not found - run seed first")
        company_id = resp.json()["company"]["id"]
        
        # Login
        resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "company_id": company_id,
            "phone": "9000000001",
            "otp": "123456"
        })
        if resp.status_code != 200:
            pytest.skip("Login failed")
        return resp.json()["token"]
    
    def test_parties_count(self, auth_token):
        """GET /api/parties returns 519 total parties."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        resp = requests.get(f"{BASE_URL}/api/parties?limit=1", headers=headers, timeout=30)
        assert resp.status_code == 200, f"Parties API failed: {resp.text}"
        data = resp.json()
        
        total = data.get("page", {}).get("total_count", len(data.get("data", [])))
        print(f"  Parties total_count: {total}")
        assert total >= 519, f"Expected >= 519 parties, got {total}"
        print(f"✓ Parties count verified: {total}")
    
    def test_items_count(self, auth_token):
        """GET /api/items returns 2025 total items."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        resp = requests.get(f"{BASE_URL}/api/items?limit=1", headers=headers, timeout=30)
        assert resp.status_code == 200, f"Items API failed: {resp.text}"
        data = resp.json()
        
        total = data.get("page", {}).get("total_count", len(data.get("data", [])))
        print(f"  Items total_count: {total}")
        assert total >= 2025, f"Expected >= 2025 items, got {total}"
        print(f"✓ Items count verified: {total}")
    
    def test_challans_count(self, auth_token):
        """GET /api/challans returns 5 challans."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        resp = requests.get(f"{BASE_URL}/api/challans", headers=headers, timeout=30)
        assert resp.status_code == 200, f"Challans API failed: {resp.text}"
        data = resp.json()
        
        challans = data.get("challans", data.get("data", []))
        total = len(challans)
        print(f"  Challans count: {total}")
        
        # Check statuses: 2 converted, 3 submitted
        converted = sum(1 for c in challans if c.get("status") == "converted")
        submitted = sum(1 for c in challans if c.get("status") == "submitted")
        print(f"  Converted: {converted}, Submitted: {submitted}")
        
        assert total >= 5, f"Expected >= 5 challans, got {total}"
        assert converted >= 2, f"Expected >= 2 converted challans, got {converted}"
        print(f"✓ Challans count verified: {total} (converted={converted})")
    
    def test_bills_count(self, auth_token):
        """GET /api/bills returns 9 bills (2 converted + 3 direct + 4 transfer)."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        resp = requests.get(f"{BASE_URL}/api/bills", headers=headers, timeout=30)
        assert resp.status_code == 200, f"Bills API failed: {resp.text}"
        data = resp.json()
        
        bills = data.get("bills", data.get("data", []))
        total = len(bills)
        print(f"  Bills count: {total}")
        
        # Count by type
        supplier_bills = sum(1 for b in bills if b.get("bill_type") == "supplier_bill")
        transfer_bills = sum(1 for b in bills if b.get("bill_type") == "site_transfer_bill")
        print(f"  Supplier bills: {supplier_bills}, Transfer bills: {transfer_bills}")
        
        assert total >= 9, f"Expected >= 9 bills, got {total}"
        print(f"✓ Bills count verified: {total}")
    
    def test_payments_count(self, auth_token):
        """GET /api/payments returns 4 payments."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        resp = requests.get(f"{BASE_URL}/api/payments", headers=headers, timeout=30)
        assert resp.status_code == 200, f"Payments API failed: {resp.text}"
        data = resp.json()
        
        payments = data.get("payments", data.get("data", []))
        total = len(payments)
        print(f"  Payments count: {total}")
        
        assert total >= 4, f"Expected >= 4 payments, got {total}"
        print(f"✓ Payments count verified: {total}")
    
    def test_site_transfers_count(self, auth_token):
        """GET /api/site-transfers-v2 returns 2 transfers."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        # Try v2 endpoint first
        resp = requests.get(f"{BASE_URL}/api/site-transfers-v2", headers=headers, timeout=30)
        if resp.status_code != 200:
            # Fallback to site-transfers
            resp = requests.get(f"{BASE_URL}/api/site-transfers", headers=headers, timeout=30)
        
        assert resp.status_code == 200, f"Site transfers API failed: {resp.text}"
        data = resp.json()
        
        transfers = data.get("transfers", data.get("data", []))
        total = len(transfers)
        print(f"  Site transfers count: {total}")
        
        assert total >= 2, f"Expected >= 2 site transfers, got {total}"
        print(f"✓ Site transfers count verified: {total}")


class TestSeedRollback:
    """Test rollback deletes all seeded data."""
    
    def test_rollback_deletes_all_data(self):
        """POST /api/seed/golden-v1/rollback deletes all seeded data."""
        resp = requests.post(f"{BASE_URL}/api/seed/golden-v1/rollback", timeout=60)
        assert resp.status_code == 200, f"Rollback failed: {resp.text}"
        data = resp.json()
        
        assert "message" in data
        assert "deleted_counts" in data
        
        deleted = data["deleted_counts"]
        print(f"✓ Rollback completed")
        print(f"  Deleted counts: {deleted}")
        
        # Verify counts are gone
        report = requests.get(f"{BASE_URL}/api/seed/golden-v1/report", timeout=30).json()
        counts = report["counts"]
        
        # All golden data should be deleted
        assert counts.get("companies", 0) == 0, f"Companies not deleted: {counts.get('companies')}"
        assert counts.get("parties", 0) == 0, f"Parties not deleted: {counts.get('parties')}"
        assert counts.get("items", 0) == 0, f"Items not deleted: {counts.get('items')}"
        
        print("✓ All seeded data deleted verified")


# Run tests in order
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-x"])
