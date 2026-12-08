"""Backups & Restore, Monthly Lender Statements, Site Card Trace API regression (FU1750 preview).
Writes only: one manual backup (owner). No restore here (restore + undo is done in UI test)."""
import io
import sys

import pytest
import requests

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

# 2026-12-08: it writes (uploads, backups, statements) into FU1750 / JO2026, which are read-only now; re-base to ST7301 / WA2606 before running.
pytestmark = pytest.mark.skip(reason="writes into read-only companies FU1750 / JO2026")

API = f"{BASE_URL}/api"
SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def read_only():
    return login_session("FU1750", "9017532604")


@pytest.fixture(scope="module")
def viewer_a():
    return login_session("FU1750", "9017532602")


@pytest.fixture(scope="module")
def jo_owner():
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def manual_backup(owner):
    r = owner.post(f"{API}/admin/backups/run", timeout=240)
    assert r.status_code == 200, r.text
    b = r.json()["backup"]
    assert b["kind"] == "manual" and b["status"] == "ready"
    return b


# ---------- Backups ----------
class TestBackups:
    def test_health(self, owner):
        r = owner.get(f"{API}/admin/backups")
        assert r.status_code == 200
        d = r.json()
        assert d["status"] in ("protected", "first_run", "attention", "setup_required")
        assert d["can_manage"] is True
        assert "2:00 AM IST" in d["schedule"]
        print("health", d["status"], d["message"], d["off_server_verified"], d["daily_late"])

    def test_run_list_detail(self, owner, manual_backup):
        segs = owner.get(f"{API}/admin/backups/list").json()["segments"]
        assert segs[0]["label"] == "Today"
        assert segs[0]["backups"][0]["id"] == manual_backup["id"]
        d = owner.get(f"{API}/admin/backups/{manual_backup['id']}").json()
        assert d["backup"]["id"] == manual_backup["id"]
        assert "Logins & passwords" in d["kept_on_restore"]
        changes = {m["module"]: m["change"] for m in d["comparison"]}
        print("comparison changes", changes)
        assert all(v == 0 for k, v in changes.items() if k != "History & system"), changes

    def test_verify(self, owner, manual_backup):
        r = owner.post(f"{API}/admin/backups/{manual_backup['id']}/verify", timeout=240)
        assert r.status_code == 200, r.text
        print("verify", str(r.json())[:400])
        assert r.json()["check"].get("passed") in (True, None) or r.json()["check"].get("ok")

    def test_backup_excel(self, owner, manual_backup):
        r = owner.get(f"{API}/admin/backups/{manual_backup['id']}/excel", timeout=240)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith(XLSX)
        assert r.content[:2] == b"PK"
        assert "SitePe_FU1750_backup_" in r.headers["content-disposition"]

    def test_live_excel(self, owner):
        r = owner.get(f"{API}/admin/backups/live/excel", timeout=240)
        assert r.status_code == 200 and r.content[:2] == b"PK"
        assert "SitePe_FU1750_all_entries_" in r.headers["content-disposition"]

    def test_restore_requires_confirm_text(self, owner, manual_backup):
        r = owner.post(f"{API}/admin/backups/{manual_backup['id']}/restore", json={"confirm_text": "restore"})
        assert r.status_code == 422

    def test_non_owner_forbidden(self, read_only, manual_backup):
        bid = manual_backup["id"]
        assert read_only.get(f"{API}/admin/backups").status_code == 403
        assert read_only.get(f"{API}/admin/backups/list").status_code == 403
        assert read_only.post(f"{API}/admin/backups/run").status_code == 403
        assert read_only.post(f"{API}/admin/backups/{bid}/verify").status_code == 403
        assert read_only.post(f"{API}/admin/backups/{bid}/restore", json={"confirm_text": "RESTORE"}).status_code == 403
        assert read_only.get(f"{API}/admin/backups/live/excel").status_code == 403
        assert read_only.get(f"{API}/admin/backups/{bid}/excel").status_code == 403

    def test_cross_company_isolation(self, jo_owner, manual_backup):
        segs = jo_owner.get(f"{API}/admin/backups/list").json()["segments"]
        ids = {b["id"] for s in segs for b in s["backups"]}
        assert manual_backup["id"] not in ids
        r = jo_owner.get(f"{API}/admin/backups/{manual_backup['id']}")
        assert r.status_code in (403, 404)
        r = jo_owner.post(f"{API}/admin/backups/{manual_backup['id']}/restore", json={"confirm_text": "RESTORE"})
        assert r.status_code in (403, 404)

    def test_cron_requires_secret(self):
        for p in ("daily-backup", "lender-statements"):
            assert requests.post(f"{API}/cron/{p}", timeout=30).status_code == 401


# ---------- Lender statements ----------
class TestLenderStatements:
    def test_months(self, owner):
        d = owner.get(f"{API}/lender-statements/months").json()
        m = {x["month"]: x for x in d["months"]}
        assert m["2026-11"]["in_progress"] is True
        assert m["2026-10"]["saved"] is True
        print("2026-09", m.get("2026-09"))

    def test_october_totals(self, owner):
        d = owner.get(f"{API}/lender-statements/2026-10").json()
        t = d["totals"]
        print("totals", t)
        assert len(d["loans"]) == 3
        assert abs(t["opening_owed"] - 81704.24) < 0.01
        assert abs(t["closing_owed"] - 75840.55) < 0.01
        assert d["saved"] and d["saved"]["changed_since"] is False
        loan = next(l for l in d["loans"] if l["loan_no"].startswith("LOAN00002"))
        print("LOAN00002", {k: v for k, v in loan.items() if not isinstance(v, (list, dict))})

    def test_downloads(self, owner):
        d = owner.get(f"{API}/lender-statements/2026-10").json()
        lid = d["loans"][0]["loan_id"]
        for ext, ctype, magic in (("pdf", "application/pdf", b"%PDF"), ("excel", XLSX, b"PK")):
            for params in ({}, {"loan_id": lid}):
                r = owner.get(f"{API}/lender-statements/2026-10/{ext}", params=params, timeout=120)
                assert r.status_code == 200 and r.content[:4].startswith(magic)
                assert r.headers["content-type"].startswith(ctype)
                assert "Lender_Statement_FU1750_2026-10_" in r.headers["content-disposition"]

    def test_bad_month_and_loan(self, owner):
        assert owner.get(f"{API}/lender-statements/2026-13").status_code in (400, 422)
        assert owner.get(f"{API}/lender-statements/2026-10/pdf", params={"loan_id": "nope"}).status_code == 404

    def test_regen_running_month_409(self, owner):
        assert owner.post(f"{API}/lender-statements/2026-11/regenerate").status_code == 409

    def test_scoped_viewer(self, viewer_a, read_only):
        for s in (viewer_a, read_only):
            r = s.get(f"{API}/lender-statements/2026-10")
            print("scoped", r.status_code, str(r.json())[:300] if r.headers.get("content-type", "").startswith("application/json") else "")
            assert r.status_code in (200, 403)
            if r.status_code == 200:
                assert r.json()["can_regenerate"] is False
                assert s.post(f"{API}/lender-statements/2026-09/regenerate").status_code == 403


# ---------- Site trace ----------
class TestSiteTrace:
    def test_grand(self, owner):
        d = owner.get(f"{API}/simple-reports/company/site-trace", timeout=180).json()
        print("grand", d["status_value"], d["all_match"], [(l["field"], l["matches"]) for l in d["lines"] if not l["matches"]])
        assert abs(d["status_value"] - (-100436.73)) < 0.01
        assert d["all_match"] is True and len(d["bridges"]) == 3

    def test_site_a(self, owner):
        d = owner.get(f"{API}/simple-reports/company/site-trace", params={"site_id": SITE_A}, timeout=180).json()
        print("siteA", d["status_value"], d["all_match"])
        assert abs(d["status_value"] - (-54008.47)) < 0.01
        assert d["all_match"] is True

    def test_excel(self, owner):
        r = owner.get(f"{API}/simple-reports/company/site-trace/excel", params={"site_id": SITE_A}, timeout=180)
        assert r.status_code == 200 and r.content[:2] == b"PK"
        assert "Site_Trace_" in r.headers["content-disposition"]

    def test_unknown_site(self, owner):
        r = owner.get(f"{API}/simple-reports/company/site-trace", params={"site_id": "nope"}, timeout=60)
        assert r.status_code in (403, 404)

    def test_viewer_a_other_site_blocked(self, viewer_a, owner):
        sites = owner.get(f"{API}/sites").json()
        sites = sites if isinstance(sites, list) else sites.get("sites") or sites.get("items") or []
        other = next((s["id"] for s in sites if s["id"] != SITE_A), None)
        if not other:
            pytest.skip("no other site")
        r = viewer_a.get(f"{API}/simple-reports/company/site-trace", params={"site_id": other}, timeout=60)
        print("viewer A other site", r.status_code)
        assert r.status_code in (403, 404)
        r = viewer_a.get(f"{API}/simple-reports/company/site-trace", timeout=60)
        print("viewer A grand", r.status_code, str(r.text)[:200])
