# Universal master lists (iteration 228): units-for-item category_id, WP stage material uom, master search, create permissions
import pytest
from auth_session_helper import BASE_URL, login_session

SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def readonly():
    return login_session("FU1750", "9017532604")


def _items(s, q):
    r = s.get(f"{BASE_URL}/api/items", params={"search": q, "limit": 50})
    assert r.status_code == 200, r.text
    d = r.json()
    return d.get("data", d.get("items")) if isinstance(d, dict) else d


def _find_item(s, name):
    for it in _items(s, name):
        if it["name"] == name:
            return it
    pytest.skip(f"item {name} missing")


# Units-for-item returns category_id and category units only
def test_units_for_item_category_id(owner):
    it = _find_item(owner, "T1 Iron 8mm")
    r = owner.get(f"{BASE_URL}/api/masters/smart/units-for-item/{it['id']}")
    assert r.status_code == 200
    d = r.json()
    assert d["category_id"] == it.get("category_id")
    assert d["source"] == "category"
    syms = {u.get("symbol") or u.get("name") for u in d["units"]}
    print("units", syms)
    assert syms, "no units"


def test_units_for_unknown_item(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/units-for-item/nope-xyz")
    assert r.status_code == 200
    assert r.json()["units"] == []


# WP stage material keeps client uom
def test_stage_material_keeps_uom(owner):
    st = owner.get(f"{BASE_URL}/api/work-programme/sites/{SITE_A}/stages")
    assert st.status_code == 200, st.text
    d = st.json()
    stages = d.get("stages", d) if isinstance(d, dict) else d
    if not stages:
        pytest.skip("no stages")
    stage_id = stages[0]["id"]
    it = _find_item(owner, "T1 Iron 8mm")
    r = owner.post(f"{BASE_URL}/api/work-programme/stages/{stage_id}/materials",
                   json={"item_id": it["id"], "item_name": it["name"], "uom": "T1MT", "planned_qty": 1, "planned_amt": 1,
                         "notes": "QA77 api uom test"})
    assert r.status_code == 200, r.text
    mat = r.json()["material"]
    try:
        assert mat["uom"] == "T1MT"
        g = owner.get(f"{BASE_URL}/api/work-programme/stages/{stage_id}/materials")
        assert g.status_code == 200
        txt = g.text
        assert mat["id"] in txt
    finally:
        dr = owner.delete(f"{BASE_URL}/api/work-programme/stages/{stage_id}/materials/{mat['id']}")
        assert dr.status_code in (200, 204)


# Server-side search used by report filters
def test_items_search_server(owner):
    res = _items(owner, "T1 Iron")
    assert any("T1 Iron" in i["name"] for i in res)


def test_parties_search_server(owner):
    r = owner.get(f"{BASE_URL}/api/parties", params={"search": "No Category"})
    assert r.status_code == 200
    d = r.json()
    rows = d.get("data", d.get("parties")) if isinstance(d, dict) else d
    assert any(p["name"] == "T1 No Category Supplier" for p in rows)


# Read-only user cannot create masters
@pytest.mark.parametrize("path,body", [
    ("/api/items", {"name": "QA77 RO Item", "category_id": "x"}),
    ("/api/parties", {"name": "QA77 RO Party", "party_type": "supplier"}),
    ("/api/masters/units", {"name": "QA77RO", "symbol": "QA77RO", "unit_type": "count", "conversion_factor": 1, "item_category_ids": ["x"]}),
])
def test_readonly_cannot_create(readonly, path, body):
    r = readonly.post(f"{BASE_URL}{path}", json=body)
    print(path, r.status_code, r.text[:150])
    assert r.status_code in (401, 403)
