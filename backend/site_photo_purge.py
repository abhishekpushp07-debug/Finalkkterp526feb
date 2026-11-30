"""Inactive site's photos: 7 days to Restore, then deleted for ever from every place.

The entry decides whose photo it is. Nothing here writes to an entry: the "photo was removed" note is read from this
file's register, so every entry stays byte for byte what it was.
Locks: the company's switch (off until the owner turns it on), the site must be inactive, and every single photo is
checked again just before it is deleted. "deleted" is written only after the storage itself said the file is not there.
"""
import logging
import math
import os
import re
import uuid
from datetime import datetime, timedelta, timezone

from deps import UPLOAD_DIR, create_audit_log, raw_db
from documents.drivers import DRIVERS
from documents.service import MODULES, thumbs
from site_inactive_facts import site_ledger
from site_lock import SITE_FIELDS

logger = logging.getLogger(__name__)
DAYS, BATCH, CHUNK, TRIES = 7, 500, 50, 3
GONE = ("deleted", "blanked", "missing")
NUMBERS = ("bill_no", "challan_no", "payment_no", "expense_no", "receipt_no", "entry_no", "deal_no", "pay_no", "advance_no", "loan_no",
           "fd_number", "bg_number", "transfer_no", "txn_no", "count_no", "pc_no")
NIGHT = {"id": "system", "name": "Night run"}
SHARED = ("bills", "challans")   # a challan made into a bill leaves the same file on both
plans, register = raw_db.site_photo_plans, raw_db.photo_purge_register


def now():
    return datetime.now(timezone.utc)


def nice(stamp):
    return (datetime.fromisoformat(stamp) + timedelta(hours=5, minutes=30)).strftime("%d %b %Y") if stamp else ""


async def ensure_indexes():
    await register.create_index([("company_id", 1), ("site_id", 1), ("key", 1)], unique=True, name="purge_file_once")
    await register.create_index([("company_id", 1), ("key", 1), ("status", 1)], name="purge_file_note")
    await plans.create_index([("company_id", 1), ("mode", 1)], name="photo_plan_mode")


async def switch(company_id):
    return await raw_db.photo_delete_switch.find_one({"_id": company_id}, {"_id": 0}) or {"company_id": company_id, "on": False}


async def note(site, kind, user, **photos):
    """One line in the Inactive Sites history."""
    await raw_db.site_status_events.insert_one({
        "id": str(uuid.uuid4()), "company_id": site["company_id"], "site_id": site.get("id"), "site_name": site["name"], "kind": kind,
        "reason": photos.pop("reason", ""), "by": user["id"], "by_name": user.get("name"), "at": now().isoformat(),
        "numbers_checked": 0, "difference_count": 0, "photos": photos})


def number_of(doc):
    return next((str(doc[key]) for key in NUMBERS if doc.get(key)), "")


def other_site(entry, site_id):
    return any(isinstance(entry.get(f), str) and entry[f] and entry[f] != site_id for f in SITE_FIELDS)


def verdict(site_id, entry, row, has_id, used_by, decision=None):
    """What happens to one file: pending = deleted; kept_shared = stays; held = the owner decides (soft) or it cannot go (hard)."""
    if used_by - {site_id}:
        return "kept_shared", "The same file is also on an entry of another site", False
    if has_id and not row:
        return "held", "This photo is not in the file register", False
    if decision == "keep":
        return "kept", "The owner chose to keep it", False
    if decision != "delete":
        if row and isinstance(row.get("tags"), dict) and row["tags"].get("site_id") != site_id:
            return "held", "The photo's tag says another site", True
        if other_site(entry, site_id):
            return "held", "This entry is also linked to another site", True
    return "pending", None, False


async def file_rows(company_id, ids, names):
    rows = {}
    if ids:
        async for row in raw_db.uploaded_files.find({"company_id": company_id, "id": {"$in": sorted(ids)}}):
            rows[row["id"]] = row
    if names:
        async for row in raw_db.uploaded_files.find({"company_id": company_id, "filename": {"$in": sorted(names)}}):
            rows.setdefault(f"name:{row['filename']}", row)
    return rows


async def users_of(company_id, ids):
    """file id -> the sites of every bill / challan that carries it."""
    used = {}
    if not ids:
        return used
    for name in SHARED:
        async for doc in raw_db[name].find({"company_id": company_id, "attachments.id": {"$in": sorted(ids)}}, {"_id": 0, "site_id": 1, "attachments.id": 1}):
            for ref in doc.get("attachments") or []:
                if isinstance(ref, dict) and ref.get("id") in ids:
                    used.setdefault(ref["id"], set()).add(doc.get("site_id"))
    return used


async def entries_of(cfg, company_id, site_id, fields):
    collection = raw_db[cfg["collection"]]
    entries = {e["id"]: e async for e in collection.find({"company_id": company_id, cfg["site"]: site_id}, fields)}
    if cfg["parent"]:   # an entry without its own site belongs to the site of its parent (the rule the photo tag follows)
        up, key = cfg["parent"]
        parents = [p["id"] async for p in raw_db[up].find(
            {"company_id": company_id, "$or": [{"site_id": site_id}, {"site_id": {"$in": [None, ""]}, "office_site_id": site_id}]}, {"_id": 0, "id": 1})]
        if parents:
            async for e in collection.find({"company_id": company_id, cfg["site"]: {"$in": [None, ""]}, key: {"$in": parents}}, fields):
                entries[e["id"]] = e
    return entries


async def owner_site(cfg, company_id, entry):
    own = entry.get(cfg["site"])
    if own or not cfg["parent"]:
        return own
    up = await raw_db[cfg["parent"][0]].find_one({"id": entry.get(cfg["parent"][1]), "company_id": company_id}, {"_id": 0, "site_id": 1, "office_site_id": 1})
    return (up or {}).get("site_id") or (up or {}).get("office_site_id")


async def photos_of(company_id, site_id, decisions=None):
    """Every file on an entry of this site (also the ones someone took off earlier), each with its verdict."""
    found, decisions = [], decisions or {}
    for module, cfg in MODULES.items():
        if not cfg["site"]:
            continue   # an entry without a site is the company's own: never touched from here
        fields = {"_id": 0, "id": 1, "attachments": 1, "party_name": 1, cfg["date"]: 1, **dict.fromkeys(SITE_FIELDS + NUMBERS, 1)}
        if cfg["name"]:
            fields[cfg["name"]] = 1
        entries = await entries_of(cfg, company_id, site_id, fields)
        for entry in entries.values():
            for ref in entry.get("attachments") or []:
                found.append((module, cfg, entry, ref if isinstance(ref, dict) else {"filename": ref}, False))
        if entries:
            async for row in raw_db.uploaded_files.find({"company_id": company_id, "module": module, "is_deleted": True,
                                                         "entity_id": {"$in": list(entries)}, "storage_path": {"$exists": True, "$ne": None}}):
                found.append((module, cfg, entries[row["entity_id"]], row, True))
    ids = {ref["id"] for _, _, _, ref, _ in found if ref.get("id")}
    rows = await file_rows(company_id, ids, {ref["filename"] for _, _, _, ref, _ in found if not ref.get("id") and ref.get("filename")})
    used, items = await users_of(company_id, ids), {}
    for module, cfg, entry, ref, removed in found:
        key = ref.get("id") or f"name:{ref.get('filename')}"
        if key in items:
            continue
        row = rows.get(key)
        status, reason, soft = verdict(site_id, entry, row, bool(ref.get("id")), used.get(ref.get("id"), set()), decisions.get(key))
        items[key] = {"key": key, "file_id": ref.get("id"), "filename": (row or ref).get("filename"),
                      "name": (row or ref).get("original_name") or ref.get("filename"), "size": int((row or ref).get("size") or 0),
                      "sha256": (row or {}).get("sha256"), "kind": (row or ref).get("kind"), "uploaded_at": (row or ref).get("uploaded_at"),
                      "module": module, "entry_id": entry["id"], "entry_no": number_of(entry), "entry_date": entry.get(cfg["date"]),
                      "party": entry.get("party_name") or (entry.get(cfg["name"]) if cfg["name"] else None) or "",
                      "removed_earlier": removed, "status": status, "hold_reason": reason, "soft": soft}
    return items


async def sync(company_id, site_id):
    """Brings the register in line with the entries. Photos already gone are never touched again."""
    old = {r["key"]: r async for r in register.find({"company_id": company_id, "site_id": site_id})}
    items = await photos_of(company_id, site_id, {key: r.get("decision") for key, r in old.items()})
    stamp = now().isoformat()
    for key, item in items.items():
        if old.get(key, {}).get("status") in GONE:
            continue
        await register.update_one({"company_id": company_id, "site_id": site_id, "key": key},
                                  {"$set": {**item, "tries": 0, "last_error": None, "tried_night": None, "synced_at": stamp},
                                   "$setOnInsert": {"id": str(uuid.uuid4())}}, upsert=True)
    for key, row in old.items():
        if key not in items and row["status"] not in GONE:
            await register.update_one({"id": row["id"]}, {"$set": {"status": "kept", "hold_reason": "No longer on an entry of this site"}})


async def look(company_id, site_id):
    """What the register would say after a sync, without saving anything."""
    old = {r["key"]: r async for r in register.find({"company_id": company_id, "site_id": site_id}, {"_id": 0})}
    items = await photos_of(company_id, site_id, {key: r.get("decision") for key, r in old.items()})
    rows = [old[key] if old.get(key, {}).get("status") in GONE else {**old.get(key, {}), **item} for key, item in items.items()]
    return rows + [r for key, r in old.items() if key not in items and r["status"] in GONE]


async def tally(company_id, site_id):
    rows = await register.aggregate([{"$match": {"company_id": company_id, "site_id": site_id}},
                                     {"$group": {"_id": "$status", "files": {"$sum": 1}, "bytes": {"$sum": "$size"}}}]).to_list(None)
    out = {status: {"files": 0, "bytes": 0} for status in ("pending", "held", "kept_shared", "kept", "failed", *GONE)}
    for row in rows:
        out[row["_id"]] = {"files": row["files"], "bytes": row["bytes"]}
    out["gone"] = {"files": sum(out[s]["files"] for s in GONE), "bytes": sum(out[s]["bytes"] for s in GONE)}
    return out


async def public(plan, switch_on, at=None):
    if not plan:
        return None
    left = None
    if plan["mode"] == "counting":
        left = max(0, math.ceil((datetime.fromisoformat(plan["due_at"]) - (at or now())).total_seconds() / 86400))
    return {**{k: plan.get(k) for k in ("site_id", "mode", "started_at", "due_at", "started_by_name", "source", "stopped_reason",
                                        "done_at", "last_run", "moved")},
            "days_left": left, "waiting_for_switch": plan["mode"] in ("counting", "deleting") and not switch_on,
            "counts": await tally(plan["company_id"], plan["site_id"])}


async def begin(site, user, source):
    """Starts the 7-day count. The callers have checked: switch on, site inactive."""
    start = now()
    await sync(site["company_id"], site["id"])
    due = (start + timedelta(days=DAYS)).isoformat()
    await plans.update_one({"_id": site["id"]}, {"$set": {
        "company_id": site["company_id"], "site_id": site["id"], "site_name": site["name"], "mode": "counting", "source": source,
        "started_at": start.isoformat(), "due_at": due, "started_by": user["id"], "started_by_name": user.get("name"),
        "stopped_reason": None, "done_at": None, "moved": None}}, upsert=True)
    await note(site, "photos_countdown_started", user, due_at=due, counts=await tally(site["company_id"], site["id"]))
    return due


async def park(site, user, mode, kind, reason=None):
    """Restore, Stop, reactivation or the switch going off: nothing more is deleted until the owner presses Delete photos again."""
    done = await plans.update_one({"_id": site["id"], "mode": {"$in": ["counting", "deleting"]}},
                                  {"$set": {"mode": mode, "stopped_reason": reason, "parked_at": now().isoformat()}})
    if done.modified_count:
        await note(site, kind, user, counts=await tally(site["company_id"], site["id"]))
    return bool(done.modified_count)


async def site_status_changed(site, target, user):
    """Called by the one status door after its proof passed."""
    if target == "active":
        await park(site, user, "kept", "photos_countdown_cancelled", "reactivated")
    elif (await switch(site["company_id"])).get("on"):
        await begin(site, user, "inactivated")


async def set_switch(company, user, on):
    cid, stamp = company["id"], now().isoformat()
    await raw_db.photo_delete_switch.update_one({"_id": cid}, {"$set": {"company_id": cid, "on": on, "at": stamp, "by": user["id"],
                                                                        "by_name": user.get("name")}}, upsert=True)
    if not on:
        async for plan in plans.find({"company_id": cid, "mode": {"$in": ["counting", "deleting"]}}):
            site = {"id": plan["site_id"], "company_id": cid, "name": plan.get("site_name")}
            await park(site, user, "kept" if plan["mode"] == "counting" else "stopped", "photos_switch_stopped", "switch_off")
    await note({"company_id": cid, "id": None, "name": "Photo delete switch"}, "photo_switch_on" if on else "photo_switch_off", user)
    await create_audit_log(cid, "company", cid, "photo_delete_switch", user["id"], user.get("name"), {"on": not on}, {"on": on})


async def blocked(company_id, site_id):
    if not (await switch(company_id)).get("on"):
        return "switch_off"
    site = await raw_db.sites.find_one({"company_id": company_id, "id": site_id}, {"_id": 0, "status": 1})
    return None if (site or {}).get("status") == "inactive" else "active"


async def erase_at(name, path):
    if name == "disk":
        if not os.path.isfile(path):
            return "missing"
        os.remove(path)
        if os.path.exists(path):
            raise RuntimeError("The file is still on the server disk")
        return "deleted"
    return await DRIVERS[name].erase(path)


def places_of(row, fresh):
    """Every place that holds this photo's bytes today."""
    if not fresh:   # first generation: a file on the server's own disk
        return [("Server disk: file", "disk", str(UPLOAD_DIR / row["company_id"] / (row.get("filename") or "")))]
    name = fresh.get("driver") or "emergent"
    words = {"emergent": "Built-in storage", "supabase_archive": "Archive"}
    out = [(f"{words.get(name, 'Supabase')}: file", name, fresh["storage_path"])]
    if fresh.get("thumb_path"):   # an archived photo's preview stays on the working shelf
        small = fresh.get("thumb_driver") or name
        out.append((f"{words.get(small, 'Supabase')}: preview", small, fresh["thumb_path"]))
    shelved = fresh.get("archived_from") or {}
    if name == "supabase_archive" and shelved.get("path") and not shelved.get("erased"):
        out.append(("Supabase: working copy", "supabase", shelved["path"]))
    if name == "supabase" and fresh.get("archive_try"):   # an archive move that did not finish may have left its copy
        out.append(("Archive: unfinished copy", "supabase_archive", fresh["storage_path"]))
    old = fresh.get("moved_from") or {}
    if old.get("path"):
        out.append(("Built-in storage: old copy", "emergent", old["path"]))
        if old.get("thumb_path"):
            out.append(("Built-in storage: old preview", "emergent", old["thumb_path"]))
    return out


async def purge_row(row, night):
    """One photo: asked again -> deleted in every place -> read again -> only then written down as gone."""
    cid, sid, cfg = row["company_id"], row["site_id"], MODULES[row["module"]]
    entry = await raw_db[cfg["collection"]].find_one({"company_id": cid, "id": row["entry_id"]},
                                                     {"_id": 0, "id": 1, **dict.fromkeys(SITE_FIELDS, 1), **({cfg["parent"][1]: 1} if cfg["parent"] else {})})
    fresh = (await file_rows(cid, {row["file_id"]} if row.get("file_id") else set(), {row["filename"]} if not row.get("file_id") else set())).get(row["key"])
    if not entry or await owner_site(cfg, cid, entry) != sid:
        status, reason = "held", "The entry was not found on this site any more"
    else:
        used = (await users_of(cid, {row["file_id"]})).get(row["file_id"], set()) if row.get("file_id") else set()
        status, reason, _ = verdict(sid, entry, fresh, bool(row.get("file_id")), used, row.get("decision"))
    if status == "pending" and not fresh and not re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+", row.get("filename") or ""):
        status, reason = "held", "The file name is not a plain file name"
    if status == "pending" and fresh and await raw_db.uploaded_files.count_documents(
            {"company_id": cid, "_id": {"$ne": fresh["_id"]}, "storage_path": fresh.get("storage_path")}, limit=1):
        status, reason = "held", "The same stored file is used by another photo"
    if status == "pending" and fresh and not fresh.get("storage_path"):
        status, reason = "held", "The file register does not say where this photo is kept"
    if status != "pending":
        await register.update_one({"id": row["id"]}, {"$set": {"status": status, "hold_reason": reason, "soft": False, "tried_night": night}})
        return status
    places = []
    try:
        for label, name, path in places_of(row, fresh):
            places.append({"place": label, "result": await erase_at(name, path)})
            thumbs.drop(path)
    except Exception as error:   # nothing is called deleted; tried again tomorrow night
        tries = row.get("tries", 0) + 1
        await register.update_one({"id": row["id"]}, {"$set": {
            "tries": tries, "tried_night": night, "status": "failed" if tries >= TRIES else "pending", "places": places,
            "last_error": str(getattr(error, "detail", error))[:300] or type(error).__name__}})
        return "failed"
    stamp = now().isoformat()
    await register.update_one({"id": row["id"]}, {"$set": {"status": places[0]["result"], "places": places, "done_at": stamp,
                                                           "tried_night": night, "last_error": None}})
    if fresh:
        await raw_db.uploaded_files.update_one({"_id": fresh["_id"]}, {"$set": {"purged_at": stamp, "purged_how": places[0]["result"]}})
    return places[0]["result"]


async def run_site(plan, at):
    cid, sid = plan["company_id"], plan["site_id"]
    site = {"id": sid, "company_id": cid, "name": plan.get("site_name")}
    why = await blocked(cid, sid)
    if why == "active":
        return await park(site, NIGHT, "kept", "photos_countdown_cancelled", "site is active")
    if why:
        return None   # switch off: every photo stays; the count simply waits
    if plan["mode"] == "counting":
        if at < datetime.fromisoformat(plan["due_at"]):
            return None
        await sync(cid, sid)
        await plans.update_one({"_id": sid, "mode": "counting"}, {"$set": {"mode": "deleting", "deleting_since": now().isoformat()}})
        await note(site, "photos_delete_began", NIGHT, counts=await tally(cid, sid))
    night = (at + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    before, done, moved, halted = await site_ledger(cid, sid, fingerprint=True), {}, [], False
    after = before
    waiting = await register.find({"company_id": cid, "site_id": sid, "status": "pending", "tried_night": {"$ne": night}}, {"id": 1}).limit(BATCH).to_list(None)
    for start in range(0, len(waiting), CHUNK):
        for ref in waiting[start:start + CHUNK]:
            if await blocked(cid, sid) or (await plans.find_one({"_id": sid}, {"mode": 1}) or {}).get("mode") != "deleting":
                halted = True   # Stop, Restore, reactivation or the switch: the rest stays
                break
            row = await register.find_one({"id": ref["id"], "status": "pending"})
            if row:
                result = await purge_row(row, night)
                done[result] = done.get(result, 0) + 1
        # Entries before = after, looked at after every few photos: one difference and nothing more is deleted.
        after = await site_ledger(cid, sid, fingerprint=True)
        moved = [row["label"] for row in after if row not in before] + [row["label"] for row in before if row["key"] not in {r["key"] for r in after}]
        if moved or halted:
            break
    counts = await tally(cid, sid)
    run = {"at": now().isoformat(), "night": night, "done": done, "equal": not moved,
           "entries": sum(r["count"] for r in after), "kinds": len(after)}
    if moved:
        await plans.update_one({"_id": sid, "mode": "deleting"}, {"$set": {"mode": "stopped", "stopped_reason": "numbers_moved", "moved": moved, "last_run": run}})
        await note(site, "photos_stopped_numbers_moved", NIGHT, moved=moved, counts=counts)
    elif not counts["pending"]["files"]:
        finished = await plans.update_one({"_id": sid, "mode": "deleting"}, {"$set": {"mode": "done", "done_at": now().isoformat(), "last_run": run}})
        if finished.modified_count:
            await note(site, "photos_deleted", NIGHT, counts=counts)
    else:
        await plans.update_one({"_id": sid}, {"$set": {"last_run": run}})
    return run


async def night(at=None, company_id=None):
    """The nightly photo work (runs with the 2:30 AM job). `at` lets a rehearsal stand on a later day without waiting."""
    at, runs = at or now(), []
    query = {"mode": {"$in": ["counting", "deleting"]}, **({"company_id": company_id} if company_id else {})}
    import emergency_lock
    closed = await emergency_lock.locked_ids()   # Emergency Lock: nothing is deleted while a company is closed; the count carries on after it opens
    for plan in await plans.find(query).to_list(None):
        if plan.get("company_id") in closed:
            continue
        try:
            runs.append({"site_id": plan["site_id"], "run": await run_site(plan, at)})
        except Exception as error:
            logger.exception("PHOTO_NIGHT_FAILED site=%s", plan["site_id"])
            await plans.update_one({"_id": plan["site_id"]}, {"$set": {"last_error": f"{type(error).__name__}: {str(error)[:200]}"}})
    return runs


async def run_night(run_id=None):
    await night()


async def gone_notes(company_id, keys):
    """file -> the note shown in place of a photo that was deleted for ever."""
    if not keys:
        return {}
    rows = await register.find({"company_id": company_id, "key": {"$in": list(keys)}, "status": {"$in": GONE}},
                               {"_id": 0, "key": 1, "done_at": 1}).to_list(None)
    return {r["key"]: {"at": r.get("done_at"), "text": f"Photo hata di gayi — site inactive · {nice(r.get('done_at'))}"} for r in rows}


async def restamp(company_id):
    """After a backup restore the file register is older than the delete: photos that are gone are marked gone again."""
    async for row in register.find({"company_id": company_id, "status": {"$in": GONE}, "file_id": {"$ne": None}}, {"file_id": 1, "done_at": 1, "status": 1}):
        await raw_db.uploaded_files.update_one({"company_id": company_id, "id": row["file_id"], "purged_at": {"$exists": False}},
                                               {"$set": {"purged_at": row.get("done_at"), "purged_how": row["status"]}})


async def due_of(company_id, site_id):
    """The day this site's photos go, while the 7-day count is running."""
    if not site_id:
        return None
    plan = await plans.find_one({"_id": site_id, "company_id": company_id, "mode": {"$in": ["counting", "deleting"]}}, {"_id": 0, "due_at": 1})
    return plan["due_at"] if plan and (await switch(company_id)).get("on") else None


async def mail_lines(company_id):
    """Short lines for the morning mail: (text, is_red)."""
    lines, at = [], now()
    async for plan in plans.find({"company_id": company_id, "mode": {"$in": ["counting", "deleting", "stopped", "done"]}}):
        name, mode = plan.get("site_name"), plan["mode"]
        if mode == "counting":
            left = max(0, math.ceil((datetime.fromisoformat(plan["due_at"]) - at).total_seconds() / 86400))
            lines.append((f"{name}: photos {'kal' if left <= 1 else f'{left} din me'} hat jayengi", False))
        elif mode == "deleting":
            lines.append((f"{name}: photos hat rahi hain", False))
        elif mode == "stopped" and plan.get("stopped_reason") == "numbers_moved":
            lines.append((f"{name}: photo ki safai ruk gayi — hisaab badla", True))
        elif mode == "done" and (plan.get("done_at") or "") >= (at - timedelta(days=1)).isoformat():
            failed = (await tally(company_id, plan["site_id"]))["failed"]["files"]
            lines.append((f"{name}: photo delete poora" + (f" · {failed} photo nahi mit saki" if failed else ""), bool(failed)))
    return lines
