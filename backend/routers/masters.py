"""
Smart Masters Router - CRUD for all master data and smart selection endpoints
FIX: B001, B002, G015, H025 — Uses shared deps.py DB connection + cached auth
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel
import uuid
import re

from deps import db, get_current_user, require_permission, serialize_doc, create_audit_log

router = APIRouter(prefix="/api/masters", tags=["Masters"])

# ==================== Request Models ====================

class UnitRequest(BaseModel):
    name: str
    symbol: str
    unit_type: str  # weight, volume, count, length, area
    conversion_factor: float = 1.0
    base_unit_id: Optional[str] = None

class ItemCategoryRequest(BaseModel):
    name: str
    code: Optional[str] = None
    parent_id: Optional[str] = None
    description: Optional[str] = None

class ItemUnitMappingRequest(BaseModel):
    item_id: str
    unit_id: str
    is_primary: bool = False
    conversion_factor: float = 1.0

class ItemSupplierMappingRequest(BaseModel):
    item_id: str
    supplier_party_id: str
    unit_id: Optional[str] = None
    last_rate: float = 0.0
    min_order_qty: float = 0.0
    lead_time_days: int = 0
    is_preferred: bool = False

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

class DepartmentRequest(BaseModel):
    name: str
    code: Optional[str] = None
    head_user_id: Optional[str] = None

# ==================== Unit of Measurement Routes ====================

@router.get("/units")
async def get_units(
    unit_type: Optional[str] = None,
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get all units. FIX H021: DB-level search instead of in-memory."""
    query = {"company_id": user["company_id"], "status": "active"}
    if unit_type:
        query["unit_type"] = unit_type
    # FIX H021: DB-level search
    if search:
        escaped = re.escape(search)
        query["$or"] = [
            {"name": {"$regex": escaped, "$options": "i"}},
            {"symbol": {"$regex": escaped, "$options": "i"}}
        ]
    units = await db.units.find(query, {"_id": 0}).to_list(500)
    # FIX C014: Enrich with base_unit name
    base_ids = {u.get("base_unit_id") for u in units if u.get("base_unit_id")}
    if base_ids:
        base_map = {b["id"]: b["name"] for b in await db.units.find({"id": {"$in": list(base_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        for u in units:
            if u.get("base_unit_id"):
                u["base_unit_name"] = base_map.get(u["base_unit_id"])
    return {"units": units}

@router.post("/units")
async def create_unit(request: UnitRequest, user: dict = Depends(require_permission("master_item"))):
    """Create new unit"""
    # FIX C022: Validate unit_type
    from validators import validate_enum_field, VALID_UNIT_TYPES
    validate_enum_field(request.unit_type, VALID_UNIT_TYPES, "unit_type")
    # FIX E021: conversion_factor must be > 0
    if request.conversion_factor <= 0:
        raise HTTPException(400, "conversion_factor must be > 0")
    unit = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "symbol": request.symbol,
        "unit_type": request.unit_type,
        "conversion_factor": request.conversion_factor,
        "base_unit_id": request.base_unit_id,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.units.insert_one(unit)
    # FIX I010: Audit trail for unit creation
    await create_audit_log(user["company_id"], "unit", unit["id"], "create", user["id"], user["name"], after_data=unit)
    return {"message": "Unit created", "unit": {k: v for k, v in unit.items() if k != "_id"}}

@router.put("/units/{unit_id}")
async def update_unit(unit_id: str, request: UnitRequest, user: dict = Depends(require_permission("master_item"))):
    """Update unit"""
    from validators import validate_enum_field, VALID_UNIT_TYPES
    validate_enum_field(request.unit_type, VALID_UNIT_TYPES, "unit_type")
    if request.conversion_factor <= 0:
        raise HTTPException(400, "conversion_factor must be > 0")
    result = await db.units.update_one(
        {"id": unit_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name,
            "symbol": request.symbol,
            "unit_type": request.unit_type,
            "conversion_factor": request.conversion_factor,
            "base_unit_id": request.base_unit_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Unit not found")
    return {"message": "Unit updated"}

@router.delete("/units/{unit_id}")
async def delete_unit(unit_id: str, user: dict = Depends(require_permission("master_item"))):
    """Soft delete unit"""
    result = await db.units.update_one(
        {"id": unit_id, "company_id": user["company_id"]},
        {"$set": {"status": "inactive", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Unit not found")
    return {"message": "Unit deleted"}

# ==================== Item Category Routes ====================

@router.get("/item-categories")
async def get_item_categories(
    parent_id: Optional[str] = None,
    tree: bool = False,
    user: dict = Depends(get_current_user)
):
    """Get item categories. FIX C015: Support hierarchy tree building."""
    query = {"company_id": user["company_id"], "status": "active"}
    if parent_id and not tree:
        query["parent_id"] = parent_id
    
    categories = await db.item_categories.find(query, {"_id": 0}).to_list(500)
    # FIX C015: Build tree structure if requested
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
    """Create item category"""
    category = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "parent_id": request.parent_id,
        "description": request.description,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.item_categories.insert_one(category)
    # FIX I010: Audit trail for category creation
    await create_audit_log(user["company_id"], "item_category", category["id"], "create", user["id"], user["name"], after_data=category)
    return {"message": "Category created", "category": {k: v for k, v in category.items() if k != "_id"}}

@router.put("/item-categories/{category_id}")
async def update_item_category(category_id: str, request: ItemCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Update item category"""
    result = await db.item_categories.update_one(
        {"id": category_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name,
            "code": request.code,
            "parent_id": request.parent_id,
            "description": request.description,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"message": "Category updated"}

# FIX F007: Item category lifecycle management
@router.patch("/item-categories/{category_id}/status")
async def toggle_item_category_status(category_id: str, user: dict = Depends(require_permission("master_item"))):
    cat = await db.item_categories.find_one({"id": category_id, "company_id": user["company_id"]}, {"_id": 0})
    if not cat:
        raise HTTPException(404, "Item category not found")
    new_status = "inactive" if cat.get("status") == "active" else "active"
    # Check if any items use this category before deactivating
    if new_status == "inactive":
        item_count = await db.items.count_documents({"company_id": user["company_id"], "category": cat.get("name"), "status": "active"})
        if item_count > 0:
            return {"message": f"Warning: {item_count} active items use this category. Category deactivated.", "status": new_status, "warning": f"{item_count} items affected"}
    await db.item_categories.update_one({"id": category_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Category status changed to {new_status}", "status": new_status}

# ==================== Item-Unit Mapping Routes ====================

@router.get("/item-unit-mappings")
async def get_item_unit_mappings(
    item_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get item-unit mappings"""
    query = {"company_id": user["company_id"], "status": "active"}
    if item_id:
        query["item_id"] = item_id
    
    mappings = await db.item_unit_mappings.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with names (bulk prefetch)
    _iids = {m.get("item_id") for m in mappings if m.get("item_id")}
    _uids = {m.get("unit_id") for m in mappings if m.get("unit_id")}
    _im = {i["id"]: i["name"] for i in await db.items.find({"id": {"$in": list(_iids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _iids else {}
    _um = {u["id"]: u for u in await db.units.find({"id": {"$in": list(_uids)}}, {"_id": 0, "id": 1, "name": 1, "symbol": 1}).to_list(500)} if _uids else {}
    for m in mappings:
        m["item_name"] = _im.get(m.get("item_id"))
        _u = _um.get(m.get("unit_id"))
        m["unit_name"] = _u["name"] if _u else None
        m["unit_symbol"] = _u["symbol"] if _u else None
    
    return {"mappings": mappings}

@router.post("/item-unit-mappings")
async def create_item_unit_mapping(request: ItemUnitMappingRequest, user: dict = Depends(require_permission("master_item"))):
    """Create item-unit mapping"""
    # FIX E021, E022, E039: Validate conversion_factor > 0 (zero causes division errors)
    if request.conversion_factor <= 0:
        raise HTTPException(400, "conversion_factor must be greater than 0")
    # Check if mapping exists
    existing = await db.item_unit_mappings.find_one({
        "company_id": user["company_id"],
        "item_id": request.item_id,
        "unit_id": request.unit_id,
        "status": "active"
    })
    if existing:
        raise HTTPException(status_code=400, detail="Mapping already exists")
    
    # If primary, unset other primaries for this item
    if request.is_primary:
        await db.item_unit_mappings.update_many(
            {"company_id": user["company_id"], "item_id": request.item_id},
            {"$set": {"is_primary": False}}
        )
    
    mapping = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "item_id": request.item_id,
        "unit_id": request.unit_id,
        "is_primary": request.is_primary,
        "conversion_factor": request.conversion_factor,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    # FIX E045: Auto-set primary if no primary exists for this item
    if not request.is_primary:
        existing_primary = await db.item_unit_mappings.find_one(
            {"company_id": user["company_id"], "item_id": request.item_id, "is_primary": True, "status": "active"},
            {"_id": 0, "id": 1}
        )
        if not existing_primary:
            mapping["is_primary"] = True
    await db.item_unit_mappings.insert_one(mapping)
    return {"message": "Mapping created", "mapping": {k: v for k, v in mapping.items() if k != "_id"}}

@router.delete("/item-unit-mappings/{mapping_id}")
async def delete_item_unit_mapping(mapping_id: str, user: dict = Depends(require_permission("master_item"))):
    """Delete item-unit mapping"""
    result = await db.item_unit_mappings.update_one(
        {"id": mapping_id, "company_id": user["company_id"]},
        {"$set": {"status": "inactive"}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Mapping not found")
    return {"message": "Mapping deleted"}

# ==================== Item-Supplier Mapping Routes ====================

@router.get("/item-supplier-mappings")
async def get_item_supplier_mappings(
    item_id: Optional[str] = None,
    supplier_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get item-supplier mappings"""
    query = {"company_id": user["company_id"], "status": "active"}
    if item_id:
        query["item_id"] = item_id
    if supplier_id:
        query["supplier_party_id"] = supplier_id
    
    mappings = await db.item_supplier_mappings.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with names (bulk prefetch)
    _iids = {m.get("item_id") for m in mappings if m.get("item_id")}
    _pids = {m.get("supplier_party_id") for m in mappings if m.get("supplier_party_id")}
    _im = {i["id"]: i["name"] for i in await db.items.find({"id": {"$in": list(_iids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _iids else {}
    _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
    for m in mappings:
        m["item_name"] = _im.get(m.get("item_id"))
        m["supplier_name"] = _pm.get(m.get("supplier_party_id"))
    
    return {"mappings": mappings}

@router.post("/item-supplier-mappings")
async def create_item_supplier_mapping(request: ItemSupplierMappingRequest, user: dict = Depends(require_permission("master_item"))):
    """Create item-supplier mapping"""
    from feature_flags import flag_enabled
    # FIX A029: Validate supplier_party_id is a valid supplier
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1"):
        supplier = await db.parties.find_one(
            {"id": request.supplier_party_id, "company_id": user["company_id"], "status": "active"},
            {"_id": 0, "party_type": 1})
        if not supplier:
            raise HTTPException(400, f"Supplier party not found: '{request.supplier_party_id}'")
        if supplier.get("party_type") != "supplier":
            raise HTTPException(400, f"Party is not a supplier (type: {supplier.get('party_type')})")
        # FIX A026: Validate item exists
        item = await db.items.find_one({"id": request.item_id, "company_id": user["company_id"], "status": "active"}, {"_id": 0, "id": 1})
        if not item:
            raise HTTPException(400, f"Item not found: '{request.item_id}'")
    mapping = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "item_id": request.item_id,
        "supplier_party_id": request.supplier_party_id,
        "unit_id": request.unit_id,
        "last_rate": max(0.0, request.last_rate) if request.last_rate else 0.0,
        "min_order_qty": max(0.0, request.min_order_qty) if request.min_order_qty else 0.0,
        "lead_time_days": request.lead_time_days,
        "is_preferred": request.is_preferred,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.item_supplier_mappings.insert_one(mapping)
    return {"message": "Mapping created", "mapping": {k: v for k, v in mapping.items() if k != "_id"}}

@router.put("/item-supplier-mappings/{mapping_id}")
async def update_item_supplier_mapping(mapping_id: str, request: ItemSupplierMappingRequest, user: dict = Depends(require_permission("master_item"))):
    """Update item-supplier mapping"""
    result = await db.item_supplier_mappings.update_one(
        {"id": mapping_id, "company_id": user["company_id"]},
        {"$set": {
            "last_rate": request.last_rate,
            "min_order_qty": request.min_order_qty,
            "lead_time_days": request.lead_time_days,
            "is_preferred": request.is_preferred,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Mapping not found")
    return {"message": "Mapping updated"}

# FIX F025: Item-supplier mapping deactivation
@router.patch("/item-supplier-mappings/{mapping_id}/status")
async def toggle_item_supplier_mapping_status(mapping_id: str, user: dict = Depends(require_permission("master_item"))):
    mapping = await db.item_supplier_mappings.find_one({"id": mapping_id, "company_id": user["company_id"]}, {"_id": 0})
    if not mapping:
        raise HTTPException(404, "Item-supplier mapping not found")
    new_status = "inactive" if mapping.get("status") == "active" else "active"
    await db.item_supplier_mappings.update_one({"id": mapping_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Mapping status changed to {new_status}", "status": new_status}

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
async def get_expense_categories(tree: bool = False, user: dict = Depends(get_current_user)):
    """Get expense categories. FIX C016: Support hierarchy tree building."""
    categories = await db.expense_categories.find(
        {"company_id": user["company_id"], "status": "active"},
        {"_id": 0}
    ).to_list(500)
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
    """Create expense category"""
    category = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "parent_id": request.parent_id,
        "is_reimbursable": request.is_reimbursable,
        "requires_approval": request.requires_approval,
        "gl_code": request.gl_code,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.expense_categories.insert_one(category)
    return {"message": "Category created", "category": {k: v for k, v in category.items() if k != "_id"}}

@router.put("/expense-categories/{category_id}")
async def update_expense_category(category_id: str, request: ExpenseCategoryRequest, user: dict = Depends(require_permission("master_item"))):
    """Update expense category"""
    result = await db.expense_categories.update_one(
        {"id": category_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name,
            "code": request.code,
            "parent_id": request.parent_id,
            "is_reimbursable": request.is_reimbursable,
            "requires_approval": request.requires_approval,
            "gl_code": request.gl_code,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"message": "Category updated"}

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
        {"id": vehicle_id, "company_id": user["company_id"]},
        {"$set": {
            "vehicle_no": request.vehicle_no.upper(),
            "vehicle_type": request.vehicle_type,
            "owner_type": request.owner_type,
            "owner_party_id": request.owner_party_id,
            "capacity": request.capacity,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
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
        {"id": category_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name, "code": request.code,
            "daily_rate": request.daily_rate, "overtime_rate": request.overtime_rate,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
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
    previous = await db.equipment.find_one({"company_id": user["company_id"], "id": equipment_id}, {"_id": 0})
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

# FIX F009: Expense category lifecycle
@router.patch("/expense-categories/{category_id}/status")
async def toggle_expense_category_status(category_id: str, user: dict = Depends(require_permission("master_item"))):
    cat = await db.expense_categories.find_one({"id": category_id, "company_id": user["company_id"]}, {"_id": 0})
    if not cat: raise HTTPException(404, "Expense category not found")
    new_status = "inactive" if cat.get("status") == "active" else "active"
    await db.expense_categories.update_one({"id": category_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": f"Expense category status changed to {new_status}", "status": new_status}

# ==================== Cost Center Routes ====================

@router.get("/cost-centers")
async def get_cost_centers(
    site_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get cost centers"""
    query = {"company_id": user["company_id"], "status": "active"}
    if site_id:
        query["site_id"] = site_id
    
    centers = await db.cost_centers.find(query, {"_id": 0}).to_list(500)
    return {"cost_centers": centers}

@router.post("/cost-centers")
async def create_cost_center(request: CostCenterRequest, user: dict = Depends(require_permission("master_site"))):
    """Create cost center"""
    from feature_flags import flag_enabled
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
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """
    Smart item search with relevance ranking.
    Uses MongoDB regex for scalable search. Returns top N when no search query.
    """
    cid = user["company_id"]
    base_query = {"company_id": cid, "status": "active"}
    if category_id:
        base_query["category"] = category_id

    # If supplier filter, get item IDs this supplier provides
    supplier_item_ids = None
    if supplier_id:
        mappings = await db.item_supplier_mappings.find(
            {"company_id": cid, "supplier_party_id": supplier_id, "status": "active"},
            {"_id": 0, "item_id": 1}
        ).to_list(1000)
        supplier_item_ids = {m["item_id"] for m in mappings}
        if supplier_item_ids:
            base_query["id"] = {"$in": list(supplier_item_ids)}
        else:
            return {"items": []}

    search_str = (search or "").strip()
    if not search_str:
        # No search: return top N sorted by name
        items = await db.items.find(base_query, {"_id": 0}).sort("name", 1).limit(limit).to_list(limit)
    else:
        # MongoDB regex search on name and code
        import re
        escaped = re.escape(search_str)
        # name_lower + case-sensitive prefix = TRUE IXSCAN (B-tree index on name_lower field)
        search_lower = search_str.lower()
        escaped_lower = re.escape(search_lower)
        prefix_on_lower = {"$regex": f"^{escaped_lower}"}   # case-sensitive on stored lowercase
        base_query["$or"] = [
            {"name_lower": prefix_on_lower},                                        # index-covered!
            {"code": {"$regex": f"^{re.escape(search_str)}", "$options": "i"}},    # code fallback
        ]
        items = await db.items.find(base_query, {"_id": 0}).limit(limit * 3).to_list(limit * 3)

        # Score and rank
        search_lower = search_str.lower()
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

    # Enrich with unit mappings (batch for efficiency)
    item_ids = [i["id"] for i in items]
    if item_ids:
        all_unit_mappings = await db.item_unit_mappings.find(
            {"company_id": cid, "item_id": {"$in": item_ids}, "status": "active"},
            {"_id": 0}
        ).to_list(500)
        all_unit_ids = list({m["unit_id"] for m in all_unit_mappings})
        all_units = {u["id"]: u for u in await db.units.find({"id": {"$in": all_unit_ids}}, {"_id": 0}).to_list(500)} if all_unit_ids else {}

        for item in items:
            mappings = [m for m in all_unit_mappings if m["item_id"] == item["id"]]
            item["valid_units"] = [
                {"id": all_units[m["unit_id"]]["id"], "name": all_units[m["unit_id"]]["name"],
                 "symbol": all_units[m["unit_id"]]["symbol"], "is_primary": m.get("is_primary", False)}
                for m in mappings if m["unit_id"] in all_units
            ]
            item["last_rate"] = None

        if supplier_id and item_ids:
            rate_mappings = await db.item_supplier_mappings.find(
                {"company_id": cid, "item_id": {"$in": item_ids}, "supplier_party_id": supplier_id},
                {"_id": 0}
            ).to_list(500)
            rate_map = {m["item_id"]: m.get("last_rate") for m in rate_mappings}
            for item in items:
                item["last_rate"] = rate_map.get(item["id"])

    return {"items": items}

@router.get("/smart/suppliers")
async def smart_supplier_search(
    search: Optional[str] = Query(None),
    item_id: Optional[str] = None,
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,  # FIX B031: Configurable party_type, defaults to "supplier"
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

    # If item filter, restrict to suppliers who provide this item
    if item_id:
        mappings = await db.item_supplier_mappings.find(
            {"company_id": cid, "item_id": item_id, "status": "active"},
            {"_id": 0, "supplier_party_id": 1}
        ).to_list(1000)
        supplier_ids = [m["supplier_party_id"] for m in mappings]
        if supplier_ids:
            base_query["id"] = {"$in": supplier_ids}
        else:
            return {"suppliers": []}

    search_str = (search or "").strip()
    if not search_str:
        suppliers = await db.parties.find(base_query, {"_id": 0}).sort("name", 1).limit(limit).to_list(limit)
    else:
        escaped = re_mod.escape(search_str)
        # name_lower + case-sensitive prefix = TRUE IXSCAN (B-tree index on name_lower field)
        search_lower = search_str.lower()
        escaped_lower = re.escape(search_lower)
        prefix_on_lower = {"$regex": f"^{escaped_lower}"}   # case-sensitive on stored lowercase
        base_query["$or"] = [
            {"name_lower": prefix_on_lower},                                        # index-covered!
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

    # Enrich with item rates if item_id
    if item_id:
        s_ids = [s["id"] for s in suppliers]
        rate_mappings = await db.item_supplier_mappings.find(
            {"company_id": cid, "item_id": item_id, "supplier_party_id": {"$in": s_ids}},
            {"_id": 0}
        ).to_list(500)
        rate_map = {m["supplier_party_id"]: m for m in rate_mappings}
        for s in suppliers:
            m = rate_map.get(s["id"])
            if m:
                s["last_rate"] = m.get("last_rate")
                s["is_preferred"] = m.get("is_preferred", False)

    return {"suppliers": suppliers}

@router.get("/smart/parties")
async def smart_party_search(
    search: Optional[str] = Query(None),
    party_type: Optional[str] = None,
    site_id: Optional[str] = None,   # kept for backward compat
    site_ids: Optional[str] = None,  # comma-separated: filter parties that have transactions in those sites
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
    if party_type:
        base_query["party_type"] = party_type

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
        prefix_on_lower = {"$regex": f"^{escaped_lower}"}   # case-sensitive on stored lowercase
        base_query["$or"] = [
            {"name_lower": prefix_on_lower},                                        # index-covered!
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
    """Get valid units for a specific item"""
    mappings = await db.item_unit_mappings.find({
        "company_id": user["company_id"],
        "item_id": item_id,
        "status": "active"
    }, {"_id": 0}).to_list(50)
    
    units = []
    _mu_ids = [m["unit_id"] for m in mappings]
    _mu_map = {u["id"]: u for u in await db.units.find({"id": {"$in": _mu_ids}}, {"_id": 0}).to_list(500)} if _mu_ids else {}
    for m in mappings:
        unit = _mu_map.get(m["unit_id"])
        if unit:
            units.append({
                "id": unit["id"],
                "name": unit["name"],
                "symbol": unit["symbol"],
                "is_primary": m.get("is_primary", False),
                "conversion_factor": m.get("conversion_factor", 1.0)
            })
    
    # Sort primary first
    units.sort(key=lambda x: (not x["is_primary"], x["name"]))
    
    return {"units": units}

@router.get("/smart/suppliers-for-item/{item_id}")
async def get_suppliers_for_item(
    item_id: str,
    site_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get suppliers who provide a specific item"""
    mappings = await db.item_supplier_mappings.find({
        "company_id": user["company_id"],
        "item_id": item_id,
        "status": "active"
    }, {"_id": 0}).to_list(100)
    
    suppliers = []
    _ms_ids = [m["supplier_party_id"] for m in mappings]
    _ms_map = {p["id"]: p for p in await db.parties.find({"id": {"$in": _ms_ids}, "status": "active"}, {"_id": 0}).to_list(None)} if _ms_ids else {}
    for m in mappings:
        supplier = _ms_map.get(m["supplier_party_id"])
        if supplier:
            supplier = dict(supplier)  # copy to avoid mutation
            supplier["last_rate"] = m.get("last_rate", 0)
            supplier["is_preferred"] = m.get("is_preferred", False)
            suppliers.append(supplier)
    
    # Check site association if site_id provided
    if site_id:
        site_mappings = await db.site_party_mappings.find({
            "company_id": user["company_id"],
            "site_id": site_id,
            "is_active": True
        }, {"_id": 0}).to_list(1000)
        site_party_ids = {m["party_id"] for m in site_mappings}
        for s in suppliers:
            s["is_site_associated"] = s["id"] in site_party_ids
    
    # Sort: preferred first, then site-associated, then by name
    suppliers.sort(key=lambda x: (
        not x.get("is_preferred", False),
        not x.get("is_site_associated", False),
        x["name"]
    ))
    
    return {"suppliers": suppliers}

@router.get("/smart/rate")
async def get_smart_rate(
    item_id: str,
    supplier_id: str,
    unit_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get the best rate for item + supplier combination"""
    # First check active rate contracts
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
    
    # Fall back to last rate from mapping
    mapping = await db.item_supplier_mappings.find_one({
        "company_id": user["company_id"],
        "item_id": item_id,
        "supplier_party_id": supplier_id
    }, {"_id": 0})
    
    if mapping and mapping.get("last_rate"):
        return {
            "rate": mapping["last_rate"],
            "source": "last_transaction",
            "updated_at": mapping.get("updated_at")
        }
    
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
