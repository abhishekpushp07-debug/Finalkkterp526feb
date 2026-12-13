"""Phase 4 filter contract checks against the Preview website pipeline (read-only).
Needs TSCHECK_OWNER_DK (a linked test phone's device_key); skipped otherwise."""
import os
import httpx
import pytest

P = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1"
DK = os.environ.get("TSCHECK_OWNER_DK")
S1 = "19d839b6-160b-4059-a39b-fbf5d0488528"
OFFICE = "e8ec7440-5346-496d-a6f7-c0041f8aebd3"
pytestmark = pytest.mark.skipif(not DK, reason="no linked test phone")


@pytest.fixture(scope="module")
def c():
    r = httpx.post(f"{P}/phone/open", json={"device_key": DK, "pin": "4643"}, timeout=30)
    assert r.status_code == 200, r.text
    with httpx.Client(base_url=P, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60) as cl:
        yield cl


def test_multi_sites_applied_echo(c):
    r = c.get("/reports/current-status", params={"sites": f"{S1},{OFFICE}"})
    assert r.status_code == 200
    f = r.json()["applied"]["filters"][0]
    assert f["key"] == "sites" and f["value"] == [S1, OFFICE] and f["text"] == "S1 Site, OFFICE"


def test_sites_list_search(c):
    r = c.get("/lists/sites", params={"search": "S1", "limit": 50})
    assert r.status_code == 200
    assert {i["name"] for i in r.json()["items"]} == {"S1 Site", "S1 Site 230741"}


def test_from_after_to_is_400(c):
    r = c.get("/reports/current-status", params={"date_from": "2026-12-10", "date_to": "2026-12-01"})
    assert r.status_code == 400 and "date range" in r.text


def test_drill_open_params(c):
    r = c.get("/reports/current-status", params={"date_from": "2026-12-10", "date_to": "2026-12-13"})
    assert r.status_code == 200
    assert '"params": {"sites": "%s", "date_from": "2026-12-10", "date_to": "2026-12-13"}' % S1 in r.text.replace('":{', '": {').replace('","', '", "').replace('":"', '": "')


def test_concurrent_supplier_choices(c):
    r = c.get("/reports/company-insights.suppliers")
    assert r.status_code == 200 and len(r.json()["applied"]["choices"]["suppliers"]) > 0


def test_checking_filtered_total(c):
    r = c.get("/checking", params={"page": 1, "limit": 25, "status": "unchecked", "sites": S1, "date_from": "2026-04-01", "date_to": "2026-12-13"})
    assert r.status_code == 200 and isinstance(r.json()["total"], int)
