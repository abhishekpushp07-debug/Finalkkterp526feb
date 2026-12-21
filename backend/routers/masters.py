"""
Smart Masters Router - CRUD for all master data and smart selection endpoints
FIX: B001, B002, G015, H025 — Uses shared deps.py DB connection + cached auth
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel
import asyncio
import uuid
import re

from deps import db, get_current_user, require_permission, create_audit_log
from access_control.service import require_super
from master_changes import delete_master, in_use_map, live
from item_identity import (unit_fields, category_fields, category_counts, party_categories, describe_items,
                           last_purchase, units_by_category, unit_choice, category_unit_ids, link_units, category_units)

router = APIRouter(prefix="/api/masters", tags=["Masters"])

# ==================== Request Models ====================

class UnitRequest(BaseModel):
    name: str
    symbol: str
    unit_type: str  # weight, volume, count, length, area
    conversion_factor: float = 1.0
    base_unit_id: Optional[str] = None
    item_category_ids: Optional[List[str]] = None
    status: Optional[str] = None

class ItemCategoryRequest(BaseModel):
    name: str
    code: Optional[str] = None
    parent_id: Optional[str] = None
    description: Optional[str] = None
    kind: Optional[str] = None  # material (keeps stock) | service (no stock)
    unit_ids: Optional[List[str]] = None  # units ticked on the category form: this is the unit-category mapping

class RateContractRequest(BaseModel):
    supplier_party_id: str
    item_id: str
    unit_id: str
    rate: float
    valid_from: str
    valid_to: str
    min_qty: float = 0.0
    max_qty: Optional[float] = None
    terms: Optional[str] = None

class SitePartyMappingRequest(BaseModel):
    site_id: str
    party_id: str
    relationship: str

class ExpenseCategoryRequest(BaseModel):
    name: str
    code: Optional[str] = None
    parent_id: Optional[str] = None
    is_reimbursable: bool = False
    requires_approval: bool = False
    gl_code: Optional[str] = None
    show_in_wallet: bool = True
    show_in_daily_kharch: bool = True

class VehicleRequest(BaseModel):
    vehicle_no: str
    vehicle_type: str
    owner_type: str
    owner_party_id: Optional[str] = None
    capacity: Optional[str] = None

class LabourCategoryRequest(BaseModel):
    name: str
    code: Optional[str] = None
    daily_rate: float = 0.0
    overtime_rate: float = 0.0

class EquipmentRequest(BaseModel):
    name: str
    code: Optional[str] = None
    equipment_type: str
    owner_type: str
    owner_party_id: Optional[str] = None
    hourly_rate: float = 0.0
    daily_rate: float = 0.0
    current_site_id: Optional[str] = None
    assignment_date: Optional[str] = None

class CostCenterRequest(BaseModel):
    name: str
    code: str
    site_id: Optional[str] = None
    parent_id: Optional[str] = None
    budget: float = 0.0

class HSNCodeRequest(BaseModel):
    code: str
    description: str
    gst_rate: float = 18.0

class BGPurposeRequest(BaseModel):
    name: str

class DepartmentRequest(BaseModel):
    name: str
    code: Optional[str] = None
    head_user_id: Optional[str] = None

# ==================== Unit of Measurement Routes ====================

async def assert_unit_free(company_id, unit):
    """A category always keeps at least one unit: its only unit cannot be switched off (its items would be left with no unit)."""
    for category in await db.item_categories.find({"company_id": company_id, "status": "active", "id": {"$in": unit.get("item_category_ids") or []}},
                                                  {"_id": 0, "id": 1, "name": 1}).to_list(500):
        others = await db.units.count_documents({"company_id": company_id, "status": "active", "item_category_ids": category["id"], "id": {"$ne": unit["id"]}})
        if not others:
            raise HTTPException(409, f"'{unit.get('symbol')}' item category '{category['name']}' ki akeli unit hai. Pehle Item Categories mein us category par doosri unit tick kijiye, phir yeh unit band hogi.")


@router.get("/units")
async def get_units(
    unit_type: Optional[str] = None,
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    include_inactive: bool = False,
    user: dict = Depends(get_current_user)
):
    """Units of the company; each carries the item categories it belongs to."""
    query = {"company_id": user["company_id"], "status": "active" if not include_inactive else {"$ne": "deleted"}}
    if unit_type:
        query["unit_type"] = unit_type
    if category_id:
        query["item_category_ids"] = category_id
    if search:
        escaped = re.escape(search)
        query["$or"] = [
            {"name": {"$regex": escaped, "$options": "i"}},
            {"symbol": {"$regex": escaped, "$options": "i"}}
        ]
    units = await db.units.find(query, {"_id": 0}).sort("name", 1).to_list(500)
    base_ids = {u.get("base_unit_id") for u in units if u.get("base_unit_id")}
    base_map = {b["id"]: b for b in await db.units.find({"id": {"$in": list(base_ids)}}, {"_id": 0, "id": 1, "name": 1, "symbol": 1}).to_list(500)} if base_ids else {}
    for u in units:
        u.setdefault("item_category_ids", [])
        base = base_map.get(u.get("base_unit_id"))
        if base:
            u["base_unit_name"], u["base_unit_symbol"] = base["name"], base["symbol"]
    return {"units": units}

@router.post("/units")
async def create_unit(request: UnitRequest, user: dict = Depends(require_permission("master_item"))):
    """Create a unit from name, symbol and type; item categories tick the units they use."""
    now = datetime.now(timezone.utc).isoformat()
    unit = {"id": str(uuid.uuid4()), "company_id": user["company_id"],
            **await unit_fields(user["company_id"], request), "status": "active",
            "created_by": user["id"], "created_at": now, "updated_at": now}
    await db.units.insert_one(unit)
    await create_audit_log(user["company_id"], "unit", unit["id"], "create", user["id"], user["name"], after_data=unit)
    return {"message": "Unit created", "unit": {k: v for k, v in unit.items() if k != "_id"}}

@router.put("/units/{unit_id}")
async def update_unit(unit_id: str, request: UnitRequest, user: dict = Depends(require_permission("master_item"))):
    """Update a unit; status 'active'/'inactive' switches it on or off."""
    before = await db.units.find_one({"id": unit_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Unit not found")
    changes = {**await unit_fields(user["company_id"], request, before), "updated_at": datetime.now(timezone.utc).isoformat()}
    if request.status in ("active", "inactive"):
        if request.status == "inactive" and before.get("status") == "active":
            await assert_unit_free(user["company_id"], before)
        changes["status"] = request.status
    await db.units.update_one({"id": unit_id, "company_id": user["company_id"]}, {"$set": changes})
    await create_audit_log(user["company_id"], "unit", unit_id, "update", user["id"], user["name"], before, {**before, **changes})
    return {"message": "Unit updated", "unit": {**before, **changes}}

@router.delete("/units/{unit_id}")
async def delete_unit(unit_id: str, user: dict = Depends(require_permission("master_item"))):
    """Delete keeps the unit (status deleted): not offered in new entries, old entries keep it. Blocked while a category ticks it."""
    return await delete_master("units", "unit", "Unit", user["company_id"], unit_id, user)


@router.get("/units/in-use")
async def units_in_use(user: dict = Depends(get_current_user)):
    """Units that cannot be deleted now, and why: the Delete button says it before any Yes / No."""
    return await in_use_map("units", "Unit", user["company_id"])


@router.get("/order-status")
async def order_status(user: dict = Depends(get_current_user)):
    """Masters ka kram (owner rule): Units -> Item Categories -> Items -> Parties. How many of each exist, and which one to make next."""
    company = {"company_id": user["company_id"]}
    counts = await asyncio.gather(
        db.units.count_documents({**company, "status": "active"}),
        db.item_categories.count_documents({**company, "status": "active"}),
        db.items.count_documents({**company, "status": {"$ne": "inactive"}}),
        db.parties.count_documents({**company, "status": "active"}))
    steps = [{"key": key, "count": count} for key, count in zip(("units", "item_categories", "items", "parties"), counts)]
    return {"steps": steps, "next": next((step["key"] for step in steps if not step["count"]), None)}

# ==================== Item Category Routes ====================

@router.get("/item-categories")
async def get_item_categories(
    parent_id: Optional[str] = None,
    tree: bool = False,
    include_inactive: bool = False,
    with_counts: bool = False,
    user: dict = Depends(get_current_user)
):
    """Item categories: the single list used by items, units, parties and entry forms."""
    query = {"company_id": user["company_id"], "status": "active" if not include_inactive else {"$ne": "deleted"}}
    if parent_id and not tree:
        query["parent_id"] = parent_id

    categories = await db.item_categories.find(query, {"_id": 0}).sort("name", 1).to_list(500)
    counts = await category_counts(user["company_id"]) if with_counts else {}
    units = await category_units(user["company_id"]) if with_counts else {}
    for c in categories:
        c.setdefault("kind", "material")
        if with_counts:
            c["counts"] = counts.get(c["id"], {"items": 0, "units": 0, "parties": 0})
            c["units"] = units.get(c["id"], [])
            c["unit_ids"] = [u["id"] for u in c["units"]]
    if tree:
        cat_map = {c["id"]: {**c, "children": []} for c in categories}
        roots = []
        for c in categories:
            pid = c.get("parent_id")
            if pid and pid in cat_map:
                cat_map[pid]["children"].append(cat_map[c["id"]])
            else:
                roots.append(cat_map[c["id"]])
        return {"categories": roots, "flat_count": len(categories)}
    return {"categories": categories}

@router.post("/item-categories")
async def create_item_category(request: ItemCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Create item category (material = keeps stock, service = no stock)."""
    now = datetime.now(timezone.utc).isoformat()
    fields = await category_fields(user["company_id"], request)
    unit_ids = await category_unit_ids(user["company_id"], request)
    category = {"id": str(uuid.uuid4()), "company_id": user["company_id"], **fields, "status": "active",
                "created_by": user["id"], "created_at": now, "updated_at": now}
    await db.item_categories.insert_one(category)
    await link_units(user["company_id"], category["id"], unit_ids, now)
    category = {k: v for k, v in category.items() if k != "_id"}
    await create_audit_log(user["company_id"], "item_category", category["id"], "create", user["id"], user["name"], after_data={**category, "unit_ids": unit_ids})
    return {"message": "Category created", "category": {**category, "unit_ids": unit_ids}}

@router.put("/item-categories/{category_id}")
async def update_item_category(category_id: str, request: ItemCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Update item category; a new name follows through to its items."""
    before = await db.item_categories.find_one({"id": category_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Category not found")
    changes = {**await category_fields(user["company_id"], request, before), "updated_at": datetime.now(timezone.utc).isoformat()}
    unit_ids = await category_unit_ids(user["company_id"], request, before)
    old_units = await db.units.distinct("id", {"company_id": user["company_id"], "status": "active", "item_category_ids": category_id})
    await db.item_categories.update_one({"id": category_id, "company_id": user["company_id"]}, {"$set": changes})
    if unit_ids is not None:
        await link_units(user["company_id"], category_id, unit_ids, changes["updated_at"])
    if changes["name"] != before.get("name"):
        await db.items.update_many({"company_id": user["company_id"], "category_id": category_id}, {"$set": {"category": changes["name"]}})
    now_units = old_units if unit_ids is None else unit_ids
    await create_audit_log(user["company_id"], "item_category", category_id, "update", user["id"], user["name"],
                           {**before, "unit_ids": sorted(old_units)}, {**before, **changes, "unit_ids": sorted(now_units)})
    return {"message": "Category updated", "category": {**before, **changes, "unit_ids": now_units}}

@router.patch("/item-categories/{category_id}/status")
async def toggle_item_category_status(category_id: str, user: dict = Depends(require_permission("master_item"))):
    cat = await db.item_categories.find_one({"id": category_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}}, {"_id": 0})
    if not cat:
        raise HTTPException(404, "Item category not found")
    new_status = "inactive" if cat.get("status") == "active" else "active"
    await db.item_categories.update_one({"id": category_id, "company_id": user["company_id"]},
                                        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "item_category", category_id, "status_change", user["id"], user["name"],
                           {"status": cat.get("status")}, {"status": new_status})
    result = {"message": f"Category status changed to {new_status}", "status": new_status}
    if new_status == "inactive":
        item_count = await db.items.count_documents({"company_id": user["company_id"], "category_id": category_id, "status": {"$ne": "inactive"}})
        if item_count:
            result["warning"] = f"{item_count} items of this category will not show in new entries until it is activated again"
    return result

@router.delete("/item-categories/{category_id}")
async def delete_item_category(category_id: str, user: dict = Depends(require_permission("master_item"))):
    """Item / service category delete: blocked while items, parties or sub-categories still use it."""
    return await delete_master("item_categories", "item_category", "Category", user["company_id"], category_id, user)


@router.get("/item-categories/in-use")
async def item_categories_in_use(user: dict = Depends(get_current_user)):
    """Item / service categories that cannot be deleted now, and why."""
    return await in_use_map("item_categories", "Category", user["company_id"])

# ==================== Retired Item Mapping Routes ====================
# Item-unit and item-supplier mappings were replaced by item categories (owner decision 2026-11-19).

MAPPINGS_RETIRED = "Mappings are retired: units and parties are linked through item categories now"

@router.get("/item-unit-mappings")
async def get_item_unit_mappings(user: dict = Depends(get_current_user)):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.post("/item-unit-mappings")
async def create_item_unit_mapping(user: dict = Depends(require_permission("master_item"))):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.delete("/item-unit-mappings/{mapping_id}")
async def delete_item_unit_mapping(mapping_id: str, user: dict = Depends(require_permission("master_item"))):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.get("/item-supplier-mappings")
async def get_item_supplier_mappings(user: dict = Depends(get_current_user)):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.post("/item-supplier-mappings")
async def create_item_supplier_mapping(user: dict = Depends(require_permission("master_item"))):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.put("/item-supplier-mappings/{mapping_id}")
async def update_item_supplier_mapping(mapping_id: str, user: dict = Depends(require_permission("master_item"))):
    raise HTTPException(410, MAPPINGS_RETIRED)

@router.patch("/item-supplier-mappings/{mapping_id}/status")
async def toggle_item_supplier_mapping_status(mapping_id: str, user: dict = Depends(require_permission("master_item"))):
    raise HTTPException(410, MAPPINGS_RETIRED)

RETIRED_MAPPING_COLLECTIONS = ("item_supplier_mappings", "item_unit_mappings")


class RemoveRetiredMappings(BaseModel):
    confirm: str


@router.get("/retired-mappings")
async def retired_mappings(user: dict = Depends(get_current_user)):
    """Old Mappings (Rates) link rows still stored for this company. No screen or calculation reads them any more."""
    require_super(user)
    counts = {name: await db[name].count_documents({"company_id": user["company_id"]}) for name in RETIRED_MAPPING_COLLECTIONS}
    return {"counts": counts, "total": sum(counts.values())}


@router.post("/retired-mappings/shift")
async def shift_retired_mappings(user: dict = Depends(get_current_user)):
    """Owner action: every old item-unit pair becomes a tick of that unit on the item's category. Nothing is deleted."""
    require_super(user)
    cid = user["company_id"]
    rows = await db.item_unit_mappings.find({"company_id": cid, "status": {"$ne": "inactive"}}, {"_id": 0, "item_id": 1, "unit_id": 1}).to_list(20000)
    item_ids = list({r["item_id"] for r in rows if r.get("item_id")})
    cat_of = {i["id"]: i.get("category_id") for i in await db.items.find({"company_id": cid, "id": {"$in": item_ids}}, {"_id": 0, "id": 1, "category_id": 1}).to_list(20000)}
    pairs = {(r.get("unit_id"), cat_of.get(r.get("item_id"))) for r in rows}
    pairs = {(u, c) for u, c in pairs if u and c}
    now = datetime.now(timezone.utc).isoformat()
    linked = 0
    for unit_id, category_id in pairs:
        result = await db.units.update_one({"company_id": cid, "id": unit_id, "item_category_ids": {"$ne": category_id}},
                                           {"$addToSet": {"item_category_ids": category_id}, "$set": {"updated_at": now}})
        linked += result.modified_count
    skipped = sum(1 for r in rows if not cat_of.get(r.get("item_id")))
    await create_audit_log(cid, "item_unit_mappings", "retired-mappings", "update", user["id"], user["name"], None,
                           {"shifted_pairs": sorted(f"{u}:{c}" for u, c in pairs), "new_links": linked, "skipped_no_category": skipped})
    return {"message": "Old mappings shifted to category units", "pairs": len(pairs), "new_links": linked, "skipped_no_category": skipped}


@router.post("/retired-mappings/remove")
async def remove_retired_mappings(request: RemoveRetiredMappings, user: dict = Depends(get_current_user)):
    """The owner's own action: removes this company's old mapping link rows. A copy of every row stays in the audit log."""
    require_super(user)
    if request.confirm.strip().upper() != "HATAO":
        raise HTTPException(400, "Type HATAO to confirm")
    removed = {}
    for name in RETIRED_MAPPING_COLLECTIONS:
        rows = await db[name].find({"company_id": user["company_id"]}, {"_id": 0}).limit(20000).to_list(20000)
        if rows:
            await create_audit_log(user["company_id"], name, "retired-mappings", "delete", user["id"], user["name"], {"rows": rows})
            result = await db[name].delete_many({"company_id": user["company_id"], "id": {"$in": [r["id"] for r in rows]}})
            removed[name] = result.deleted_count
    return {"message": "Old mapping links removed", "removed": removed, "total": sum(removed.values())}


# ==================== Site-Party Mapping Routes ====================

@router.get("/site-party-mappings")
async def get_site_party_mappings(
    site_id: Optional[str] = None,
    party_id: Optional[str] = None,
    relationship: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get site-party mappings"""
    query = {"company_id": user["company_id"], "is_active": True}
    if site_id:
        query["site_id"] = site_id
    if party_id:
        query["party_id"] = party_id
    if relationship:
        query["relationship"] = relationship
    
    mappings = await db.site_party_mappings.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with names (bulk prefetch)
    _sids = {m.get("site_id") for m in mappings if m.get("site_id")}
    _pids = {m.get("party_id") for m in mappings if m.get("party_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
    for m in mappings:
        m["site_name"] = _sm.get(m.get("site_id"))
        m["party_name"] = _pm.get(m.get("party_id"))
    
    return {"mappings": mappings}

@router.post("/site-party-mappings")
async def create_site_party_mapping(request: SitePartyMappingRequest, user: dict = Depends(require_permission("master_site"))):
    """Create site-party mapping"""
    # FIX C021: Validate relationship against party_types or allowed values
    from validators import validate_enum_field, VALID_RELATIONSHIPS
    # Allow party_type codes as relationships too
    party_types = await db.party_types.find(
        {"company_id": user["company_id"], "is_active": True}, {"_id": 0, "code": 1}
    ).to_list(100)
    allowed = VALID_RELATIONSHIPS | {pt["code"] for pt in party_types}
    validate_enum_field(request.relationship, allowed, "relationship")
    # Check if exists
    existing = await db.site_party_mappings.find_one({
        "company_id": user["company_id"],
        "site_id": request.site_id,
        "party_id": request.party_id,
        "is_active": True
    })
    if existing:
        raise HTTPException(status_code=400, detail="Mapping already exists")
    
    mapping = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "site_id": request.site_id,
        "party_id": request.party_id,
        "relationship": request.relationship,
        "is_active": True,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.site_party_mappings.insert_one(mapping)
    return {"message": "Mapping created", "mapping": {k: v for k, v in mapping.items() if k != "_id"}}

@router.delete("/site-party-mappings/{mapping_id}")
async def delete_site_party_mapping(mapping_id: str, user: dict = Depends(require_permission("master_site"))):
    """Delete site-party mapping"""
    result = await db.site_party_mappings.update_one(
        {"id": mapping_id, "company_id": user["company_id"]},
        {"$set": {"is_active": False}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Mapping not found")
    return {"message": "Mapping deleted"}

# ==================== Expense Category Routes ====================

@router.get("/expense-categories")
async def get_expense_categories(tree: bool = False, include_inactive: bool = False, user: dict = Depends(get_current_user)):
    """Kharch Category master: the six defaults are always there; FIX C016 hierarchy tree kept."""
    from daily_kharch import list_categories
    categories = [c for c in await list_categories(user["company_id"], include_inactive=include_inactive) if c.get("status") != "deleted"]
    if tree:
        cat_map = {c["id"]: {**c, "children": []} for c in categories}
        roots = []
        for c in categories:
            pid = c.get("parent_id")
            if pid and pid in cat_map:
                cat_map[pid]["children"].append(cat_map[c["id"]])
            else:
                roots.append(cat_map[c["id"]])
        return {"categories": roots, "flat_count": len(categories)}
    return {"categories": categories}

@router.post("/expense-categories")
async def create_expense_category(request: ExpenseCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Create expense category (one name once per company)"""
    from daily_kharch import assert_unique
    key = await assert_unique(user["company_id"], request.name)
    if not (request.show_in_wallet or request.show_in_daily_kharch):
        raise HTTPException(400, "Category kam se kam ek jagah dikhni chahiye: Wallet Spend ya Daily Kharch")
    category = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": " ".join(request.name.split()),
        "name_key": key,
        "code": request.code,
        "parent_id": request.parent_id,
        "is_reimbursable": request.is_reimbursable,
        "requires_approval": request.requires_approval,
        "gl_code": request.gl_code,
        "show_in_wallet": request.show_in_wallet,
        "show_in_daily_kharch": request.show_in_daily_kharch,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.expense_categories.insert_one(category)
    await create_audit_log(user["company_id"], "expense_category", category["id"], "create", user["id"], user.get("name", ""),
                           after_data={k: v for k, v in category.items() if k != "_id"})
    return {"message": "Category created", "category": {k: v for k, v in category.items() if k != "_id"}}

@router.put("/expense-categories/{category_id}")
async def update_expense_category(category_id: str, request: ExpenseCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Update expense category; old entries keep the name they were saved with."""
    from daily_kharch import assert_unique
    before = await db.expense_categories.find_one({"id": category_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Category not found")
    key = await assert_unique(user["company_id"], request.name, exclude_id=category_id)
    if before.get("individual_only"):
        request.show_in_wallet, request.show_in_daily_kharch = True, False  # Payment stays only for Individual wallet spends
    if not (request.show_in_wallet or request.show_in_daily_kharch):
        raise HTTPException(400, "Category kam se kam ek jagah dikhni chahiye: Wallet Spend ya Daily Kharch")
    change = {"name": " ".join(request.name.split()), "name_key": key, "code": request.code, "parent_id": request.parent_id,
              "is_reimbursable": request.is_reimbursable, "requires_approval": request.requires_approval, "gl_code": request.gl_code,
              "show_in_wallet": request.show_in_wallet, "show_in_daily_kharch": request.show_in_daily_kharch,
              "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.expense_categories.update_one({"id": category_id, "company_id": user["company_id"]}, {"$set": change})
    await create_audit_log(user["company_id"], "expense_category", category_id, "update", user["id"], user.get("name", ""),
                           before_data=before, after_data={**before, **change})
    return {"message": "Category updated"}

@router.delete("/expense-categories/{category_id}")
async def delete_expense_category(category_id: str, user: dict = Depends(require_permission("master_item"))):
    """Kharch category delete; "Payment" (Individual wallet spends) is never deleted."""
    return await delete_master("expense_categories", "expense_category", "Kharch category", user["company_id"], category_id, user,
                               protected=lambda c: "Payment category is never deleted: it is the default of Individual wallet spends" if c.get("individual_only") else None)


@router.get("/expense-categories/in-use")
async def expense_categories_in_use(user: dict = Depends(get_current_user)):
    """Kharch categories that cannot be deleted now (they have sub-categories), and why."""
    return await in_use_map("expense_categories", "Kharch category", user["company_id"])

# ==================== Vehicle Routes ====================

@router.get("/vehicles")
async def get_vehicles(
    vehicle_type: Optional[str] = None,
    owner_type: Optional[str] = None,
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get vehicles. FIX H022: DB-level search instead of in-memory."""
    query = {"company_id": user["company_id"], "status": "active"}
    if vehicle_type:
        query["vehicle_type"] = vehicle_type
    if owner_type:
        query["owner_type"] = owner_type
    # FIX H022: DB-level search
    if search:
        escaped = re.escape(search)
        query["vehicle_no"] = {"$regex": escaped, "$options": "i"}
    vehicles = await db.vehicles.find(query, {"_id": 0}).to_list(500)
    
    # Enrich with owner name
    _v_pids = {v.get("owner_party_id") for v in vehicles if v.get("owner_party_id")}
    _v_pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_v_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _v_pids else {}
    for v in vehicles:
        if v.get("owner_party_id"):
            v["owner_name"] = _v_pm.get(v["owner_party_id"])
    
    return {"vehicles": vehicles}

@router.post("/vehicles")
async def create_vehicle(request: VehicleRequest, user: dict = Depends(require_permission("master_item"))):
    """Create vehicle"""
    from feature_flags import flag_enabled
    # FIX C023, C024: Validate vehicle_type and owner_type
    from validators import validate_enum_field, VALID_VEHICLE_TYPES, VALID_OWNER_TYPES
    validate_enum_field(request.vehicle_type, VALID_VEHICLE_TYPES, "vehicle_type")
    validate_enum_field(request.owner_type, VALID_OWNER_TYPES, "owner_type")
    # FIX A022: Validate owner_party_id if provided
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.owner_party_id:
        party = await db.parties.find_one({"id": request.owner_party_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not party:
            raise HTTPException(400, f"Owner party not found: '{request.owner_party_id}'")
    vehicle = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "vehicle_no": request.vehicle_no.upper(),
        "vehicle_type": request.vehicle_type,
        "owner_type": request.owner_type,
        "owner_party_id": request.owner_party_id,
        "capacity": request.capacity,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.vehicles.insert_one(vehicle)
    return {"message": "Vehicle created", "vehicle": {k: v for k, v in vehicle.items() if k != "_id"}}

@router.put("/vehicles/{vehicle_id}")
async def update_vehicle(vehicle_id: str, request: VehicleRequest, user: dict = Depends(require_permission("master_item"))):
    """Update vehicle"""
    from validators import validate_enum_field, VALID_VEHICLE_TYPES, VALID_OWNER_TYPES
    validate_enum_field(request.vehicle_type, VALID_VEHICLE_TYPES, "vehicle_type")
    validate_enum_field(request.owner_type, VALID_OWNER_TYPES, "owner_type")
    result = await db.vehicles.update_one(
        {"id": vehicle_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}},
        {"$set": {
            "vehicle_no": request.vehicle_no.upper(),
            "vehicle_type": request.vehicle_type,
            "owner_type": request.owner_type,
            "owner_party_id": request.owner_party_id,
            "capacity": request.capacity,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return {"message": "Vehicle updated"}

# FIX F005: Vehicle lifecycle management
@router.patch("/vehicles/{vehicle_id}/status")
async def toggle_vehicle_status(vehicle_id: str, user: dict = Depends(require_permission("master_item"))):
    vehicle = await db.vehicles.find_one({"id": vehicle_id, "company_id": user["company_id"]}, {"_id": 0})
    if not vehicle: raise HTTPException(404, "Vehicle not found")
    new_status = "inactive" if vehicle.get("status") == "active" else "active"
    await db.vehicles.update_one({"id": vehicle_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Vehicle status changed to {new_status}", "status": new_status}

@router.delete("/vehicles/{vehicle_id}")
async def delete_vehicle(vehicle_id: str, user: dict = Depends(require_permission("master_item"))):
    return await delete_master("vehicles", "vehicle", "Vehicle", user["company_id"], vehicle_id, user)

# ==================== Labour Category Routes ====================

@router.get("/labour-categories")
async def get_labour_categories(user: dict = Depends(get_current_user)):
    """Get labour categories"""
    categories = await db.labour_categories.find(
        {"company_id": user["company_id"], "status": "active"},
        {"_id": 0}
    ).to_list(500)
    return {"categories": categories}

@router.post("/labour-categories")
async def create_labour_category(request: LabourCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Create labour category"""
    # FIX E015: Validate rates are non-negative
    if request.daily_rate and request.daily_rate < 0:
        raise HTTPException(400, "daily_rate cannot be negative")
    if request.overtime_rate and request.overtime_rate < 0:
        raise HTTPException(400, "overtime_rate cannot be negative")
    category = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "daily_rate": request.daily_rate,
        "overtime_rate": request.overtime_rate,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.labour_categories.insert_one(category)
    return {"message": "Category created", "category": {k: v for k, v in category.items() if k != "_id"}}

# FIX B043: Missing PUT endpoint for labour_categories
@router.put("/labour-categories/{category_id}")
async def update_labour_category(category_id: str, request: LabourCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Update labour category"""
    result = await db.labour_categories.update_one(
        {"id": category_id, "company_id": user["company_id"], "status": {"$ne": "deleted"}},
        {"$set": {
            "name": request.name, "code": request.code,
            "daily_rate": request.daily_rate, "overtime_rate": request.overtime_rate,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Labour category not found")
    return {"message": "Category updated"}

# FIX F006: Labour category lifecycle
@router.patch("/labour-categories/{category_id}/status")
async def toggle_labour_category_status(category_id: str, user: dict = Depends(require_permission("master_item"))):
    cat = await db.labour_categories.find_one({"id": category_id, "company_id": user["company_id"]}, {"_id": 0})
    if not cat: raise HTTPException(404, "Labour category not found")
    new_status = "inactive" if cat.get("status") == "active" else "active"
    await db.labour_categories.update_one({"id": category_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Labour category status changed to {new_status}", "status": new_status}

@router.delete("/labour-categories/{category_id}")
async def delete_labour_category(category_id: str, user: dict = Depends(require_permission("master_item"))):
    return await delete_master("labour_categories", "labour_category", "Labour category", user["company_id"], category_id, user)

# ==================== Equipment Routes ====================

@router.get("/equipment")
async def get_equipment(
    equipment_type: Optional[str] = None,
    site_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get equipment"""
    query = {"company_id": user["company_id"], "status": "active"}
    if equipment_type:
        query["equipment_type"] = equipment_type
    from transaction_queries import site_scope
    scope = site_scope(user, site_id)
    if scope:
        query["current_site_id"] = scope["site_id"]
    
    equipment = await db.equipment.find(query, {"_id": 0}).to_list(500)
    
    # Enrich with site name
    _eq_sids = {e.get("current_site_id") for e in equipment if e.get("current_site_id")}
    _eq_sm = {s["id"]: s["name"] for s in await db.sites.find({"company_id": user["company_id"], "id": {"$in": list(_eq_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _eq_sids else {}
    for e in equipment:
        if e.get("current_site_id"):
            e["current_site_name"] = _eq_sm.get(e["current_site_id"])
    
    return {"equipment": equipment}

@router.post("/equipment")
async def create_equipment(request: EquipmentRequest, user: dict = Depends(require_permission("master_item"))):
    """Create equipment"""
    from feature_flags import flag_enabled
    from equipment_sources import validate_equipment, record_assignment
    await validate_equipment(request, user)
    # FIX C025: Validate equipment_type and owner_type
    from validators import validate_enum_field, VALID_EQUIPMENT_TYPES, VALID_OWNER_TYPES
    validate_enum_field(request.equipment_type, VALID_EQUIPMENT_TYPES, "equipment_type")
    validate_enum_field(request.owner_type, VALID_OWNER_TYPES, "owner_type")
    # FIX A023: Validate owner_party_id if provided
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.owner_party_id:
        party = await db.parties.find_one({"id": request.owner_party_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not party:
            raise HTTPException(400, f"Owner party not found: '{request.owner_party_id}'")
    # FIX A024: Validate current_site_id if provided
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.current_site_id:
        site = await db.sites.find_one({"id": request.current_site_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not site:
            raise HTTPException(400, f"Current site not found: '{request.current_site_id}'")
    # FIX E014: Validate rates are non-negative
    if request.hourly_rate and request.hourly_rate < 0:
        raise HTTPException(400, "hourly_rate cannot be negative")
    if request.daily_rate and request.daily_rate < 0:
        raise HTTPException(400, "daily_rate cannot be negative")
    equipment = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "equipment_type": request.equipment_type,
        "owner_type": request.owner_type,
        "owner_party_id": request.owner_party_id,
        "hourly_rate": request.hourly_rate,
        "daily_rate": request.daily_rate,
        "current_site_id": request.current_site_id,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.equipment.insert_one(equipment)
    await record_assignment(equipment, None, user, request.assignment_date)
    return {"message": "Equipment created", "equipment": {k: v for k, v in equipment.items() if k != "_id"}}

# FIX B046: Missing PUT for equipment
@router.put("/equipment/{equipment_id}")
async def update_equipment(equipment_id: str, request: EquipmentRequest, user: dict = Depends(require_permission("master_item"))):
    """Update equipment"""
    from validators import validate_enum_field, VALID_EQUIPMENT_TYPES, VALID_OWNER_TYPES
    validate_enum_field(request.equipment_type, VALID_EQUIPMENT_TYPES, "equipment_type")
    validate_enum_field(request.owner_type, VALID_OWNER_TYPES, "owner_type")
    from equipment_sources import validate_equipment, record_assignment
    previous = await db.equipment.find_one({"company_id": user["company_id"], "id": equipment_id, "status": {"$ne": "deleted"}}, {"_id": 0})
    if not previous:
        raise HTTPException(404, "Equipment not found")
    await validate_equipment(request, user, previous)
    await record_assignment({**previous, "current_site_id": request.current_site_id}, previous, user, request.assignment_date)
    result = await db.equipment.update_one(
        {"id": equipment_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name, "code": request.code,
            "equipment_type": request.equipment_type, "owner_type": request.owner_type,
            "owner_party_id": request.owner_party_id,
            "hourly_rate": request.hourly_rate, "daily_rate": request.daily_rate,
            "current_site_id": request.current_site_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return {"message": "Equipment updated"}

# FIX F007: Equipment lifecycle management
@router.patch("/equipment/{equipment_id}/status")
async def toggle_equipment_status(equipment_id: str, user: dict = Depends(require_permission("master_item"))):
    equip = await db.equipment.find_one({"id": equipment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not equip: raise HTTPException(404, "Equipment not found")
    new_status = "inactive" if equip.get("status") == "active" else "active"
    await db.equipment.update_one({"id": equipment_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Equipment status changed to {new_status}", "status": new_status}

@router.delete("/equipment/{equipment_id}")
async def delete_equipment(equipment_id: str, user: dict = Depends(require_permission("master_item"))):
    return await delete_master("equipment", "equipment", "Equipment", user["company_id"], equipment_id, user)

# FIX F009: Expense category lifecycle
@router.patch("/expense-categories/{category_id}/status")
async def toggle_expense_category_status(category_id: str, user: dict = Depends(require_permission("master_item"))):
    cat = await db.expense_categories.find_one({"id": category_id, "company_id": user["company_id"]}, {"_id": 0})
    if not cat: raise HTTPException(404, "Expense category not found")
    if cat.get("individual_only") and cat.get("status", "active") == "active":
        raise HTTPException(409, "Payment category band nahi hoti: Individual wallet kharch ka default yahi hai")
    new_status = "inactive" if cat.get("status") == "active" else "active"
    await db.expense_categories.update_one({"id": category_id, "company_id": user["company_id"]}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "expense_category", category_id, "status", user["id"], user.get("name", ""),
                           before_data={"status": cat.get("status")}, after_data={"status": new_status})
    return {"message": f"Expense category status changed to {new_status}", "status": new_status}

# ==================== Cost Center Routes ====================

@router.get("/cost-centers")
async def get_cost_centers(
    site_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get cost centers"""
    from transaction_queries import site_scope
    query = {"company_id": user["company_id"], "status": "active"}
    scope = site_scope(user, site_id or None)   # a site outside a site-limited person's list: 403
    if site_id:
        query.update(scope)
    elif scope:   # a site-limited person: his sites' centers and the company-level ones
        query["$or"] = [scope, {"site_id": {"$in": [None, ""]}}]

    centers = await db.cost_centers.find(query, {"_id": 0}).to_list(500)
    return {"cost_centers": centers}

@router.post("/cost-centers")
async def create_cost_center(request: CostCenterRequest, user: dict = Depends(require_permission("master_site"))):
    """Create cost center"""
    from feature_flags import flag_enabled
    from transaction_queries import assert_site_access
    if request.site_id:
        assert_site_access(user, request.site_id)   # a site-limited person: only on his own sites
    # FIX A030: Validate site_id and parent_id
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1"):
        if request.site_id:
            site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
            if not site:
                raise HTTPException(400, f"Site not found: '{request.site_id}'")
        if request.parent_id:
            parent = await db.cost_centers.find_one({"id": request.parent_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
            if not parent:
                raise HTTPException(400, f"Parent cost center not found: '{request.parent_id}'")
    # FIX E014: Budget cannot be negative
    if request.budget and request.budget < 0:
        raise HTTPException(400, "Budget cannot be negative")
    center = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "site_id": request.site_id,
        "parent_id": request.parent_id,
        "budget": request.budget,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.cost_centers.insert_one(center)
    return {"message": "Cost center created", "cost_center": {k: v for k, v in center.items() if k != "_id"}}

# FIX B045: Missing PUT endpoint for cost_centers
@router.put("/cost-centers/{center_id}")
async def update_cost_center(center_id: str, request: CostCenterRequest, user: dict = Depends(require_permission("master_site"))):
    """Update cost center"""
    from transaction_queries import assert_site_access
    current = await db.cost_centers.find_one({"id": center_id, "company_id": user["company_id"]}, {"_id": 0, "site_id": 1})
    for site in {(current or {}).get("site_id"), request.site_id} - {None, ""}:
        assert_site_access(user, site)   # a site-limited person: neither from nor to another site
    result = await db.cost_centers.update_one(
        {"id": center_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name, "code": request.code,
            "site_id": request.site_id, "parent_id": request.parent_id,
            "budget": request.budget,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Cost center not found")
    return {"message": "Cost center updated"}

# ==================== HSN Code Routes ====================

@router.get("/hsn-codes")
async def get_hsn_codes(
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get HSN codes. FIX B042: DB-level search instead of in-memory."""
    query = {"company_id": user["company_id"], "status": "active"}
    if search:
        import re as re_mod
        escaped = re_mod.escape(search)
        query["$or"] = [
            {"code": {"$regex": escaped, "$options": "i"}},
            {"description": {"$regex": escaped, "$options": "i"}}
        ]
    codes = await db.hsn_codes.find(query, {"_id": 0}).limit(200).to_list(200)
    return {"hsn_codes": codes}

@router.post("/hsn-codes")
async def create_hsn_code(request: HSNCodeRequest, user: dict = Depends(require_permission("master_item"))):
    """Create HSN code"""
    hsn = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "code": request.code,
        "description": request.description,
        "gst_rate": request.gst_rate,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.hsn_codes.insert_one(hsn)
    return {"message": "HSN code created", "hsn_code": {k: v for k, v in hsn.items() if k != "_id"}}

@router.put("/hsn-codes/{hsn_id}")
async def update_hsn_code(hsn_id: str, request: HSNCodeRequest, user: dict = Depends(require_permission("master_item"))):
    before = await live("hsn_codes", user["company_id"], hsn_id, "HSN code")
    change = {"code": request.code.strip(), "description": request.description.strip(), "gst_rate": request.gst_rate, "updated_at": datetime.now(timezone.utc).isoformat()}
    if not change["code"] or not change["description"]:
        raise HTTPException(400, "Code and description are required")
    await db.hsn_codes.update_one({"company_id": user["company_id"], "id": hsn_id}, {"$set": change})
    await create_audit_log(user["company_id"], "hsn_code", hsn_id, "update", user["id"], user.get("name", ""), before_data=before, after_data={**before, **change})
    return {"message": "HSN code updated"}

@router.delete("/hsn-codes/{hsn_id}")
async def delete_hsn_code(hsn_id: str, user: dict = Depends(require_permission("master_item"))):
    return await delete_master("hsn_codes", "hsn_code", "HSN code", user["company_id"], hsn_id, user)


@router.get("/hsn-codes/in-use")
async def hsn_codes_in_use(user: dict = Depends(get_current_user)):
    """HSN codes that cannot be deleted now, and why."""
    return await in_use_map("hsn_codes", "HSN code", user["company_id"])

# ==================== BG Purpose Routes ====================

@router.get("/bg-purposes")
async def get_bg_purposes(user: dict = Depends(get_current_user)):
    from fd_bg_changes import list_purposes
    return {"purposes": await list_purposes(user["company_id"])}

@router.post("/bg-purposes")
async def create_bg_purpose(request: BGPurposeRequest, user: dict = Depends(require_permission("master_item"))):
    from fd_bg_changes import ensure_purposes, assert_purpose_name, _key
    cid = user["company_id"]
    await ensure_purposes(cid)
    name = await assert_purpose_name(cid, request.name)
    last = await db.bg_purposes.find({"company_id": cid}, {"_id": 0, "sort_order": 1}).sort("sort_order", -1).limit(1).to_list(1)
    now = datetime.now(timezone.utc).isoformat()
    purpose = {"id": str(uuid.uuid4()), "company_id": cid, "name": name, "name_key": _key(name), "sort_order": ((last[0].get("sort_order") or 0) if last else 0) + 1,
               "is_others": False, "status": "active", "created_by": user["id"], "created_at": now, "updated_at": now}
    await db.bg_purposes.insert_one(purpose)
    await create_audit_log(cid, "bg_purpose", purpose["id"], "create", user["id"], user.get("name", ""), after_data={k: v for k, v in purpose.items() if k != "_id"})
    return {"message": "BG Purpose added", "purpose": {k: v for k, v in purpose.items() if k != "_id"}}

@router.put("/bg-purposes/{purpose_id}")
async def update_bg_purpose(purpose_id: str, request: BGPurposeRequest, user: dict = Depends(require_permission("master_item"))):
    from fd_bg_changes import assert_purpose_name, _key
    cid = user["company_id"]
    before = await live("bg_purposes", cid, purpose_id, "BG Purpose")
    if before.get("is_others"):
        raise HTTPException(409, "Others always stays as it is")
    name = await assert_purpose_name(cid, request.name, exclude_id=purpose_id)
    change = {"name": name, "name_key": _key(name), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.bg_purposes.update_one({"company_id": cid, "id": purpose_id}, {"$set": change})
    await create_audit_log(cid, "bg_purpose", purpose_id, "update", user["id"], user.get("name", ""), before_data=before, after_data={**before, **change})
    return {"message": "BG Purpose updated · old BGs keep the name they were saved with"}

@router.delete("/bg-purposes/{purpose_id}")
async def delete_bg_purpose(purpose_id: str, user: dict = Depends(require_permission("master_item"))):
    return await delete_master("bg_purposes", "bg_purpose", "BG Purpose", user["company_id"], purpose_id, user,
                               protected=lambda p: "Others is never deleted" if p.get("is_others") else None)

# ==================== Department Routes ====================

@router.get("/departments")
async def get_departments(user: dict = Depends(get_current_user)):
    """Get departments"""
    departments = await db.departments.find(
        {"company_id": user["company_id"], "status": "active"},
        {"_id": 0}
    ).to_list(100)
    return {"departments": departments}

@router.post("/departments")
async def create_department(request: DepartmentRequest, user: dict = Depends(require_permission("master_item"))):
    """Create department"""
    dept = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "head_user_id": request.head_user_id,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.departments.insert_one(dept)
    return {"message": "Department created", "department": {k: v for k, v in dept.items() if k != "_id"}}

# FIX B044: Missing PUT endpoint for departments
@router.put("/departments/{dept_id}")
async def update_department(dept_id: str, request: DepartmentRequest, user: dict = Depends(require_permission("master_item"))):
    """Update department"""
    result = await db.departments.update_one(
        {"id": dept_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name, "code": request.code,
            "head_user_id": request.head_user_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return {"message": "Department updated"}

# ==================== Rate Contract Routes ====================

@router.get("/rate-contracts")
async def get_rate_contracts(
    supplier_id: Optional[str] = None,
    item_id: Optional[str] = None,
    active_only: bool = True,
    user: dict = Depends(get_current_user)
):
    """Get rate contracts"""
    query = {"company_id": user["company_id"]}
    if supplier_id:
        query["supplier_party_id"] = supplier_id
    if item_id:
        query["item_id"] = item_id
    if active_only:
        query["status"] = "active"
        # FIX B026: Use date-only comparison (YYYY-MM-DD) for consistent filtering
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        query["valid_from"] = {"$lte": now}
        query["valid_to"] = {"$gte": now}
    
    contracts = await db.rate_contracts.find(query, {"_id": 0}).to_list(500)
    
    # Enrich with names (bulk prefetch)
    _rc_pids = {c.get("supplier_party_id") for c in contracts if c.get("supplier_party_id")}
    _rc_iids = {c.get("item_id") for c in contracts if c.get("item_id")}
    _rc_pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_rc_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _rc_pids else {}
    _rc_im = {i["id"]: i["name"] for i in await db.items.find({"id": {"$in": list(_rc_iids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _rc_iids else {}
    for c in contracts:
        c["supplier_name"] = _rc_pm.get(c.get("supplier_party_id"))
        c["item_name"] = _rc_im.get(c.get("item_id"))
    
    return {"contracts": contracts}

@router.post("/rate-contracts")
async def create_rate_contract(request: RateContractRequest, user: dict = Depends(require_permission("master_item"))):
    """Create rate contract"""
    from feature_flags import flag_enabled
    # FIX B026: Validate valid_from < valid_to
    if request.valid_from and request.valid_to and request.valid_from >= request.valid_to:
        raise HTTPException(400, "valid_from must be before valid_to")
    # FIX B028: Validate rate > 0
    if request.rate <= 0:
        raise HTTPException(400, "Rate must be greater than 0")
    # FIX E032: Validate min_qty <= max_qty
    if request.min_qty and request.max_qty and request.min_qty > request.max_qty:
        raise HTTPException(400, "min_qty must be <= max_qty")
    # FIX A025: Validate supplier is actually a supplier
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.supplier_party_id:
        supplier = await db.parties.find_one(
            {"id": request.supplier_party_id, "company_id": user["company_id"]},
            {"_id": 0, "party_type": 1})
        if not supplier:
            raise HTTPException(400, f"Supplier not found: '{request.supplier_party_id}'")
    # FIX A026: Validate item exists
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.item_id:
        item = await db.items.find_one({"id": request.item_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not item:
            raise HTTPException(400, f"Item not found: '{request.item_id}'")
    # FIX B023: Atomic number generation for rate contracts
    from deps import get_next_number
    contract_no = await get_next_number(user["company_id"], "rate_contract", "RC")
    contract = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "contract_no": contract_no,
        "supplier_party_id": request.supplier_party_id,
        "item_id": request.item_id,
        "unit_id": request.unit_id,
        "rate": request.rate,
        "valid_from": request.valid_from,
        "valid_to": request.valid_to,
        "min_qty": request.min_qty,
        "max_qty": request.max_qty,
        "terms": request.terms,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.rate_contracts.insert_one(contract)
    return {"message": "Rate contract created", "contract": {k: v for k, v in contract.items() if k != "_id"}}

# FIX F017: Rate contract status management
@router.patch("/rate-contracts/{contract_id}/status")
async def update_rate_contract_status(contract_id: str, status: str, user: dict = Depends(require_permission("master_item"))):
    if status not in ("active", "expired", "cancelled"):
        raise HTTPException(400, f"Invalid status: '{status}'")
    result = await db.rate_contracts.update_one(
        {"id": contract_id, "company_id": user["company_id"]},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(404, "Rate contract not found")
    return {"message": f"Rate contract status changed to {status}", "status": status}

# ==================== SMART SELECTOR ENDPOINTS ====================

@router.get("/smart/items")
async def smart_item_search(
    search: Optional[str] = Query(None),
    category_id: Optional[str] = None,
    supplier_id: Optional[str] = None,
    site_id: Optional[str] = None,
    kind: Optional[str] = None,
    limit: int = 20,
    all_ids: bool = False,
    user: dict = Depends(get_current_user)
):
    """
    Items for an entry form. With supplier_id (any party) only the items of that party's
    item categories are returned; the list opens without typing. kind = material | service.
    all_ids adds allowed_item_ids: every item of the party's categories (to check a saved entry's lines).
    """
    cid = user["company_id"]
    limit = max(1, min(limit, 200))
    base_query = {"company_id": cid, "status": "active"}
    wanted, attached = None, None
    if supplier_id:
        attached = await party_categories(cid, supplier_id)
        wanted = [c["id"] for c in attached if not kind or c["kind"] == kind]
        if not wanted:
            return {"items": [], "party_categories": attached, **({"allowed_item_ids": []} if all_ids else {}),
                    "reason": "party_has_no_categories" if not attached else f"party_has_no_{kind}_categories"}
        if all_ids:
            allowed_ids = await db.items.distinct("id", {"company_id": cid, "category_id": {"$in": wanted}})
    elif kind:
        cats = await db.item_categories.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "kind": 1}).to_list(2000)
        wanted = [c["id"] for c in cats if c.get("kind", "material") == kind]
    if category_id:
        wanted = [c for c in wanted if c == category_id] if wanted is not None else None
        if wanted is None:
            base_query["$and"] = [{"$or": [{"category_id": category_id}, {"category": category_id}]}]
    if wanted is not None:
        base_query["category_id"] = {"$in": wanted}

    search_str = (search or "").strip()
    if not search_str:
        items = await db.items.find(base_query, {"_id": 0}).sort("name_lower", 1).limit(limit).to_list(limit)
    else:
        search_lower = search_str.lower()
        base_query["$or"] = [
            {"name_lower": {"$regex": re.escape(search_lower)}},
            {"code": {"$regex": f"^{re.escape(search_str)}", "$options": "i"}},
        ]
        items = await db.items.find(base_query, {"_id": 0}).limit(limit * 3).to_list(limit * 3)
        for item in items:
            name_lower = item["name"].lower()
            code_lower = (item.get("code") or "").lower()
            if name_lower == search_lower or code_lower == search_lower:
                item["score"] = 100
            elif name_lower.startswith(search_lower) or code_lower.startswith(search_lower):
                item["score"] = 50
            else:
                item["score"] = 10
        items.sort(key=lambda x: (-x.get("score", 0), x["name"]))
        items = items[:limit]

    await describe_items(cid, items)
    rates = await last_purchase(cid, supplier_id, [i["id"] for i in items]) if supplier_id else {}
    for item in items:
        last = rates.get(item["id"])
        item["last_rate"] = last["rate"] if last else None
        item["last_rate_unit"] = last["unit"] if last else None
    if attached is None:
        return {"items": items}
    return {"items": items, "party_categories": attached, **({"allowed_item_ids": allowed_ids} if all_ids else {})}


@router.get("/smart/last-rates")
async def smart_last_rates(party_id: str, item_ids: str = "", user: dict = Depends(get_current_user)):
    """What this party last charged for each item (bill, challan or GRN). Entry forms show it under Rate, never fill it in."""
    ids = [i for i in dict.fromkeys(x.strip() for x in item_ids.split(",")) if i][:100]
    return {"rates": await last_purchase(user["company_id"], party_id, ids)}


def category_ids_param(raw):
    """Comma-separated item categories a party must carry, all of them (order-free entry: item first, party after)."""
    return [c for c in dict.fromkeys(x.strip() for x in (raw or "").split(",")) if c][:20]

@router.get("/smart/suppliers")
async def smart_supplier_search(
    search: Optional[str] = Query(None),
    item_id: Optional[str] = None,
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,  # FIX B031: Configurable party_type, defaults to "supplier"
    category_ids: Optional[str] = None,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """
    Smart supplier search with MongoDB regex. Returns top N when no search query.
    FIX B031: party_type is now configurable (defaults to 'supplier').
    """
    import re as re_mod
    cid = user["company_id"]
    effective_type = party_type or "supplier"
    base_query = {"company_id": cid, "status": "active", "party_type": effective_type}

    # If item filter, restrict to parties that deal in this item's category
    need = category_ids_param(category_ids)
    if item_id:
        item = await db.items.find_one({"id": item_id, "company_id": cid}, {"_id": 0, "category_id": 1})
        if not item or not item.get("category_id"):
            return {"suppliers": []}
        need = list(dict.fromkeys([*need, item["category_id"]]))
    if need:
        base_query["item_category_ids"] = {"$all": need}

    search_str = (search or "").strip()
    if not search_str:
        suppliers = await db.parties.find(base_query, {"_id": 0}).sort("name", 1).limit(limit).to_list(limit)
    else:
        escaped = re_mod.escape(search_str)
        # name_lower + case-sensitive prefix = TRUE IXSCAN (B-tree index on name_lower field)
        search_lower = search_str.lower()
        escaped_lower = re.escape(search_lower)
        base_query["$or"] = [
            {"name_lower": {"$regex": escaped_lower}},                              # any part of the name
            {"name": {"$regex": escaped, "$options": "i"}},                         # rows saved without name_lower
            {"code": {"$regex": f"^{re.escape(search_str)}", "$options": "i"}},    # code fallback
        ]
        suppliers = await db.parties.find(base_query, {"_id": 0}).limit(limit * 3).to_list(limit * 3)

        search_lower = search_str.lower()
        for s in suppliers:
            name_lower = s["name"].lower()
            code_lower = (s.get("code") or "").lower()
            if name_lower == search_lower or code_lower == search_lower:
                s["score"] = 100
            elif name_lower.startswith(search_lower) or code_lower.startswith(search_lower):
                s["score"] = 50
            else:
                s["score"] = 10
        suppliers.sort(key=lambda x: (-x.get("score", 0), x["name"]))
        suppliers = suppliers[:limit]

    # Enrich with site association
    if site_id:
        site_mappings = await db.site_party_mappings.find(
            {"company_id": cid, "site_id": site_id, "is_active": True},
            {"_id": 0, "party_id": 1}
        ).to_list(1000)
        site_party_ids = {m["party_id"] for m in site_mappings}
        for s in suppliers:
            s["is_site_associated"] = s["id"] in site_party_ids

    # Enrich with the rate each party last charged for this item
    if item_id:
        for s in suppliers:
            last = (await last_purchase(cid, s["id"], [item_id])).get(item_id)
            if last:
                s["last_rate"], s["last_rate_unit"] = last["rate"], last["unit"]

    return {"suppliers": suppliers}

@router.get("/smart/parties")
async def smart_party_search(
    search: Optional[str] = Query(None),
    party_type: Optional[str] = None,
    site_id: Optional[str] = None,   # kept for backward compat
    site_ids: Optional[str] = None,  # comma-separated: filter parties that have transactions in those sites
    category_ids: Optional[str] = None,  # comma-separated: only parties carrying every one of these item categories
    limit: int = 80,
    user: dict = Depends(get_current_user)
):
    """
    Smart party search. Returns parties filtered by type + optionally by site activity.
    If site_ids provided, only returns parties that have bills or payments in those sites.
    """
    import re as re_mod
    cid = user["company_id"]
    base_query = {"company_id": cid, "status": "active"}
    if party_type:   # several types: comma-separated (Bills list: the chosen bill types' parties)
        base_query["party_type"] = {"$in": party_type.split(",")} if "," in party_type else party_type
    need = category_ids_param(category_ids)
    if need:
        base_query["item_category_ids"] = {"$all": need}

    # ── Site filtering: only parties with activity in the selected sites ──────────
    resolved_site_ids = []
    if site_ids:
        resolved_site_ids = [s.strip() for s in site_ids.split(",") if s.strip()]
    elif site_id:
        resolved_site_ids = [site_id]

    if resolved_site_ids:
        # Find party_ids that have bills or payments in those sites
        bill_pids  = await db.bills.distinct(
            "party_id",
            {"company_id": cid, "site_id": {"$in": resolved_site_ids},
             "party_id": {"$exists": True, "$ne": None}}
        )
        pay_pids   = await db.payments.distinct(
            "party_id",
            {"company_id": cid, "site_id": {"$in": resolved_site_ids},
             "party_id": {"$exists": True, "$ne": None}}
        )
        active_ids = list(set(bill_pids) | set(pay_pids))
        if not active_ids:
            return {"parties": []}   # no parties for those sites
        base_query["id"] = {"$in": active_ids}

    # ── Search ────────────────────────────────────────────────────────────────────
    search_str = (search or "").strip()
    if not search_str:
        parties = await db.parties.find(base_query, {"_id": 0}).sort("name", 1).limit(limit).to_list(limit)
    else:
        escaped = re_mod.escape(search_str)
        # name_lower + case-sensitive prefix = TRUE IXSCAN (B-tree index on name_lower field)
        search_lower = search_str.lower()
        escaped_lower = re.escape(search_lower)
        base_query["$or"] = [
            {"name_lower": {"$regex": escaped_lower}},                              # any part of the name
            {"name": {"$regex": escaped, "$options": "i"}},                         # rows saved without name_lower
            {"code": {"$regex": f"^{re.escape(search_str)}", "$options": "i"}},    # code fallback
        ]
        parties = await db.parties.find(base_query, {"_id": 0}).limit(limit * 3).to_list(limit * 3)

        search_lower = search_str.lower()
        for p in parties:
            name_lower = p["name"].lower()
            code_lower = (p.get("code") or "").lower()
            if name_lower == search_lower or code_lower == search_lower:
                p["score"] = 100
            elif name_lower.startswith(search_lower) or code_lower.startswith(search_lower):
                p["score"] = 50
            else:
                p["score"] = 10
        parties.sort(key=lambda x: (-x.get("score", 0), x["name"]))
        parties = parties[:limit]

    return {"parties": parties}

@router.get("/smart/vehicles")
async def smart_vehicle_search(
    search: Optional[str] = Query(None),
    vehicle_type: Optional[str] = None,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """Smart vehicle number search. Uses MongoDB regex for scalable search."""
    import re as re_mod
    query = {"company_id": user["company_id"], "status": "active"}
    if vehicle_type:
        query["vehicle_type"] = vehicle_type

    search_str = (search or "").strip()
    if not search_str:
        vehicles = await db.vehicles.find(query, {"_id": 0}).sort("vehicle_no", 1).limit(limit).to_list(limit)
    else:
        escaped = re_mod.escape(search_str)
        # Prefix-anchor: ^prefix regex uses index (IXSCAN vs COLLSCAN for mid-word)
        regex = {"$regex": f"^{escaped}", "$options": "i"}
        query["vehicle_no"] = regex
        vehicles = await db.vehicles.find(query, {"_id": 0}).limit(limit * 3).to_list(limit * 3)

        search_upper = search_str.upper()
        for v in vehicles:
            vno = v["vehicle_no"].upper()
            if vno == search_upper:
                v["score"] = 100
            elif vno.startswith(search_upper):
                v["score"] = 50
            else:
                v["score"] = 10
        vehicles.sort(key=lambda x: (-x.get("score", 0), x["vehicle_no"]))
        vehicles = vehicles[:limit]

    return {"vehicles": vehicles}

@router.get("/smart/units-for-item/{item_id}")
async def get_units_for_item(
    item_id: str,
    user: dict = Depends(get_current_user)
):
    """Units allowed for an item = the units of its item category. An old item without a category may use any unit."""
    cid = user["company_id"]
    item = await db.items.find_one({"id": item_id, "company_id": cid}, {"_id": 0, "id": 1, "unit": 1, "category_id": 1})
    if not item:
        return {"units": [], "source": "unknown_item"}
    grouped, symbols, active = await units_by_category(cid)
    source = "category" if item.get("category_id") else "all_units"
    units = [unit_choice(u, symbols, item.get("unit")) for u in (grouped.get(item["category_id"], []) if item.get("category_id") else active)]
    units.sort(key=lambda x: (not x["is_primary"], x["name"]))
    return {"units": units, "source": source, "category_id": item.get("category_id")}

@router.get("/smart/suppliers-for-item/{item_id}")
async def get_suppliers_for_item(
    item_id: str,
    site_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Parties that deal in this item's category, each with the last rate it charged for the item."""
    cid = user["company_id"]
    item = await db.items.find_one({"id": item_id, "company_id": cid}, {"_id": 0, "category_id": 1})
    if not item or not item.get("category_id"):
        return {"suppliers": []}
    suppliers = await db.parties.find({"company_id": cid, "status": "active", "item_category_ids": item["category_id"]},
                                      {"_id": 0}).sort("name", 1).to_list(500)
    for s in suppliers:
        last = (await last_purchase(cid, s["id"], [item_id])).get(item_id)
        s["last_rate"] = last["rate"] if last else 0
        s["last_rate_unit"] = last["unit"] if last else None
        s["is_preferred"] = False
    if site_id:
        site_mappings = await db.site_party_mappings.find({
            "company_id": cid,
            "site_id": site_id,
            "is_active": True
        }, {"_id": 0}).to_list(1000)
        site_party_ids = {m["party_id"] for m in site_mappings}
        for s in suppliers:
            s["is_site_associated"] = s["id"] in site_party_ids
    suppliers.sort(key=lambda x: (not x.get("is_site_associated", False), x["name"]))
    return {"suppliers": suppliers}

@router.get("/smart/rate")
async def get_smart_rate(
    item_id: str,
    supplier_id: str,
    unit_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Best rate for item + party: an active rate contract, else what the party last charged."""
    now = datetime.now(timezone.utc).isoformat()
    contract = await db.rate_contracts.find_one({
        "company_id": user["company_id"],
        "item_id": item_id,
        "supplier_party_id": supplier_id,
        "status": "active",
        "valid_from": {"$lte": now},
        "valid_to": {"$gte": now}
    }, {"_id": 0})

    if contract:
        return {
            "rate": contract["rate"],
            "source": "rate_contract",
            "contract_no": contract["contract_no"],
            "valid_to": contract["valid_to"]
        }

    last = (await last_purchase(user["company_id"], supplier_id, [item_id])).get(item_id)
    if last:
        return {"rate": last["rate"], "unit": last["unit"], "source": "last_transaction", "updated_at": last["date"]}

    return {"rate": None, "source": None}

@router.get("/smart/expense-categories")
async def get_expense_categories_for_select(
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get expense categories for dropdown"""
    categories = await db.expense_categories.find({
        "company_id": user["company_id"],
        "status": "active"
    }, {"_id": 0}).to_list(500)
    
    if search:
        search_lower = search.lower()
        categories = [c for c in categories if search_lower in c["name"].lower()]
    
    categories.sort(key=lambda x: x["name"])
    
    return {"categories": categories}
