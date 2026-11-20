"""Step 2 backend tests: Units -> Item Categories -> Items with retired mappings.
Run tag used to prefix created records for easy identification/cleanup."""
from __future__ import annotations

import os
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session

RUN_TAG = f"S2T_{int(time.time())}_{uuid.uuid4().hex[:4]}"


@pytest.fixture(scope="module")
def owner():
    """ST7301 throwaway company owner - the only writer for Step 2 tests."""
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def non_owner():
    """A JO2026 non-owner (storekeeper) - for 403 on owner-only endpoints."""
    return login_session("JO2026", "9000000206")


@pytest.fixture(scope="module")
def created():
    return {"units": [], "categories": [], "items": []}


# ---------- Retired mappings: 410 Gone ----------

class TestRetiredEndpoints:
    def test_get_item_unit_mappings_410(self, owner):
        r = owner.get(f"{BASE_URL}/api/masters/item-unit-mappings")
        assert r.status_code == 410, r.text

    def test_post_item_unit_mappings_410(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/item-unit-mappings", json={})
        assert r.status_code == 410, r.text

    def test_delete_item_unit_mappings_410(self, owner):
        r = owner.delete(f"{BASE_URL}/api/masters/item-unit-mappings/does-not-exist")
        assert r.status_code == 410, r.text

    def test_get_item_supplier_mappings_410(self, owner):
        r = owner.get(f"{BASE_URL}/api/masters/item-supplier-mappings")
        assert r.status_code == 410, r.text

    def test_post_item_supplier_mappings_410(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/item-supplier-mappings", json={})
        assert r.status_code == 410, r.text


# ---------- Retired mappings: owner shift + non-owner 403 ----------

class TestRetiredMappingsShift:
    def test_get_retired_mappings_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/masters/retired-mappings")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "counts" in data and "total" in data
        assert isinstance(data["total"], int)

    def test_shift_as_owner(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/retired-mappings/shift")
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("pairs", "new_links", "skipped_no_category"):
            assert k in data, f"missing {k} in {data}"

    def test_shift_as_non_owner_forbidden(self, non_owner):
        r = non_owner.post(f"{BASE_URL}/api/masters/retired-mappings/shift")
        assert r.status_code == 403, f"non-owner should be 403, got {r.status_code} {r.text}"


# ---------- Units ----------

class TestUnits:
    def test_create_unit_minimal(self, owner, created):
        payload = {"name": f"{RUN_TAG}_U1", "symbol": f"{RUN_TAG[:6]}1", "unit_type": "count"}
        r = owner.post(f"{BASE_URL}/api/masters/units", json=payload)
        assert r.status_code == 200, r.text
        u = r.json()["unit"]
        assert u["name"] == payload["name"]
        assert u["symbol"] == payload["symbol"]
        # no category tie-in at create
        assert u.get("item_category_ids", []) == []
        created["units"].append(u["id"])

    def test_create_unit_two(self, owner, created):
        payload = {"name": f"{RUN_TAG}_U2", "symbol": f"{RUN_TAG[:6]}2", "unit_type": "count"}
        r = owner.post(f"{BASE_URL}/api/masters/units", json=payload)
        assert r.status_code == 200, r.text
        created["units"].append(r.json()["unit"]["id"])

    def test_list_units_contains_created(self, owner, created):
        r = owner.get(f"{BASE_URL}/api/masters/units")
        assert r.status_code == 200
        ids = {u["id"] for u in r.json()["units"]}
        for uid in created["units"]:
            assert uid in ids, f"newly created unit {uid} missing from list"


# ---------- Item Categories ----------

class TestItemCategories:
    def test_create_category_without_unit_ids_400(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"{RUN_TAG}_NoUnits"})
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"

    def test_create_category_empty_unit_ids_400(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/item-categories",
                       json={"name": f"{RUN_TAG}_Empty", "unit_ids": []})
        assert r.status_code == 400, r.text

    def test_create_category_with_units(self, owner, created):
        payload = {
            "name": f"{RUN_TAG}_Cat1",
            "kind": "material",
            "unit_ids": created["units"][:2],
        }
        r = owner.post(f"{BASE_URL}/api/masters/item-categories", json=payload)
        assert r.status_code == 200, r.text
        cat = r.json()["category"]
        assert cat["name"] == payload["name"]
        assert set(cat["unit_ids"]) == set(payload["unit_ids"])
        created["categories"].append(cat["id"])

    def test_category_with_counts_shows_unit_ids(self, owner, created):
        r = owner.get(f"{BASE_URL}/api/masters/item-categories?with_counts=true")
        assert r.status_code == 200
        cats = {c["id"]: c for c in r.json()["categories"]}
        cat_id = created["categories"][0]
        assert cat_id in cats
        c = cats[cat_id]
        assert "unit_ids" in c and "units" in c and "counts" in c
        assert set(c["unit_ids"]) == set(created["units"][:2])

    def test_units_reflect_category_link(self, owner, created):
        """After linking units in a category, each unit shows the category in its item_category_ids."""
        r = owner.get(f"{BASE_URL}/api/masters/units")
        assert r.status_code == 200
        units = {u["id"]: u for u in r.json()["units"]}
        cat_id = created["categories"][0]
        for uid in created["units"][:2]:
            assert cat_id in units[uid].get("item_category_ids", []), f"unit {uid} missing cat link"

    def test_update_category_untick_unit(self, owner, created):
        """Removing a unit from the category tick list unlinks it from the unit."""
        cat_id = created["categories"][0]
        keep = [created["units"][0]]
        r = owner.put(f"{BASE_URL}/api/masters/item-categories/{cat_id}",
                      json={"name": f"{RUN_TAG}_Cat1", "unit_ids": keep})
        assert r.status_code == 200, r.text
        cat = r.json()["category"]
        assert set(cat["unit_ids"]) == set(keep)
        # Unit#2 must now not reference the category
        r2 = owner.get(f"{BASE_URL}/api/masters/units")
        units = {u["id"]: u for u in r2.json()["units"]}
        assert cat_id not in units[created["units"][1]].get("item_category_ids", [])
        assert cat_id in units[created["units"][0]].get("item_category_ids", [])

    def test_toggle_category_status(self, owner, created):
        cat_id = created["categories"][0]
        r = owner.patch(f"{BASE_URL}/api/masters/item-categories/{cat_id}/status")
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "inactive"
        # Toggle back to active so later tests can use it
        r2 = owner.patch(f"{BASE_URL}/api/masters/item-categories/{cat_id}/status")
        assert r2.status_code == 200
        assert r2.json()["status"] == "active"


# ---------- Items ----------

class TestItems:
    def test_create_item_without_category_fails_or_allows(self, owner):
        """Spec: new item requires category. Attempt without should fail."""
        r = owner.post(f"{BASE_URL}/api/items",
                       json={"name": f"{RUN_TAG}_ItemNoCat", "unit": "pcs"})
        # Per spec: category required. Accept 400 or 422.
        assert r.status_code in (400, 422), f"expected 400/422, got {r.status_code} {r.text}"

    def test_create_item_in_category(self, owner, created):
        cat_id = created["categories"][0]
        # Use a real unit symbol that exists in the company (the first created unit)
        # But after untick, only unit[0] remains linked to the category
        r_units = owner.get(f"{BASE_URL}/api/masters/units")
        units = {u["id"]: u for u in r_units.json()["units"]}
        unit_symbol = units[created["units"][0]]["symbol"]
        r = owner.post(f"{BASE_URL}/api/items",
                       json={"name": f"{RUN_TAG}_Item1", "category_id": cat_id, "unit": unit_symbol})
        assert r.status_code == 200, r.text
        item = r.json().get("item") or r.json()
        iid = item.get("id")
        assert iid, f"no id in response: {r.text}"
        assert item.get("category_id") == cat_id
        created["items"].append(iid)

    def test_smart_units_for_item_returns_category_units(self, owner, created):
        iid = created["items"][0]
        r = owner.get(f"{BASE_URL}/api/masters/smart/units-for-item/{iid}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("source") == "category"
        returned = {u["id"] for u in data["units"]}
        # Category had only unit[0] ticked after untick test
        assert created["units"][0] in returned
        assert created["units"][1] not in returned, "unticked unit leaked into smart units"


# ---------- Cleanup ----------

@pytest.fixture(scope="module", autouse=True)
def cleanup(created, owner):
    yield
    # Soft-delete items
    for iid in created["items"]:
        try:
            owner.delete(f"{BASE_URL}/api/items/{iid}")
        except Exception:
            pass
    # Inactivate categories
    for cid in created["categories"]:
        try:
            r = owner.get(f"{BASE_URL}/api/masters/item-categories?with_counts=true")
            if r.status_code == 200:
                cats = {c["id"]: c for c in r.json()["categories"]}
                if cid in cats and cats[cid].get("status") == "active":
                    owner.patch(f"{BASE_URL}/api/masters/item-categories/{cid}/status")
        except Exception:
            pass
    # Soft-delete units
    for uid in created["units"]:
        try:
            owner.delete(f"{BASE_URL}/api/masters/units/{uid}")
        except Exception:
            pass
