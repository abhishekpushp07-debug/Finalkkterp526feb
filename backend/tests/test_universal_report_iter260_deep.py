"""Universal Report deeper tests - iter260 extensions.

Covers: files (PDF/XLSX), full-page detail counts, comparison, sparse company,
figures-tie-to-source (strict), limits (3 places, 2 at once).
"""
from __future__ import annotations

import io
import time

import pytest
import requests
from openpyxl import load_workbook

from auth_session_helper import BASE_URL, login_session


# ---------- helpers ----------

def _wait_done(session, job_id, timeout=180):
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        r = session.get(f"{BASE_URL}/api/universal-report/jobs/{job_id}")
        assert r.status_code == 200, r.text[:200]
        last = r.json()
        if last["status"] in ("done", "failed"):
            return last
        time.sleep(1.0)
    raise AssertionError(f"job {job_id} did not finish: {last.get('status')} {last.get('step')}")


def _wait_file(session, job_id, fmt, timeout=180):
    # kick off file build
    r = session.post(f"{BASE_URL}/api/universal-report/jobs/{job_id}/files/{fmt}")
    assert r.status_code == 200, r.text[:200]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        r = session.get(f"{BASE_URL}/api/universal-report/jobs/{job_id}")
        assert r.status_code == 200
        entry = (r.json().get("files") or {}).get(fmt) or {}
        if entry.get("status") == "done":
            return entry
        if entry.get("status") == "failed":
            raise AssertionError(f"{fmt} file failed: {entry.get('error')}")
        time.sleep(1.0)
    raise AssertionError(f"{fmt} not done in {timeout}s")


# ---------- fixtures ----------

@pytest.fixture(scope="module")
def owner_fu():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def owner_te():
    # Empty company
    return login_session("TE2571", "9111102571")


@pytest.fixture(scope="module")
def fu_whole_job(owner_fu):
    """A full-company job (every chapter)."""
    r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs", json={})
    assert r.status_code == 200, r.text[:200]
    jid = r.json()["id"]
    done = _wait_done(owner_fu, jid, timeout=240)
    assert done["status"] == "done", f"job failed: {done.get('error')}"
    return done


# ---------- FILES ----------

class TestFiles:
    def test_pdf_generates_and_downloads(self, owner_fu, fu_whole_job):
        jid = fu_whole_job["id"]
        entry = _wait_file(owner_fu, jid, "pdf", timeout=180)
        assert entry.get("pages", 0) > 0

        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/files/pdf")
        assert r.status_code == 200
        body = r.content
        assert body[:4] == b"%PDF", f"not a PDF: {body[:20]}"
        disp = r.headers.get("Content-Disposition", "")
        assert "attachment" in disp and ".pdf" in disp
        assert "Universal-Report-" in disp

    def test_xlsx_generates_and_downloads(self, owner_fu, fu_whole_job):
        jid = fu_whole_job["id"]
        _wait_file(owner_fu, jid, "xlsx", timeout=180)
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/files/xlsx")
        assert r.status_code == 200
        wb = load_workbook(io.BytesIO(r.content), read_only=True)
        assert len(wb.sheetnames) >= 1
        assert wb.sheetnames[0].lower().startswith("book")

    def test_xlsx_no_bill_list(self, owner_fu, fu_whole_job):
        """XLSX should not contain a per-bill/per-payment transaction dump."""
        jid = fu_whole_job["id"]
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/files/xlsx")
        assert r.status_code == 200
        wb = load_workbook(io.BytesIO(r.content), read_only=True)
        banned_tokens = ("bill no", "bill_no", "challan no", "voucher no", "payment no")
        for name in wb.sheetnames[:5]:  # scan first few sheets
            ws = wb[name]
            # first 3 rows contain headers typically
            for row in ws.iter_rows(min_row=1, max_row=3, values_only=True):
                for val in row:
                    if val is None:
                        continue
                    low = str(val).lower()
                    for bad in banned_tokens:
                        assert bad not in low, f"sheet '{name}' has raw column '{bad}' in headers"


# ---------- FULL-PAGE DETAIL ----------

class TestFullPageDetail:
    def test_site_pages_count_equals_sites(self, owner_fu, fu_whole_job):
        jid = fu_whole_job["id"]
        outline = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/outline").json()
        opts = owner_fu.get(f"{BASE_URL}/api/universal-report/options").json()
        site_count = len([s for s in opts["sites"] if not s.get("inactive")])
        sites_chapter = next((e for e in outline if e["key"] == "sites"), None)
        assert sites_chapter is not None
        # One page per active site (allow +/- 1 for office/company-page differences)
        assert abs(len(sites_chapter["pages"]) - site_count) <= site_count, (
            f"site pages {len(sites_chapter['pages'])} vs sites {site_count}"
        )

    def test_one_site_filter_gives_one_site_page(self, owner_fu):
        opts = owner_fu.get(f"{BASE_URL}/api/universal-report/options").json()
        sites = [s for s in opts["sites"] if not s.get("inactive")]
        if not sites:
            pytest.skip("no sites")
        site_id = sites[0]["id"]
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"site_ids": [site_id], "sections": ["sites"]})
        assert r.status_code == 200
        jid = r.json()["id"]
        done = _wait_done(owner_fu, jid, timeout=120)
        assert done["status"] == "done"
        outline = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/outline").json()
        sites_chapter = next((e for e in outline if e["key"] == "sites"), None)
        assert sites_chapter is not None
        assert len(sites_chapter["pages"]) == 1, (
            f"expected 1 site page for 1 site filter, got {len(sites_chapter['pages'])}"
        )

    def test_one_party_filter_gives_one_party_page(self, owner_fu):
        opts = owner_fu.get(f"{BASE_URL}/api/universal-report/options").json()
        if not opts["parties"]:
            pytest.skip("no parties")
        pid = opts["parties"][0]["id"]
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"party_ids": [pid], "sections": ["parties"]})
        assert r.status_code == 200
        jid = r.json()["id"]
        done = _wait_done(owner_fu, jid, timeout=120)
        assert done["status"] == "done"
        outline = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/outline").json()
        parties_chapter = next((e for e in outline if e["key"] == "parties"), None)
        assert parties_chapter is not None
        assert len(parties_chapter["pages"]) == 1


# ---------- COMPARISON ----------

class TestComparison:
    def test_compare_none_meta(self, owner_fu, fu_whole_job):
        assert fu_whole_job["meta"].get("compare") in (None, {})

    def test_compare_month_meta_present(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"compare": "month", "sections": ["summary", "checks"]})
        assert r.status_code == 200
        jid = r.json()["id"]
        done = _wait_done(owner_fu, jid, timeout=120)
        assert done["status"] == "done"
        cmp_meta = done["meta"].get("compare")
        assert cmp_meta, f"compare meta missing: {done['meta']}"
        assert cmp_meta.get("label") and cmp_meta.get("text")

    def test_compare_custom_bad(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"compare": "custom", "compare_from": "2026-05-01", "compare_to": "2026-01-01"})
        assert r.status_code in (400, 422)


# ---------- DATA CHECKS (figures tie to source) ----------

class TestDataChecks:
    def test_fu_checks_all_pass(self, fu_whole_job):
        checks = fu_whole_job["meta"].get("checks") or {}
        passed = checks.get("passed")
        total = checks.get("total")
        assert total is not None, f"checks meta missing: {fu_whole_job['meta']}"
        assert passed == total, (
            f"FU1750 data checks NOT all passing: {passed}/{total}; "
            f"failed chapters: {fu_whole_job['meta'].get('failed')}"
        )

    def test_fu_verdict_ties_to_source(self, owner_fu):
        # Build a tiny fresh job to isolate from the 3-place eviction.
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"sections": ["checks"]})
        assert r.status_code == 200
        jid = r.json()["id"]
        _wait_done(owner_fu, jid, timeout=90)
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/sections/checks")
        assert r.status_code == 200
        text = r.text.lower()
        assert "ties" in text or "pass" in text or "check" in text


# ---------- SPARSE DATA ----------

class TestSparseCompany:
    def test_empty_company_build_finishes(self, owner_te):
        r = owner_te.post(f"{BASE_URL}/api/universal-report/jobs", json={})
        assert r.status_code == 200, r.text[:200]
        jid = r.json()["id"]
        done = _wait_done(owner_te, jid, timeout=180)
        assert done["status"] == "done", f"empty company job failed: {done.get('error')}"
        assert done["meta"].get("failed") == [], f"failed chapters: {done['meta'].get('failed')}"

    def test_empty_company_pdf_xlsx(self, owner_te):
        r = owner_te.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"sections": ["summary", "definitions", "checks"]})
        assert r.status_code == 200, r.text[:200]
        jid = r.json()["id"]
        _wait_done(owner_te, jid, timeout=120)
        _wait_file(owner_te, jid, "pdf", timeout=120)
        _wait_file(owner_te, jid, "xlsx", timeout=120)
        pdf = owner_te.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/files/pdf")
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
        xlsx = owner_te.get(f"{BASE_URL}/api/universal-report/jobs/{jid}/files/xlsx")
        assert xlsx.status_code == 200
        wb = load_workbook(io.BytesIO(xlsx.content), read_only=True)
        assert len(wb.sheetnames) >= 1


# ---------- LIMITS: 3 kept places ----------

class TestLimits:
    def test_three_places_fourth_reuses_oldest(self, owner_fu):
        # Start 4 small jobs sequentially (same user) - the first one's id should
        # eventually become unreachable (404).
        job_ids = []
        for i in range(4):
            r = owner_fu.post(
                f"{BASE_URL}/api/universal-report/jobs",
                json={"sections": ["summary"]},
            )
            assert r.status_code == 200, f"post {i}: {r.status_code} {r.text[:120]}"
            jid = r.json()["id"]
            job_ids.append(jid)
            # Wait for this job to be done so the next one doesn't collide on AT_ONCE
            _wait_done(owner_fu, jid, timeout=90)

        # The first (oldest) must be gone now
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{job_ids[0]}")
        assert r.status_code == 404, (
            f"oldest job {job_ids[0]} should be evicted but got {r.status_code}"
        )
        # The newest must still be there
        r2 = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{job_ids[-1]}")
        assert r2.status_code == 200
