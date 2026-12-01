"""Iteration 345: Data Masters in-use map lifecycle with TEST records (unit free -> ticked -> blocked -> freed -> deleted)."""
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PIN = "4643"


def _login(code, phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("ST7301", "9111107301")


# Unit lifecycle: in-use map follows category ticks; DELETE 409 detail equals the map text
def test_unit_lifecycle(owner):
    tag = uuid.uuid4().hex[:5].upper()
    u = owner.post(f"{BASE_URL}/api/masters/units", json={"name": f"TEST Unit {tag}", "symbol": f"TU{tag}", "unit_type": "count"}, timeout=60)
    assert u.status_code == 200, u.text
    unit_id = u.json()["unit"]["id"]
    cat_id = None
    try:
        m = owner.get(f"{BASE_URL}/api/masters/units/in-use", timeout=60).json()["in_use"]
        assert unit_id not in m
        c = owner.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"TEST Cat {tag}", "kind": "material", "unit_ids": [unit_id]}, timeout=60)
        assert c.status_code == 200, c.text
        cat_id = c.json()["category"]["id"]
        m = owner.get(f"{BASE_URL}/api/masters/units/in-use", timeout=60).json()["in_use"]
        assert unit_id in m
        assert f"TEST Cat {tag}" in m[unit_id] and m[unit_id].startswith("Unit is still in use — Item Categories:")
        d = owner.delete(f"{BASE_URL}/api/masters/units/{unit_id}", timeout=60)
        assert d.status_code == 409 and d.json()["detail"] == m[unit_id]
        # category itself is free (no items / parties)
        cm = owner.get(f"{BASE_URL}/api/masters/item-categories/in-use", timeout=60).json()["in_use"]
        assert cat_id not in cm
        d = owner.delete(f"{BASE_URL}/api/masters/item-categories/{cat_id}", timeout=60)
        assert d.status_code == 200, d.text
        cat_id = None
        m = owner.get(f"{BASE_URL}/api/masters/units/in-use", timeout=60).json()["in_use"]
        assert unit_id not in m, "unit still blocked after its category was deleted"
        d = owner.delete(f"{BASE_URL}/api/masters/units/{unit_id}", timeout=60)
        assert d.status_code == 200, d.text
        unit_id = None
    finally:
        if cat_id:
            owner.delete(f"{BASE_URL}/api/masters/item-categories/{cat_id}", timeout=60)
        if unit_id:
            owner.delete(f"{BASE_URL}/api/masters/units/{unit_id}", timeout=60)


# Expense / HSN in-use maps agree with DELETE answers
@pytest.mark.parametrize("kind", ["expense-categories", "hsn-codes"])
def test_in_use_matches_delete(owner, kind):
    in_use = owner.get(f"{BASE_URL}/api/masters/{kind}/in-use", timeout=60).json()["in_use"]
    if not in_use:
        pytest.skip("nothing in use")
    for rid, words in list(in_use.items())[:3]:
        r = owner.delete(f"{BASE_URL}/api/masters/{kind}/{rid}", timeout=60)
        assert r.status_code == 409 and r.json()["detail"] == words


def test_in_use_requires_auth():
    assert requests.get(f"{BASE_URL}/api/masters/units/in-use", timeout=60).status_code in (401, 403)
