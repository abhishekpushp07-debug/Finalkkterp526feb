"""Site Works <-> Work Programme stages (Subcontract S2, owner rule 2026-12-02): copy either way, linked, never a duplicate.
A stage and a work are one thing when linked (site_works.wp_stage_id) or when they carry the same name on the same site.
Nothing is renamed or deleted on either side; a Work Programme stage is only made by Work Programme's own create_stage."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from access_control.source_checks import require_source
from deps import create_audit_log, db, get_current_user, require_permission
from master_changes import GONE
from routers.site_works import MAX_WORKS, add_work, name_key, now, site_of

router = APIRouter(prefix="/api/masters", tags=["Site Works"])
WP_VIEW, WP_CREATE = "operations.work_programme.view", "operations.work_programme.create"


class SyncBody(BaseModel):
    site_id: str
    ids: list[str] = Field(min_length=1, max_length=MAX_WORKS)


class UnlinkBody(BaseModel):
    reason: str = Field(default="", max_length=300)   # length checked after spaces are folded: one 400 for every too-short reason


async def sides(cid, site_id):
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_system": {"$ne": True}},
                                    {"_id": 0, "id": 1, "stage_name": 1, "seq_no": 1, "is_active": 1}).sort("seq_no", 1).to_list(500)
    works = await db.site_works.find({"company_id": cid, "site_id": site_id, "status": GONE},
                                     {"_id": 0, "id": 1, "name": 1, "wp_stage_id": 1, "status": 1, "seq_no": 1}).sort("seq_no", 1).to_list(MAX_WORKS)
    return stages, works


def plan(stages, works):
    """What a copy would do, row by row: create, link (same name already there), linked (nothing to do) or skip (with why)."""
    by_stage = {s["id"]: s for s in stages}
    stage_named, work_named = {}, {}
    for s in stages:
        stage_named.setdefault(name_key(s["stage_name"]), s)
    for w in works:
        work_named.setdefault(name_key(w["name"]), w)
    linked = {w["wp_stage_id"]: w for w in works if w.get("wp_stage_id") in by_stage}
    taken_works, new_names, from_wp = {w["id"] for w in linked.values()}, set(), []
    for s in stages:      # one work per stage: a second stage of the same name never re-links or doubles a work
        key, same = name_key(s["stage_name"]), work_named.get(name_key(s["stage_name"]))
        if s["id"] in linked:
            row = {"action": "linked", "with_id": linked[s["id"]]["id"], "with_name": linked[s["id"]]["name"]}
        elif same and same["id"] not in taken_works:
            row = {"action": "link", "with_id": same["id"], "with_name": same["name"]}
            taken_works.add(same["id"])
        elif same:
            row = {"action": "skip", "why": f"'{same['name']}' Work doosre stage se juda hai"}
        elif key in new_names:
            row = {"action": "skip", "why": "Isi naam ka doosra stage upar hai; ek hi Work banega"}
        else:
            row = {"action": "create"}
            new_names.add(key)
        from_wp.append({"id": s["id"], "name": s["stage_name"], "active": s.get("is_active", True) is not False, **row})
    taken_stages, to_wp = set(linked), []
    for w in works:
        same = stage_named.get(name_key(w["name"]))
        if w.get("wp_stage_id") in by_stage:
            row = {"action": "linked", "with_id": w["wp_stage_id"], "with_name": by_stage[w["wp_stage_id"]]["stage_name"]}
        elif w.get("status") != "active":
            row = {"action": "skip", "why": "Work band hai"}
        elif same and same["id"] not in taken_stages:
            row = {"action": "link", "with_id": same["id"], "with_name": same["stage_name"]}
            taken_stages.add(same["id"])
        elif same:
            row = {"action": "skip", "why": f"Work Programme me '{same['stage_name']}' doosre Work se juda hai"}
        else:
            row = {"action": "create"}
        to_wp.append({"id": w["id"], "name": w["name"], **row})
    return {"from_wp": from_wp, "to_wp": to_wp}


async def link(user, work_id, stage_id):
    cid = user["company_id"]
    before = await db.site_works.find_one({"company_id": cid, "id": work_id}, {"_id": 0})
    change = {"wp_stage_id": stage_id, "updated_at": now()}
    await db.site_works.update_one({"company_id": cid, "id": work_id}, {"$set": change})
    await create_audit_log(cid, "site_work", work_id, "update", user["id"], user.get("name", ""), before_data=before, after_data={**before, **change})


@router.get("/site-works/wp-sync")
async def wp_sync_plan(site_id: str, user: dict = Depends(get_current_user)):
    require_source(user, WP_VIEW)
    await site_of(user, site_id)
    return plan(*await sides(user["company_id"], site_id))


@router.post("/site-works/import-from-wp")
async def import_from_wp(body: SyncBody, user: dict = Depends(require_permission("master_item"))):
    """Chosen Work Programme stages become site works (or link to the work of the same name)."""
    require_source(user, WP_VIEW)
    site = await site_of(user, body.site_id, write=True)
    wanted, done = set(body.ids), {"created": 0, "linked": 0, "already": 0, "skipped": 0}
    for row in plan(*await sides(user["company_id"], site["id"]))["from_wp"]:
        if row["id"] not in wanted:
            continue
        if row["action"] == "create":
            try:
                await add_work(user, site["id"], " ".join(row["name"].split())[:120], {"wp_stage_id": row["id"], "status": "active" if row["active"] else "inactive"})
            except HTTPException as e:      # two Work Programme stages with one name: the first one is enough
                if e.status_code != 409:
                    raise
                done["skipped"] += 1
                continue
            done["created"] += 1
        elif row["action"] == "link":
            await link(user, row["with_id"], row["id"])
            done["linked"] += 1
        else:
            done["already" if row["action"] == "linked" else "skipped"] += 1
    return {"message": f"Work Programme se: {done['created']} naye Works, {done['linked']} jode, {done['already']} pehle se jude, {done['skipped']} chhode", **done}


@router.post("/site-works/export-to-wp")
async def export_to_wp(body: SyncBody, user: dict = Depends(require_permission("master_item"))):
    """Chosen site works become Work Programme stages through Work Programme's own rules (or link to the stage of the same name)."""
    from routers.work_programme import StageCreate, create_stage, ensure_unstaged
    require_source(user, WP_CREATE)
    site = await site_of(user, body.site_id, write=True)
    cid, wanted, done = user["company_id"], set(body.ids), {"created": 0, "linked": 0, "already": 0, "skipped": 0}
    rows = [r for r in plan(*await sides(cid, site["id"]))["to_wp"] if r["id"] in wanted]
    if any(r["action"] == "create" for r in rows):
        await ensure_unstaged(cid, site["id"], user["id"])
    for row in rows:
        if row["action"] == "create":
            made = await create_stage(site["id"], StageCreate(stage_name=row["name"]), user)
            await link(user, row["id"], made["stage"]["id"])
            done["created"] += 1
        elif row["action"] == "link":
            await link(user, row["id"], row["with_id"])
            done["linked"] += 1
        else:
            done["already" if row["action"] == "linked" else "skipped"] += 1
    if not rows:
        raise HTTPException(409, "Chune gaye Works is site par nahi mile; list dobara kholiye")
    return {"message": f"Work Programme me: {done['created']} naye stage, {done['linked']} jode, {done['already']} pehle se jude, {done['skipped']} chhode", **done}


@router.post("/site-works/{work_id}/unlink-wp")
async def unlink_wp(work_id: str, body: UnlinkBody, user: dict = Depends(get_current_user)):
    """Work Disconnect (owner rule 2026-12-03): the Work and its Work Programme stage stop being one; both stay as they are.
    Only Owner / Super Admin. Same name on the same site => the next copy (either way) links them again (owner's choice)."""
    if not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Work ko Work Programme se sirf Owner ya Super Admin tod sakte hain")
    cid, reason = user["company_id"], " ".join(body.reason.split())
    if len(reason) < 3:
        raise HTTPException(400, "Wajah likhiye (kam se kam 3 akshar)")
    before = await db.site_works.find_one({"company_id": cid, "id": work_id, "status": GONE}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Work nahi mila")
    await site_of(user, before["site_id"], write=True)
    stage_id = before.get("wp_stage_id")
    if not stage_id:
        raise HTTPException(409, "Yeh Work kisi Work Programme stage se juda nahi hai")
    note = {"stage_id": stage_id, "at": now(), "by": user["id"], "by_name": user.get("name", ""), "reason": reason}
    done = await db.site_works.update_one({"company_id": cid, "id": work_id, "wp_stage_id": stage_id},
                                          {"$unset": {"wp_stage_id": ""}, "$set": {"wp_unlinked": note, "updated_at": note["at"]}})
    if not done.modified_count:
        raise HTTPException(409, "Isi waqt kisi aur ne badla; list dobara kholiye")
    after = {**{k: v for k, v in before.items() if k != "wp_stage_id"}, "wp_unlinked": note, "updated_at": note["at"]}
    await create_audit_log(cid, "site_work", work_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return {"message": f"'{before['name']}' ab Work Programme se juda nahi · dono jagah sab waise hi hai"}
