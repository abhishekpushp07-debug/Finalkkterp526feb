"""Universal Report (owner/super-admin only book) backend tests - iter260."""
from __future__ import annotations

import io
import time
from typing import Any

import pytest
import requests

from auth_session_helper import BASE_URL, login_session


def _token(session: requests.Session) -> str:
    auth = session.headers.get("Authorization", "")
    return auth.replace("Bearer ", "") if auth else ""


# ---------- Session fixtures (cached, paced logins) ----------

@pytest.fixture(scope="module")
def owner_fu():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def owner_jo():
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def readonly_fu():
    return login_session("FU1750", "9017532604")


@pytest.fixture(scope="module")
def accountant_jo():
    return login_session("JO2026", "9000000202")


@pytest.fixture(scope="module")
def no_access_jo():
    return login_session("JO2026", "9000000209")


# ---------- ACCESS: 401 and 403 ----------

ENDPOINTS_GET = [
    "/api/universal-report/options",
    "/api/universal-report/views",
    "/api/universal-report/jobs/does-not-exist",
    "/api/universal-report/jobs/does-not-exist/outline",
    "/api/universal-report/jobs/does-not-exist/sections/summary",
    "/api/universal-report/jobs/does-not-exist/sections/summary/page?index=0",
    "/api/universal-report/jobs/does-not-exist/files/pdf",
]
ENDPOINTS_POST = [
    ("/api/universal-report/estimate", {}),
    ("/api/universal-report/views", {"name": "X", "state": {}}),
    ("/api/universal-report/jobs", {}),
    ("/api/universal-report/jobs/does-not-exist/files/pdf", {}),
]


class TestAccessNoToken:
    """No bearer -> 401 everywhere."""

    def test_get_endpoints_require_auth(self):
        for path in ENDPOINTS_GET:
            r = requests.get(f"{BASE_URL}{path}")
            assert r.status_code in (401, 403), f"{path} -> {r.status_code}"

    def test_post_endpoints_require_auth(self):
        for path, body in ENDPOINTS_POST:
            r = requests.post(f"{BASE_URL}{path}", json=body)
            assert r.status_code in (401, 403), f"{path} -> {r.status_code}"

    def test_delete_requires_auth(self):
        r = requests.delete(f"{BASE_URL}/api/universal-report/views/anything")
        assert r.status_code in (401, 403)


class TestAccessNonOwner:
    """Non-owner signed-in user -> 403."""

    @pytest.mark.parametrize("fixture_name", ["readonly_fu", "accountant_jo", "no_access_jo"])
    def test_non_owner_denied_options(self, request, fixture_name):
        s = request.getfixturevalue(fixture_name)
        r = s.get(f"{BASE_URL}/api/universal-report/options")
        assert r.status_code == 403, f"{fixture_name}: {r.status_code} {r.text[:120]}"

    def test_non_owner_denied_estimate(self, readonly_fu):
        r = readonly_fu.post(f"{BASE_URL}/api/universal-report/estimate", json={})
        assert r.status_code == 403

    def test_non_owner_denied_jobs(self, readonly_fu):
        r = readonly_fu.post(f"{BASE_URL}/api/universal-report/jobs", json={})
        assert r.status_code == 403

    def test_non_owner_denied_views(self, readonly_fu):
        r = readonly_fu.get(f"{BASE_URL}/api/universal-report/views")
        assert r.status_code == 403


# ---------- OPTIONS ----------

class TestOptions:
    def test_options_shape(self, owner_fu):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/options")
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        for key in ("company", "sites", "party_types", "parties", "categories", "items",
                    "chapters", "books", "compare", "period", "views"):
            assert key in data, f"missing {key}"
        assert isinstance(data["sites"], list)
        assert len(data["chapters"]) == 13, f"expected 13 chapters got {len(data['chapters'])}"
        for ch in data["chapters"]:
            assert set(ch) >= {"key", "title", "about"}
        assert "from" in data["period"] and "to" in data["period"]
        # party_types contain count
        if data["party_types"]:
            assert "count" in data["party_types"][0]


# ---------- ESTIMATE ----------

class TestEstimate:
    def test_estimate_default(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate", json={})
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        for key in ("pages", "sites", "parties", "items", "period"):
            assert key in data
        assert isinstance(data["pages"], int) and data["pages"] > 0

    def test_estimate_single_chapter_is_smaller(self, owner_fu):
        full = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate", json={}).json()
        one = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate",
                            json={"sections": ["summary"]}).json()
        assert one["pages"] < full["pages"]

    def test_estimate_extra_forbidden(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate",
                          json={"totally_unknown_key": 1})
        assert r.status_code in (400, 422), r.text[:200]

    def test_estimate_bad_date(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate",
                          json={"date_from": "not-a-date"})
        assert r.status_code in (400, 422)

    def test_estimate_date_from_after_to(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate",
                          json={"date_from": "2026-06-01", "date_to": "2026-01-01"})
        # period_of should refuse or estimate itself may raise; expect 4xx
        assert r.status_code in (400, 422), f"got {r.status_code}: {r.text[:200]}"

    def test_estimate_custom_compare_missing_dates(self, owner_fu):
        # estimate does not raise on compare; but /jobs -> verify should.
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                          json={"compare": "custom"})
        assert r.status_code in (400, 422)

    def test_estimate_negative_due_above(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/estimate",
                          json={"due_above": -10})
        assert r.status_code in (400, 422)


# ---------- BOOK JOB FLOW ----------

def _wait_done(session: requests.Session, job_id: str, timeout: int = 120) -> dict:
    deadline = time.monotonic() + timeout
    last: dict[str, Any] = {}
    while time.monotonic() < deadline:
        r = session.get(f"{BASE_URL}/api/universal-report/jobs/{job_id}")
        assert r.status_code == 200, f"job poll: {r.status_code} {r.text[:200]}"
        last = r.json()
        if last["status"] in ("done", "failed"):
            return last
        time.sleep(1.0)
    raise AssertionError(f"job {job_id} did not finish in {timeout}s; last={last.get('status')} step={last.get('step')}")


@pytest.fixture(scope="module")
def fu_small_job(owner_fu):
    """Small job (summary + definitions only) to keep it quick."""
    r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs",
                      json={"sections": ["summary", "definitions", "checks"]})
    assert r.status_code == 200, r.text[:200]
    job = r.json()
    assert job["status"] in ("queued", "running", "done")
    done = _wait_done(owner_fu, job["id"], timeout=120)
    assert done["status"] == "done", f"job failed: {done.get('error')}"
    return done


class TestJobFlow:
    def test_job_has_meta(self, fu_small_job):
        meta = fu_small_job["meta"]
        for key in ("company", "scope", "period", "as_of", "ref", "generated_at", "failed"):
            assert key in meta, f"meta missing {key}"
        assert isinstance(meta.get("failed", []), list)

    def test_outline(self, owner_fu, fu_small_job):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/outline")
        assert r.status_code == 200
        outline = r.json()
        assert isinstance(outline, list) and outline
        keys = {e["key"] for e in outline}
        assert {"summary", "definitions", "checks"} <= keys

    def test_section(self, owner_fu, fu_small_job):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/sections/summary")
        assert r.status_code == 200
        data = r.json()
        assert "blocks" in data

    def test_section_unknown_404(self, owner_fu, fu_small_job):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/sections/nonsense_key")
        assert r.status_code == 404

    def test_page_out_of_range(self, owner_fu, fu_small_job):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/sections/summary/page",
                         params={"index": 9999})
        assert r.status_code == 404

    def test_file_before_build_409_ignored(self, owner_fu, fu_small_job):
        # Already done - requesting file should be allowed
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/files/pdf")
        assert r.status_code == 200, r.text[:200]

    def test_unknown_fmt(self, owner_fu, fu_small_job):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/files/docx")
        assert r.status_code == 404


# ---------- ISOLATION (cross company) ----------

class TestIsolation:
    def test_other_company_cannot_read(self, owner_jo, fu_small_job):
        r = owner_jo.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}")
        assert r.status_code == 404

    def test_other_company_cannot_outline(self, owner_jo, fu_small_job):
        r = owner_jo.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/outline")
        assert r.status_code == 404

    def test_other_company_cannot_section(self, owner_jo, fu_small_job):
        r = owner_jo.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/sections/summary")
        assert r.status_code == 404

    def test_other_company_cannot_file(self, owner_jo, fu_small_job):
        r = owner_jo.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/files/pdf")
        assert r.status_code == 404

    def test_cross_company_site_id_refused(self, owner_jo, owner_fu):
        # Get an FU1750 site id
        opt = owner_fu.get(f"{BASE_URL}/api/universal-report/options").json()
        if not opt["sites"]:
            pytest.skip("no FU1750 sites")
        foreign_site = opt["sites"][0]["id"]
        r = owner_jo.post(f"{BASE_URL}/api/universal-report/estimate",
                          json={"site_ids": [foreign_site]})
        # Per Ctx spec: a site_id of another company must be refused or ignored, never leak
        # Accept either 4xx or an empty/ignored result (sites count 0 is fine too).
        if r.status_code == 200:
            # Make sure nothing leaked: the response is just counts/period, so OK
            # but ensure job cannot be made with that id
            r2 = owner_jo.post(f"{BASE_URL}/api/universal-report/jobs",
                               json={"site_ids": [foreign_site]})
            assert r2.status_code in (400, 404, 422), f"cross-company site leak: {r2.status_code}"
        else:
            assert r.status_code in (400, 404, 422)


# ---------- SAVED VIEWS ----------

def _cleanup_views(session: requests.Session, ids: list[str]):
    for vid in ids:
        try:
            session.delete(f"{BASE_URL}/api/universal-report/views/{vid}")
        except Exception:
            pass


class TestSavedViews:
    def test_save_rename_update_delete(self, owner_fu):
        created: list[str] = []
        try:
            name = f"TEST_UR_{int(time.time())}"
            r = owner_fu.post(f"{BASE_URL}/api/universal-report/views",
                              json={"name": name, "state": {"sections": ["summary"]}})
            assert r.status_code == 200, r.text[:200]
            views = r.json()
            mine = [v for v in views if v["name"] == name]
            assert len(mine) == 1
            vid = mine[0]["id"]
            created.append(vid)

            # Same name different case -> update not duplicate
            r2 = owner_fu.post(f"{BASE_URL}/api/universal-report/views",
                               json={"name": "  " + name.lower() + "  ",
                                     "state": {"sections": ["summary", "definitions"]}})
            assert r2.status_code == 200
            after = r2.json()
            same_name = [v for v in after if v["name"].lower() == name.lower()]
            assert len(same_name) == 1, f"duplicate created: {[v['name'] for v in after]}"

            # Delete -> hidden from list
            rd = owner_fu.delete(f"{BASE_URL}/api/universal-report/views/{vid}")
            assert rd.status_code == 200
            remaining = rd.json()
            assert not any(v["id"] == vid for v in remaining)

            # Delete again -> 404
            rd2 = owner_fu.delete(f"{BASE_URL}/api/universal-report/views/{vid}")
            assert rd2.status_code == 404
            created.remove(vid)
        finally:
            _cleanup_views(owner_fu, created)

    def test_empty_name_4xx(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/views",
                          json={"name": "", "state": {}})
        assert r.status_code in (400, 422)

    def test_long_name_4xx(self, owner_fu):
        r = owner_fu.post(f"{BASE_URL}/api/universal-report/views",
                          json={"name": "x" * 61, "state": {}})
        assert r.status_code in (400, 422)

    def test_views_are_company_isolated(self, owner_fu, owner_jo):
        # Create in FU1750, ensure JO2026 does not see it
        name = f"TEST_UR_ISO_{int(time.time())}"
        created: list[str] = []
        try:
            r = owner_fu.post(f"{BASE_URL}/api/universal-report/views",
                              json={"name": name, "state": {}})
            assert r.status_code == 200
            views = r.json()
            vid = next(v["id"] for v in views if v["name"] == name)
            created.append(vid)

            jo_views = owner_jo.get(f"{BASE_URL}/api/universal-report/views").json()
            assert not any(v["name"] == name for v in jo_views), "cross-company view leak"
        finally:
            _cleanup_views(owner_fu, created)


# ---------- NO RAW DUMP (text-level heuristic) ----------

class TestNoRawDump:
    def test_summary_section_has_no_bill_list(self, owner_fu, fu_small_job):
        r = owner_fu.get(f"{BASE_URL}/api/universal-report/jobs/{fu_small_job['id']}/sections/summary")
        assert r.status_code == 200
        text = r.text.lower()
        # No bill/payment/challan transaction listing columns expected in summary
        for bad in ("bill no", "bill_no", "challan no", "payment no", "voucher no"):
            assert bad not in text, f"summary leaked raw column {bad}"
