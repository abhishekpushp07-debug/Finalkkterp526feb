"""120-day archive: an old photo's original goes to the archive shelf (a second private Supabase bucket); its small preview stays.

A photo goes when its entry's date AND its upload are both older than 120 days. The move happens inside the storage:
copy -> the storage is asked what it now holds (size + fingerprint) -> only then the file's pointer changes -> only then
the working copy is deleted. A step that fails leaves the photo exactly where it was. No entry is ever written from here.
"""
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from deps import raw_db
from documents.drivers import DRIVERS, healthy, supabase_config
from documents.service import MODULES
from documents.shelf import sample_file

logger = logging.getLogger(__name__)
DAYS, BATCH, STOP_AFTER = 120, 300, 5
SHARED = {"bills": "bill_date", "challans": "challan_date"}   # a challan made into a bill leaves the same file on both
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
WORK, SHELF = DRIVERS["supabase"], DRIVERS["supabase_archive"]
NOT_YET = {"driver": "supabase", "storage_path": {"$exists": True, "$ne": None}, "purged_at": {"$exists": False}}
# What is wrong with one file, not with the storage: such a file is set aside once and never holds up the others.
MISSING, MISFIT = "The working storage does not hold this file", "The stored file does not match its size in the file register"
CHANGED = "The file's record changed meanwhile"
register, runs = raw_db.photo_archive_register, raw_db.photo_archive_runs


def now():
    return datetime.now(timezone.utc)


async def ensure_indexes():
    await register.create_index([("company_id", 1), ("file_id", 1)], unique=True, name="archive_file_once")
    await register.create_index([("company_id", 1), ("working", 1)], name="archive_working_copy")


def cutoffs(at):
    """(upload before, entry date before): a photo goes only when both are older than 120 days."""
    return (at - timedelta(days=DAYS)).isoformat(), ((at + timedelta(hours=5, minutes=30)).date() - timedelta(days=DAYS)).isoformat()


async def carried_days(company_id, ids):
    """file id -> the latest date among the bills / challans that carry it."""
    days = {}
    for name, field in SHARED.items() if ids else ():
        async for doc in raw_db[name].find({"company_id": company_id, "attachments.id": {"$in": ids}}, {"_id": 0, field: 1, "attachments.id": 1}):
            for ref in doc.get("attachments") or []:
                if isinstance(ref, dict) and ref.get("id") in ids:
                    days[ref["id"]] = max(days.get(ref["id"], ""), str(doc.get(field) or "")[:10])
    return days


async def old_enough(company_id, rows, day_before, busy):
    """Of these files (already old by upload), the ones whose entry is old as well."""
    days, sites = {}, {}
    for module in {row["module"] for row in rows}:
        cfg = MODULES[module]
        fields = {"_id": 0, "id": 1, cfg["date"]: 1, **({cfg["site"]: 1} if cfg["site"] else {})}
        ids = [row["entity_id"] for row in rows if row["module"] == module]
        async for entry in raw_db[cfg["collection"]].find({"company_id": company_id, "id": {"$in": ids}}, fields):
            days[(module, entry["id"])] = str(entry.get(cfg["date"]) or "")[:10]
            sites[(module, entry["id"])] = entry.get(cfg["site"]) if cfg["site"] else None
    shared = await carried_days(company_id, [row["id"] for row in rows if row["module"] in SHARED])
    out = []
    for row in rows:
        key = (row["module"], row["entity_id"])
        own = days.get(key, "")
        # a site whose 7-day photo count is running is left alone: its photos are about to be deleted, not shelved
        if DAY.fullmatch(own) and max(own, shared.get(row["id"], "")) < day_before and not {sites.get(key), (row.get("tags") or {}).get("site_id")} & busy:
            out.append(row)
    return out


async def ready_rows(company_id, at):
    """One night's worth: files older than 120 days by upload AND by their entry's date, oldest upload first."""
    upload_before, day_before = cutoffs(at)
    busy = set(await raw_db.site_photo_plans.distinct("site_id", {"company_id": company_id, "mode": {"$in": ["counting", "deleting"]}}))
    cursor = raw_db.uploaded_files.find({"company_id": company_id, **NOT_YET, "id": {"$type": "string"}, "module": {"$in": list(MODULES)},
                                         "entity_id": {"$type": "string"}, "uploaded_at": {"$lt": upload_before},
                                         "archive_parked": {"$exists": False}}).sort("uploaded_at", 1)
    ready, chunk = [], []
    async for row in cursor:
        chunk.append(row)
        if len(chunk) == 200:
            ready += await old_enough(company_id, chunk, day_before, busy)
            chunk = []
            if len(ready) >= BATCH:
                break
    if chunk:
        ready += await old_enough(company_id, chunk, day_before, busy)
    return ready[:BATCH]


async def clear_copy(row):
    """A copy that will not be used is taken back from the archive, but only while the working storage still holds the photo."""
    try:
        if await WORK.info(row["storage_path"]):
            await SHELF.erase(row["storage_path"])
            await raw_db.uploaded_files.update_one({"_id": row["_id"], "driver": "supabase"}, {"$unset": {"archive_try": ""}})
    except HTTPException:
        pass   # the mark stays on the file, so the inactive-site photo delete also looks in the archive


async def drop_working(company_id, file_id):
    """The working copy goes last, and only after the archive was asked once more. If it cannot go, the photo simply exists
    twice until the next night; it already opens from the archive."""
    item = await register.find_one({"company_id": company_id, "file_id": file_id})
    row = await raw_db.uploaded_files.find_one({"company_id": company_id, "id": file_id}, {"_id": 1, "driver": 1, "purged_at": 1})
    if row and row.get("purged_at"):   # deleted for ever with its inactive site, working copy included
        await register.update_one({"id": item["id"]}, {"$set": {"working": "purged", "last_error": None}})
        return True
    try:
        if not row or row.get("driver") != "supabase_archive" or await SHELF.info(item["path"]) != {"size": item["size"], "etag": item["etag"]}:
            raise HTTPException(503, "The archive copy could not be confirmed")
        await WORK.erase(item["path"])
    except HTTPException as error:
        await register.update_one({"id": item["id"]}, {"$set": {"last_error": str(error.detail)[:200]}})
        return False
    await register.update_one({"id": item["id"]}, {"$set": {"working": "deleted", "last_error": None}})
    await raw_db.uploaded_files.update_one({"_id": row["_id"]}, {"$set": {"archived_from.erased": True}})
    return True


async def move_one(row):
    """One photo. None = it now opens from the archive; otherwise the reason it stayed exactly where it was."""
    path, stamp = row["storage_path"], now()
    mine = {**NOT_YET, "_id": row["_id"], "storage_path": path}
    # one worker per file; a mark older than an hour was left by a run that died
    claimed = await raw_db.uploaded_files.update_one(
        {**mine, "$or": [{"archive_try": {"$exists": False}}, {"archive_try": {"$lt": (stamp - timedelta(hours=1)).isoformat()}}]},
        {"$set": {"archive_try": stamp.isoformat()}})
    if not claimed.modified_count:
        return CHANGED
    here = None
    try:
        here = await WORK.info(path)
        if not here or not here["etag"]:
            problem = MISSING
        elif row.get("size") and here["size"] != int(row["size"]):
            problem = MISFIT
        else:
            await WORK.copy_to(path, SHELF)
            problem = None if await SHELF.info(path) == here else "The copy in the archive does not match"
    except HTTPException as error:
        problem = str(error.detail)
    if problem in (MISSING, MISFIT):   # nothing was copied; the file is left alone from now on (an older unfinished try keeps its mark)
        await raw_db.uploaded_files.update_one({"_id": row["_id"], "driver": "supabase"}, {
            "$set": {"archive_parked": {"at": stamp.isoformat(), "reason": problem}}, **({} if row.get("archive_try") else {"$unset": {"archive_try": ""}})})
        return problem
    if not problem:
        moved = await raw_db.uploaded_files.update_one(mine, {
            "$set": {"driver": "supabase_archive", "thumb_driver": "supabase", "archived_at": stamp.isoformat(),
                     "archived_from": {"driver": "supabase", "path": path, "erased": False}},
            "$unset": {"archive_try": ""}})
        problem = None if moved.modified_count else CHANGED
    if problem:
        await clear_copy(row)
        return problem
    await register.update_one({"company_id": row["company_id"], "file_id": row["id"]}, {
        "$set": {"path": path, "size": here["size"], "etag": here["etag"], "at": stamp.isoformat(), "module": row["module"],
                 "entity_id": row["entity_id"], "site_id": (row.get("tags") or {}).get("site_id"),
                 "name": row.get("original_name") or row.get("filename"), "working": "left", "last_error": None},
        "$setOnInsert": {"id": str(uuid.uuid4())}}, upsert=True)
    await drop_working(row["company_id"], row["id"])
    return None


async def prove(tag):
    """The night's own test on a throwaway file, before any photo is touched: after its working copy is deleted it must still open from the archive."""
    path, data, steps = f"sitepe/_selftest/archive-{tag}.png", sample_file(), []
    step = lambda name, ok: steps.append({"step": name, "ok": bool(ok)}) or bool(ok)
    try:
        await WORK.put(path, data, "image/png")
        here = await WORK.info(path)
        step("save", here)
        await WORK.copy_to(path, SHELF)
        if step("copy", await SHELF.info(path) == here) and step("delete_working", await WORK.erase(path) == "deleted" and await WORK.info(path) is None):
            step("opens_from_archive", await SHELF.get(path) == data)
        await SHELF.erase(path)
        await WORK.erase(path)
        step("tidy", await SHELF.gone(path) and await WORK.gone(path))
    except HTTPException as error:
        steps.append({"step": "stopped", "ok": False, "note": str(error.detail)})
    return {"passed": len(steps) == 5 and all(s["ok"] for s in steps), "steps": steps}


async def run_company(company_id, at, test):
    run = {"company_id": company_id, "at": now().isoformat(), "night": (at + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d"),
           "test_passed": test["passed"], "test": test["steps"], "moved": {"files": 0, "bytes": 0}, "kept": [], "not_tried": 0, "more": False}
    if test["passed"]:
        async for item in register.find({"company_id": company_id, "working": "left"}, {"file_id": 1}):
            await drop_working(company_id, item["file_id"])
        rows, failing = await ready_rows(company_id, at), 0
        run["more"] = len(rows) == BATCH
        for index, row in enumerate(rows):
            if failing >= STOP_AFTER:   # the storage stopped answering: the rest waits for the next night
                run["not_tried"] = len(rows) - index
                break
            try:
                problem = await move_one(row)
            except Exception as error:   # one bad file must not stop the rest
                problem = type(error).__name__
            if problem:
                failing += problem not in (MISSING, MISFIT, CHANGED)
                if not (problem == MISSING and row.get("is_deleted")):   # a photo someone removed and that is not in storage: nothing to tell
                    run["kept"].append({"name": row.get("original_name") or row.get("filename"), "bytes": int(row.get("size") or 0), "reason": problem})
            else:
                failing = 0
                run["moved"]["files"] += 1
                run["moved"]["bytes"] += int(row.get("size") or 0)
    run["kept_count"], run["kept"] = len(run["kept"]), run["kept"][:50]
    run["twice"] = await register.count_documents({"company_id": company_id, "working": "left"})
    await runs.update_one({"_id": company_id}, {"$set": run}, upsert=True)   # one row per company: its last night
    return run


async def night(at=None, company_id=None):
    """The nightly archive work (after the photo delete work of the 2:30 AM job). `at` lets a rehearsal stand on a later day."""
    at = at or now()
    if not (supabase_config() and await healthy("supabase")):
        return {"off": "Supabase is not connected", "companies": []}
    one = {"company_id": company_id} if company_id else {}
    companies = set(await raw_db.uploaded_files.distinct("company_id", {**NOT_YET, **one, "uploaded_at": {"$lt": cutoffs(at)[0]}}))
    companies |= set(await register.distinct("company_id", {**one, "working": "left"}))
    import emergency_lock
    companies -= await emergency_lock.locked_ids()   # Emergency Lock: nothing is moved or deleted while a company is closed
    out = []
    if companies:
        test = await prove(uuid.uuid4().hex[:12])
        for cid in sorted(c for c in companies if c):
            try:
                out.append(await run_company(cid, at, test))
            except Exception:
                logger.exception("PHOTO_ARCHIVE_FAILED company=%s", cid)
    return {"companies": out}


async def run_night(run_id=None):
    await night()


async def on_shelf(company_id, ids, names):
    """Which of these files open from the archive (the small "Archive" chip)."""
    if not ids and not names:
        return set()
    rows = raw_db.uploaded_files.find({"company_id": company_id, "driver": "supabase_archive", "purged_at": {"$exists": False},
                                       "$or": [{"id": {"$in": ids}}, {"filename": {"$in": names}}]}, {"_id": 0, "id": 1, "filename": 1})
    return {key async for row in rows for key in (row.get("id"), f"name:{row.get('filename')}")}


async def restamp(company_id):
    """After a backup restore the file register is older than the move: archived photos are pointed at the archive again."""
    async for item in register.find({"company_id": company_id}):
        await raw_db.uploaded_files.update_one(
            {"company_id": company_id, "id": item["file_id"], **NOT_YET},
            {"$set": {"driver": "supabase_archive", "thumb_driver": "supabase", "archived_at": item["at"],
                      "archived_from": {"driver": "supabase", "path": item["path"], "erased": item.get("working") == "deleted"}}})


async def shelves(company_id):
    """For the Photo Storage screen: is the archive on, what did the last night do, and which photos were set aside."""
    aside = {"company_id": company_id, "driver": "supabase", "archive_parked": {"$exists": True}, "purged_at": {"$exists": False}, "is_deleted": {"$ne": True}}
    names = raw_db.uploaded_files.find(aside, {"_id": 0, "original_name": 1, "filename": 1, "archive_parked": 1}).sort("archive_parked.at", -1).limit(10)
    return {"on": bool(supabase_config()) and await healthy("supabase"), "days": DAYS,
            "parked": await raw_db.uploaded_files.count_documents(aside),
            "parked_files": [{"name": r.get("original_name") or r.get("filename"), "reason": r["archive_parked"]["reason"]} async for r in names],
            "last_run": await runs.find_one({"_id": company_id}, {"_id": 0, "company_id": 0})}


async def mail_lines(company_id):
    """Short lines for the morning mail: (text, is_red). Only when last night left something stuck."""
    run = await runs.find_one({"_id": company_id})
    if not run or run["at"] < (now() - timedelta(days=1)).isoformat():
        return []
    if not run["test_passed"]:
        return [("Photo archive ruk gaya: raat ki jaanch pass nahi hui, koi photo nahi hili", True)]
    stuck = run.get("kept_count", 0) + run.get("not_tried", 0)
    return [(f"{stuck} photo archive me nahi ja saki (wajah Photo Storage screen par)", True)] if stuck else []
