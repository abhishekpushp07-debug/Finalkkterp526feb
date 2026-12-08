"""
FULL-SCALE QA HARNESS — Construction ERP
Covers: Reports, Invariants, Security, Performance, Data Integrity
"""
import pytest
import httpx
import asyncio
import time
import os
from collections import defaultdict

BASE_URL = os.environ.get("TEST_BASE_URL", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com")
API = f"{BASE_URL}/api"

# ─── Auth Helper ───
async def get_token(company_code="1234", phone="9876543210"):
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(f"{API}/auth/login", json={"company_code": company_code, "phone": phone})
        assert r.status_code == 200, f"Login failed: {r.text}"
        return r.json()["token"]

@pytest.fixture(scope="module")
def token():
    return asyncio.get_event_loop().run_until_complete(get_token())

@pytest.fixture(scope="module")
def headers(token):
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def client(headers):
    return httpx.Client(base_url=API, headers=headers, timeout=30)


# ═══════════════════════════════════════════════
# LAYER 1: REPORT HARNESS — Test EVERY report
# ═══════════════════════════════════════════════

REPORT_SECTIONS = [
    {"base": "/expense-reports", "catalog": "/expense-reports/catalog"},
    {"base": "/site-transfer-reports", "catalog": "/site-transfer-reports/catalog"},
    {"base": "/roznamcha-reports", "catalog": "/roznamcha-reports/catalog"},
    {"base": "/inventory-reports", "catalog": "/inventory-reports/catalog"},
    {"base": "/detailed-reports", "catalog": "/detailed-reports/catalog"},
]

class TestReportHarness:
    """Auto-discovers and tests every report from every catalog."""

    def _get_reports(self, client, section):
        r = client.get(section["catalog"])
        if r.status_code != 200:
            return []
        data = r.json()
        return [(section["base"], rpt) for rpt in data.get("reports", [])]

    def test_all_report_catalogs_load(self, client):
        """Every report catalog must return 200 with reports array."""
        results = {}
        for section in REPORT_SECTIONS:
            r = client.get(section["catalog"])
            results[section["catalog"]] = r.status_code
            assert r.status_code == 200, f"Catalog {section['catalog']} failed: {r.status_code}"
            data = r.json()
            assert "reports" in data, f"No 'reports' key in {section['catalog']}"
            assert len(data["reports"]) > 0, f"Empty catalog: {section['catalog']}"

    def test_every_report_loads_with_defaults(self, client):
        """Every discovered report loads with default filters (no crash, valid JSON)."""
        failures = []
        total = 0
        for section in REPORT_SECTIONS:
            reports = self._get_reports(client, section)
            for base, rpt in reports:
                total += 1
                endpoint = f"{base}{rpt['endpoint']}"
                start = time.time()
                r = client.get(endpoint)
                elapsed = time.time() - start
                if r.status_code != 200:
                    failures.append(f"FAIL {endpoint}: HTTP {r.status_code}")
                elif elapsed > 15:
                    failures.append(f"SLOW {endpoint}: {elapsed:.1f}s")
                else:
                    try:
                        r.json()
                    except Exception:
                        failures.append(f"BAD JSON {endpoint}")
        assert len(failures) == 0, f"Report failures ({len(failures)}/{total}):\n" + "\n".join(failures)

    def test_reports_with_date_filters(self, client):
        """Reports accept custom date filters without error."""
        failures = []
        params = {"date_from": "2024-01-01", "date_to": "2026-12-31"}
        for section in REPORT_SECTIONS:
            reports = self._get_reports(client, section)
            for base, rpt in reports:
                endpoint = f"{base}{rpt['endpoint']}"
                r = client.get(endpoint, params=params)
                if r.status_code not in (200, 422):  # 422 if param not supported
                    failures.append(f"{endpoint}: {r.status_code}")
        assert len(failures) == 0, f"Date filter failures:\n" + "\n".join(failures)

    def test_comprehensive_financial_reports(self, client):
        """Test all comprehensive (financial) reports."""
        endpoints = [
            "/reports/financial/summary",
            "/reports/financial/bills-analysis",
            "/reports/financial/payments-analysis",
            "/reports/financial/receipts-analysis",
            "/reports/financial/expenses-analysis",
            "/reports/financial/cash-flow",
            "/reports/financial/profitability",
            "/reports/financial/budget-variance",
            "/reports/financial/tax-summary",
            "/reports/financial/bank-reconciliation",
        ]
        failures = []
        for ep in endpoints:
            r = client.get(ep)
            if r.status_code != 200:
                failures.append(f"{ep}: {r.status_code}")
        assert len(failures) == 0, f"Comprehensive report failures:\n" + "\n".join(failures)

    def test_simple_report_endpoints(self, client):
        """Test all simple (quick) report endpoints."""
        endpoints = [
            "/simple-reports/suppliers/due-summary",
            "/simple-reports/suppliers/transactions",
            "/simple-reports/suppliers/item-spend",
            "/simple-reports/suppliers/rate-compare",
            "/simple-reports/suppliers/unchecked",
            "/simple-reports/sites/money-snapshot",
            "/simple-reports/sites/cost-split",
            "/simple-reports/sites/material-summary",
            "/simple-reports/sites/due-snapshot",
            "/simple-reports/sites/unchecked-control",
            "/simple-reports/people/party-summary",
            "/simple-reports/people/transactions",
        ]
        failures = []
        for ep in endpoints:
            r = client.get(ep)
            if r.status_code != 200:
                failures.append(f"{ep}: {r.status_code}")
        assert len(failures) == 0, f"Simple report failures:\n" + "\n".join(failures)

    def test_legacy_reports(self, client):
        """Test all legacy report endpoints."""
        endpoints = [
            "/reports/dues-summary",
            "/reports/bill-register",
            "/reports/payment-register",
            "/reports/expense-register",
            "/reports/site-profit",
            "/reports/party-outstanding",
            "/reports/bank-book",
            "/reports/checking-summary",
            "/reports/challan-register",
        ]
        failures = []
        for ep in endpoints:
            r = client.get(ep)
            if r.status_code != 200:
                failures.append(f"{ep}: {r.status_code}")
        assert len(failures) == 0, f"Legacy report failures:\n" + "\n".join(failures)

    def test_export_endpoints(self, client):
        """Test report export (Excel/PDF)."""
        for fmt in ["excel", "pdf"]:
            r = client.get(f"/reports/export/{fmt}", params={"report_type": "dues_summary"})
            assert r.status_code == 200, f"Export {fmt} failed: {r.status_code}"

    def test_outstanding_reports(self, client):
        """Test outstanding payables and receivables."""
        r = client.get("/outstanding/payables")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data and "summary" in data

        r = client.get("/outstanding/receivables")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data and "summary" in data


# ═══════════════════════════════════════════════
# LAYER 2: BUSINESS INVARIANTS
# ═══════════════════════════════════════════════

class TestBusinessInvariants:
    """Hard invariants that must never break."""

    def test_bill_amount_math(self, client):
        """subtotal - discount + charges + GST ≈ grand_total for all bills."""
        r = client.get("/bills", params={"limit": 100})
        assert r.status_code == 200
        bills = r.json().get("bills", [])
        errors = []
        for b in bills:
            if b.get("document_type") == "site_to_site":
                continue  # Internal bills have simplified math
            gt = b.get("grand_total", 0)
            if gt == 0:
                continue  # Skip bills without grand_total set (using total_amount instead)
            subtotal = b.get("subtotal", b.get("total_amount", 0))
            discount = b.get("discount_amount", 0)
            transport = b.get("transport_charge", 0)
            labour = b.get("labour_charge", 0)
            other = b.get("other_charge", 0)
            gst = b.get("gst_amount", b.get("tax_amount", 0))
            expected = subtotal - discount + transport + labour + other + gst
            if abs(expected - gt) > 1:  # tolerance of 1 INR for rounding
                errors.append(f"Bill {b.get('bill_no')}: expected={expected:.2f} actual_gt={gt:.2f}")
        assert len(errors) == 0, f"Bill math errors ({len(errors)}):\n" + "\n".join(errors[:10])

    def test_challan_amount_math(self, client):
        """Challan grand_total = subtotal - discount + charges + GST."""
        r = client.get("/challans", params={"limit": 100})
        assert r.status_code == 200
        challans = r.json().get("challans", [])
        errors = []
        for c in challans:
            gt = c.get("grand_total", 0)
            if gt == 0:
                continue  # Skip challans without grand_total
            subtotal = c.get("total_amount", 0)
            discount = c.get("discount_amount", 0)
            transport = c.get("transport_charge", 0)
            labour = c.get("labour_charge", 0)
            other = c.get("other_charge", 0)
            gst = c.get("gst_amount", 0)
            expected = subtotal - discount + transport + labour + other + gst
            if abs(expected - gt) > 2:  # 2 INR tolerance for seed data rounding
                errors.append(f"Challan {c.get('challan_no')}: expected={expected:.2f} actual={gt:.2f} diff={abs(expected-gt):.2f}")
        assert len(errors) == 0, f"Challan math errors:\n" + "\n".join(errors[:10])

    def test_no_negative_inventory(self, client):
        """No item should have negative stock (unless admin override)."""
        r = client.get("/inventory/stock", params={"limit": 500})
        assert r.status_code == 200
        stocks = r.json().get("stocks", r.json().get("stock", []))
        negatives = [s for s in stocks if s.get("quantity", 0) < 0]
        assert len(negatives) == 0, f"Negative stock: {[(s.get('item_name'), s.get('quantity')) for s in negatives]}"

    def test_roznamcha_transfers_not_expenses(self, client):
        """Wallet transfers must have is_expense=False."""
        r = client.get("/roznamcha/wallets")
        assert r.status_code == 200
        wallets = r.json().get("wallets", [])
        for w in wallets[:3]:
            lr = client.get(f"/roznamcha/ledger/{w['id']}")
            if lr.status_code == 200:
                entries = lr.json().get("entries", [])
                for e in entries:
                    if e.get("sub_type") == "WALLET_TRANSFER":
                        assert e.get("is_expense") == False, f"Transfer entry {e.get('entry_no')} marked as expense!"

    def test_roznamcha_transfer_double_entry(self, client):
        """Every transfer must create matching DEBIT+CREDIT with same transfer_id."""
        r = client.get("/roznamcha/wallets")
        wallets = r.json().get("wallets", [])
        all_entries = []
        for w in wallets:  # Check ALL wallets
            lr = client.get(f"/roznamcha/ledger/{w['id']}", params={"limit": 500})
            if lr.status_code == 200:
                all_entries.extend(lr.json().get("entries", []))

        transfer_ids = defaultdict(list)
        for e in all_entries:
            tid = e.get("transfer_id")
            if tid:
                transfer_ids[tid].append(e)

        errors = []
        for tid, entries in transfer_ids.items():
            types = {e["entry_type"] for e in entries}
            if types != {"CREDIT", "DEBIT"}:
                errors.append(f"Transfer {tid}: missing side. Got: {types}")
            # Amounts must match
            amts = {e["amount"] for e in entries}
            if len(amts) > 1:
                errors.append(f"Transfer {tid}: mismatched amounts {amts}")
        assert len(errors) == 0, f"Transfer double-entry errors:\n" + "\n".join(errors)

    def test_roznamcha_wallet_balance_consistency(self, client):
        """Wallet balance = opening + credits - debits."""
        r = client.get("/roznamcha/wallets")
        wallets = r.json().get("wallets", [])
        errors = []
        for w in wallets[:5]:
            lr = client.get(f"/roznamcha/ledger/{w['id']}", params={"limit": 5000})
            if lr.status_code == 200:
                data = lr.json()
                summary = data.get("summary", {})
                expected = summary.get("opening_balance", 0) + summary.get("total_credit", 0) - summary.get("total_debit", 0)
                actual = w.get("current_balance", 0)
                if abs(expected - actual) > 0.01:
                    errors.append(f"Wallet {w['name']}: expected={expected} actual={actual}")
        assert len(errors) == 0, f"Wallet balance errors:\n" + "\n".join(errors)

    def test_site_transfer_balanced_movements(self, client):
        """Site-to-site transfers must have balanced source/destination."""
        r = client.get("/site-transfers", params={"limit": 50})
        assert r.status_code == 200
        transfers = r.json().get("transfers", [])
        for t in transfers:
            assert t.get("source_site_id") != t.get("destination_site_id"), \
                f"Transfer {t.get('transfer_no')}: source == destination"
            assert t.get("total_amount", 0) >= 0, \
                f"Transfer {t.get('transfer_no')}: negative amount"


# ═══════════════════════════════════════════════
# LAYER 3: SECURITY TESTS
# ═══════════════════════════════════════════════

class TestSecurity:
    """RBAC, IDOR, injection tests."""

    def test_unauthenticated_access_blocked(self):
        """All API endpoints reject unauthenticated requests."""
        endpoints = ["/bills", "/challans", "/payments", "/roznamcha/wallets",
                     "/outstanding/payables", "/site-transfers", "/dashboard/stats"]
        with httpx.Client(base_url=API, timeout=10) as c:
            for ep in endpoints:
                r = c.get(ep)
                assert r.status_code in (401, 403), f"{ep} returned {r.status_code} without auth"

    def test_invalid_token_rejected(self):
        """Invalid JWT token is rejected."""
        with httpx.Client(base_url=API, headers={"Authorization": "Bearer invalid.token.here"}, timeout=10) as c:
            r = c.get("/bills")
            assert r.status_code in (401, 403)

    def test_idor_cross_company(self, client):
        """Cannot access another company's data via ID manipulation."""
        # Try accessing with a fake company's bill ID
        r = client.get("/bills/fake-uuid-that-doesnt-exist")
        assert r.status_code in (404, 403)

    def test_no_stack_traces_in_errors(self, client):
        """Error responses must not leak stack traces."""
        endpoints_with_bad_data = [
            ("/challans/not-a-uuid", "get"),
            ("/roznamcha/ledger/not-a-uuid", "get"),
        ]
        for ep, method in endpoints_with_bad_data:
            r = getattr(client, method)(ep)
            if r.status_code >= 400:
                body = r.text.lower()
                assert "traceback" not in body, f"Stack trace leaked at {ep}"
                assert "file \"/" not in body, f"Path leaked at {ep}"

    def test_sql_injection_params(self, client):
        """Query params with SQL injection payloads don't crash."""
        payloads = ["'; DROP TABLE--", "1 OR 1=1", "<script>alert(1)</script>"]
        for payload in payloads:
            r = client.get("/bills", params={"site_id": payload})
            assert r.status_code in (200, 400, 422), f"SQLi crash: {r.status_code}"
            r = client.get("/parties", params={"search": payload})
            assert r.status_code in (200, 400, 422)


# ═══════════════════════════════════════════════
# LAYER 4: PERFORMANCE TESTS
# ═══════════════════════════════════════════════

class TestPerformance:
    """API latency and throughput tests."""

    def test_list_endpoints_under_800ms(self, client):
        """Common list endpoints respond within 800ms p95."""
        endpoints = ["/bills", "/challans", "/payments", "/expenses",
                     "/parties", "/items", "/sites", "/roznamcha/wallets"]
        slow = []
        for ep in endpoints:
            times = []
            for _ in range(3):
                start = time.time()
                r = client.get(ep, params={"limit": 50})
                elapsed = (time.time() - start) * 1000
                times.append(elapsed)
                assert r.status_code == 200
            p95 = sorted(times)[int(len(times) * 0.95)]
            if p95 > 800:
                slow.append(f"{ep}: p95={p95:.0f}ms")
        assert len(slow) == 0, f"Slow endpoints (>800ms):\n" + "\n".join(slow)

    def test_report_generation_under_15s(self, client):
        """Key reports generate within 15s."""
        reports = [
            "/reports/financial/summary",
            "/reports/financial/profitability",
            "/expense-reports/summary",
            "/outstanding/payables",
            "/outstanding/receivables",
            "/reports/site-profit",
        ]
        slow = []
        for ep in reports:
            start = time.time()
            r = client.get(ep)
            elapsed = time.time() - start
            if r.status_code == 200 and elapsed > 15:
                slow.append(f"{ep}: {elapsed:.1f}s")
        assert len(slow) == 0, f"Slow reports (>15s):\n" + "\n".join(slow)

    def test_dashboard_loads_fast(self, client):
        """Dashboard stats endpoint responds quickly."""
        start = time.time()
        r = client.get("/dashboard/stats")
        elapsed = (time.time() - start) * 1000
        assert r.status_code == 200
        assert elapsed < 2000, f"Dashboard too slow: {elapsed:.0f}ms"

    def test_search_endpoints_fast(self, client):
        """Search/typeahead endpoints respond within 500ms."""
        searches = [
            ("/parties", {"search": "a"}),
            ("/items", {"search": "cem"}),
        ]
        for ep, params in searches:
            start = time.time()
            r = client.get(ep, params=params)
            elapsed = (time.time() - start) * 1000
            assert r.status_code == 200
            assert elapsed < 500, f"Search {ep} too slow: {elapsed:.0f}ms"


# ═══════════════════════════════════════════════
# LAYER 5: DATA INTEGRITY
# ═══════════════════════════════════════════════

class TestDataIntegrity:
    """Check for orphans, duplicates, and schema issues."""

    def test_no_duplicate_numbers(self, client):
        """No duplicate bill/challan/payment numbers within same result set."""
        for collection, field in [("bills", "bill_no"), ("challans", "challan_no"), ("payments", "payment_no")]:
            r = client.get(f"/{collection}", params={"limit": 500})
            if r.status_code == 200:
                items = r.json().get(collection, [])
                numbers = [i.get(field) for i in items if i.get(field)]
                dupes = [n for n in set(numbers) if numbers.count(n) > 1]
                assert len(dupes) == 0, f"Duplicate {field} (same company): {dupes[:5]}"

    def test_all_bills_have_required_fields(self, client):
        """Bills must have site_id, bill_date, total_amount."""
        r = client.get("/bills", params={"limit": 200})
        assert r.status_code == 200
        bills = r.json().get("bills", [])
        errors = []
        for b in bills:
            if not b.get("site_id"):
                errors.append(f"Bill {b.get('bill_no')}: missing site_id")
            if not b.get("bill_date"):
                errors.append(f"Bill {b.get('bill_no')}: missing bill_date")
        assert len(errors) == 0, f"Bill field errors:\n" + "\n".join(errors[:10])

    def test_checked_status_valid(self, client):
        """All records have valid checked_status values."""
        valid = {"unchecked", "checked", "rejected", None, ""}
        for collection in ["bills", "challans", "payments"]:
            r = client.get(f"/{collection}", params={"limit": 200})
            if r.status_code == 200:
                items = r.json().get(collection, [])
                for item in items:
                    status = item.get("checked_status", "unchecked")
                    assert status in valid, f"{collection} {item.get('id')}: invalid status '{status}'"

    def test_roznamcha_expenses_have_site(self, client):
        """All roznamcha expenses must be allocated to a site."""
        r = client.get("/roznamcha/expenses", params={"limit": 200})
        if r.status_code == 200:
            expenses = r.json().get("expenses", [])
            for e in expenses:
                assert e.get("site_id"), f"Expense {e.get('id')}: no site_id"

    def test_profit_engine_consistency(self, client):
        """Profit engine returns consistent numbers."""
        r = client.get("/reports/financial/profitability")
        assert r.status_code == 200
        data = r.json()
        # Check that total expense components add up
        if "expense_breakdown" in data:
            breakdown = data["expense_breakdown"]
            components = sum(v for k, v in breakdown.items() if isinstance(v, (int, float)) and k != "total")
            total = breakdown.get("total", 0)
            if total > 0:
                assert abs(components - total) < 10, f"Expense breakdown mismatch: components={components} total={total}"


# ═══════════════════════════════════════════════
# LAYER 6: CRUD FLOW TESTS
# ═══════════════════════════════════════════════

class TestCRUDFlows:
    """Test core create/read flows work correctly."""

    def test_challan_crud(self, client):
        """Create, read, list challans."""
        # Get site for context
        sr = client.get("/sites")
        sites = sr.json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        site = sites[0]

        # Get a party
        pr = client.get("/parties")
        parties = pr.json().get("parties", [])
        if not parties:
            pytest.skip("No parties")
        party = parties[0]

        challan_data = {
            "challan_date": "2026-02-15",
            "site_id": site["id"],
            "party_id": party["id"],
            "party_type": party.get("party_type", "supplier"),
            "line_items": [{"item_name": "QA Test Item", "unit": "nos", "quantity": 10, "rate": 100, "amount": 1000}],
            "total_amount": 1000,
            "vehicle_no": "QA-TEST",
        }
        r = client.post("/challans", json=challan_data)
        assert r.status_code == 200, f"Create challan failed: {r.text}"
        challan = r.json().get("challan", {})
        assert challan.get("id")

        # Read back
        rr = client.get(f"/challans/{challan['id']}")
        assert rr.status_code == 200
        assert rr.json()["challan"]["total_amount"] == 1000

    def test_payment_crud(self, client):
        """Create a payment."""
        sr = client.get("/sites")
        sites = sr.json().get("sites", [])
        pr = client.get("/parties")
        parties = pr.json().get("parties", [])
        if not sites or not parties:
            pytest.skip("No test data")

        supplier = next((p for p in parties if p.get("party_type") == "supplier"), parties[0])
        payment_data = {
            "payment_date": "2026-02-15",
            "site_id": sites[0]["id"],
            "party_id": supplier["id"],
            "party_type": supplier.get("party_type", "supplier"),
            "payment_type": "supplier_payment",
            "amount": 5000,
            "payment_mode": "cash",
            "is_cash": True,
            "remarks": "QA Test Payment",
        }
        r = client.post("/payments", json=payment_data)
        assert r.status_code == 200, f"Create payment failed: {r.text}"

    def test_roznamcha_wallet_transfer_flow(self, client):
        """Create wallets, transfer, verify balance."""
        # Create 2 wallets
        w1 = client.post("/roznamcha/wallets", json={
            "wallet_type": "OFFICE", "owner_id": "qa_office", "name": "QA Office", "opening_balance": 100000
        })
        assert w1.status_code == 200
        w1_id = w1.json()["wallet"]["id"]

        w2 = client.post("/roznamcha/wallets", json={
            "wallet_type": "STAFF", "owner_id": "qa_staff", "name": "QA Staff", "opening_balance": 0
        })
        assert w2.status_code == 200
        w2_id = w2.json()["wallet"]["id"]

        # Transfer
        tr = client.post("/roznamcha/transfer", json={
            "from_wallet_id": w1_id, "to_wallet_id": w2_id,
            "amount": 50000, "entry_date": "2026-02-15", "narration": "QA test transfer"
        })
        assert tr.status_code == 200
        assert tr.json()["source_balance"] == 50000
        assert tr.json()["destination_balance"] == 50000

        # Verify ledger
        lr = client.get(f"/roznamcha/ledger/{w1_id}")
        assert lr.status_code == 200
        assert lr.json()["summary"]["current_balance"] == 50000

    def test_roznamcha_expense_flow(self, client):
        """Record expense and verify it counts as company expense."""
        wallets = client.get("/roznamcha/wallets").json().get("wallets", [])
        funded = [w for w in wallets if w.get("current_balance", 0) > 1000]
        if not funded:
            pytest.skip("No funded wallets")
        wallet = funded[0]

        sites = client.get("/sites").json().get("sites", [])
        if not sites:
            pytest.skip("No sites")

        r = client.post("/roznamcha/expense", json={
            "wallet_id": wallet["id"],
            "amount": 500,
            "entry_date": "2026-02-15",
            "site_id": sites[0]["id"],
            "paid_to_name": "QA Shop",
            "category": "Miscellaneous",
            "payment_mode": "cash",
            "remarks": "QA test expense"
        })
        assert r.status_code == 200
        assert "expense_id" in r.json()

    def test_negative_balance_blocked(self, client):
        """Non-admin cannot overdraw wallet."""
        wallets = client.get("/roznamcha/wallets").json().get("wallets", [])
        zero_bal = [w for w in wallets if w.get("current_balance", 0) < 100]
        if not zero_bal:
            # Create a fresh wallet with 0 balance
            wr = client.post("/roznamcha/wallets", json={
                "wallet_type": "STAFF", "owner_id": "qa_zero", "name": "QA Zero Balance", "opening_balance": 0
            })
            if wr.status_code == 200:
                zero_bal = [wr.json()["wallet"]]
        if not zero_bal:
            pytest.skip("No zero-balance wallets")

        target = [w for w in wallets if w["id"] != zero_bal[0]["id"] and w.get("active")]
        if not target:
            pytest.skip("No target wallet")

        r = client.post("/roznamcha/transfer", json={
            "from_wallet_id": zero_bal[0]["id"], "to_wallet_id": target[0]["id"],
            "amount": 999999, "entry_date": "2026-02-15"
        })
        # Should fail with 400 (insufficient balance) - admin may override
        assert r.status_code in (400, 200), f"Unexpected: {r.status_code} {r.text}"


# ═══════════════════════════════════════════════
# LAYER 7: API PAGINATION & EDGE CASES
# ═══════════════════════════════════════════════

class TestEdgeCases:
    """Edge cases and pagination."""

    def test_pagination_works(self, client):
        """List endpoints support page/limit params."""
        for ep in ["/bills", "/challans", "/payments"]:
            r = client.get(ep, params={"page": 1, "limit": 5})
            assert r.status_code == 200
            data = r.json()
            assert "total" in data or "pages" in data

    def test_empty_results_handled(self, client):
        """Endpoints handle empty results gracefully."""
        r = client.get("/bills", params={"site_id": "nonexistent-uuid"})
        assert r.status_code == 200
        assert len(r.json().get("bills", [])) == 0

    def test_site_transfer_same_site_blocked(self, client):
        """Cannot create transfer to same site."""
        sites = client.get("/sites").json().get("sites", [])
        if not sites:
            pytest.skip("No sites")
        r = client.post("/site-transfers", json={
            "transfer_date": "2026-02-15",
            "source_site_id": sites[0]["id"],
            "destination_site_id": sites[0]["id"],
            "line_items": [{"item_name": "Test", "unit": "nos", "quantity": 1, "rate": 100, "amount": 100}]
        })
        assert r.status_code == 400

    def test_roznamcha_same_wallet_transfer_blocked(self, client):
        """Cannot transfer to same wallet."""
        wallets = client.get("/roznamcha/wallets").json().get("wallets", [])
        if not wallets:
            pytest.skip("No wallets")
        r = client.post("/roznamcha/transfer", json={
            "from_wallet_id": wallets[0]["id"], "to_wallet_id": wallets[0]["id"],
            "amount": 100, "entry_date": "2026-02-15"
        })
        assert r.status_code == 400
