"""The one door for a site's status (owner only).

Make inactive / reactivate: check -> change -> prove. Every number is read before and after;
if one moves, the site is put back and nothing else is touched.
An inactive site is view only (owner rule 2026-11-22): site_lock stops every new entry and every change on it.
"""
import asyncio
import io
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, db, get_current_user, raw_db
from hot_cache import cache_invalidate_company
from site_inactive_facts import entries_since, pending_entries, site_ledger, site_photos, sites_summary
from site_inactive_proof import build_proof, snapshot, unread
import site_photo_purge as photo_purge

router = APIRouter(prefix="/api/site-inactive", tags=["Site status"])
OFFICE_NOTE = "The Office site can never be made inactive."
STATUS_FIELDS = ("status", "status_reason", "inactivated_at", "inactivated_by", "inactivated_by_name", "reactivated_at", "updated_by", "updated_at")
NO_PHOTOS = {"count": 0, "bytes": 0}


class Change(BaseModel):
    reason: str = Field(min_length=3, max_length=300)
    confirm_name: str = Field(default="", max_length=200)


def now():
    return datetime.now(timezone.utc).isoformat()


def owner_only(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the company owner can make a site inactive or active again")


async def load_site(site_id, user):
    site = await raw_db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(404, "Site not found")
    return site


@router.on_event("startup")
async def site_status_indexes():
    await raw_db.site_status_events.create_index([("company_id", 1), ("at", -1)], name="site_events_recent")
    await raw_db.site_status_events.create_index([("company_id", 1), ("id", 1)], name="site_events_identity")


@router.get("/overview")
async def overview(user: dict = Depends(get_current_user)):
    owner_only(user)
    cid = user["company_id"]
    sites, summary, photos, history, projects = await asyncio.gather(
        raw_db.sites.find({"company_id": cid, "status": {"$in": ["active", "inactive"]}}, {"_id": 0}).sort([("status", 1), ("name", 1)]).to_list(1000),
        sites_summary(cid), site_photos(cid),
        raw_db.site_status_events.find({"company_id": cid}, {"_id": 0, "proof": 0, "statement": 0}).sort("at", -1).to_list(60),
        raw_db.projects.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(1000))
    project_names = {p["id"]: p["name"] for p in projects}
    inactive = [s for s in sites if s["status"] == "inactive"]
    after = dict(zip((s["id"] for s in inactive),
                     await asyncio.gather(*(entries_since(cid, s["id"], s.get("inactivated_at")) for s in inactive))))
    # The proof of each inactive site is looked up by itself: photo lines must not push it out of the short history list.
    proof_of = {row["_id"]: row["id"] for row in await raw_db.site_status_events.aggregate([
        {"$match": {"company_id": cid, "kind": "inactivated", "site_id": {"$in": [s["id"] for s in inactive]}}},
        {"$sort": {"at": -1}}, {"$group": {"_id": "$site_id", "id": {"$first": "$id"}}}]).to_list(None)}
    switch_on = bool((await photo_purge.switch(cid)).get("on"))
    photo_plans = {p["site_id"]: await photo_purge.public(p, switch_on) async for p in raw_db.site_photo_plans.find({"company_id": cid})}
    rows = [{**{k: site.get(k) for k in ("id", "name", "code", "is_office", "status", "inactivated_at", "inactivated_by_name", "status_reason")},
             "photo_plan": photo_plans.get(site["id"]) if site["status"] == "inactive" else None,
             "project_name": project_names.get(site.get("project_id")),
             **summary.get(site["id"], {"entries": 0, "last_entry_date": None, "unchecked": 0}),
             "photos": photos.get(site["id"], NO_PHOTOS),
             "entries_after_inactive": after.get(site["id"], 0),
             "proof_event_id": proof_of.get(site["id"]) if site["status"] == "inactive" else None} for site in sites]
    return {"sites": rows, "history": history, "photo_switch_on": switch_on,
            "counts": {"active": len(sites) - len(inactive), "inactive": len(inactive)}}


@router.get("/{site_id}/precheck")
async def precheck(site_id: str, user: dict = Depends(get_current_user)):
    """Live numbers of the site before it is made inactive or active again. Nothing is changed here."""
    owner_only(user)
    site = await load_site(site_id, user)
    cid, status = user["company_id"], site.get("status") or "active"
    resuming = status == "inactive"
    ledger, photos, after, pending = await asyncio.gather(
        site_ledger(cid, site_id), site_photos(cid),
        entries_since(cid, site_id, site.get("inactivated_at") if resuming else None),
        pending_entries(cid, site_id) if resuming else asyncio.sleep(0, []))
    blockers = []
    if site.get("is_office"):
        blockers.append({"code": "office", "text": OFFICE_NOTE})
    if status not in ("active", "inactive"):
        blockers.append({"code": "status", "text": f"{site['name']} is {status}."})
    dates = [str(r["last_date"]) for r in ledger if r.get("last_date")]
    since = None
    if resuming:
        stopped = site.get("inactivated_at")
        days = (datetime.now(timezone.utc) - datetime.fromisoformat(stopped)).days if stopped else None
        since = {"inactivated_at": stopped, "days_inactive": days, "by_name": site.get("inactivated_by_name"),
                 "reason": site.get("status_reason"), "entries_after_inactive": after}
    return {"site": {k: site.get(k) for k in ("id", "name", "code", "is_office", "status")}, "blockers": blockers,
            "direction": "reactivate" if resuming else "inactivate", "since": since, "pending": pending,
            "photo_switch_on": bool((await photo_purge.switch(cid)).get("on")), "photo_days": photo_purge.DAYS,
            "facts": {"entries": ledger, "total_entries": sum(r["count"] for r in ledger),
                      "unchecked": sum(r["unchecked"] for r in ledger), "last_entry_date": max(dates) if dates else None,
                      "photos": photos.get(site_id, NO_PHOTOS)}}


async def write_status(site, user, fields):
    """`db` (not raw_db) so the change lands in the global history like every other save."""
    await db.sites.update_one({"id": site["id"], "company_id": site["company_id"]}, {"$set": fields})
    # Same signal a save gives: cached reads are dropped and open screens re-read.
    await raw_db.business_read_versions.update_one({"_id": site["company_id"]}, {"$inc": {"revision": 1}}, upsert=True)
    cache_invalidate_company(site["company_id"])


async def claim(site_id, company_id, stamp):
    """One status change per site at a time. Kept off the site row, so a rolled-back change cannot leave the site claimed."""
    stale = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
    await raw_db.site_status_claims.delete_one({"_id": site_id, "at": {"$lt": stale}})
    try:
        await raw_db.site_status_claims.insert_one({"_id": site_id, "company_id": company_id, "at": stamp})
    except DuplicateKeyError:
        raise HTTPException(409, "This site's status is being changed right now. Please try again in a minute.") from None


async def record(site, user, kind, reason, stamp, proof, ledger, store=db):
    event = {"id": str(uuid.uuid4()), "company_id": site["company_id"], "site_id": site["id"], "site_name": site["name"],
             "kind": kind, "reason": reason, "by": user["id"], "by_name": user.get("name"), "at": stamp,
             "numbers_checked": proof["numbers_checked"], "difference_count": proof["difference_count"],
             "proof": proof, "statement": {"entries": ledger}}
    await store.site_status_events.insert_one(dict(event))
    return event


async def change_status(request, site_id, body, user, target):
    owner_only(user)
    site = await load_site(site_id, user)
    cid, source = user["company_id"], "active" if target == "inactive" else "inactive"
    current = site.get("status") or "active"
    if current != source:
        raise HTTPException(409, f"{site['name']} is already {current}.")
    if target == "inactive":
        if site.get("is_office"):
            raise HTTPException(400, OFFICE_NOTE)
        if body.confirm_name.strip().lower() != site["name"].strip().lower():
            raise HTTPException(400, "Type the site name exactly to confirm.")
    stamp, reason = now(), body.reason.strip()
    await claim(site_id, cid, stamp)
    previous = {field: site.get(field) for field in STATUS_FIELDS}
    fields = {"status": target, "status_reason": reason, "updated_by": user["id"], "updated_at": stamp,
              **({"inactivated_at": stamp, "inactivated_by": user["id"], "inactivated_by_name": user.get("name")} if target == "inactive"
                 else {"reactivated_at": stamp, "inactivated_at": None, "inactivated_by": None, "inactivated_by_name": None})}
    auth, verb = request.headers.get("authorization", ""), "inactivate" if target == "inactive" else "reactivate"
    try:
        for attempt in (1, 2, 3):
            before = await snapshot(request.app, auth, cid, site_id)
            missing = unread(before)
            if missing:
                raise HTTPException(503, {"code": "PROOF_UNAVAILABLE", "reports": missing,
                                          "message": f"{len(missing)} report(s) could not be read, so {site['name']} was kept {source}. Nothing was changed. Please try again."})
            await write_status(site, user, fields)
            try:
                after = await snapshot(request.app, auth, cid, site_id)
                proof = {**build_proof(before, after, site_id), "attempts": attempt}
            except BaseException:
                await write_status(site, user, previous)
                raise
            if proof["equal"]:
                event = await record(site, user, f"{verb}d", reason, stamp, proof, before["ledger"])
                await create_audit_log(cid, "site", site_id, "status_change", user["id"], user.get("name"),
                                       {"status": source}, {"status": target, "reason": reason, "numbers_checked": proof["numbers_checked"]})
                # Photos: with the company's switch on, the 7-day count starts here; a reactivation cancels it.
                await photo_purge.site_status_changed(site, target, user)
                return {"event": {k: v for k, v in event.items() if k != "statement"}}
            await write_status(site, user, previous)
            again = await snapshot(request.app, auth, cid, site_id)
            # Numbers that stay moved after the site is put back were moved by another save, not by the status: try again.
            if attempt == 3 or not build_proof(after, again, site_id)["equal"]:
                # raw_db: the stopped change is rolled back, its record must stay in History.
                event = await record(site, user, f"{verb}_stopped", reason, stamp, proof, before["ledger"], store=raw_db)
                raise HTTPException(409, {"code": "PROOF_FAILED", "event_id": event["id"], "proof": proof,
                                          "message": f"A number moved, so {site['name']} was kept {source}. Nothing was changed."})
    finally:
        await raw_db.site_status_claims.delete_one({"_id": site_id, "at": stamp})


@router.post("/{site_id}/deactivate")
async def deactivate(site_id: str, body: Change, request: Request, user: dict = Depends(get_current_user)):
    return await change_status(request, site_id, body, user, "inactive")


@router.post("/{site_id}/reactivate")
async def reactivate(site_id: str, body: Change, request: Request, user: dict = Depends(get_current_user)):
    return await change_status(request, site_id, body, user, "active")


async def load_event(event_id, user):
    owner_only(user)
    event = await raw_db.site_status_events.find_one({"id": event_id, "company_id": user["company_id"]}, {"_id": 0})
    if not event:
        raise HTTPException(404, "Record not found")
    return event


@router.get("/events/{event_id}")
async def event_detail(event_id: str, user: dict = Depends(get_current_user)):
    event = await load_event(event_id, user)
    return {"event": {k: v for k, v in event.items() if k != "statement"}}


@router.get("/events/{event_id}/statement")
async def event_statement(event_id: str, user: dict = Depends(get_current_user)):
    """Excel of what the site held at that moment, with the Before = After proof."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    event = await load_event(event_id, user)
    proof, bold = event["proof"], Font(bold=True)
    book = Workbook()
    sheet = book.active
    sheet.title = "Site statement"
    for row in (["Site", event["site_name"]], ["Event", event["kind"].replace("_", " ")], ["When (UTC)", event["at"]],
                ["By", event.get("by_name")], ["Reason", event.get("reason")],
                ["Result", "Before = After" if proof["equal"] else "A number moved — site status was put back"],
                ["Numbers compared", proof["numbers_checked"]], []):
        sheet.append(row)
    for title, header, rows in (
        ("Headline numbers", ["Number", "Before", "After"], [[r["label"], r["before"], r["after"]] for r in proof["headline"]]),
        ("Entries of this site at that moment", ["Type", "Count", "Amount", "Last entry date", "Fingerprint"],
         [[r["label"], r["count"], r["amount"], r.get("last_date"), r.get("fingerprint")] for r in event["statement"]["entries"]]),
        ("Reports compared", ["Report", "Numbers compared", "Equal"], [[r["label"], r["numbers"], "Yes" if r["equal"] else "No"] for r in proof["reports"]]),
        ("Differences", ["Where", "Number", "Before", "After"], [[r["where"], r["label"], str(r["before"]), str(r["after"])] for r in proof["differences"]]),
    ):
        if not rows:
            continue
        sheet.append([title])
        sheet.cell(row=sheet.max_row, column=1).font = bold
        sheet.append(header)
        for cell in sheet[sheet.max_row]:
            cell.font = bold
        for row in rows:
            sheet.append(row)
        sheet.append([])
    for column, width in zip("ABCDE", (46, 18, 18, 18, 70)):
        sheet.column_dimensions[column].width = width
    data = io.BytesIO()
    book.save(data)
    name = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in event["site_name"]).strip() or "site"
    return Response(data.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name} statement {event["at"][:10]}.xlsx"'})
