"""Subcontract S1 (2026-12-02): Data Masters > Site Works API: add / list / edit / order / delete, site scope, permissions, History."""
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
API = f"{BASE_URL}/api/masters/site-works"


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("9111107301")


@pytest.fixture(scope="module")
def site(owner):
    sites = owner.get(f"{API}/sites", timeout=60).json()["sites"]
    return next(s for s in sites if not s.get("is_office") and s.get("status", "active") == "active")


@pytest.fixture(scope="module")
def unit(owner):
    data = owner.get(f"{BASE_URL}/api/masters/units", timeout=60).json()
    return (data if isinstance(data, list) else data["units"])[0]


def test_full_journey(owner, site, unit):
    tag = uuid.uuid4().hex[:5].upper()
    a = owner.post(API, json={"site_id": site["id"], "name": f"TEST SW {tag} Foundation"}, timeout=60)
    assert a.status_code == 200 and a.json()["work"]["planned_qty"] is None and a.json()["work"]["over_plan"] == "warn"
    dup = owner.post(API, json={"site_id": site["id"], "name": f"  test sw {tag.lower()}   foundation "}, timeout=60)
    assert dup.status_code == 409 and f"TEST SW {tag} Foundation" in dup.json()["detail"]
    b = owner.post(API, json={"site_id": site["id"], "name": f"TEST SW {tag} 4th Floor", "planned_qty": 4500.5, "unit_id": unit["id"], "over_plan": "block"}, timeout=60)
    assert b.status_code == 200 and b.json()["work"]["unit_symbol"] == unit["symbol"] and b.json()["work"]["planned_qty"] == 4500.5
    assert owner.post(API, json={"site_id": site["id"], "name": f"TEST SW {tag} x", "planned_qty": 5}, timeout=60).status_code == 400
    assert owner.post(API, json={"site_id": site["id"], "name": f"TEST SW {tag} y", "planned_qty": -1, "unit_id": unit["id"]}, timeout=60).status_code == 400
    works = owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"]
    ids = [w["id"] for w in works]
    assert ids.index(a.json()["work"]["id"]) < ids.index(b.json()["work"]["id"])
    assert owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": ids[::-1]}, timeout=60).status_code == 200
    again = [w["id"] for w in owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"]]
    assert again == ids[::-1]
    assert owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": ids[:1]}, timeout=60).status_code == 409
    owner.post(f"{API}/reorder", json={"site_id": site["id"], "ids": ids}, timeout=60)
    wid = a.json()["work"]["id"]
    e = owner.put(f"{API}/{wid}", json={"name": f"TEST SW {tag} Raft", "status": "inactive", "over_plan": "none"}, timeout=60)
    assert e.status_code == 200
    cleared = owner.put(f"{API}/{b.json()['work']['id']}", json={"planned_qty": None, "unit_id": None}, timeout=60)
    assert cleared.status_code == 200
    row = next(w for w in owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["id"] == b.json()["work"]["id"])
    assert row["planned_qty"] is None and row["unit_id"] is None
    assert owner.delete(f"{API}/{wid}", timeout=60).status_code == 200
    assert wid not in [w["id"] for w in owner.get(API, params={"site_id": site["id"]}, timeout=60).json()["works"]]
    history = owner.get(f"{BASE_URL}/api/global-audit/record", params={"module": "site_works", "record_id": wid}, timeout=60).json()
    assert [ev["action"] for ev in history["events"]][:1] == ["deleted"] and len(history["events"]) >= 3
    owner.delete(f"{API}/{b.json()['work']['id']}", timeout=60)


def test_checker_and_bad_site(owner, site):
    checker = _login("9111107303")
    assert checker.get(f"{API}/sites", timeout=60).status_code == 403
    assert checker.post(API, json={"site_id": site["id"], "name": "TEST nope"}, timeout=60).status_code == 403
    assert owner.get(API, params={"site_id": "no-such-site"}, timeout=60).status_code == 404
    assert owner.post(API, json={"site_id": site["id"], "name": "   "}, timeout=60).status_code == 400
