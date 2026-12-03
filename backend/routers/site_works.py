"""Data Masters > Site Works (Subcontract S1, owner plan 2026-12-02): each site's own list of works (Foundation, Plinth,
1st Floor...). It grows any time; nothing is needed on day one. Every field except the name is optional. Old records keep
the name they were saved with; Delete keeps the record (status "deleted") and its History."""
import math
import re
import uuid
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db, get_current_user, require_permission
from master_changes import GONE, delete_master, in_use_map, live
from transaction_queries import assert_site_access, site_scope

router = APIRouter(prefix="/api/masters", tags=["Site Works"])
MAX_WORKS = 500
# What a measured quantity above the planned quantity does: warn (default), stop the entry, or nothing.
OVER_PLAN = Literal["warn", "block", "none"]
PUBLIC = {"_id": 0, "name_key": 0}


class SiteWorkBody(BaseModel):
    site_id: str
    name: str = Field(min_length=1, max_length=120)
    planned_qty: Optional[float] = None
    unit_id: Optional[str] = None
    note: Optional[str] = Field(None, max_length=500)
    over_plan: OVER_PLAN = "warn"


class SiteWorkEdit(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    planned_qty: Optional[float] = None
    unit_id: Optional[str] = None
    note: Optional[str] = Field(None, max_length=500)
    over_plan: Optional[OVER_PLAN] = None
    status: Optional[Literal["active", "inactive"]] = None


class ReorderBody(BaseModel):
    site_id: str
    ids: list[str] = Field(min_length=1, max_length=MAX_WORKS)


def now():
    return datetime.now(timezone.utc).isoformat()


def name_of(text):
    name = re.sub(r"\s+", " ", text or "").strip()
    if not name:
        raise HTTPException(400, "Work ka naam likhiye")
    return name


async def site_of(user, site_id, write=False):
    assert_site_access(user, site_id)
    site = await db.sites.find_one({"company_id": user["company_id"], "id": site_id, "status": GONE}, {"_id": 0, "id": 1, "name": 1, "status": 1})
    if not site:
        raise HTTPException(404, "Site not found")
    if write:
        from routers.site_lifecycle import guard_site_active
        guard_site_active(site)
    return site


async def unique(cid, site_id, name, exclude_id=None):
    query = {"company_id": cid, "site_id": site_id, "name_key": name.lower(), "status": GONE}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    same = await db.site_works.find_one(query, {"_id": 0, "name": 1})
    if same:
        raise HTTPException(409, f"Is site par '{same['name']}' Work pehle se hai")


async def plan_fields(cid, planned_qty, unit_id, before=None):
    """Planned quantity and its unit go together; both may stay empty. A unit already saved on the work stays usable even if it was deleted later."""
    if planned_qty is None and not unit_id:
        return {"planned_qty": None, "unit_id": None, "unit_symbol": None}
    if planned_qty is None or not unit_id:
        raise HTTPException(400, "Plan ki matra aur unit dono bhariye (ya dono khaali chhodiye)")
    if not math.isfinite(planned_qty) or planned_qty <= 0 or planned_qty > 1e9:
        raise HTTPException(400, "Plan ki matra 0 se zyada ho")
    kept = before and before.get("unit_id") == unit_id
    unit = {"id": unit_id, "symbol": before.get("unit_symbol")} if kept else await db.units.find_one({"company_id": cid, "id": unit_id, "status": GONE}, {"_id": 0, "id": 1, "symbol": 1})
    if not unit:
        raise HTTPException(400, "Unit not found")
    return {"planned_qty": round(planned_qty, 4), "unit_id": unit["id"], "unit_symbol": unit.get("symbol")}


async def with_units(cid, works):
    """Today's unit symbol (a renamed unit shows its new symbol); a deleted unit keeps the symbol saved with the work."""
    ids = list({w["unit_id"] for w in works if w.get("unit_id")})
    units = {u["id"]: u.get("symbol") for u in await db.units.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "symbol": 1}).to_list(len(ids))} if ids else {}
    return [{**w, "unit_symbol": units.get(w.get("unit_id")) or w.get("unit_symbol")} for w in works]


async def with_wp(cid, works):
    """The linked Work Programme stage: linked (same name), renamed (names differ now) or missing (stage deleted in Work Programme)."""
    ids = [w["wp_stage_id"] for w in works if w.get("wp_stage_id")]
    stages = {s["id"]: s["stage_name"] for s in await db.wp_stage.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "stage_name": 1}).to_list(len(ids))} if ids else {}
    def state(w):
        if not w.get("wp_stage_id"):
            return None
        name = stages.get(w["wp_stage_id"])
        return "missing" if name is None else "linked" if name_key(name) == name_key(w["name"]) else "renamed"
    return [{**w, "wp_stage_name": stages.get(w.get("wp_stage_id")), "wp_state": state(w)} for w in works]


def name_key(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


@router.get("/site-works/sites")
async def site_works_sites(user: dict = Depends(get_current_user)):
    """The sites this person may open, with how many works each has."""
    cid = user["company_id"]
    sites = await db.sites.find({"company_id": cid, **({"id": site_scope(user)["site_id"]} if site_scope(user) else {})},
                                {"_id": 0, "id": 1, "name": 1, "code": 1, "status": 1, "is_office": 1, "project_id": 1}).sort("name", 1).to_list(2000)
    counts = {r["_id"]: r["n"] for r in await db.site_works.aggregate([
        {"$match": {"company_id": cid, "status": GONE}}, {"$group": {"_id": "$site_id", "n": {"$sum": 1}}}]).to_list(None)}
    return {"sites": [{**s, "works": counts.get(s["id"], 0)} for s in sites if s.get("status") != "deleted"]}


@router.get("/site-works/in-use")
async def site_works_in_use(site_id: str, user: dict = Depends(get_current_user)):
    """This site's works that cannot be deleted now (a theka is on them), and why."""
    await site_of(user, site_id)
    return await in_use_map("site_works", "Site work", user["company_id"], {"site_id": site_id})


@router.get("/site-works")
async def list_site_works(site_id: str, user: dict = Depends(get_current_user)):
    site = await site_of(user, site_id)
    works = await db.site_works.find({"company_id": user["company_id"], "site_id": site_id, "status": GONE}, PUBLIC).sort([("seq_no", 1), ("name", 1)]).to_list(MAX_WORKS)
    return {"site": site, "works": await with_wp(user["company_id"], await with_units(user["company_id"], works))}


async def add_work(user, site_id, name, fields):
    """One new work at the end of the site's list (also used by the Work Programme import)."""
    cid = user["company_id"]
    await unique(cid, site_id, name)
    if await db.site_works.count_documents({"company_id": cid, "site_id": site_id, "status": GONE}) >= MAX_WORKS:
        raise HTTPException(409, f"Ek site par {MAX_WORKS} se zyada Works nahi")
    last = await db.site_works.find({"company_id": cid, "site_id": site_id}, {"_id": 0, "seq_no": 1}).sort("seq_no", -1).limit(1).to_list(1)
    stamp = now()
    work = {"id": str(uuid.uuid4()), "company_id": cid, "site_id": site_id, "name": name, "name_key": name.lower(),
            "seq_no": ((last[0].get("seq_no") or 0) if last else 0) + 1, "planned_qty": None, "unit_id": None, "unit_symbol": None,
            "note": None, "over_plan": "warn", "status": "active", "wp_stage_id": None, **fields,
            "created_by": user["id"], "created_by_name": user.get("name"), "created_at": stamp, "updated_at": stamp}
    await db.site_works.insert_one(dict(work))
    await create_audit_log(cid, "site_work", work["id"], "create", user["id"], user.get("name", ""), after_data=work)
    return {k: v for k, v in work.items() if k not in PUBLIC}


@router.post("/site-works")
async def create_site_work(body: SiteWorkBody, user: dict = Depends(require_permission("master_item"))):
    site = await site_of(user, body.site_id, write=True)
    name = name_of(body.name)
    work = await add_work(user, site["id"], name, {**await plan_fields(user["company_id"], body.planned_qty, body.unit_id),
                                                   "note": (body.note or "").strip() or None, "over_plan": body.over_plan})
    return {"message": f"Work '{name}' jud gaya", "work": work}


@router.put("/site-works/{work_id}")
async def update_site_work(work_id: str, body: SiteWorkEdit, user: dict = Depends(require_permission("master_item"))):
    cid = user["company_id"]
    before = await live("site_works", cid, work_id, "Site work")
    await site_of(user, before["site_id"], write=True)
    sent = body.model_fields_set
    change = {}
    if "name" in sent and body.name is not None:
        name = name_of(body.name)
        await unique(cid, before["site_id"], name, exclude_id=work_id)
        change.update(name=name, name_key=name.lower())
    if sent & {"planned_qty", "unit_id"}:
        change.update(await plan_fields(cid, body.planned_qty if "planned_qty" in sent else before.get("planned_qty"),
                                        body.unit_id if "unit_id" in sent else before.get("unit_id"), before))
    if "note" in sent:
        change["note"] = (body.note or "").strip() or None
    if body.over_plan:
        change["over_plan"] = body.over_plan
    if body.status:
        change["status"] = body.status
    if not change:
        return {"message": "Kuch nahi badla"}
    change["updated_at"] = now()
    await db.site_works.update_one({"company_id": cid, "id": work_id}, {"$set": change})
    await create_audit_log(cid, "site_work", work_id, "update", user["id"], user.get("name", ""), before_data=before, after_data={**before, **change})
    return {"message": "Work badal gaya · purane records apna naam rakhte hain"}


@router.post("/site-works/reorder")
async def reorder_site_works(body: ReorderBody, user: dict = Depends(require_permission("master_item"))):
    """New order of a site's works: the full list, top to bottom."""
    cid = user["company_id"]
    await site_of(user, body.site_id, write=True)
    ids = list(dict.fromkeys(body.ids))
    live_ids = {w["id"] for w in await db.site_works.find({"company_id": cid, "site_id": body.site_id, "status": GONE}, {"_id": 0, "id": 1}).to_list(MAX_WORKS)}
    if len(ids) != len(body.ids) or set(ids) != live_ids:
        raise HTTPException(409, "Kaamon ki list badal gayi hai; list dobara kholiye")
    stamp = now()
    for seq, work_id in enumerate(ids, start=1):
        await db.site_works.update_one({"company_id": cid, "id": work_id, "seq_no": {"$ne": seq}}, {"$set": {"seq_no": seq, "updated_at": stamp}})
    return {"message": "Kram save ho gaya"}


@router.delete("/site-works/{work_id}")
async def delete_site_work(work_id: str, user: dict = Depends(require_permission("master_item"))):
    work = await live("site_works", user["company_id"], work_id, "Site work")
    await site_of(user, work["site_id"], write=True)
    return await delete_master("site_works", "site_work", "Site work", user["company_id"], work_id, user)
