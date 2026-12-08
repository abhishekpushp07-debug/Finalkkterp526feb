# Iter 444: Inventory Reports valuation/movement API (read-only) + detailed reports counts + owner-app check (ST7301 owner)
import json
import pytest
from tests.auth_session_helper import BASE_URL, login_session

OWNER = ("ST7301", "9111107301")
OUT = "/tmp/iter444_api.json"


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


def _dump(key, val):
    try:
        d = json.load(open(OUT))
    except Exception:
        d = {}
    d[key] = val
    json.dump(d, open(OUT, "w"))


# Valuation: all sites
def test_valuation_all(owner):
    r = owner.get(f"{BASE_URL}/api/inventory/reports/valuation", timeout=60)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert isinstance(d["data"], list) and len(d["data"]) > 0
    assert abs(sum(i["total_value"] for i in d["data"]) - d["total_value"]) < 0.01
    _dump("val_all", {"n": len(d["data"]), "total": d["total_value"],
                      "sites": sorted({s.get("site_name") or "" for i in d["data"] for s in i["sites"]})})


# Valuation per site (sites list)
def test_valuation_per_site(owner):
    sites = owner.get(f"{BASE_URL}/api/sites", timeout=60).json()
    sites = sites if isinstance(sites, list) else sites.get("sites", [])
    out = {}
    for s in sites[:40]:
        r = owner.get(f"{BASE_URL}/api/inventory/reports/valuation", params={"site_id": s["id"]}, timeout=60)
        assert r.status_code == 200
        d = r.json()
        if d["data"]:
            out[s["id"]] = {"name": s["name"], "n": len(d["data"]), "total": d["total_value"]}
    _dump("val_sites", out)
    assert out


# Movement: all time and a date range
@pytest.mark.parametrize("params", [{}, {"from_date": "2026-11-01", "to_date": "2026-12-31"}])
def test_movement(owner, params):
    r = owner.get(f"{BASE_URL}/api/inventory/reports/movement", params=params, timeout=60)
    assert r.status_code == 200, r.text[:300]
    s = r.json()["summary"]
    assert "by_type" in s and "total_inbound" in s and "total_outbound" in s
    _dump("mov_" + (params.get("from_date") or "all"), s)


# Detailed reports counts for export comparison
@pytest.mark.parametrize("rid", ["bills", "payments", "total-expense"])
def test_detailed_counts(owner, rid):
    r = owner.get(f"{BASE_URL}/api/detailed-reports/{rid}", params={"page": 1, "limit": 100}, timeout=90)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    _dump("det_" + rid, {"total": d.get("total"), "pages": d.get("pages"), "len": len(d.get("cards", [])),
                         "summary": d.get("summary")})


# Owner app check
def test_owner_app_check(owner):
    r = owner.get(f"{BASE_URL}/api/owner-app/v1/check", timeout=120)
    assert r.status_code == 200
    assert r.json().get("ok") is True
