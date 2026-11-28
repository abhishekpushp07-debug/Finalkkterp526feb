"""Inactive site's photos, the owner's buttons: the company switch, Delete photos (7 days), Restore, Stop, held photos, certificate."""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

import site_photo_certificate as certificate
import site_photo_purge as purge
from deps import get_current_user, raw_db
from documents.drivers import healthy, supabase_config

router = APIRouter(prefix="/api/site-photos", tags=["Site photos"])
SWITCH_OFF = "The photo delete switch of this company is off. No photo is deleted."


class Confirm(BaseModel):
    confirm_name: str = Field(default="", max_length=200)


class Switch(Confirm):
    on: bool


class Decision(BaseModel):
    delete: bool


def owner_only(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the company owner can decide about an inactive site's photos")


@router.on_event("startup")
async def photo_indexes():
    await purge.ensure_indexes()


async def site_of(site_id, user, inactive=True):
    site = await raw_db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    if inactive and site.get("status") != "inactive":
        raise HTTPException(409, f"{site['name']} is active. Its photos stay.")
    return site


async def switch_state(company_id):
    state = await purge.switch(company_id)
    test = await raw_db.storage_jobs.find_one({"company_id": company_id, "kind": "delete_test", "status": "done", "passed": True},
                                              {"_id": 0, "finished_at": 1}, sort=[("finished_at", -1)])
    company = await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1})
    return {"on": bool(state.get("on")), "at": state.get("at"), "by_name": state.get("by_name"), "company_name": (company or {}).get("name"),
            "ready": {"supabase": bool(supabase_config()) and await healthy("supabase"), "delete_test_at": (test or {}).get("finished_at")}}


@router.get("/switch")
async def get_switch(user: dict = Depends(get_current_user)):
    owner_only(user)
    return await switch_state(user["company_id"])


@router.post("/switch")
async def set_switch(body: Switch, user: dict = Depends(get_current_user)):
    owner_only(user)
    state = await switch_state(user["company_id"])
    if body.on == state["on"]:
        raise HTTPException(409, f"The switch is already {'on' if body.on else 'off'}.")
    if body.on:
        if body.confirm_name.strip().lower() != (state["company_name"] or "").strip().lower():
            raise HTTPException(400, "Type the company name exactly to turn the switch on.")
        if not state["ready"]["supabase"]:
            raise HTTPException(409, "Supabase storage is not connected or not answering. The switch stays off.")
        if not state["ready"]["delete_test_at"]:
            raise HTTPException(409, "Run the delete test on the Photo Storage screen first. The switch stays off.")
    await purge.set_switch({"id": user["company_id"]}, user, body.on)
    return await switch_state(user["company_id"])


@router.get("/{site_id}/photos")
async def site_photos(site_id: str, user: dict = Depends(get_current_user)):
    """What would go, what is held and what is already gone. Nothing changes here."""
    owner_only(user)
    site = await site_of(site_id, user, inactive=False)
    cid = user["company_id"]
    plan = await raw_db.site_photo_plans.find_one({"_id": site_id, "company_id": cid})
    if (plan or {}).get("mode") in ("counting", "deleting"):
        rows = await purge.register.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    else:   # no count is running: a live look, nothing is saved
        rows = await purge.look(cid, site_id)
    order = ("pending", "failed", "held", "kept", "kept_shared", "deleted", "blanked", "missing")   # what still needs the owner's eye comes first
    rows.sort(key=lambda r: (order.index(r["status"]), str(r.get("entry_date") or "")))
    from employee_activity import ENTRY_LABELS
    for row in rows:
        row["entry_type"] = ENTRY_LABELS.get(row["module"]) or row["module"].replace("_", " ").title()
    totals = {}
    for row in rows:
        bucket = totals.setdefault(row["status"], {"files": 0, "bytes": 0})
        bucket["files"] += 1
        bucket["bytes"] += row.get("size") or 0
    on = (await purge.switch(cid)).get("on")
    return {"site": {"id": site["id"], "name": site["name"], "status": site.get("status")}, "switch_on": bool(on),
            "plan": await purge.public(plan, on), "totals": totals, "rows": rows}


@router.post("/{site_id}/delete")
async def delete_photos(site_id: str, body: Confirm, user: dict = Depends(get_current_user)):
    """Starts a fresh 7-day count. Nothing is deleted before it ends."""
    owner_only(user)
    site = await site_of(site_id, user)
    if not (await purge.switch(user["company_id"])).get("on"):
        raise HTTPException(409, SWITCH_OFF)
    if body.confirm_name.strip().lower() != site["name"].strip().lower():
        raise HTTPException(400, "Type the site name exactly to confirm.")
    plan = await raw_db.site_photo_plans.find_one({"_id": site_id}, {"mode": 1})
    if (plan or {}).get("mode") in ("counting", "deleting"):
        raise HTTPException(409, "The 7-day count of this site is already running.")
    return {"due_at": await purge.begin(site, user, "delete_pressed")}


@router.post("/{site_id}/restore")
async def restore_photos(site_id: str, user: dict = Depends(get_current_user)):
    owner_only(user)
    site = await site_of(site_id, user, inactive=False)
    plan = await raw_db.site_photo_plans.find_one({"_id": site_id, "company_id": user["company_id"]}, {"mode": 1})
    if (plan or {}).get("mode") == "deleting":
        raise HTTPException(409, "Deleting has begun. Press Stop to keep the photos that are still there.")
    if not await purge.park(site, user, "kept", "photos_restored"):
        raise HTTPException(409, "No 7-day count is running for this site.")
    return {"message": "Photos are kept. Nothing will be deleted."}


@router.post("/{site_id}/stop")
async def stop_delete(site_id: str, user: dict = Depends(get_current_user)):
    owner_only(user)
    site = await site_of(site_id, user, inactive=False)
    done = await raw_db.site_photo_plans.update_one({"_id": site_id, "company_id": user["company_id"], "mode": "deleting"},
                                                    {"$set": {"mode": "stopped", "stopped_reason": "owner", "parked_at": purge.now().isoformat()}})
    if not done.modified_count:
        raise HTTPException(409, "Nothing is being deleted for this site right now.")
    await purge.note(site, "photos_stopped", user, counts=await purge.tally(user["company_id"], site_id))
    return {"message": "Stopped. The photos still there are kept; the ones already deleted cannot come back."}


@router.post("/{site_id}/retry")
async def retry_failed(site_id: str, user: dict = Depends(get_current_user)):
    """Photos that could not be deleted in three nights are tried again from tonight."""
    owner_only(user)
    site = await site_of(site_id, user)
    cid = user["company_id"]
    if not (await purge.switch(cid)).get("on"):
        raise HTTPException(409, SWITCH_OFF)
    plan = await raw_db.site_photo_plans.find_one({"_id": site_id, "company_id": cid}, {"mode": 1})
    if (plan or {}).get("mode") != "done":
        raise HTTPException(409, "There is nothing to try again for this site.")
    again = await purge.register.update_many({"company_id": cid, "site_id": site_id, "status": "failed"},
                                             {"$set": {"status": "pending", "tries": 0, "tried_night": None}})
    if not again.modified_count:
        raise HTTPException(409, "There is nothing to try again for this site.")
    await raw_db.site_photo_plans.update_one({"_id": site_id}, {"$set": {"mode": "deleting", "done_at": None}})
    await purge.note(site, "photos_retry", user, files=again.modified_count)
    return {"files": again.modified_count}


@router.post("/{site_id}/held/{row_id}")
async def decide_held(site_id: str, row_id: str, body: Decision, user: dict = Depends(get_current_user)):
    owner_only(user)
    site = await site_of(site_id, user, inactive=False)
    cid = user["company_id"]
    row = await purge.register.find_one({"id": row_id, "company_id": cid, "site_id": site_id, "status": "held"})
    if not row:
        raise HTTPException(404, "This photo is not waiting for a decision")
    if body.delete and not row.get("soft"):
        raise HTTPException(409, f"This photo cannot be deleted from here: {row.get('hold_reason')}")
    fields = {"decision": "delete", "status": "pending", "hold_reason": None, "tries": 0, "tried_night": None} if body.delete else \
             {"decision": "keep", "status": "kept", "hold_reason": "The owner chose to keep it"}
    await purge.register.update_one({"id": row_id}, {"$set": {**fields, "decided_by_name": user.get("name"), "decided_at": purge.now().isoformat()}})
    if body.delete and (await purge.switch(cid)).get("on") and site.get("status") == "inactive":
        await raw_db.site_photo_plans.update_one({"_id": site_id, "mode": "done"}, {"$set": {"mode": "deleting", "done_at": None}})
    await purge.note(site, "photos_held_decided", user, file=row.get("name"), decision="delete" if body.delete else "keep")
    return {"status": fields["status"]}


@router.get("/{site_id}/certificate")
async def delete_certificate(site_id: str, fmt: str = "xlsx", user: dict = Depends(get_current_user)):
    owner_only(user)
    await site_of(site_id, user, inactive=False)
    if fmt not in ("xlsx", "pdf"):
        raise HTTPException(400, "Unknown file type")
    name, top, lines = await certificate.facts(user["company_id"], site_id)
    if not lines:
        raise HTTPException(404, "No photo of this site has been through the delete yet")
    data = certificate.xlsx(top, lines) if fmt == "xlsx" else certificate.pdf(top, lines)
    safe = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in name).strip() or "site"
    kind = "application/pdf" if fmt == "pdf" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(data, media_type=kind, headers={"Content-Disposition": f'attachment; filename="{safe} photo delete certificate.{fmt}"'})
