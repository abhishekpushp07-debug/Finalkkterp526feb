"""Pocket 2 (guideline 2026-11-26): Services master and party ↔ category kind rule. Writes only in ST7301 (run-tagged)."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = f"p2s{int(time.time()) % 100000}"


@pytest.fixture(scope="module")
def world():
    s = login_session("ST7301", "9111107301")
    units = s.get(f"{BASE_URL}/api/masters/units").json()["units"]
    unit = next(u for u in units if u.get("status", "active") == "active")
    svc = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Labour {TAG}", "kind": "service", "unit_ids": [unit["id"]]})
    assert svc.status_code == 200, svc.text
    mat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Cement {TAG}", "kind": "material", "unit_ids": [unit["id"]]})
    assert mat.status_code == 200, mat.text
    return {"s": s, "svc": svc.json()["category"], "mat": mat.json()["category"]}


def party(world, kind, cats, name):
    return world["s"].post(f"{BASE_URL}/api/parties", json={"name": f"{name} {TAG}", "party_type": kind, "item_category_ids": cats,
                                                            "opening_balance": 0, "opening_balance_type": "cr"})


def test_service_item_two_levels(world):
    r = world["s"].post(f"{BASE_URL}/api/items", json={"name": f"Mistri {TAG}", "category_id": world["svc"]["id"]})
    assert r.status_code == 200, r.text
    rows = world["s"].get(f"{BASE_URL}/api/items", params={"category_id": world["svc"]["id"], "limit": 200}).json()["data"]
    assert [i["name"] for i in rows] == [f"Mistri {TAG}"]
    cats = world["s"].get(f"{BASE_URL}/api/masters/item-categories", params={"include_inactive": True, "with_counts": True}).json()["categories"]
    mine = next(c for c in cats if c["id"] == world["svc"]["id"])
    assert mine["kind"] == "service" and mine["units"]


def test_contractor_takes_service_only(world):
    ok = party(world, "subcontractor", [world["svc"]["id"]], "Ramesh Contractor")
    assert ok.status_code == 200, ok.text
    bad = party(world, "subcontractor", [world["mat"]["id"]], "Wrong Contractor")
    assert bad.status_code == 400 and "service" in bad.json()["detail"]


def test_supplier_takes_material_only(world):
    ok = party(world, "supplier", [world["mat"]["id"]], "Ramesh Supplier")
    assert ok.status_code == 200, ok.text
    bad = party(world, "supplier", [world["svc"]["id"]], "Wrong Supplier")
    assert bad.status_code == 400 and "material" in bad.json()["detail"]


def test_patch_adds_only_right_kind(world):
    p = party(world, "labour_contractor", [world["svc"]["id"]], "Petidar").json()["party"]
    url = f"{BASE_URL}/api/parties/{p['id']}/item-categories"
    assert world["s"].patch(url, json={"item_category_ids": [world["svc"]["id"], world["mat"]["id"]]}).status_code == 400
    assert world["s"].patch(url, json={"item_category_ids": [world["svc"]["id"]]}).status_code == 200


def test_old_wrong_kind_link_is_kept():
    """A link made before the rule stays: only newly added categories are checked (no lookup for kept ones)."""
    import asyncio
    import item_identity
    ids = asyncio.run(item_identity.category_links("any-company", ["old-material-cat"], keep=["old-material-cat"], party_type="subcontractor"))
    assert ids == ["old-material-cat"]
