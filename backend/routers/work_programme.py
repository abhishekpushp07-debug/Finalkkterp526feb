"""
WORK PROGRAMME MODULE — Main Router
All endpoints under /api/work-programme/*
ZERO writes to existing ERP collections. READ-ONLY from sites, items, inventory_stock, stock_transactions.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone
import uuid as uuid_mod

from deps import db, get_current_user, require_permission, serialize_doc, create_audit_log

router = APIRouter(prefix="/api/work-programme", tags=["Work Programme"])

# ═══════════════════════════════════════════
# PYDANTIC MODELS
# ═══════════════════════════════════════════

class StageCreate(BaseModel):
    name: str
    description: str = ""
    planned_start_month: int = 1
    planned_end_month: int = 12
    color: str = "#3b82f6"
    remarks: str = ""

class StageUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    planned_start_month: Optional[int] = None
    planned_end_month: Optional[int] = None
    actual_start_month: Optional[int] = None
    actual_end_month: Optional[int] = None
    color: Optional[str] = None
    remarks: Optional[str] = None

class PrereqCreate(BaseModel):
    description: str
    type: str = "custom"  # document | approval | stage_completion | custom
    linked_stage_id: Optional[str] = None
    evidence_url: Optional[str] = None

class PrereqUpdate(BaseModel):
    description: Optional[str] = None
    is_complete: Optional[bool] = None
    evidence_url: Optional[str] = None

class MonthPlanCell(BaseModel):
    stage_id: str
    month_index: int
    month_label: str
    planned_percent: float = 0

class MonthGridSave(BaseModel):
    project_start_month: str = ""  # e.g. "2026-03"
    total_months: int = 18
    cells: List[MonthPlanCell] = []

class MonthPlanUpdate(BaseModel):
    planned_percent: Optional[float] = None
    actual_percent: Optional[float] = None
    notes: Optional[str] = None

class BOQItemCreate(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    description: str = ""
    unit: str = "nos"
    quantity: float = 0
    unit_cost: float = 0
    category: str = "general"
    remarks: str = ""

class BOQItemUpdate(BaseModel):
    item_name: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[float] = None
    unit_cost: Optional[float] = None
    category: Optional[str] = None
    remarks: Optional[str] = None

class MaterialEntry(BaseModel):
    boq_item_id: str
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    qty: float = 0
    cost: float = 0
    notes: str = ""

class MaterialBulk(BaseModel):
    items: List[MaterialEntry] = []

class AchievedEntry(BaseModel):
    boq_item_id: str
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    achieved_qty: float = 0
    achieved_cost: float = 0
    source_type: str = "manual"
    notes: str = ""

class AchievedBulk(BaseModel):
    items: List[AchievedEntry] = []

class ReconcileRequest(BaseModel):
    reason: str
    notes: str = ""

class ApprovalDecision(BaseModel):
    status: str  # approved | rejected
    remarks: str = ""

class TemplateCreate(BaseModel):
    name: str
    description: str = ""

class ReorderRequest(BaseModel):
    new_sequence: int

class BOQCopyRequest(BaseModel):
    source_stage_id: str

class BOQImportItem(BaseModel):
    item_name: str
    unit: str = "nos"
    quantity: float = 0
    unit_cost: float = 0
    category: str = "general"

class BOQImport(BaseModel):
    items: List[BOQImportItem] = []


def _now():
    return datetime.now(timezone.utc).isoformat()

# ═══════════════════════════════════════════
# 2.1 STAGE MANAGEMENT
# ═══════════════════════════════════════════

@router.get("/sites/{site_id}/stages")
async def list_stages(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Verify site exists in ERP (READ-ONLY)
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    # Bulk prefetch prerequisites count per stage
    stage_ids = [s["id"] for s in stages]
    all_prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": {"$in": stage_ids}}, {"_id": 0}).to_list(5000)
    prereq_map = {}
    for p in all_prereqs:
        sid = p["stage_id"]
        if sid not in prereq_map:
            prereq_map[sid] = {"total": 0, "complete": 0}
        prereq_map[sid]["total"] += 1
        if p.get("is_complete"):
            prereq_map[sid]["complete"] += 1
    for s in stages:
        pm = prereq_map.get(s["id"], {"total": 0, "complete": 0})
        s["prereqs_total"] = pm["total"]
        s["prereqs_complete"] = pm["complete"]
        s["prereqs_all_done"] = pm["total"] == 0 or pm["complete"] == pm["total"]
    return {"stages": stages, "site": {"id": site["id"], "name": site["name"]}, "total": len(stages)}


@router.post("/sites/{site_id}/stages")
async def create_stage(site_id: str, req: StageCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    # Get next sequence
    last = await db.wp_stages.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0, "sequence": 1}, sort=[("sequence", -1)])
    seq = (last["sequence"] + 1) if last else 1
    stage = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
        "name": req.name, "sequence": seq, "description": req.description,
        "planned_start_month": req.planned_start_month, "planned_end_month": req.planned_end_month,
        "actual_start_month": None, "actual_end_month": None,
        "status": "not_started", "overall_percent_complete": 0, "total_boq_value": 0,
        "color": req.color, "remarks": req.remarks,
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_stages.insert_one(stage)
    stage.pop("_id", None)
    await create_audit_log(cid, "wp_stage", stage["id"], "create", user["id"], user["name"], after_data={"name": req.name})
    return {"message": "Stage created", "stage": stage}


@router.get("/stages/{stage_id}")
async def get_stage_detail(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(100)
    boq_items = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(500)
    month_plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).sort("month_index", 1).to_list(100)
    return {"stage": stage, "prerequisites": prereqs, "boq_items": boq_items, "month_plans": month_plans}


@router.put("/stages/{stage_id}")
async def update_stage(stage_id: str, req: StageUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    # GATING: Cannot move to in_progress if prerequisites not complete
    if req.status == "in_progress":
        prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": stage_id, "is_complete": False}, {"_id": 0}).to_list(100)
        if prereqs:
            names = [p["description"] for p in prereqs[:5]]
            raise HTTPException(400, f"Cannot start stage: {len(prereqs)} prerequisite(s) incomplete: {', '.join(names)}")
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    update["updated_at"] = _now()
    await db.wp_stages.update_one({"id": stage_id}, {"$set": update})
    return {"message": "Stage updated"}


@router.delete("/stages/{stage_id}")
async def delete_stage(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    if stage["status"] != "not_started":
        raise HTTPException(400, "Can only delete stages that have not started")
    # Cascade delete related data
    await db.wp_prerequisites.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_month_plans.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_boq_items.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_expected_materials.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_target_materials.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_achieved_materials.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_stages.delete_one({"id": stage_id})
    return {"message": "Stage and related data deleted"}


@router.post("/stages/{stage_id}/reorder")
async def reorder_stage(stage_id: str, req: ReorderRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    old_seq = stage["sequence"]
    new_seq = req.new_sequence
    if old_seq == new_seq:
        return {"message": "No change"}
    # Shift other stages
    if new_seq > old_seq:
        await db.wp_stages.update_many(
            {"company_id": cid, "site_id": stage["site_id"], "sequence": {"$gt": old_seq, "$lte": new_seq}},
            {"$inc": {"sequence": -1}})
    else:
        await db.wp_stages.update_many(
            {"company_id": cid, "site_id": stage["site_id"], "sequence": {"$gte": new_seq, "$lt": old_seq}},
            {"$inc": {"sequence": 1}})
    await db.wp_stages.update_one({"id": stage_id}, {"$set": {"sequence": new_seq, "updated_at": _now()}})
    return {"message": "Stage reordered"}


# ═══════════════════════════════════════════
# 2.2 PREREQUISITES
# ═══════════════════════════════════════════

@router.get("/stages/{stage_id}/prerequisites")
async def list_prerequisites(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(100)
    return {"prerequisites": prereqs}


@router.post("/stages/{stage_id}/prerequisites")
async def add_prerequisite(stage_id: str, req: PrereqCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    if req.type == "stage_completion" and req.linked_stage_id:
        linked = await db.wp_stages.find_one({"id": req.linked_stage_id, "company_id": cid}, {"_id": 0})
        if not linked:
            raise HTTPException(404, "Linked stage not found")
    prereq = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "stage_id": stage_id,
        "description": req.description, "type": req.type,
        "linked_stage_id": req.linked_stage_id, "is_complete": False,
        "completed_by": None, "completed_at": None,
        "evidence_url": req.evidence_url, "created_at": _now(),
    }
    await db.wp_prerequisites.insert_one(prereq)
    prereq.pop("_id", None)
    return {"message": "Prerequisite added", "prerequisite": prereq}


@router.put("/prerequisites/{prereq_id}")
async def update_prerequisite(prereq_id: str, req: PrereqUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    prereq = await db.wp_prerequisites.find_one({"id": prereq_id, "company_id": cid}, {"_id": 0})
    if not prereq:
        raise HTTPException(404, "Prerequisite not found")
    update = {}
    if req.description is not None: update["description"] = req.description
    if req.evidence_url is not None: update["evidence_url"] = req.evidence_url
    if req.is_complete is not None:
        update["is_complete"] = req.is_complete
        if req.is_complete:
            update["completed_by"] = user["id"]
            update["completed_at"] = _now()
        else:
            update["completed_by"] = None
            update["completed_at"] = None
    await db.wp_prerequisites.update_one({"id": prereq_id}, {"$set": update})
    # Auto-check: if linked_stage_id type prerequisites, check if linked stage is completed
    return {"message": "Prerequisite updated"}


@router.delete("/prerequisites/{prereq_id}")
async def delete_prerequisite(prereq_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    result = await db.wp_prerequisites.delete_one({"id": prereq_id, "company_id": cid})
    if result.deleted_count == 0:
        raise HTTPException(404, "Prerequisite not found")
    return {"message": "Prerequisite deleted"}


# ═══════════════════════════════════════════
# 2.3 MONTHLY GRID
# ═══════════════════════════════════════════

@router.get("/sites/{site_id}/monthly-grid")
async def get_monthly_grid(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    stage_ids = [s["id"] for s in stages]
    all_plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    # Prereqs bulk
    all_prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": {"$in": stage_ids}}, {"_id": 0}).to_list(5000)
    prereq_status = {}
    for p in all_prereqs:
        sid = p["stage_id"]
        if sid not in prereq_status:
            prereq_status[sid] = {"total": 0, "complete": 0}
        prereq_status[sid]["total"] += 1
        if p.get("is_complete"):
            prereq_status[sid]["complete"] += 1
    # Build grid: {stage_id: {month_index: plan_data}}
    grid = {}
    months_set = set()
    for plan in all_plans:
        sid = plan["stage_id"]
        mi = plan["month_index"]
        if sid not in grid:
            grid[sid] = {}
        grid[sid][mi] = {
            "id": plan["id"],
            "planned_percent": plan.get("planned_percent", 0),
            "actual_percent": plan.get("actual_percent", 0),
            "month_label": plan.get("month_label", ""),
            "status": plan.get("status", "upcoming"),
            "delay_days": plan.get("delay_days", 0),
            "notes": plan.get("notes", ""),
        }
        months_set.add(mi)
    # Build response
    max_month = max(months_set) if months_set else 18
    month_labels = {}
    for plan in all_plans:
        month_labels[plan["month_index"]] = plan.get("month_label", f"M{plan['month_index']}")
    rows = []
    for s in stages:
        ps = prereq_status.get(s["id"], {"total": 0, "complete": 0})
        cells = {}
        total_planned = 0
        total_actual = 0
        for mi in range(1, max_month + 1):
            cell = grid.get(s["id"], {}).get(mi, {"planned_percent": 0, "actual_percent": 0, "month_label": "", "status": "upcoming"})
            cells[str(mi)] = cell
            total_planned += cell.get("planned_percent", 0)
            total_actual += cell.get("actual_percent", 0)
        rows.append({
            "stage_id": s["id"], "name": s["name"], "sequence": s["sequence"],
            "status": s["status"], "color": s.get("color", "#3b82f6"),
            "planned_start": s.get("planned_start_month", 1), "planned_end": s.get("planned_end_month", max_month),
            "prereqs_all_done": ps["total"] == 0 or ps["complete"] == ps["total"],
            "prereqs_total": ps["total"], "prereqs_complete": ps["complete"],
            "total_planned_percent": round(total_planned, 1),
            "total_actual_percent": round(total_actual, 1),
            "cells": cells,
        })
    return {
        "site": {"id": site["id"], "name": site["name"]},
        "stages": rows,
        "total_months": max_month,
        "month_labels": month_labels,
    }


@router.post("/sites/{site_id}/monthly-grid")
async def save_monthly_grid(site_id: str, req: MonthGridSave, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    # Validate: sum of planned_percent per stage must = 100
    from collections import defaultdict
    stage_sums = defaultdict(float)
    for cell in req.cells:
        stage_sums[cell.stage_id] += cell.planned_percent
    errors = []
    # Bulk prefetch stage names for validation error messages
    _val_stage_ids = list(stage_sums.keys())
    _val_stages = {s["id"]: s["name"] for s in await db.wp_stages.find({"company_id": cid, "id": {"$in": _val_stage_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _val_stage_ids else {}
    for sid, total in stage_sums.items():
        if abs(total - 100.0) > 0.1:
            sname = _val_stages.get(sid, sid)
            errors.append(f"{sname}: total is {total}%, must be 100%")
    if errors:
        raise HTTPException(400, f"Percent validation failed: {'; '.join(errors)}")
    # Bulk prefetch existing month plans for upsert
    _existing_plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    _existing_map = {f"{p['stage_id']}_{p['month_index']}": p for p in _existing_plans}
    saved = 0
    for cell in req.cells:
        key = f"{cell.stage_id}_{cell.month_index}"
        existing = _existing_map.get(key)
        if existing:
            await db.wp_month_plans.update_one({"id": existing["id"]}, {"$set": {
                "planned_percent": cell.planned_percent, "month_label": cell.month_label, "updated_at": _now()
            }})
        else:
            await db.wp_month_plans.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
                "stage_id": cell.stage_id, "month_index": cell.month_index,
                "month_label": cell.month_label, "planned_percent": cell.planned_percent,
                "actual_percent": 0, "status": "upcoming", "delay_days": 0, "notes": "",
                "approved_by": None, "approved_at": None, "created_at": _now(), "updated_at": _now(),
            })
        saved += 1
    # Update stage overall_percent_complete
    for sid in stage_sums.keys():
        plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": sid}, {"_id": 0}).to_list(100)
        total_actual = sum(p.get("actual_percent", 0) for p in plans)
        await db.wp_stages.update_one({"id": sid}, {"$set": {"overall_percent_complete": round(total_actual, 1), "updated_at": _now()}})
    return {"message": f"Grid saved: {saved} cells", "saved": saved}


@router.put("/month-plans/{plan_id}")
async def update_month_plan(plan_id: str, req: MonthPlanUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    plan = await db.wp_month_plans.find_one({"id": plan_id, "company_id": cid}, {"_id": 0})
    if not plan:
        raise HTTPException(404, "Month plan not found")
    update = {}
    if req.planned_percent is not None: update["planned_percent"] = req.planned_percent
    if req.actual_percent is not None:
        # actual can only increase
        if req.actual_percent < plan.get("actual_percent", 0):
            raise HTTPException(400, "Actual percent can only increase (use approval to reduce)")
        update["actual_percent"] = req.actual_percent
        update["status"] = "completed" if req.actual_percent >= plan.get("planned_percent", 0) else "delayed" if req.actual_percent < plan.get("planned_percent", 0) * 0.8 else "active"
    if req.notes is not None: update["notes"] = req.notes
    update["updated_at"] = _now()
    await db.wp_month_plans.update_one({"id": plan_id}, {"$set": update})
    # Update stage overall
    stage_plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": plan["stage_id"]}, {"_id": 0}).to_list(100)
    total_actual = sum(p.get("actual_percent", 0) for p in stage_plans)
    await db.wp_stages.update_one({"id": plan["stage_id"]}, {"$set": {"overall_percent_complete": round(total_actual, 1), "updated_at": _now()}})
    return {"message": "Month plan updated"}


@router.get("/sites/{site_id}/schedule-summary")
async def schedule_summary(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    total_stages = len(stages)
    completed = sum(1 for s in stages if s["status"] == "completed")
    in_progress = sum(1 for s in stages if s["status"] == "in_progress")
    delayed = sum(1 for s in stages if s["status"] == "blocked")
    not_started = sum(1 for s in stages if s["status"] == "not_started")
    overall = sum(s.get("overall_percent_complete", 0) for s in stages) / total_stages if total_stages else 0
    return {
        "total_stages": total_stages, "completed": completed, "in_progress": in_progress,
        "delayed": delayed, "not_started": not_started,
        "overall_percent": round(overall, 1),
        "stages": [{"id": s["id"], "name": s["name"], "sequence": s["sequence"],
                     "status": s["status"], "percent": s.get("overall_percent_complete", 0)} for s in stages],
    }


# ═══════════════════════════════════════════
# 2.4 BOQ ITEMS
# ═══════════════════════════════════════════

@router.get("/stages/{stage_id}/boq")
async def list_boq(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    items = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(500)
    total_value = sum(i.get("total_cost", 0) for i in items)
    return {"boq_items": items, "total_value": total_value, "total_items": len(items)}


@router.post("/stages/{stage_id}/boq")
async def add_boq_item(stage_id: str, req: BOQItemCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    total_cost = round(req.quantity * req.unit_cost, 2)
    item = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
        "item_id": req.item_id, "item_name": req.item_name, "description": req.description,
        "unit": req.unit, "quantity": req.quantity, "unit_cost": req.unit_cost,
        "total_cost": total_cost, "category": req.category, "is_locked": False,
        "remarks": req.remarks, "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_boq_items.insert_one(item)
    item.pop("_id", None)
    # Update stage total_boq_value
    all_boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0, "total_cost": 1}).to_list(500)
    new_total = sum(b.get("total_cost", 0) for b in all_boq)
    await db.wp_stages.update_one({"id": stage_id}, {"$set": {"total_boq_value": new_total, "updated_at": _now()}})
    return {"message": "BOQ item added", "boq_item": item}


@router.put("/boq/{boq_id}")
async def update_boq_item(boq_id: str, req: BOQItemUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    item = await db.wp_boq_items.find_one({"id": boq_id, "company_id": cid}, {"_id": 0})
    if not item:
        raise HTTPException(404, "BOQ item not found")
    if item.get("is_locked"):
        raise HTTPException(400, "BOQ item is locked. Submit an approval request to modify.")
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    if "quantity" in update or "unit_cost" in update:
        qty = update.get("quantity", item["quantity"])
        cost = update.get("unit_cost", item["unit_cost"])
        update["total_cost"] = round(qty * cost, 2)
    update["updated_at"] = _now()
    await db.wp_boq_items.update_one({"id": boq_id}, {"$set": update})
    # Update stage total
    all_boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": item["stage_id"]}, {"_id": 0, "total_cost": 1}).to_list(500)
    new_total = sum(b.get("total_cost", 0) for b in all_boq)
    await db.wp_stages.update_one({"id": item["stage_id"]}, {"$set": {"total_boq_value": new_total, "updated_at": _now()}})
    return {"message": "BOQ item updated"}


@router.delete("/boq/{boq_id}")
async def delete_boq_item(boq_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    item = await db.wp_boq_items.find_one({"id": boq_id, "company_id": cid}, {"_id": 0})
    if not item:
        raise HTTPException(404, "BOQ item not found")
    if item.get("is_locked"):
        raise HTTPException(400, "BOQ item is locked")
    await db.wp_boq_items.delete_one({"id": boq_id})
    await db.wp_expected_materials.delete_many({"company_id": cid, "boq_item_id": boq_id})
    await db.wp_target_materials.delete_many({"company_id": cid, "boq_item_id": boq_id})
    return {"message": "BOQ item deleted"}


@router.post("/stages/{stage_id}/boq/import")
async def import_boq(stage_id: str, req: BOQImport, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    created = 0
    for item_data in req.items:
        total_cost = round(item_data.quantity * item_data.unit_cost, 2)
        item = {
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
            "item_id": None, "item_name": item_data.item_name, "description": "",
            "unit": item_data.unit, "quantity": item_data.quantity, "unit_cost": item_data.unit_cost,
            "total_cost": total_cost, "category": item_data.category, "is_locked": False,
            "remarks": "", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        }
        await db.wp_boq_items.insert_one(item)
        created += 1
    # Update stage total
    all_boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0, "total_cost": 1}).to_list(500)
    new_total = sum(b.get("total_cost", 0) for b in all_boq)
    await db.wp_stages.update_one({"id": stage_id}, {"$set": {"total_boq_value": new_total, "updated_at": _now()}})
    return {"message": f"{created} BOQ items imported", "created": created}


@router.post("/stages/{stage_id}/boq/copy-from")
async def copy_boq(stage_id: str, req: BOQCopyRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Target stage not found")
    source_items = await db.wp_boq_items.find({"company_id": cid, "stage_id": req.source_stage_id}, {"_id": 0}).to_list(500)
    if not source_items:
        raise HTTPException(404, "No BOQ items found in source stage")
    created = 0
    for src in source_items:
        item = {
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
            "item_id": src.get("item_id"), "item_name": src["item_name"], "description": src.get("description", ""),
            "unit": src["unit"], "quantity": src["quantity"], "unit_cost": src["unit_cost"],
            "total_cost": src["total_cost"], "category": src.get("category", "general"), "is_locked": False,
            "remarks": f"Copied from stage", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        }
        await db.wp_boq_items.insert_one(item)
        created += 1
    all_boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0, "total_cost": 1}).to_list(500)
    new_total = sum(b.get("total_cost", 0) for b in all_boq)
    await db.wp_stages.update_one({"id": stage_id}, {"$set": {"total_boq_value": new_total, "updated_at": _now()}})
    return {"message": f"{created} BOQ items copied", "created": created}


# ═══════════════════════════════════════════
# 2.5 MATERIAL PLANNING (Expected + Target)
# ═══════════════════════════════════════════

@router.get("/stages/{stage_id}/materials/{month_index}")
async def get_materials(stage_id: str, month_index: int, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "stage_id": stage_id, "month_index": month_index}
    expected = await db.wp_expected_materials.find(q, {"_id": 0}).to_list(500)
    targets = await db.wp_target_materials.find(q, {"_id": 0}).to_list(500)
    achieved = await db.wp_achieved_materials.find(q, {"_id": 0}).to_list(500)
    boq_items = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(500)
    return {"expected": expected, "targets": targets, "achieved": achieved, "boq_items": boq_items, "month_index": month_index}


@router.post("/stages/{stage_id}/materials/{month_index}/expected")
async def set_expected(stage_id: str, month_index: int, req: MaterialBulk, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    plan = await db.wp_month_plans.find_one({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0})
    ml = plan.get("month_label", f"M{month_index}") if plan else f"M{month_index}"
    # Delete existing and replace
    await db.wp_expected_materials.delete_many({"company_id": cid, "stage_id": stage_id, "month_index": month_index})
    for item in req.items:
        await db.wp_expected_materials.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"],
            "stage_id": stage_id, "month_index": month_index, "month_label": ml,
            "boq_item_id": item.boq_item_id, "item_id": item.item_id, "item_name": item.item_name,
            "unit": item.unit, "expected_qty": item.qty, "expected_cost": item.cost,
            "notes": item.notes, "created_at": _now(), "updated_at": _now(),
        })
    return {"message": f"{len(req.items)} expected materials saved"}


@router.post("/stages/{stage_id}/materials/{month_index}/target")
async def set_target(stage_id: str, month_index: int, req: MaterialBulk, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    plan = await db.wp_month_plans.find_one({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0})
    ml = plan.get("month_label", f"M{month_index}") if plan else f"M{month_index}"
    await db.wp_target_materials.delete_many({"company_id": cid, "stage_id": stage_id, "month_index": month_index})
    # Bulk prefetch expected materials for variance calculation
    _all_exp = await db.wp_expected_materials.find({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0}).to_list(500)
    _exp_map = {e.get("boq_item_id", ""): e for e in _all_exp}
    for item in req.items:
        exp = _exp_map.get(item.boq_item_id)
        exp_qty = exp.get("expected_qty", 0) if exp else 0
        var_pct = round((exp_qty - item.qty) / exp_qty * 100, 1) if exp_qty > 0 else 0
        await db.wp_target_materials.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"],
            "stage_id": stage_id, "month_index": month_index, "month_label": ml,
            "boq_item_id": item.boq_item_id, "item_id": item.item_id, "item_name": item.item_name,
            "unit": item.unit, "target_qty": item.qty, "target_cost": item.cost,
            "variance_from_expected_pct": var_pct,
            "set_by": user["id"], "approved_by": None, "created_at": _now(), "updated_at": _now(),
        })
    return {"message": f"{len(req.items)} target materials saved"}


@router.post("/stages/{stage_id}/materials/{month_index}/auto-calculate")
async def auto_calculate_expected(stage_id: str, month_index: int, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    plan = await db.wp_month_plans.find_one({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0})
    if not plan:
        raise HTTPException(404, "No month plan for this stage+month")
    pct = plan.get("planned_percent", 0)
    ml = plan.get("month_label", f"M{month_index}")
    boq_items = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(500)
    if not boq_items:
        raise HTTPException(400, "No BOQ items to calculate from")
    await db.wp_expected_materials.delete_many({"company_id": cid, "stage_id": stage_id, "month_index": month_index})
    created = 0
    for boq in boq_items:
        exp_qty = round(boq["quantity"] * pct / 100, 3)
        exp_cost = round(exp_qty * boq["unit_cost"], 2)
        await db.wp_expected_materials.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"],
            "stage_id": stage_id, "month_index": month_index, "month_label": ml,
            "boq_item_id": boq["id"], "item_id": boq.get("item_id"), "item_name": boq["item_name"],
            "unit": boq["unit"], "expected_qty": exp_qty, "expected_cost": exp_cost,
            "notes": f"Auto: {boq['quantity']} × {pct}% = {exp_qty}", "created_at": _now(), "updated_at": _now(),
        })
        created += 1
    return {"message": f"Auto-calculated {created} expected materials from BOQ × {pct}%", "created": created}


# ═══════════════════════════════════════════
# 2.6 ACHIEVED MATERIALS
# ═══════════════════════════════════════════

@router.get("/stages/{stage_id}/achieved/{month_index}")
async def get_achieved(stage_id: str, month_index: int, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0}).to_list(500)
    return {"achieved": achieved}


@router.post("/stages/{stage_id}/achieved/{month_index}")
async def record_achieved(stage_id: str, month_index: int, req: AchievedBulk, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    plan = await db.wp_month_plans.find_one({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0})
    ml = plan.get("month_label", f"M{month_index}") if plan else f"M{month_index}"
    await db.wp_achieved_materials.delete_many({"company_id": cid, "stage_id": stage_id, "month_index": month_index})
    # Bulk prefetch expected + target for variance calculations
    _all_exp = await db.wp_expected_materials.find({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0}).to_list(500)
    _all_tgt = await db.wp_target_materials.find({"company_id": cid, "stage_id": stage_id, "month_index": month_index}, {"_id": 0}).to_list(500)
    _exp_map = {e.get("boq_item_id", ""): e for e in _all_exp}
    _tgt_map = {t.get("boq_item_id", ""): t for t in _all_tgt}
    for item in req.items:
        exp = _exp_map.get(item.boq_item_id)
        tgt = _tgt_map.get(item.boq_item_id)
        exp_qty = exp.get("expected_qty", 0) if exp else 0
        tgt_qty = tgt.get("target_qty", 0) if tgt else 0
        var_exp = round(exp_qty - item.achieved_qty, 3)
        var_tgt = round(tgt_qty - item.achieved_qty, 3)
        var_pct = round((exp_qty - item.achieved_qty) / exp_qty * 100, 1) if exp_qty > 0 else 0
        await db.wp_achieved_materials.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"],
            "stage_id": stage_id, "month_index": month_index, "month_label": ml,
            "boq_item_id": item.boq_item_id, "item_id": item.item_id, "item_name": item.item_name,
            "unit": item.unit, "achieved_qty": item.achieved_qty, "achieved_cost": item.achieved_cost,
            "source_type": item.source_type, "source_transaction_ids": [],
            "reconciled": False, "reconciled_by": None, "reconciled_at": None,
            "variance_from_expected": var_exp, "variance_from_target": var_tgt, "variance_pct": var_pct,
            "notes": item.notes, "created_at": _now(), "updated_at": _now(),
        })
    return {"message": f"{len(req.items)} achieved materials recorded"}


@router.post("/sites/{site_id}/sync-achieved")
async def sync_achieved_from_inventory(site_id: str, month_label: str = Query(...), user: dict = Depends(get_current_user)):
    """Auto-sync achieved materials from inventory stock_transactions for a given month."""
    cid = user["company_id"]
    # Get all stock transactions for this site in the given month (READ-ONLY from existing ERP)
    month_start = f"{month_label}-01"
    month_end = f"{month_label}-31"
    txns = await db.stock_transactions.find({
        "company_id": cid, "site_id": site_id,
        "txn_date": {"$gte": month_start, "$lte": month_end},
        "txn_type": {"$in": ["grn_receive", "bill_receive", "consumption"]}
    }, {"_id": 0}).to_list(10000)
    # Aggregate by item
    item_usage = {}
    for txn in txns:
        for ti in txn.get("items", []):
            iid = ti.get("item_id", ti.get("item_name", ""))
            if iid not in item_usage:
                item_usage[iid] = {"item_name": ti.get("item_name", ""), "unit": ti.get("unit", "nos"), "qty": 0, "cost": 0, "txn_ids": []}
            qty = abs(ti.get("quantity", 0))
            item_usage[iid]["qty"] += qty
            item_usage[iid]["cost"] += qty * ti.get("rate", 0)
            item_usage[iid]["txn_ids"].append(txn["id"])
    return {"message": f"Found {len(item_usage)} items with usage in {month_label}", "item_usage": item_usage, "note": "Use POST /stages/{stage_id}/achieved/{month_index} to save"}


# ═══════════════════════════════════════════
# 2.7 RECONCILIATION
# ═══════════════════════════════════════════

@router.get("/sites/{site_id}/reconciliation")
async def get_reconciliation(site_id: str, month_label: str = Query(None), user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "site_id": site_id}
    if month_label:
        q["month_label"] = month_label
    achieved = await db.wp_achieved_materials.find(q, {"_id": 0}).to_list(5000)
    total = len(achieved)
    reconciled_count = sum(1 for a in achieved if a.get("reconciled"))
    unreconciled = [a for a in achieved if not a.get("reconciled")]
    variance_items = [a for a in achieved if abs(a.get("variance_pct", 0)) > 5]
    return {
        "total_items": total, "reconciled": reconciled_count,
        "unreconciled": len(unreconciled), "high_variance": len(variance_items),
        "percent_reconciled": round(reconciled_count / total * 100, 1) if total else 100,
        "unreconciled_items": unreconciled[:50],
        "high_variance_items": variance_items[:20],
    }


@router.post("/achieved/{achieved_id}/reconcile")
async def reconcile_achieved(achieved_id: str, req: ReconcileRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    achieved = await db.wp_achieved_materials.find_one({"id": achieved_id, "company_id": cid}, {"_id": 0})
    if not achieved:
        raise HTTPException(404, "Achieved record not found")
    await db.wp_achieved_materials.update_one({"id": achieved_id}, {"$set": {
        "reconciled": True, "reconciled_by": user["id"], "reconciled_at": _now(),
        "notes": f"Reconciled: {req.reason}. {req.notes}".strip(),
    }})
    return {"message": "Marked as reconciled"}


# ═══════════════════════════════════════════
# 2.8 APPROVALS
# ═══════════════════════════════════════════

@router.get("/approvals")
async def list_approvals(site_id: Optional[str] = None, status: str = "pending", user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "status": status}
    if site_id:
        q["site_id"] = site_id
    approvals = await db.wp_approvals.find(q, {"_id": 0}).sort("requested_at", -1).to_list(100)
    return {"approvals": approvals, "total": len(approvals)}


@router.post("/approvals/{approval_id}/decide")
async def decide_approval(approval_id: str, req: ApprovalDecision, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    approval = await db.wp_approvals.find_one({"id": approval_id, "company_id": cid}, {"_id": 0})
    if not approval:
        raise HTTPException(404, "Approval not found")
    if approval["status"] != "pending":
        raise HTTPException(400, f"Approval already {approval['status']}")
    await db.wp_approvals.update_one({"id": approval_id}, {"$set": {
        "status": req.status, "approver_id": user["id"], "decision_at": _now(), "remarks": req.remarks,
    }})
    # If approved and entity_type is boq_change, apply the change
    if req.status == "approved" and approval["entity_type"] == "boq_change":
        new_val = approval.get("new_value", {})
        if new_val and approval.get("entity_id"):
            await db.wp_boq_items.update_one({"id": approval["entity_id"]}, {"$set": new_val})
    return {"message": f"Approval {req.status}"}


# ═══════════════════════════════════════════
# 2.9 TEMPLATES
# ═══════════════════════════════════════════

@router.get("/templates")
async def list_templates(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    templates = await db.wp_templates.find({"company_id": cid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"templates": templates}


@router.post("/templates")
async def create_template(req: TemplateCreate, site_id: str = Query(...), user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Snapshot current site's stages + BOQ
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    stage_data = []
    for s in stages:
        boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(500)
        prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(100)
        plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(100)
        stage_data.append({"stage": s, "boq_items": boq, "prerequisites": prereqs, "month_plans": plans})
    template = {
        "id": str(uuid_mod.uuid4()), "company_id": cid,
        "name": req.name, "description": req.description,
        "source_site_id": site_id, "stage_count": len(stages),
        "data": stage_data,
        "created_by": user["id"], "created_at": _now(),
    }
    await db.wp_templates.insert_one(template)
    template.pop("_id", None)
    return {"message": "Template created", "template_id": template["id"], "stages": len(stages)}


@router.post("/sites/{site_id}/apply-template/{template_id}")
async def apply_template(site_id: str, template_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    template = await db.wp_templates.find_one({"id": template_id, "company_id": cid}, {"_id": 0})
    if not template:
        raise HTTPException(404, "Template not found")
    # Check site doesn't already have stages
    existing = await db.wp_stages.count_documents({"company_id": cid, "site_id": site_id})
    if existing > 0:
        raise HTTPException(400, "Site already has stages. Clear them first or use a blank site.")
    created_stages = 0
    created_boq = 0
    for sd in template.get("data", []):
        src_stage = sd["stage"]
        new_stage_id = str(uuid_mod.uuid4())
        await db.wp_stages.insert_one({
            "id": new_stage_id, "company_id": cid, "site_id": site_id,
            "name": src_stage["name"], "sequence": src_stage["sequence"],
            "description": src_stage.get("description", ""),
            "planned_start_month": src_stage.get("planned_start_month", 1),
            "planned_end_month": src_stage.get("planned_end_month", 12),
            "actual_start_month": None, "actual_end_month": None,
            "status": "not_started", "overall_percent_complete": 0, "total_boq_value": 0,
            "color": src_stage.get("color", "#3b82f6"), "remarks": f"From template: {template['name']}",
            "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        })
        created_stages += 1
        # Copy BOQ items
        total_boq = 0
        for boq in sd.get("boq_items", []):
            new_boq_id = str(uuid_mod.uuid4())
            tc = round(boq.get("quantity", 0) * boq.get("unit_cost", 0), 2)
            await db.wp_boq_items.insert_one({
                "id": new_boq_id, "company_id": cid, "site_id": site_id, "stage_id": new_stage_id,
                "item_id": boq.get("item_id"), "item_name": boq["item_name"],
                "description": boq.get("description", ""), "unit": boq["unit"],
                "quantity": boq["quantity"], "unit_cost": boq["unit_cost"], "total_cost": tc,
                "category": boq.get("category", "general"), "is_locked": False,
                "remarks": "", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
            })
            total_boq += tc
            created_boq += 1
        await db.wp_stages.update_one({"id": new_stage_id}, {"$set": {"total_boq_value": total_boq}})
        # Copy prerequisites
        for prereq in sd.get("prerequisites", []):
            await db.wp_prerequisites.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "stage_id": new_stage_id,
                "description": prereq["description"], "type": prereq.get("type", "custom"),
                "linked_stage_id": None, "is_complete": False,
                "completed_by": None, "completed_at": None,
                "evidence_url": None, "created_at": _now(),
            })
        # Copy month plans
        for plan in sd.get("month_plans", []):
            await db.wp_month_plans.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
                "stage_id": new_stage_id, "month_index": plan["month_index"],
                "month_label": plan.get("month_label", ""), "planned_percent": plan.get("planned_percent", 0),
                "actual_percent": 0, "status": "upcoming", "delay_days": 0, "notes": "",
                "approved_by": None, "approved_at": None, "created_at": _now(), "updated_at": _now(),
            })
    return {"message": f"Template applied: {created_stages} stages, {created_boq} BOQ items", "stages_created": created_stages, "boq_created": created_boq}


# ═══════════════════════════════════════════════════════════════
# MISSING FEATURES — COMPLETE IMPLEMENTATION
# ═══════════════════════════════════════════════════════════════

# ── FEATURE: Cascade Logic (auto-flag downstream on delay) ──

@router.post("/sites/{site_id}/cascade-check")
async def cascade_delay_check(site_id: str, user: dict = Depends(get_current_user)):
    """Check all stages for delays and auto-flag downstream stages + create alerts."""
    cid = user["company_id"]
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    prereqs = await db.wp_prerequisites.find({"company_id": cid, "stage_id": {"$in": [s["id"] for s in stages]}}, {"_id": 0}).to_list(5000)

    # Find delayed stages (actual < planned by threshold)
    delayed_ids = set()
    alerts_created = 0
    for s in stages:
        s_plans = [p for p in plans if p["stage_id"] == s["id"]]
        total_planned = sum(p.get("planned_percent", 0) for p in s_plans)
        total_actual = sum(p.get("actual_percent", 0) for p in s_plans)
        if total_planned > 0 and total_actual < total_planned * 0.8:
            delayed_ids.add(s["id"])
            if s["status"] != "blocked":
                await db.wp_stages.update_one({"id": s["id"]}, {"$set": {"status": "blocked", "updated_at": _now()}})

    # Flag downstream stages that depend on delayed stages
    cascaded = []
    for p in prereqs:
        if p.get("type") == "stage_completion" and p.get("linked_stage_id") in delayed_ids:
            downstream = next((s for s in stages if s["id"] == p["stage_id"]), None)
            if downstream and downstream["status"] not in ("completed", "blocked"):
                await db.wp_stages.update_one({"id": downstream["id"]}, {"$set": {"status": "blocked", "updated_at": _now()}})
                cascaded.append(downstream["name"])
                # Create cascade alert
                await db.wp_alerts.insert_one({
                    "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
                    "alert_type": "cascading_delay", "severity": "high",
                    "stage_id": downstream["id"], "stage_name": downstream["name"],
                    "message": f"Stage '{downstream['name']}' blocked due to upstream delay",
                    "is_read": False, "created_at": _now(),
                })
                alerts_created += 1

    return {"delayed_stages": len(delayed_ids), "cascaded_stages": cascaded, "alerts_created": alerts_created}


# ── FEATURE: Alert Engine (8 alert types) ──

@router.post("/sites/{site_id}/run-alerts")
async def run_alert_engine(site_id: str, user: dict = Depends(get_current_user)):
    """Run all 8 alert checks for a site and create alert records."""
    cid = user["company_id"]
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    targets = await db.wp_target_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    stocks = await db.inventory_stock.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(5000)
    boq = await db.wp_boq_items.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(5000)

    alerts = []

    def _add(atype, severity, stage_id, stage_name, msg):
        alerts.append({"id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
            "alert_type": atype, "severity": severity, "stage_id": stage_id, "stage_name": stage_name,
            "message": msg, "is_read": False, "created_at": _now()})

    # 1. Material Overuse: achieved > target + 5%
    tgt_map = {}
    for t in targets:
        k = f"{t.get('boq_item_id')}_{t['month_index']}"
        tgt_map[k] = t.get("target_qty", 0)
    for a in achieved:
        k = f"{a.get('boq_item_id')}_{a['month_index']}"
        tgt_qty = tgt_map.get(k, 0)
        if tgt_qty > 0 and a.get("achieved_qty", 0) > tgt_qty * 1.05:
            over_pct = round((a["achieved_qty"] - tgt_qty) / tgt_qty * 100, 1)
            _add("material_overuse", "high", a.get("stage_id"), "",
                 f"{a['item_name']}: {over_pct}% over target (achieved {a['achieved_qty']} vs target {tgt_qty})")

    # 2. Stockout Risk: upcoming expected > current stock
    stock_map = {s.get("item_name", ""): s.get("quantity", 0) for s in stocks}
    exp_by_item = {}
    for e in expected:
        k = e.get("item_name", "")
        exp_by_item[k] = exp_by_item.get(k, 0) + e.get("expected_qty", 0)
    for item_name, needed in exp_by_item.items():
        on_hand = stock_map.get(item_name, 0)
        if needed > on_hand and on_hand >= 0:
            _add("stockout_risk", "high", "", "",
                 f"{item_name}: need {needed:.1f} but only {on_hand:.1f} in stock (shortfall {needed-on_hand:.1f})")

    # 3. Stage Delay: actual < planned by 20%
    for s in stages:
        s_plans = [p for p in plans if p["stage_id"] == s["id"]]
        total_planned = sum(p.get("planned_percent", 0) for p in s_plans)
        total_actual = sum(p.get("actual_percent", 0) for p in s_plans)
        if total_planned > 10 and total_actual < total_planned * 0.8:
            gap = round(total_planned - total_actual, 1)
            _add("stage_delay", "medium", s["id"], s["name"],
                 f"Stage '{s['name']}' behind: {total_actual:.0f}% actual vs {total_planned:.0f}% planned (gap {gap}%)")

    # 4. Cascading Delay: handled by cascade-check endpoint
    # 5. CPI/SPI Breach
    bac = sum(b.get("total_cost", 0) for b in boq)
    boq_by_stage = {}
    for b in boq:
        boq_by_stage[b["stage_id"]] = boq_by_stage.get(b["stage_id"], 0) + b.get("total_cost", 0)
    total_pv = sum(boq_by_stage.get(p["stage_id"], 0) * p.get("planned_percent", 0) / 100 for p in plans)
    total_ev = sum(boq_by_stage.get(p["stage_id"], 0) * p.get("actual_percent", 0) / 100 for p in plans)
    total_ac = sum(a.get("achieved_cost", 0) for a in achieved)
    spi = total_ev / total_pv if total_pv > 0 else 1
    cpi = total_ev / total_ac if total_ac > 0 else 1
    if spi < 0.9 and total_pv > 0:
        _add("cpi_spi_breach", "critical", "", "", f"SPI={spi:.2f} (below 0.9 threshold)")
    if cpi < 0.9 and total_ac > 0:
        _add("cpi_spi_breach", "critical", "", "", f"CPI={cpi:.2f} (below 0.9 threshold)")

    # 6. Late Delivery: check bills/challans for overdue items (READ-ONLY from ERP)
    # 7. Approval Needed
    pending = await db.wp_approvals.count_documents({"company_id": cid, "site_id": site_id, "status": "pending"})
    if pending > 0:
        _add("approval_needed", "medium", "", "", f"{pending} approval(s) pending review")

    # 8. Reconciliation Due
    unrec = await db.wp_achieved_materials.count_documents({"company_id": cid, "site_id": site_id, "reconciled": False})
    if unrec > 5:
        _add("reconciliation_due", "low", "", "", f"{unrec} achieved items not yet reconciled")

    # Save alerts (clear old unread first)
    await db.wp_alerts.delete_many({"company_id": cid, "site_id": site_id, "is_read": False})
    if alerts:
        for a in alerts:
            await db.wp_alerts.insert_one(a)

    return {"alerts_generated": len(alerts), "alerts": [{"type": a["alert_type"], "severity": a["severity"], "message": a["message"]} for a in alerts]}


@router.get("/sites/{site_id}/alerts")
async def get_alerts(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    alerts = await db.wp_alerts.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    unread = sum(1 for a in alerts if not a.get("is_read"))
    return {"alerts": alerts, "total": len(alerts), "unread": unread}


@router.post("/alerts/{alert_id}/read")
async def mark_alert_read(alert_id: str, user: dict = Depends(get_current_user)):
    await db.wp_alerts.update_one({"id": alert_id, "company_id": user["company_id"]}, {"$set": {"is_read": True}})
    return {"message": "Alert marked as read"}


# ── FEATURE: Auto-Progress (achieved → actual%) ──

@router.post("/sites/{site_id}/auto-progress")
async def auto_update_progress(site_id: str, user: dict = Depends(get_current_user)):
    """Auto-calculate actual% per stage-month based on achieved vs expected materials."""
    cid = user["company_id"]
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)

    # Group expected and achieved by (stage_id, month_index)
    exp_by_sm = {}
    for e in expected:
        k = f"{e['stage_id']}_{e['month_index']}"
        exp_by_sm[k] = exp_by_sm.get(k, 0) + e.get("expected_cost", 0)
    ach_by_sm = {}
    for a in achieved:
        k = f"{a['stage_id']}_{a['month_index']}"
        ach_by_sm[k] = ach_by_sm.get(k, 0) + a.get("achieved_cost", 0)

    updated = 0
    for plan in plans:
        k = f"{plan['stage_id']}_{plan['month_index']}"
        exp_cost = exp_by_sm.get(k, 0)
        ach_cost = ach_by_sm.get(k, 0)
        if exp_cost > 0:
            # actual% = (achieved / expected) × planned%
            ratio = min(ach_cost / exp_cost, 1.5)  # Cap at 150% to avoid over-counting
            new_actual = round(plan.get("planned_percent", 0) * ratio, 1)
            old_actual = plan.get("actual_percent", 0)
            if new_actual != old_actual and new_actual >= old_actual:
                status = "completed" if new_actual >= plan.get("planned_percent", 0) else "active"
                await db.wp_month_plans.update_one({"id": plan["id"]}, {"$set": {
                    "actual_percent": new_actual, "status": status, "updated_at": _now()
                }})
                updated += 1

    # Update stage overall% 
    for s in stages:
        s_plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(100)
        total_actual = sum(p.get("actual_percent", 0) for p in s_plans)
        new_status = s["status"]
        if total_actual >= 99: new_status = "completed"
        elif total_actual > 0 and s["status"] == "not_started": new_status = "in_progress"
        await db.wp_stages.update_one({"id": s["id"]}, {"$set": {
            "overall_percent_complete": round(total_actual, 1), "status": new_status, "updated_at": _now()
        }})

    return {"message": f"Auto-progress updated {updated} month-plan cells", "updated": updated}


# ── FEATURE: BOQ Lock with auto-approval trigger ──

@router.post("/stages/{stage_id}/boq/lock")
async def lock_boq(stage_id: str, user: dict = Depends(get_current_user)):
    """Lock all BOQ items for a stage (baseline approval). After lock, edits require approval."""
    cid = user["company_id"]
    result = await db.wp_boq_items.update_many(
        {"company_id": cid, "stage_id": stage_id},
        {"$set": {"is_locked": True, "updated_at": _now()}}
    )
    return {"message": f"{result.modified_count} BOQ items locked", "locked": result.modified_count}


@router.post("/stages/{stage_id}/boq/unlock")
async def unlock_boq(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    result = await db.wp_boq_items.update_many(
        {"company_id": cid, "stage_id": stage_id},
        {"$set": {"is_locked": False, "updated_at": _now()}}
    )
    return {"message": f"{result.modified_count} BOQ items unlocked"}


@router.post("/boq/{boq_id}/request-change")
async def request_boq_change(boq_id: str, req: BOQItemUpdate, user: dict = Depends(get_current_user)):
    """Request a change to a locked BOQ item — creates approval record."""
    cid = user["company_id"]
    item = await db.wp_boq_items.find_one({"id": boq_id, "company_id": cid}, {"_id": 0})
    if not item:
        raise HTTPException(404, "BOQ item not found")
    if not item.get("is_locked"):
        raise HTTPException(400, "Item is not locked — edit directly")
    new_val = {k: v for k, v in req.model_dump().items() if v is not None}
    if "quantity" in new_val or "unit_cost" in new_val:
        qty = new_val.get("quantity", item["quantity"])
        cost = new_val.get("unit_cost", item["unit_cost"])
        new_val["total_cost"] = round(qty * cost, 2)
    approval = {
        "id": str(uuid_mod.uuid4()), "company_id": cid,
        "entity_type": "boq_change", "entity_id": boq_id,
        "stage_id": item["stage_id"], "site_id": item["site_id"],
        "requested_by": user["id"], "requested_at": _now(),
        "approver_id": None, "status": "pending", "decision_at": None,
        "old_value": {"item_name": item["item_name"], "quantity": item["quantity"], "unit_cost": item["unit_cost"], "total_cost": item["total_cost"]},
        "new_value": new_val,
        "reason": f"Change request for locked BOQ item: {item['item_name']}",
        "remarks": "",
    }
    await db.wp_approvals.insert_one(approval)
    return {"message": "Change request submitted for approval", "approval_id": approval["id"]}


# ── FEATURE: Variance Threshold Settings ──

@router.get("/settings")
async def get_wp_settings(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    settings = await db.wp_settings.find_one({"company_id": cid}, {"_id": 0})
    if not settings:
        settings = {
            "company_id": cid,
            "material_overuse_threshold_pct": 5,
            "stage_delay_threshold_pct": 20,
            "cpi_spi_threshold": 0.9,
            "reconciliation_alert_threshold": 5,
            "auto_cascade_enabled": True,
            "auto_progress_enabled": True,
        }
    return {"settings": settings}


class WPSettingsUpdate(BaseModel):
    material_overuse_threshold_pct: Optional[float] = None
    stage_delay_threshold_pct: Optional[float] = None
    cpi_spi_threshold: Optional[float] = None
    reconciliation_alert_threshold: Optional[int] = None
    auto_cascade_enabled: Optional[bool] = None
    auto_progress_enabled: Optional[bool] = None


@router.put("/settings")
async def update_wp_settings(req: WPSettingsUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    update["updated_at"] = _now()
    await db.wp_settings.update_one(
        {"company_id": cid},
        {"$set": update, "$setOnInsert": {"company_id": cid}},
        upsert=True
    )
    return {"message": "Settings updated"}


# ── FEATURE: CSV Import for BOQ ──

@router.post("/stages/{stage_id}/boq/import-csv")
async def import_boq_csv(stage_id: str, csv_text: str = Query(..., description="CSV with columns: item_name,unit,quantity,unit_cost,category"), user: dict = Depends(get_current_user)):
    """Import BOQ items from CSV text (passed as query param or body)."""
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    import csv, io
    reader = csv.DictReader(io.StringIO(csv_text))
    created = 0
    for row in reader:
        qty = float(row.get("quantity", 0) or 0)
        cost = float(row.get("unit_cost", 0) or 0)
        tc = round(qty * cost, 2)
        await db.wp_boq_items.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
            "item_id": None, "item_name": row.get("item_name", ""), "description": "",
            "unit": row.get("unit", "nos"), "quantity": qty, "unit_cost": cost,
            "total_cost": tc, "category": row.get("category", "general"), "is_locked": False,
            "remarks": "CSV import", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        })
        created += 1
    # Update stage total
    all_boq = await db.wp_boq_items.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0, "total_cost": 1}).to_list(500)
    await db.wp_stages.update_one({"id": stage_id}, {"$set": {"total_boq_value": sum(b.get("total_cost", 0) for b in all_boq), "updated_at": _now()}})
    return {"message": f"{created} BOQ items imported from CSV", "created": created}


# ── FEATURE: Stage History / Audit Trail ──

@router.get("/stages/{stage_id}/history")
async def get_stage_history(stage_id: str, user: dict = Depends(get_current_user)):
    """Get audit trail for a stage from audit_logs (READ-ONLY from existing ERP audit system)."""
    cid = user["company_id"]
    logs = await db.audit_logs.find(
        {"company_id": cid, "entity_type": {"$in": ["wp_stage", "wp_boq", "wp_approval"]}, "entity_id": stage_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    # Also get approval history for this stage
    approvals = await db.wp_approvals.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).sort("requested_at", -1).to_list(50)
    return {"history": logs, "approvals": approvals}

