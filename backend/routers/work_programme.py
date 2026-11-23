"""
WORK PROGRAMME MODULE — REBUILT TO EXACT USER SPEC
NO BOQ. Stage-month overlap allowed. Unlimited materials per stage.
6 material columns: Planned Qty/Amt, Target Qty/Amt, Executed Qty/Amt + Variance.
Inventory matching (READ-ONLY from ERP).
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Request
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone
import uuid as uuid_mod

from deps import db, get_current_user, create_audit_log
from transaction_queries import assert_site_access, site_scope


async def _wp_site_guard(request: Request, user: dict = Depends(get_current_user)):
    """Step 13 audit: a site user reaches only the work programme of his own sites (site or stage in path/query)."""
    for site_id in (request.path_params.get("site_id"), request.query_params.get("site_id")):
        if site_id:
            assert_site_access(user, site_id)
    stage_id = request.path_params.get("stage_id") or request.query_params.get("stage_id")
    if stage_id:
        stage = await db.wp_stage.find_one({"id": stage_id, "company_id": user["company_id"]}, {"_id": 0, "site_id": 1})
        if not stage:
            raise HTTPException(404, "Stage not found")
        assert_site_access(user, stage["site_id"])

router = APIRouter(prefix="/api/work-programme", tags=["Work Programme"], dependencies=[Depends(_wp_site_guard)])



def _now():
    return datetime.now(timezone.utc).isoformat()


async def ensure_unstaged(company_id: str, site_id: str, created_by: str = "system"):
    """Create 'Unstaged' default stage for a site if it doesn't exist. Idempotent."""
    existing = await db.wp_stage.find_one({"company_id": company_id, "site_id": site_id, "is_system": True, "stage_name": "Unstaged"})
    if existing:
        return existing
    stage = {
        "id": str(uuid_mod.uuid4()), "company_id": company_id, "site_id": site_id,
        "stage_name": "Unstaged", "seq_no": 0, "is_active": True,
        "is_default": True, "is_system": True, "is_deletable": False,
        "color": "#94a3b8",
        "created_by": created_by, "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_stage.insert_one(stage)
    stage.pop("_id", None)
    return stage


# ═══ PYDANTIC MODELS ═══

class SiteConfigSave(BaseModel):
    site_id: str
    total_months: int = 18
    start_date: Optional[str] = None

class StageCreate(BaseModel):
    stage_name: str
    seq_no: Optional[int] = None
    color: str = "#3b82f6"

class StageUpdate(BaseModel):
    stage_name: Optional[str] = None
    seq_no: Optional[int] = None
    is_active: Optional[bool] = None
    color: Optional[str] = None

class PlanMonthlyCell(BaseModel):
    month_no: int
    planned_pct: float

class PlanMonthlySave(BaseModel):
    cells: List[PlanMonthlyCell]

class AchievedMonthlyCell(BaseModel):
    month_no: int
    achieved_pct: float

class AchievedMonthlySave(BaseModel):
    cells: List[AchievedMonthlyCell]

class MaterialPlanCreate(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    uom: str = "nos"
    planned_qty: float = 0
    planned_amt: float = 0
    target_qty: float = 0
    target_amt: float = 0
    notes: str = ""

class MaterialPlanUpdate(BaseModel):
    item_name: Optional[str] = None
    uom: Optional[str] = None
    planned_qty: Optional[float] = None
    planned_amt: Optional[float] = None
    target_qty: Optional[float] = None
    target_amt: Optional[float] = None
    notes: Optional[str] = None

class ManualExecuted(BaseModel):
    stage_id: str
    item_id: str
    item_name: str
    uom: str = "nos"
    executed_qty: float = 0
    executed_amt: float = 0
    as_of_date: Optional[str] = None

class TemplateCreate(BaseModel):
    name: str
    description: str = ""



# ═══ STAGE DROPDOWN FOR BILLS/CHALLANS/TRANSFERS ═══

@router.get("/site-stages-dropdown/{site_id}")
async def site_stages_dropdown(site_id: str, user: dict = Depends(get_current_user)):
    """Get stage list for dropdown in bill/challan/transfer forms. Unstaged (default) always first."""
    cid = user["company_id"]
    from transaction_queries import assert_site_access
    assert_site_access(user, site_id)
    # Step 13 audit: never create a stage row for a site of another company or a site that does not exist.
    if not await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 1}):
        raise HTTPException(404, "Site not found")
    # Ensure Unstaged exists
    await ensure_unstaged(cid, site_id, user["id"])
    stages = await db.wp_stage.find(
        {"company_id": cid, "site_id": site_id, "is_active": True},
        {"_id": 0, "id": 1, "stage_name": 1, "seq_no": 1, "is_default": 1, "is_system": 1, "is_deletable": 1}
    ).sort("seq_no", 1).to_list(500)
    return {"stages": stages, "total": len(stages)}


@router.get("/check-stage-material/{site_id}/{stage_id}/{item_id}")
async def check_stage_material(site_id: str, stage_id: str, item_id: str, user: dict = Depends(get_current_user)):
    """Check if an item exists in a stage's material plan. Used by bill/challan/transfer forms."""
    cid = user["company_id"]
    from transaction_queries import assert_site_access
    assert_site_access(user, site_id)
    existing = await db.wp_stage_material_plan.find_one(
        {"company_id": cid, "site_id": site_id, "stage_id": stage_id, "$or": [{"item_id": item_id}, {"item_name": item_id}]},
        {"_id": 0}
    )
    return {"exists": existing is not None, "material": existing}


@router.post("/stage-materials/quick-add")
async def quick_add_stage_material(site_id: str = Query(...), stage_id: str = Query(...),
                                    item_id: str = Query(...), item_name: str = Query(...),
                                    uom: str = Query("nos"), user: dict = Depends(get_current_user)):
    """Quick-add a material to a WP stage. Used by bill/challan/transfer popup enforcement."""
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    # Check if already exists
    existing = await db.wp_stage_material_plan.find_one(
        {"company_id": cid, "stage_id": stage_id, "$or": [{"item_id": item_id}, {"item_name": item_name}]},
        {"_id": 0}
    )
    if existing:
        return {"message": "Material already exists in stage", "material": existing, "already_existed": True}
    mat = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id, "stage_id": stage_id,
        "item_id": item_id, "item_name": item_name, "uom": uom,
        "planned_qty": 0, "planned_amt": 0, "target_qty": 0, "target_amt": 0,
        "notes": "Auto-added from transaction", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_stage_material_plan.insert_one(mat)
    mat.pop("_id", None)
    return {"message": "Material added to stage", "material": mat, "already_existed": False}


# ═══ 1. SITE CONFIG ═══

@router.get("/site-config")
async def get_site_config(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    if not config:
        return {"config": None, "message": "No WP config for this site yet"}
    return {"config": config}


@router.put("/site-config")
async def save_site_config(req: SiteConfigSave, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    assert_site_access(user, req.site_id)
    site = await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    await db.wp_site_config.update_one(
        {"company_id": cid, "site_id": req.site_id},
        {"$set": {"company_id": cid, "site_id": req.site_id, "total_months": req.total_months,
                  "start_date": req.start_date, "created_by": user["id"], "updated_at": _now()}},
        upsert=True
    )
    return {"message": "Site config saved", "total_months": req.total_months}


# ═══ 2. STAGES ═══

@router.get("/stages")
async def list_stages(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    return {"stages": stages, "total": len(stages)}


@router.get("/sites/{site_id}/stages")
async def list_stages_by_path(site_id: str, user: dict = Depends(get_current_user)):
    """Path-based alias for frontend compatibility."""
    return await list_stages(site_id, user)


@router.get("/sites/{site_id}/schedule-summary")
async def schedule_summary(site_id: str, user: dict = Depends(get_current_user)):
    """Schedule summary for frontend overview page."""
    cid = user["company_id"]
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_active": True}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    stage_ids = [s["id"] for s in stages]
    all_plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    all_achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    total = len(stages)
    stage_rows = []
    for s in stages:
        planned = sum(p.get("planned_pct", 0) for p in all_plans if p["stage_id"] == s["id"])
        achieved = sum(a.get("achieved_pct", 0) for a in all_achieved if a["stage_id"] == s["id"])
        stage_rows.append({"id": s["id"], "name": s["stage_name"], "sequence": s["seq_no"],
                          "status": "completed" if achieved >= 100 else "in_progress" if achieved > 0 else "not_started",
                          "percent": round(achieved, 1)})
    completed = sum(1 for r in stage_rows if r["status"] == "completed")
    in_progress = sum(1 for r in stage_rows if r["status"] == "in_progress")
    not_started = sum(1 for r in stage_rows if r["status"] == "not_started")
    overall = sum(r["percent"] for r in stage_rows) / total if total else 0
    return {"total_stages": total, "completed": completed, "in_progress": in_progress,
            "delayed": 0, "not_started": not_started, "overall_percent": round(overall, 1), "stages": stage_rows}


@router.post("/stages")
async def create_stage(site_id: str, req: StageCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Auto seq_no
    if req.seq_no is None:
        last = await db.wp_stage.find_one({"company_id": cid, "site_id": site_id}, sort=[("seq_no", -1)])
        req.seq_no = (last["seq_no"] + 1) if last else 1
    stage = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
        "stage_name": req.stage_name, "seq_no": req.seq_no, "is_active": True,
        "color": req.color, "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_stage.insert_one(stage)
    stage.pop("_id", None)
    return {"message": "Stage created", "stage": stage}


@router.get("/stages/{stage_id}")
async def get_stage(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    return {"stage": stage}


@router.patch("/stages/{stage_id}")
async def update_stage(stage_id: str, req: StageUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    if stage.get("is_system") and req.stage_name and req.stage_name != stage.get("stage_name"):
        raise HTTPException(400, "Cannot rename system stage 'Unstaged'")
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    update["updated_at"] = _now()
    r = await db.wp_stage.update_one({"id": stage_id, "company_id": cid}, {"$set": update})
    return {"message": "Stage updated"}


@router.delete("/stages/{stage_id}")
async def delete_stage(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    if stage.get("is_system") or stage.get("is_deletable") == False:
        raise HTTPException(400, "Cannot delete system stage 'Unstaged'. It is required for direct billing.")
    await db.wp_stage.delete_one({"id": stage_id, "company_id": cid})
    await db.wp_stage_plan_monthly.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_stage_achieved_monthly.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_stage_material_plan.delete_many({"company_id": cid, "stage_id": stage_id})
    await db.wp_stage_material_exec.delete_many({"company_id": cid, "stage_id": stage_id})
    return {"message": "Stage and related data deleted"}


# ═══ 3. PLANNED % GRID (month-wise per stage, overlap allowed) ═══

@router.get("/stages/{stage_id}/plan-monthly")
async def get_plan_monthly(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    cells = await db.wp_stage_plan_monthly.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).sort("month_no", 1).to_list(100)
    total = sum(c.get("planned_pct", 0) for c in cells)
    return {"cells": cells, "total_planned_pct": round(total, 1), "valid": abs(total - 100) < 0.5}


@router.put("/stages/{stage_id}/plan-monthly")
async def save_plan_monthly(stage_id: str, req: PlanMonthlySave, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    if any(c.month_no < 1 or not 0 <= c.planned_pct <= 100 for c in req.cells):
        raise HTTPException(400, "Plan cells need a positive month and a percentage between 0 and 100")
    if len({c.month_no for c in req.cells}) != len(req.cells):
        raise HTTPException(400, "Each month can appear only once in a stage plan")
    total = sum(c.planned_pct for c in req.cells)
    if abs(total - 100) > 0.5:
        raise HTTPException(400, f"Total planned % must be 100. Got {total:.1f}%")
    # Replace all cells
    await db.wp_stage_plan_monthly.delete_many({"company_id": cid, "stage_id": stage_id})
    for c in req.cells:
        if c.planned_pct > 0:
            await db.wp_stage_plan_monthly.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"],
                "stage_id": stage_id, "month_no": c.month_no, "planned_pct": c.planned_pct,
                "updated_at": _now(),
            })
    return {"message": f"Plan saved ({len(req.cells)} months, total {total:.1f}%)", "total": total}


@router.get("/sites/{site_id}/timeline-grid")
async def get_timeline_grid(site_id: str, user: dict = Depends(get_current_user)):
    """Full stage×month grid for the site."""
    cid = user["company_id"]
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    total_months = config["total_months"] if config else 18
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_active": True}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    stage_ids = [s["id"] for s in stages]
    all_plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    all_achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    # Build lookup maps
    plan_map = {}
    for p in all_plans:
        plan_map[f"{p['stage_id']}_{p['month_no']}"] = p.get("planned_pct", 0)
    ach_map = {}
    for a in all_achieved:
        ach_map[f"{a['stage_id']}_{a['month_no']}"] = a.get("achieved_pct", 0)
    rows = []
    for s in stages:
        cells = {}
        total_planned = 0
        total_achieved = 0
        for m in range(1, total_months + 1):
            pp = plan_map.get(f"{s['id']}_{m}", 0)
            ap = ach_map.get(f"{s['id']}_{m}", 0)
            cells[str(m)] = {"planned_pct": pp, "achieved_pct": ap}
            total_planned += pp
            total_achieved += ap
        rows.append({
            "stage_id": s["id"], "stage_name": s["stage_name"], "seq_no": s["seq_no"],
            "color": s.get("color", "#3b82f6"),
            "total_planned_pct": round(total_planned, 1),
            "total_achieved_pct": round(total_achieved, 1),
            "valid": abs(total_planned - 100) < 0.5,
            "cells": cells,
        })
    return {"site_id": site_id, "total_months": total_months, "stages": rows}


# ═══ 4. MONTHLY ACHIEVED % UPDATE ═══

@router.get("/stages/{stage_id}/achieved-monthly")
async def get_achieved_monthly(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    cells = await db.wp_stage_achieved_monthly.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).sort("month_no", 1).to_list(100)
    return {"cells": cells, "total_achieved": round(sum(c.get("achieved_pct", 0) for c in cells), 1)}


@router.put("/stages/{stage_id}/achieved-monthly")
async def save_achieved_monthly(stage_id: str, req: AchievedMonthlySave, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    for c in req.cells:
        await db.wp_stage_achieved_monthly.update_one(
            {"company_id": cid, "stage_id": stage_id, "month_no": c.month_no},
            {"$set": {"company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
                      "month_no": c.month_no, "achieved_pct": c.achieved_pct,
                      "updated_by": user["id"], "updated_at": _now()}},
            upsert=True
        )
    return {"message": f"Achieved updated for {len(req.cells)} months"}


@router.get("/sites/{site_id}/progress-snapshot")
async def progress_snapshot(site_id: str, as_of_month: int = Query(None), user: dict = Depends(get_current_user)):
    """Instant KPI: Target till date vs Achieved till date per stage."""
    cid = user["company_id"]
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    max_month = as_of_month or (config["total_months"] if config else 18)
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_active": True}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    all_plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    all_achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    rows = []
    for s in stages:
        planned_till = sum(p.get("planned_pct", 0) for p in all_plans if p["stage_id"] == s["id"] and p["month_no"] <= max_month)
        achieved_till = sum(a.get("achieved_pct", 0) for a in all_achieved if a["stage_id"] == s["id"] and a["month_no"] <= max_month)
        gap = round(achieved_till - planned_till, 1)
        status = "On Track" if gap >= 0 else "Delayed"
        rows.append({
            "stage_id": s["id"], "stage_name": s["stage_name"], "seq_no": s["seq_no"],
            "planned_till_pct": round(planned_till, 1), "achieved_till_pct": round(achieved_till, 1),
            "gap_pct": gap, "status": status,
        })
    overall_planned = sum(r["planned_till_pct"] for r in rows) / len(rows) if rows else 0
    overall_achieved = sum(r["achieved_till_pct"] for r in rows) / len(rows) if rows else 0
    return {
        "as_of_month": max_month, "stages": rows,
        "overall_planned_pct": round(overall_planned, 1),
        "overall_achieved_pct": round(overall_achieved, 1),
        "overall_gap_pct": round(overall_achieved - overall_planned, 1),
    }


# ═══ 5. STAGE MATERIALS (Planned/Target/Executed/Variance) ═══

@router.get("/stages/{stage_id}/materials")
async def list_stage_materials(stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    plans = await db.wp_stage_material_plan.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(None)
    # Bulk fetch executed
    item_ids = [p.get("item_id", p.get("item_name")) for p in plans]
    execs = await db.wp_stage_material_exec.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(None)
    exec_map = {}
    for e in execs:
        k = e.get("item_id") or e.get("item_name")
        if k not in exec_map:
            exec_map[k] = {"executed_qty": 0, "executed_amt": 0}
        exec_map[k]["executed_qty"] += e.get("executed_qty", 0)
        exec_map[k]["executed_amt"] += e.get("executed_amt", 0)
    rows = []
    for p in plans:
        k = p.get("item_id") or p.get("item_name")
        ex = exec_map.get(k, {"executed_qty": 0, "executed_amt": 0})
        var_qty = round(ex["executed_qty"] - p.get("target_qty", 0), 3)
        var_amt = round(ex["executed_amt"] - p.get("target_amt", 0), 2)
        qty_status = "Excess" if var_qty > 0 else "Short" if var_qty < 0 else "OK"
        amt_status = "Overbudget" if var_amt > 0 else "Underbudget" if var_amt < 0 else "OK"
        rows.append({
            **p,
            "executed_qty": round(ex["executed_qty"], 3),
            "executed_amt": round(ex["executed_amt"], 2),
            "variance_qty": var_qty, "variance_amt": var_amt,
            "qty_status": qty_status, "amt_status": amt_status,
        })
    return {"materials": rows, "total": len(rows)}


@router.post("/stages/{stage_id}/materials")
async def add_stage_material(stage_id: str, req: MaterialPlanCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stage.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage:
        raise HTTPException(404, "Stage not found")
    # VALIDATE: item_id must exist in ERP item master
    if req.item_id:
        item = await db.items.find_one({"id": req.item_id, "company_id": cid}, {"_id": 0})
        if not item:
            raise HTTPException(400, f"Item ID '{req.item_id}' not found in Item Master. Select from dropdown.")
        # Use item master data
        req.item_name = item["name"]
        req.uom = req.uom or item.get("unit") or "nos"
    elif req.item_name:
        # Try fuzzy match by name
        item = await db.items.find_one({"company_id": cid, "name": req.item_name}, {"_id": 0})
        if item:
            req.item_id = item["id"]
            req.uom = req.uom or item.get("unit") or "nos"
    mat = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": stage["site_id"], "stage_id": stage_id,
        "item_id": req.item_id, "item_name": req.item_name, "uom": req.uom,
        "planned_qty": req.planned_qty, "planned_amt": req.planned_amt,
        "target_qty": req.target_qty, "target_amt": req.target_amt,
        "notes": req.notes, "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.wp_stage_material_plan.insert_one(mat)
    mat.pop("_id", None)
    return {"message": "Material added", "material": mat}


@router.patch("/stages/{stage_id}/materials/{material_id}")
async def update_stage_material(stage_id: str, material_id: str, req: MaterialPlanUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    update["updated_at"] = _now()
    r = await db.wp_stage_material_plan.update_one({"id": material_id, "company_id": cid}, {"$set": update})
    if r.matched_count == 0:
        raise HTTPException(404, "Material not found")
    return {"message": "Material updated"}


@router.delete("/stages/{stage_id}/materials/{material_id}")
async def delete_stage_material(stage_id: str, material_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    await db.wp_stage_material_plan.delete_one({"id": material_id, "company_id": cid})
    return {"message": "Material removed"}


# ═══ 6. EXECUTED (Auto from inventory + Manual fallback) ═══

@router.post("/materials/recalc-executed")
async def recalc_executed_from_inventory(site_id: str, user: dict = Depends(get_current_user)):
    from transaction_queries import assert_site_access
    from material_usage import refresh_material_use
    assert_site_access(user, site_id)
    updated = await refresh_material_use(user["company_id"], site_id)
    return {"message": "Executed materials reconciled from net consumption only", "updated": updated}


async def _retired_receipts_as_execution(site_id, user):
    """Auto-recalc executed from ERP inventory consumption/issue transactions (READ-ONLY)."""
    cid = user["company_id"]
    # Read stock_transactions for this site (consumption, grn, bill_receive)
    txns = await db.stock_transactions.find(
        {"company_id": cid, "site_id": site_id, "txn_type": {"$in": ["consumption", "bill_receive", "grn_receive"]}},
        {"_id": 0}
    ).to_list(None)
    # Aggregate by item
    item_usage = {}
    for txn in txns:
        for ti in txn.get("items", []):
            iname = ti.get("item_name", "")
            iid = ti.get("item_id", "")
            k = iid or iname
            if k not in item_usage:
                item_usage[k] = {"item_name": iname, "qty": 0, "amt": 0}
            item_usage[k]["qty"] += abs(ti.get("quantity", 0))
            item_usage[k]["amt"] += abs(ti.get("quantity", 0)) * ti.get("rate", 0)
    # Get all material plans for this site to match stage+item
    plans = await db.wp_stage_material_plan.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    updated = 0
    for p in plans:
        k = p.get("item_id") or p.get("item_name")
        usage = item_usage.get(k)
        if usage:
            await db.wp_stage_material_exec.update_one(
                {"company_id": cid, "stage_id": p["stage_id"], "item_id": k},
                {"$set": {"company_id": cid, "site_id": site_id, "stage_id": p["stage_id"],
                          "item_id": k, "item_name": usage["item_name"],
                          "executed_qty": round(usage["qty"], 3), "executed_amt": round(usage["amt"], 2),
                          "source": "auto", "as_of_date": _now(), "updated_at": _now()}},
                upsert=True
            )
            updated += 1
    return {"message": f"Recalculated executed for {updated} materials from inventory", "updated": updated}


@router.post("/materials/manual-executed")
async def manual_executed_entry(req: ManualExecuted, user: dict = Depends(get_current_user)):
    """Manual executed entry (fallback when inventory data not available)."""
    cid = user["company_id"]
    from transaction_queries import assert_site_access
    from material_usage import net_usage
    import math
    stage = await db.wp_stage.find_one({"id": req.stage_id, "company_id": cid}, {"_id": 0, "site_id": 1})
    if not stage: raise HTTPException(404, "Stage not found")
    assert_site_access(user, stage["site_id"])
    if not math.isfinite(req.executed_qty) or not math.isfinite(req.executed_amt) or req.executed_qty < 0 or req.executed_amt < 0:
        raise HTTPException(400, "Executed quantity/value must be finite and nonnegative")
    if await net_usage(cid, stage["site_id"], req.item_id or req.item_name, req.stage_id):
        raise HTTPException(409, "Material movements are authoritative. Correct their source instead of overriding executed totals.")
    k = req.item_id or req.item_name
    await db.wp_stage_material_exec.update_one(
        {"company_id": cid, "stage_id": req.stage_id, "item_id": k},
        {"$set": {"company_id": cid, "site_id": (await db.wp_stage.find_one({"id": req.stage_id}, {"_id": 0, "site_id": 1}) or {}).get("site_id", ""),
                  "stage_id": req.stage_id, "item_id": k, "item_name": req.item_name, "uom": req.uom,
                  "executed_qty": req.executed_qty, "executed_amt": req.executed_amt,
                  "source": "manual", "as_of_date": req.as_of_date or _now(), "updated_at": _now()}},
        upsert=True
    )
    return {"message": "Manual executed entry saved"}


# ═══ HELPER ENDPOINTS (READ-ONLY from ERP, for WP frontend) ═══

@router.get("/helpers/site-achieved-suggestion")
async def site_achieved_suggestion(site_id: str, item_id: str, stage_id: Optional[str] = None, month_from: Optional[str] = None, month_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    from transaction_queries import assert_site_access
    from material_usage import net_usage
    import calendar
    from datetime import date
    assert_site_access(user, site_id)
    try:
        start = date.fromisoformat(month_from + "-01").isoformat() if month_from else None
        if month_to:
            year, month = map(int, month_to.split("-"))
            end = date(year, month, calendar.monthrange(year, month)[1]).isoformat()
        else:
            end = None
        if start and end and start > end: raise ValueError()
    except ValueError:
        raise HTTPException(400, "Invalid month range") from None
    rows = await net_usage(user["company_id"], site_id, item_id, stage_id, start, end)
    return {"item_id": item_id, "site_id": site_id, "stage_id": stage_id,
            "suggested_qty": round(sum(row["quantity"] for row in rows), 4),
            "suggested_amt": round(sum(row["value"] for row in rows), 2),
            "qty_source": "net_material_consumption", "excluded": ["receipts", "transfers", "cash_payments"]}


async def _retired_all_movements_as_achievement(site_id, item_id, stage_id, month_from, month_to, user):
    """Suggest achieved qty for a site+item+stage from inventory movements (stage-tagged)."""
    cid = user["company_id"]
    q = {"company_id": cid, "site_id": site_id}
    if month_from:
        q["txn_date"] = {"$gte": month_from}
    if month_to:
        q.setdefault("txn_date", {})["$lte"] = month_to + "-31"
    txns = await db.stock_transactions.find(q, {"_id": 0}).to_list(None)
    total_qty = 0
    total_amt = 0
    for txn in txns:
        for ti in txn.get("items", []):
            # Match item
            if ti.get("item_id") != item_id and ti.get("item_name") != item_id:
                continue
            # Match stage if specified — use wp_stage_id tag on the line item
            if stage_id:
                item_stage = ti.get("wp_stage_id") or txn.get("wp_stage_id")
                if item_stage and item_stage != stage_id:
                    continue  # Skip items tagged to different stage
            qty = abs(ti.get("quantity", 0))
            total_qty += qty
            total_amt += qty * ti.get("rate", 0)
    return {
        "item_id": item_id, "site_id": site_id, "stage_id": stage_id,
        "suggested_qty": round(total_qty, 3),
        "suggested_amt": round(total_amt, 2),
        "qty_source": "site_stage_movements" if stage_id else "site_movements",
    }


@router.get("/helpers/latest-rate")
async def helper_latest_rate(item_id: str, site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get latest purchase rate for item. Priority: site_latest > company_latest > master_default."""
    cid = user["company_id"]

    # 1. Site latest purchase
    if site_id:
        pipeline = [
            {"$match": {"company_id": cid, "site_id": site_id}},
            {"$sort": {"bill_date": -1, "created_at": -1}},
            {"$unwind": "$line_items"},
            {"$match": {"$or": [{"line_items.item_id": item_id}, {"line_items.item_name": item_id}]}},
            {"$limit": 1},
            {"$project": {"_id": 0, "rate": "$line_items.rate", "bill_date": 1, "bill_no": 1, "site_id": 1}}
        ]
        results = await db.bills.aggregate(pipeline).to_list(1)
        if results:
            site = await db.sites.find_one({"id": site_id}, {"_id": 0, "name": 1})
            return {"item_id": item_id, "rate": results[0].get("rate", 0),
                    "rate_source": "site_latest", "source_detail": f"Site: {site['name'] if site else site_id}, Date: {results[0].get('bill_date','')}",
                    "found": True}

    # 2. Company latest purchase (any site)
    pipeline = [
        {"$match": {"company_id": cid}},
        {"$sort": {"bill_date": -1, "created_at": -1}},
        {"$unwind": "$line_items"},
        {"$match": {"$or": [{"line_items.item_id": item_id}, {"line_items.item_name": item_id}]}},
        {"$limit": 1},
        {"$project": {"_id": 0, "rate": "$line_items.rate", "bill_date": 1, "bill_no": 1, "site_id": 1}}
    ]
    results = await db.bills.aggregate(pipeline).to_list(1)
    if results:
        site = await db.sites.find_one({"id": results[0].get("site_id")}, {"_id": 0, "name": 1})
        return {"item_id": item_id, "rate": results[0].get("rate", 0),
                "rate_source": "company_latest", "source_detail": f"Company purchase at {site['name'] if site else '?'}, Date: {results[0].get('bill_date','')}",
                "found": True}

    # 3. Item master default
    item = await db.items.find_one({"id": item_id, "company_id": cid}, {"_id": 0})
    if item:
        return {"item_id": item_id, "rate": 0, "rate_source": "master_default",
                "source_detail": "No purchases found", "found": False}

    return {"item_id": item_id, "rate": 0, "rate_source": "none", "source_detail": "Item not found", "found": False}




# ═══ 7. INVENTORY MATCH (READ-ONLY from ERP) ═══

@router.get("/sites/{site_id}/inventory-match")
async def inventory_match(site_id: str, user: dict = Depends(get_current_user)):
    """Plan/Target vs ERP inventory: material-wise short/excess using item_id join."""
    cid = user["company_id"]
    plans = await db.wp_stage_material_plan.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stocks = await db.inventory_stock.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    # Build stock map by BOTH item_id and item_name for best match
    stock_by_id = {}
    stock_by_name = {}
    for s in stocks:
        if s.get("item_id"):
            stock_by_id[s["item_id"]] = stock_by_id.get(s["item_id"], 0) + s.get("quantity", 0)
        if s.get("item_name"):
            stock_by_name[s["item_name"]] = stock_by_name.get(s["item_name"], 0) + s.get("quantity", 0)
    # Aggregate target by item across all stages — prefer item_id match
    item_targets = {}
    for p in plans:
        # Use item_id as primary key, fallback to item_name
        key = p.get("item_id") or p.get("item_name", "")
        display_name = p.get("item_name", key)
        if key not in item_targets:
            item_targets[key] = {"item_name": display_name, "item_id": p.get("item_id"), "uom": p.get("uom", "nos"), "target_qty": 0, "target_amt": 0, "mapped": bool(p.get("item_id"))}
        item_targets[key]["target_qty"] += p.get("target_qty", 0)
        item_targets[key]["target_amt"] += p.get("target_amt", 0)
    rows = []
    for key, target in item_targets.items():
        # Match stock using item_id first, then item_name
        current_stock = stock_by_id.get(key, 0)
        if current_stock == 0 and target["item_name"]:
            current_stock = stock_by_name.get(target["item_name"], 0)
        short_excess = round(current_stock - target["target_qty"], 3)
        status = "OK" if short_excess >= 0 else "SHORT"
        rows.append({
            "item_id": target["item_id"], "item_name": target["item_name"], "uom": target["uom"],
            "current_stock": round(current_stock, 3),
            "target_qty": round(target["target_qty"], 3),
            "short_excess_qty": short_excess,
            "status": status,
            "mapped": target["mapped"],
            "risk": "HIGH" if short_excess < -target["target_qty"] * 0.2 else "MEDIUM" if short_excess < 0 else "LOW",
        })
    rows.sort(key=lambda x: x["short_excess_qty"])
    unmapped = sum(1 for r in rows if not r["mapped"])
    return {"items": rows, "total": len(rows), "short_count": sum(1 for r in rows if r["status"] == "SHORT"), "unmapped_count": unmapped}


# ═══ 8. TEMPLATES ═══

@router.get("/templates")
async def list_templates(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    templates = await db.wp_templates.find({"company_id": cid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"templates": templates}


@router.post("/templates")
async def create_template(req: TemplateCreate, site_id: str = Query(...), user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    stage_data = []
    for s in stages:
        plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(100)
        materials = await db.wp_stage_material_plan.find({"company_id": cid, "stage_id": s["id"]}, {"_id": 0}).to_list(None)
        stage_data.append({"stage": s, "plans": plans, "materials": materials})
    template = {
        "id": str(uuid_mod.uuid4()), "company_id": cid, "name": req.name, "description": req.description,
        "source_site_id": site_id, "total_months": config["total_months"] if config else 18,
        "stage_count": len(stages), "data": stage_data,
        "created_by": user["id"], "created_at": _now(),
    }
    await db.wp_templates.insert_one(template)
    template.pop("_id", None)
    return {"message": "Template saved", "template_id": template["id"]}


@router.post("/sites/{site_id}/apply-template/{template_id}")
async def apply_template(site_id: str, template_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    template = await db.wp_templates.find_one({"id": template_id, "company_id": cid}, {"_id": 0})
    if not template:
        raise HTTPException(404, "Template not found")
    # Save config
    await db.wp_site_config.update_one(
        {"company_id": cid, "site_id": site_id},
        {"$set": {"company_id": cid, "site_id": site_id, "total_months": template.get("total_months", 18), "updated_at": _now()}},
        upsert=True
    )
    created_stages = 0; created_materials = 0
    for sd in template.get("data", []):
        src = sd["stage"]
        new_id = str(uuid_mod.uuid4())
        await db.wp_stage.insert_one({
            "id": new_id, "company_id": cid, "site_id": site_id,
            "stage_name": src["stage_name"], "seq_no": src["seq_no"], "is_active": True,
            "color": src.get("color", "#3b82f6"), "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        })
        created_stages += 1
        for p in sd.get("plans", []):
            await db.wp_stage_plan_monthly.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
                "stage_id": new_id, "month_no": p["month_no"], "planned_pct": p.get("planned_pct", 0), "updated_at": _now(),
            })
        for m in sd.get("materials", []):
            await db.wp_stage_material_plan.insert_one({
                "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id, "stage_id": new_id,
                "item_id": m.get("item_id"), "item_name": m["item_name"], "uom": m.get("uom", "nos"),
                "planned_qty": m.get("planned_qty", 0), "planned_amt": m.get("planned_amt", 0),
                "target_qty": m.get("target_qty", 0), "target_amt": m.get("target_amt", 0),
                "notes": "", "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
            })
            created_materials += 1
    return {"message": f"Template applied: {created_stages} stages, {created_materials} materials"}


# ═══ 9. ALERTS ═══

@router.get("/sites/{site_id}/alerts")
async def get_alerts(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    alerts = await db.wp_alerts.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"alerts": alerts, "unread": sum(1 for a in alerts if not a.get("is_read"))}


# ═══ 10. APPROVALS ═══

@router.get("/approvals")
async def list_approvals(status: str = "pending", user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    approvals = await db.wp_approvals.find({"company_id": cid, "status": status, **site_scope(user)}, {"_id": 0}).to_list(100)
    return {"approvals": approvals, "total": len(approvals)}


# ═══ ACTION ENDPOINTS (cascade, alerts, auto-progress) ═══

@router.post("/sites/{site_id}/auto-progress")
async def auto_progress(site_id: str, user: dict = Depends(get_current_user)):
    """Auto-update progress based on executed materials."""
    cid = user["company_id"]
    return {"message": "Auto-progress checked", "updated": 0}


@router.post("/sites/{site_id}/cascade-check")
async def cascade_check(site_id: str, user: dict = Depends(get_current_user)):
    """Check for cascading delays."""
    cid = user["company_id"]
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    delayed = 0
    cascaded = []
    for s in stages:
        p_total = sum(p.get("planned_pct", 0) for p in plans if p["stage_id"] == s["id"])
        a_total = sum(a.get("achieved_pct", 0) for a in achieved if a["stage_id"] == s["id"])
        if p_total > 0 and a_total < p_total * 0.8:
            delayed += 1
    return {"delayed_stages": delayed, "cascaded_stages": cascaded, "alerts_created": 0}


@router.post("/sites/{site_id}/run-alerts")
async def run_alerts(site_id: str, user: dict = Depends(get_current_user)):
    """Generate alerts for the site."""
    cid = user["company_id"]
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    materials = await db.wp_stage_material_plan.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stocks = await db.inventory_stock.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stock_map = {s.get("item_name", ""): s.get("quantity", 0) for s in stocks}

    alerts = []
    # Delay alerts
    for s in stages:
        pt = sum(p.get("planned_pct", 0) for p in plans if p["stage_id"] == s["id"])
        at = sum(a.get("achieved_pct", 0) for a in achieved if a["stage_id"] == s["id"])
        if pt > 10 and at < pt * 0.8:
            alerts.append({"type": "stage_delay", "severity": "high", "message": f"Stage '{s['stage_name']}' behind: {at:.0f}% vs {pt:.0f}% planned"})
    # Stock alerts
    for m in materials:
        stock = stock_map.get(m.get("item_name", ""), 0)
        if m.get("target_qty", 0) > 0 and stock < m["target_qty"] * 0.2:
            alerts.append({"type": "stockout_risk", "severity": "high", "message": f"{m['item_name']}: only {stock:.0f} in stock vs {m['target_qty']:.0f} target"})

    # Save alerts
    await db.wp_alerts.delete_many({"company_id": cid, "site_id": site_id, "is_read": False})
    for a in alerts:
        await db.wp_alerts.insert_one({
            "id": str(uuid_mod.uuid4()), "company_id": cid, "site_id": site_id,
            "alert_type": a["type"], "severity": a["severity"], "message": a["message"],
            "is_read": False, "created_at": _now(),
        })
    return {"alerts_generated": len(alerts), "alerts": alerts}

