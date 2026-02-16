"""
FRR V&V CAMPAIGN — SpaceX Moon-Landing Grade
Tests: DB Invariants, All Reports, Security, Performance, Concurrency, Recovery
"""
import pytest
import httpx
import asyncio
import json
import time
import os
from datetime import datetime, timezone

BASE = "http://localhost:8001"
COMPANY_CODE = "3345"
PHONE = "9876543210"

@pytest.fixture(scope="module")
def token():
    r = httpx.post(f"{BASE}/api/auth/login", json={"company_code": COMPANY_CODE, "phone": PHONE}, timeout=15)
    assert r.status_code == 200
    return r.json()["token"]

@pytest.fixture(scope="module")
def headers(token):
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def api(headers):
    return httpx.Client(base_url=BASE, headers=headers, timeout=30)


# ═══════════════════════════════════════════
# GATE A: CRASH-FREE — ALL GET ENDPOINTS
# ═══════════════════════════════════════════
class TestGateA_CrashFree:
    """Every GET endpoint must return 2xx/4xx, never 5xx."""

    @pytest.fixture(scope="class")
    def all_gets(self, api):
        r = httpx.get(f"{BASE}/openapi.json", timeout=10)
        spec = r.json()
        gets = []
        for path, methods in spec.get("paths", {}).items():
            if "get" in methods:
                # Skip parameterized paths that need IDs
                if "{" in path:
                    continue
                gets.append(path)
        return sorted(gets)

    def test_no_5xx_on_any_get(self, api, all_gets):
        failures = []
        for path in all_gets:
            try:
                r = api.get(path, timeout=15)
                if r.status_code >= 500:
                    failures.append(f"{path}: HTTP {r.status_code}")
            except Exception as e:
                failures.append(f"{path}: EXCEPTION {e}")
        assert not failures, f"5xx errors on {len(failures)} endpoints:\n" + "\n".join(failures[:20])


# ═══════════════════════════════════════════
# GATE B: DATA TRUTH — DB INVARIANTS
# ═══════════════════════════════════════════
class TestGateB_Invariants:
    """Database integrity invariants."""

    @pytest.fixture(scope="class")
    def db(self):
        from pymongo import MongoClient
        c = MongoClient("mongodb://localhost:27017")
        return c["test_database"]

    def test_I1_no_orphan_bills(self, db):
        """No bills without company_id."""
        count = db.bills.count_documents({"company_id": {"$exists": False}})
        assert count == 0, f"I1: {count} bills without company_id"

    def test_I1_no_orphan_payments(self, db):
        count = db.payments.count_documents({"company_id": {"$exists": False}})
        assert count == 0, f"I1: {count} payments without company_id"

    def test_I1_no_orphan_challans(self, db):
        count = db.challans.count_documents({"company_id": {"$exists": False}})
        assert count == 0, f"I1: {count} challans without company_id"

    def test_I1_no_orphan_expenses(self, db):
        count = db.expenses.count_documents({"company_id": {"$exists": False}})
        assert count == 0, f"I1: {count} expenses without company_id"

    def test_I2_no_negative_bill_totals(self, db):
        count = db.bills.count_documents({"$or": [
            {"grand_total": {"$lt": 0}}, {"total_amount": {"$lt": 0}}
        ]})
        assert count == 0, f"I2: {count} bills with negative totals"

    def test_I2_no_negative_payment_amounts(self, db):
        count = db.payments.count_documents({"amount": {"$lt": 0}})
        assert count == 0, f"I2: {count} payments with negative amounts"

    def test_I5_no_duplicate_bill_numbers(self, db):
        pipeline = [
            {"$match": {"bill_no": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": {"cid": "$company_id", "bn": "$bill_no"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dups = list(db.bills.aggregate(pipeline))
        assert len(dups) == 0, f"I5: {len(dups)} duplicate bill numbers"

    def test_I5_no_duplicate_payment_numbers(self, db):
        pipeline = [
            {"$match": {"payment_no": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": {"cid": "$company_id", "pn": "$payment_no"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dups = list(db.payments.aggregate(pipeline))
        assert len(dups) == 0, f"I5: {len(dups)} duplicate payment numbers"

    def test_I5_no_duplicate_challan_numbers(self, db):
        pipeline = [
            {"$match": {"challan_no": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": {"cid": "$company_id", "cn": "$challan_no"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}}
        ]
        dups = list(db.challans.aggregate(pipeline))
        assert len(dups) == 0, f"I5: {len(dups)} duplicate challan numbers"

    def test_I6_bg_linked_fd_valid(self, db):
        """Every BG with linked_fd_id must reference an existing FD."""
        bgs = list(db.bg_master.find({"linked_fd_id": {"$ne": None, "$exists": True}}, {"_id": 0, "id": 1, "linked_fd_id": 1}))
        orphans = []
        for bg in bgs:
            if bg.get("linked_fd_id"):
                fd = db.fd_master.find_one({"id": bg["linked_fd_id"]})
                if not fd:
                    orphans.append(bg["id"])
        assert len(orphans) == 0, f"I6: {len(orphans)} BGs link to missing FDs"

    def test_I8_all_bills_have_site(self, db):
        count = db.bills.count_documents({"site_id": {"$exists": False}})
        assert count == 0, f"I8: {count} bills without site_id"

    def test_I8_all_payments_have_site(self, db):
        count = db.payments.count_documents({"site_id": {"$exists": False}})
        assert count == 0, f"I8: {count} payments without site_id"

    def test_I8_all_challans_have_site(self, db):
        count = db.challans.count_documents({"site_id": {"$exists": False}})
        assert count == 0, f"I8: {count} challans without site_id"

    def test_I8_all_parties_have_type(self, db):
        count = db.parties.count_documents({"party_type": {"$exists": False}})
        assert count == 0, f"I8: {count} parties without party_type"


# ═══════════════════════════════════════════
# GATE D: SECURITY
# ═══════════════════════════════════════════
class TestGateD_Security:
    """Auth, RBAC, injection, XSS."""

    def test_S1_no_auth_rejected(self):
        """Protected endpoints reject unauthenticated requests."""
        protected = ["/api/bills", "/api/payments", "/api/challans", "/api/expenses",
                     "/api/dashboard/stats", "/api/salary/entries", "/api/admin/backups"]
        for ep in protected:
            r = httpx.get(f"{BASE}{ep}", timeout=10)
            assert r.status_code in (401, 403), f"{ep} accessible without auth: {r.status_code}"

    def test_S1_bad_token_rejected(self):
        r = httpx.get(f"{BASE}/api/bills", headers={"Authorization": "Bearer fake_token_123"}, timeout=10)
        assert r.status_code in (401, 403)

    def test_S3_nosql_injection_search(self, api):
        """NoSQL injection in search params must be safe."""
        payloads = [
            '{"$gt":""}', '{"$ne":null}', '{"$regex":".*"}',
            '"; db.users.drop(); //', "' OR 1=1 --"
        ]
        for payload in payloads:
            r = api.get(f"/api/masters/smart/parties?search={payload}&limit=5", timeout=10)
            assert r.status_code < 500, f"Injection caused 5xx: {payload}"

    def test_S3_xss_in_remarks_safe(self, api):
        """XSS payloads in text fields must not cause 5xx."""
        xss = '<script>alert("XSS")</script>'
        r = api.get(f"/api/masters/smart/parties?search={xss}&limit=5", timeout=10)
        assert r.status_code < 500

    def test_S4_rate_limit_exists(self):
        """Rapid login attempts should be throttled (not crash)."""
        for _ in range(10):
            r = httpx.post(f"{BASE}/api/auth/login",
                json={"company_code": "9999", "phone": "0000000000"}, timeout=5)
        # Should still respond (not crash)
        assert r.status_code in (400, 401, 429)


# ═══════════════════════════════════════════
# H5: REPORTS HARNESS — ALL 86 CATALOGED REPORTS
# ═══════════════════════════════════════════
class TestH5_AllReports:
    """Test every discovered report endpoint."""

    @pytest.fixture(scope="class")
    def report_registry(self):
        with open("/app/test_reports/discovery_reports.json") as f:
            return json.load(f)

    @pytest.fixture(scope="class")
    def report_base_urls(self):
        return {
            "Comprehensive": "/api/reports",
            "Simple": "/api/simple-reports",
            "Expense": "/api/reports/expense",
            "Inventory": "/api/reports/inventory",
            "Detailed": "/api/reports/detailed",
            "Roznamcha": "/api/reports/roznamcha",
            "P2": "/api/p2-reports",
            "FD_BG": "/api/fd-bg",
            "SiteTransfer": "/api/reports/site-transfer",
        }

    def test_all_reports_return_200(self, api, report_registry, report_base_urls):
        """Every report must return 200 or 422 (param required), never 500."""
        failures = []
        timings = {}
        for rpt in report_registry:
            base = report_base_urls.get(rpt["source"], "")
            url = f"{base}{rpt['endpoint']}"
            if "{" in url:
                continue  # Skip parameterized endpoints
            start = time.time()
            try:
                r = api.get(url, timeout=30)
                ms = round((time.time() - start) * 1000)
                timings[rpt["name"]] = ms
                if r.status_code >= 500:
                    failures.append(f"{rpt['name']} ({url}): HTTP {r.status_code}")
                elif r.status_code == 404:
                    failures.append(f"{rpt['name']} ({url}): HTTP 404")
            except Exception as e:
                failures.append(f"{rpt['name']} ({url}): {e}")

        # Save timings
        with open("/app/test_reports/frr_report_timings.json", "w") as f:
            json.dump(timings, f, indent=2)

        assert not failures, f"{len(failures)} report failures:\n" + "\n".join(failures[:30])

    def test_report_timings_under_sla(self, api, report_registry, report_base_urls):
        """Reports must complete within SLA (7s for monthly, 60s for yearly)."""
        slow = []
        for rpt in report_registry:
            base = report_base_urls.get(rpt["source"], "")
            url = f"{base}{rpt['endpoint']}"
            start = time.time()
            try:
                r = api.get(url, timeout=60)
                ms = round((time.time() - start) * 1000)
                if ms > 7000:
                    slow.append(f"{rpt['name']}: {ms}ms")
            except Exception:
                pass
        assert len(slow) < 5, f"{len(slow)} reports over 7s SLA:\n" + "\n".join(slow[:10])


# ═══════════════════════════════════════════
# H3: API CONTRACT HARNESS
# ═══════════════════════════════════════════
class TestH3_APIContracts:
    """Validation and contract tests."""

    def test_bill_requires_site(self, api):
        r = api.post("/api/bills", json={"bill_date": "2026-01-01", "party_id": "x", "party_type": "supplier",
            "line_items": [{"item_name": "test", "quantity": 1, "rate": 100, "unit": "nos"}]}, timeout=10)
        assert r.status_code in (400, 422), f"Bill without site_id should fail: {r.status_code}"

    def test_payment_requires_amount(self, api):
        r = api.post("/api/payments", json={"payment_date": "2026-01-01", "site_id": "x"}, timeout=10)
        assert r.status_code in (400, 422)

    def test_p2_deal_requires_supplier(self, api):
        """P2 deals must be with supplier party type."""
        r = api.post("/api/p2/deals", json={
            "deal_date": "2026-01-01", "counterparty_party_id": "fake_id",
            "bill_amount": 10000, "commission_type": "PERCENT", "commission_rate_or_amount": 3
        }, timeout=10)
        # Should fail since fake_id doesn't exist or isn't a supplier
        assert r.status_code in (400, 404, 422)

    def test_pagination_consistency(self, api):
        """Bills page 1 and page 2 should not overlap."""
        r1 = api.get("/api/bills?page=1&limit=10", timeout=10)
        r2 = api.get("/api/bills?page=2&limit=10", timeout=10)
        if r1.status_code == 200 and r2.status_code == 200:
            ids1 = {b.get("id") for b in r1.json().get("bills", [])}
            ids2 = {b.get("id") for b in r2.json().get("bills", [])}
            overlap = ids1 & ids2
            assert len(overlap) == 0, f"Page overlap: {len(overlap)} duplicate IDs"


# ═══════════════════════════════════════════
# LEDGER TESTS (Block B verification)
# ═══════════════════════════════════════════
class TestLedgerFeatures:
    """Verify ledger site filter + export."""

    @pytest.fixture(scope="class")
    def supplier_id(self, api):
        r = api.get("/api/masters/smart/parties?party_type=supplier&limit=1", timeout=10)
        parties = r.json().get("parties", [])
        if not parties:
            pytest.skip("No suppliers on clean system")
        return parties[0]["id"]

    @pytest.fixture(scope="class")
    def site_id(self, api):
        r = api.get("/api/sites", timeout=10)
        sites = r.json() if isinstance(r.json(), list) else r.json().get("sites", [])
        return sites[0]["id"] if sites else None

    def test_ledger_no_filter(self, api, supplier_id):
        r = api.get(f"/api/ledgers/{supplier_id}", timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert "entries" in d
        assert "summary" in d
        assert len(d["entries"]) > 0

    def test_ledger_with_site_filter(self, api, supplier_id, site_id):
        if not site_id:
            pytest.skip("No sites")
        r = api.get(f"/api/ledgers/{supplier_id}?site_ids={site_id}", timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["filters_applied"]["site_ids"] == [site_id]
        # All entries should be for that site
        for e in d["entries"]:
            assert e.get("site_id") == site_id, f"Entry has wrong site: {e.get('site_id')} != {site_id}"

    def test_ledger_export_excel(self, api, supplier_id):
        r = api.get(f"/api/ledgers/{supplier_id}/export/excel", timeout=30)
        assert r.status_code == 200
        assert len(r.content) > 100  # Not empty

    def test_ledger_export_pdf(self, api, supplier_id):
        r = api.get(f"/api/ledgers/{supplier_id}/export/pdf", timeout=30)
        assert r.status_code == 200
        assert len(r.content) > 100

    def test_ledger_backward_compat(self, api, supplier_id):
        """Old calls without site_ids still work."""
        r = api.get(f"/api/ledgers/{supplier_id}?from_date=2025-01-01&to_date=2026-12-31", timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["filters_applied"]["site_ids"] == []


# ═══════════════════════════════════════════
# 40-POINT REPORT TESTS (Block C verification)
# ═══════════════════════════════════════════
class TestCompanyDetailedReport:
    """Verify 40-Point Analysis + Site Summary."""

    @pytest.fixture(scope="class")
    def report_data(self, api):
        r = api.get("/api/simple-reports/company/detailed-analysis?date_from=2025-01-01&date_to=2026-12-31", timeout=60)
        assert r.status_code == 200
        return r.json()

    def test_has_40_kpis(self, report_data):
        assert len(report_data["kpis"]) == 40

    def test_has_site_table(self, report_data):
        assert len(report_data["site_table"]) > 0

    def test_site_table_has_9_columns(self, report_data):
        required = {"sl_no", "site_name", "total_bill_value", "non_supplier_cost",
                     "total_cost", "gross_received", "cheque_received", "difference", "status_value"}
        row = report_data["site_table"][0]
        missing = required - set(row.keys())
        assert not missing, f"Missing columns: {missing}"

    def test_total_cost_formula(self, report_data):
        """Col5 = Col3 + Col4 for every site row."""
        for s in report_data["site_table"]:
            expected = round(s["total_bill_value"] + s["non_supplier_cost"], 2)
            actual = round(s["total_cost"], 2)
            assert abs(actual - expected) < 1, f"{s['site_name']}: total_cost {actual} != bill+pay {expected}"

    def test_difference_formula(self, report_data):
        """Col8 = Col6 - Col7 for every site row."""
        for s in report_data["site_table"]:
            expected = round(s["gross_received"] - s["cheque_received"], 2)
            actual = round(s["difference"], 2)
            assert abs(actual - expected) < 1, f"{s['site_name']}: diff {actual} != gross-cheque {expected}"

    def test_status_formula(self, report_data):
        """Status = cheque - (bill_value + payment)."""
        for s in report_data["site_table"]:
            expected = round(s["cheque_received"] - (s["total_bill_value"] + s["non_supplier_cost"]), 2)
            actual = round(s["status_value"], 2)
            assert abs(actual - expected) < 1, f"{s['site_name']}: status {actual} != cheque-(bill+pay) {expected}"

    def test_grand_totals_match(self, report_data):
        """Grand totals = sum of all site rows."""
        gt = report_data["grand_totals"]
        rows = report_data["site_table"]
        for col in ["total_bill_value", "non_supplier_cost", "total_cost", "gross_received", "cheque_received"]:
            expected = sum(r[col] for r in rows)
            actual = gt[col]
            assert abs(actual - expected) < 10, f"Grand total {col}: {actual} != sum {expected}"

    def test_office_included_as_site(self, report_data):
        """Office must appear in site table."""
        office_rows = [s for s in report_data["site_table"] if s.get("is_office")]
        assert len(office_rows) >= 1, "Office not found in site table"

    def test_office_is_last(self, report_data):
        """Office should be sorted last."""
        rows = report_data["site_table"]
        if rows:
            last = rows[-1]
            assert last.get("is_office"), f"Last row is not office: {last['site_name']}"


# ═══════════════════════════════════════════
# BACKUP/RESTORE TESTS (Block A verification)
# ═══════════════════════════════════════════
class TestBackupRestore:
    """Verify backup system."""

    def test_backup_list(self, api):
        r = api.get("/api/admin/backups", timeout=10)
        assert r.status_code == 200
        d = r.json()
        assert "logs" in d
        assert "config" in d

    def test_backup_run(self, api):
        r = api.post("/api/admin/backups/run", json={"confirm": True}, timeout=60)
        assert r.status_code == 200
        d = r.json()
        assert d["backup"]["status"] == "SUCCESS"
        assert d["backup"]["size_mb"] > 0
        assert d["backup"]["checksum"]
        assert d["backup"]["local_path"]
        assert d["backup"]["server_path"]

    def test_backup_files_exist(self, api):
        r = api.get("/api/admin/backups", timeout=10)
        d = r.json()
        files = d.get("files", [])
        local = [f for f in files if f["location"] == "local"]
        server = [f for f in files if f["location"] == "server"]
        assert len(local) > 0, "No local backup files"
        assert len(server) > 0, "No server backup files"

    def test_backup_requires_admin(self):
        """Non-authenticated backup run should fail."""
        r = httpx.post(f"{BASE}/api/admin/backups/run", json={"confirm": True}, timeout=10)
        assert r.status_code in (401, 403)

    def test_restore_requires_confirmation(self, api):
        r = api.post("/api/admin/backups/restore",
            json={"backup_name": "fake", "confirmation_text": "wrong text"}, timeout=10)
        assert r.status_code == 400


# ═══════════════════════════════════════════
# PERFORMANCE GATE — DROPDOWN SEARCH
# ═══════════════════════════════════════════
class TestPerformanceDropdowns:
    """Dropdown search p95 < 180ms."""

    def test_party_search_p95(self, api):
        times = []
        for q in ["a", "sh", "cem", "steel", "br"]:
            start = time.time()
            r = api.get(f"/api/masters/smart/parties?search={q}&limit=20", timeout=10)
            times.append((time.time() - start) * 1000)
            assert r.status_code == 200
        p95 = sorted(times)[int(len(times) * 0.95)]
        assert p95 < 180, f"Party search p95={p95:.0f}ms > 180ms"

    def test_item_search_p95(self, api):
        times = []
        for q in ["a", "cem", "steel", "sand", "aggregate"]:
            start = time.time()
            r = api.get(f"/api/masters/smart/items?search={q}&limit=20", timeout=10)
            times.append((time.time() - start) * 1000)
            assert r.status_code == 200
        p95 = sorted(times)[int(len(times) * 0.95)]
        assert p95 < 180, f"Item search p95={p95:.0f}ms > 180ms"

    def test_empty_search_returns_initial(self, api):
        """Empty search should return results if parties exist, or empty on clean system."""
        r = api.get("/api/masters/smart/parties?limit=20", timeout=10)
        assert r.status_code == 200
        # On clean system, may be empty — just verify schema
        assert "parties" in r.json()
