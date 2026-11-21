# Iteration 239: backup full-data-file download/import, retention text, cron auth, orjson/ASGI middleware regression
import gzip
import json
import math
import re

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def ni_owner():
    return login_session("NI0901", "9111100901")


@pytest.fixture(scope="module")
def ni_emp():
    return login_session("NI0901", "9111100907")


@pytest.fixture(scope="module")
def jo_owner():
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def fu_owner():
    return login_session("FU1750", "9017532522")


def _latest_ready(s):
    r = s.get(f"{API}/admin/backups/list", timeout=60)
    assert r.status_code == 200, r.text[:300]
    for seg in r.json()["segments"]:
        for b in seg["backups"]:
            if b.get("status") == "ready":
                return b
    return None


@pytest.fixture(scope="module")
def ni_file(ni_owner):
    b = _latest_ready(ni_owner)
    if not b:
        r = ni_owner.post(f"{API}/admin/backups/run", timeout=120)
        assert r.status_code == 200, r.text[:300]
        b = r.json()["backup"]
    r = ni_owner.get(f"{API}/admin/backups/{b['id']}/file", timeout=120)
    assert r.status_code == 200, r.text[:300]
    return b, r


# --- retention + schedule text
@pytest.mark.parametrize("who", ["fu", "ni"])
def test_backup_health_retention(who, request):
    s = request.getfixturevalue("fu_owner" if who == "fu" else "ni_owner")
    r = s.get(f"{API}/admin/backups", timeout=60)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert d["retention"] == "Every backup is kept for the last 30 days, then removed automatically"
    assert d["schedule"] == "Every night at 2:00 AM IST"


# --- full data file download
def test_fu_file_download_readonly(fu_owner):
    b = _latest_ready(fu_owner)
    assert b, "FU1750 has no ready backup"
    r = fu_owner.get(f"{API}/admin/backups/{b['id']}/file", timeout=120)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/gzip")
    assert re.search(r'filename="SitePe_FU1750_full_backup_\d{4}-\d{2}-\d{2}_\d{4}\.json\.gz"', r.headers["content-disposition"])
    first = gzip.decompress(r.content).split(b"\n", 1)[0]
    assert json.loads(first)["manifest"]["company_code"] == "FU1750"


def test_ni_file_download(ni_file):
    b, r = ni_file
    assert r.headers["content-type"].startswith("application/gzip")
    assert "SitePe_NI0901_full_backup_" in r.headers["content-disposition"]
    manifest = json.loads(gzip.decompress(r.content).split(b"\n", 1)[0])["manifest"]
    assert manifest["company_code"] == "NI0901"


# --- import
def test_import_untouched(ni_owner, ni_file):
    _, r = ni_file
    res = ni_owner.post(f"{API}/admin/backups/import", data=r.content,
                        headers={"Content-Type": "application/gzip"}, timeout=180)
    assert res.status_code == 200, res.text[:300]
    bk = res.json()["backup"]
    assert bk["kind"] == "uploaded" and bk["kind_label"] == "From downloaded file" and bk["status"] == "ready"
    det = ni_owner.get(f"{API}/admin/backups/{bk['id']}", timeout=60)
    assert det.status_code == 200 and det.json()["backup"]["kind"] == "uploaded"


def test_import_modified(ni_owner, ni_file):
    _, r = ni_file
    plain = gzip.decompress(r.content)
    tampered = gzip.compress(plain.replace(b"NI0901", b"NI0902", 1) if b"NI0901" in plain else plain + b"\n{}")
    res = ni_owner.post(f"{API}/admin/backups/import", data=tampered, headers={"Content-Type": "application/gzip"}, timeout=120)
    assert res.status_code == 409, res.text[:300]


def test_import_single_byte_change(ni_owner, ni_file):
    _, r = ni_file
    raw = bytearray(r.content)
    raw[-10] ^= 0x01
    res = ni_owner.post(f"{API}/admin/backups/import", data=bytes(raw), headers={"Content-Type": "application/gzip"}, timeout=120)
    assert res.status_code == 409, res.text[:300]


def test_import_junk(ni_owner):
    res = ni_owner.post(f"{API}/admin/backups/import", data=b"not a backup at all \x00\x01",
                        headers={"Content-Type": "application/gzip"}, timeout=60)
    assert res.status_code == 409, res.text[:300]


def test_import_empty(ni_owner):
    res = ni_owner.post(f"{API}/admin/backups/import", data=b"", headers={"Content-Type": "application/gzip"}, timeout=60)
    assert res.status_code in (400, 409, 422), res.text[:300]


def test_import_cross_company(jo_owner, ni_file):
    _, r = ni_file
    res = jo_owner.post(f"{API}/admin/backups/import", data=r.content, headers={"Content-Type": "application/gzip"}, timeout=120)
    assert res.status_code == 409, res.text[:300]


def test_cross_company_file_download(jo_owner, ni_file):
    b, _ = ni_file
    res = jo_owner.get(f"{API}/admin/backups/{b['id']}/file", timeout=60)
    assert res.status_code in (403, 404), res.text[:300]


def test_employee_forbidden(ni_emp, ni_file):
    b, r = ni_file
    f = ni_emp.get(f"{API}/admin/backups/{b['id']}/file", timeout=60)
    assert f.status_code == 403, f.text[:300]
    i = ni_emp.post(f"{API}/admin/backups/import", data=r.content, headers={"Content-Type": "application/gzip"}, timeout=60)
    assert i.status_code == 403, i.text[:300]


def test_unauth_import():
    r = requests.post(f"{API}/admin/backups/import", data=b"x", headers={"Content-Type": "application/gzip"}, timeout=30)
    assert r.status_code == 401


# --- cron auth
def test_cron_no_auth():
    assert requests.post(f"{API}/cron/daily-backup", timeout=30).status_code == 401


def test_cron_wrong_bearer():
    r = requests.post(f"{API}/cron/daily-backup", headers={"Authorization": "Bearer wrong-secret-xyz"}, timeout=30)
    assert r.status_code == 401


# --- orjson / ASGI middleware regression
ROUTES = ["/auth/me", "/bills", "/challans", "/payments", "/expenses", "/kpi/pack",
          "/reports/site-profit", "/checking/pending", "/sites"]


def _walk(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)
    else:
        yield o


@pytest.mark.parametrize("path", ROUTES)
def test_get_routes_json_headers(fu_owner, path):
    r = fu_owner.get(f"{API}{path}", timeout=90)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    assert r.headers["content-type"].startswith("application/json")
    assert "NaN" not in r.text and "Infinity" not in r.text
    data = r.json()
    for v in _walk(data):
        if isinstance(v, float):
            assert math.isfinite(v)
    h = r.headers
    assert h.get("X-Request-Id")
    assert h.get("Server-Timing")
    assert h.get("X-Service") == "erp-api"
    assert h.get("X-Content-Type-Options") == "nosniff"
    cc = h.get("Cache-Control", "")
    # preview ingress rewrites to "no-store, no-cache, must-revalidate"; backend itself emits "private, no-store"
    assert "no-store" in cc, cc
    if path != "/auth/me":
        assert h.get("X-Company-Revision") is not None, f"{path} missing X-Company-Revision"
    if path == "/auth/me":
        assert data.get("company_code") == "FU1750" or "FU1750" in r.text
