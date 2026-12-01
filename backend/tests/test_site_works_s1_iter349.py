"""Subcontract S1 iter349: Site Works master edge cases: validation, reuse of deleted name, partial edit, reactivate,
reorder guards, cross-company isolation, site-scoped supervisor, tab + row History, backup label. ST7301 only, TEST data."""
import os
import uuid

import pytest
import requests

from auth_session_helper import login_session

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api/masters/site-works"


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def site(owner):
    sites = owner.get(f"{API}/sites", timeout=60).json()["sites"]
    return next(s for s in sites if not s.get("is_office") and s.get("status", "active") == "active")


@pytest.fixture(scope="module")
def unit(owner):
    data = owner.get(f"{BASE_URL}/api/masters/units", timeout=60).json()
    return (data if isinstance(data, list) else data["units"])[0]


@pytest.fixture(scope="module")
def made(owner):
    ids = []
    yield ids
    for wid in ids:
        owner.delete(f"{API}/{wid}", timeout=60)


def _add(owner, site, made, name, **extra):
    r = owner.post(API, json={"site_id": site["id"], "name": name, **extra}, timeout=60)
    if r.status_code == 200:
        made.append(r.json()["work"]["id"])
    return r


TAG = uuid.uuid4().hex[:5].upper()


# Validation
def test_validation(owner, site, unit, made):
    assert _add(owner, site, made, "x" * 121).status_code == 422
    assert _add(owner, site, made, f"TEST_{TAG} bad", over_plan="maybe").status_code == 422
    assert _add(owner, site, made, f"TEST_{TAG} bad", planned_qty=10, unit_id="no-unit").status_code == 400
    assert _add(owner, site, made, f"TEST_{TAG} bad", unit_id=unit["id"]).status_code == 400
    assert _add(owner, site, made, f"TEST_{TAG} bad", planned_qty=0, unit_id=unit["id"]).status_code == 400
    assert _add(owner, site, made, f"TEST_{TAG} bad", planned_qty=2e9, unit_id=unit["id"]).status_code == 400
    assert owner.post(API, json={"name": "no site"}, timeout=60).status_code == 422


# Partial edit keeps other fields; reactivate; name collision on edit; deleted name can be reused
def test_edit_and_reuse(owner, site, unit, made):
    a = _add(owner, site, made, f"TEST_{TAG} Plinth", planned_qty=100, unit_id=unit["id"], note="n1")
    assert a.status_code == 200
    wid = a.json()["work"]["id"]
    assert owner.put(f"{API}/{wid}", json={"planned_qty": 250}, timeout=60).status_code == 200
    row = next(w for w in owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["id"] == wid)
    assert row["planned_qty"] == 250 and row["unit_id"] == unit["id"] and row["note"] == "n1" and row["over_plan"] == "warn"
    assert owner.put(f"{API}/{wid}", json={"status": "inactive"}, timeout=60).status_code == 200
    assert owner.put(f"{API}/{wid}", json={"status": "active"}, timeout=60).status_code == 200
    assert owner.put(f"{API}/{wid}", json={"status": "deleted"}, timeout=60).status_code == 422
    b = _add(owner, site, made, f"TEST_{TAG} Raft")
    bid = b.json()["work"]["id"]
    assert owner.put(f"{API}/{bid}", json={"name": f"test_{TAG.lower()} plinth"}, timeout=60).status_code == 409
    assert owner.put(f"{API}/{bid}", json={}, timeout=60).json()["message"] == "Kuch nahi badla"
    assert owner.delete(f"{API}/{bid}", timeout=60).status_code == 200
    assert owner.delete(f"{API}/{bid}", timeout=60).status_code == 404
    assert owner.put(f"{API}/{bid}", json={"name": "zz"}, timeout=60).status_code == 404
    again = _add(owner, site, made, f"TEST_{TAG} Raft")
    assert again.status_code == 200 and again.json()["work"]["id"] != bid


# Reorder guards: duplicate ids, foreign id
def test_reorder_guards(owner, site, made):
    ids = [w["id"] for w in owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"]]
    assert len(ids) >= 2
    assert owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": ids + ids[:1]}, timeout=60).status_code == 409
    assert owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": ids[:-1] + ["foreign"]}, timeout=60).status_code == 409
    assert owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": []}, timeout=60).status_code == 422


# Sites list counts
def test_sites_count(owner, site):
    s = next(x for x in owner.get(f"{API}/sites", timeout=60).json()["sites"] if x["id"] == site["id"])
    live = owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"]
    assert s["works"] == len(live)


# Another company cannot see / change ST7301 works
def test_cross_company(owner, site, made):
    other = login_session("JO2026", "9000000201")
    wid = made[0]
    assert other.get(API, params={"site_id": site["id"]}, timeout=60).status_code in (403, 404)
    assert other.put(f"{API}/{wid}", json={"name": "hack"}, timeout=60).status_code == 404
    assert other.delete(f"{API}/{wid}", timeout=60).status_code == 404
    assert other.post(API, json={"site_id": site["id"], "name": "TEST hack"}, timeout=60).status_code in (403, 404)
    hist = other.get(f"{BASE_URL}/api/global-audit/record", params={"module": "site_works", "record_id": wid}, timeout=60)
    assert hist.status_code in (403, 404) or not hist.json().get("events")


# Site-scoped supervisor: only own site(s)
def test_site_scoped_supervisor(owner, site):
    sup = login_session("ST7301", "9111107302")
    r = sup.get(f"{API}/sites", timeout=60)
    print("supervisor sites", r.status_code, r.text[:300])
    if r.status_code == 403:
        pytest.skip("supervisor has no masters.site_work.view grant")
    mine = {s["id"] for s in r.json()["sites"]}
    all_sites = {s["id"] for s in owner.get(f"{API}/sites", timeout=60).json()["sites"]}
    assert mine and mine < all_sites
    outside = next(iter(all_sites - mine))
    assert sup.get(API, params={"site_id": outside}, timeout=60).status_code == 403


# History: row events, tab list
def test_history(owner, made):
    wid = made[0]
    h = owner.get(f"{BASE_URL}/api/global-audit/record", params={"module": "site_works", "record_id": wid}, timeout=60)
    assert h.status_code == 200
    actions = [e["action"] for e in h.json()["events"]]
    print("row history", actions)
    assert len(actions) >= 3
    tab = owner.get(f"{BASE_URL}/api/global-audit", params={"module": "site_works"}, timeout=60)
    assert tab.status_code == 200
    assert any(e.get("record_id") == wid for e in tab.json()["events"])
