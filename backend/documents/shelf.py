"""Photo shelves, the foundation.

1. Old files: whatever the built-in storage still holds is brought to Supabase: copy -> read back -> same fingerprint ->
   only then the file's pointer changes. A file that fails any step stays exactly where it was; its old copy is not touched.
2. Delete test: a throwaway file is saved, read, deleted and read again. "deleted" is said only when the storage says "not there".
No photo of any entry is deleted from here: erase() is used on the throwaway test file only.
"""
import asyncio
import contextvars
import hashlib
import io
import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from PIL import Image
from pymongo.errors import DuplicateKeyError

from deps import raw_db
from .drivers import DRIVERS, MARKER, supabase_config

OLD = {"storage_path": {"$exists": True, "$ne": None}, "driver": {"$in": [None, "emergent"]}, "purged_at": {"$exists": False}}
KINDS = ("move", "delete_test")
STOP_AFTER = 5
_tasks = set()


def now():
    return datetime.now(timezone.utc).isoformat()


async def register(company_id):
    """The company's file register in numbers: everything stored, and what the built-in storage still holds."""
    rows = await raw_db.uploaded_files.aggregate([
        {"$match": {"company_id": company_id, "storage_path": {"$exists": True, "$ne": None}, "purged_at": {"$exists": False}}},
        {"$group": {"_id": {"old": {"$eq": [{"$ifNull": ["$driver", "emergent"]}, "emergent"]}, "gone": {"$eq": ["$is_deleted", True]}},
                    "files": {"$sum": 1}, "bytes": {"$sum": {"$ifNull": ["$size", 0]}}}}]).to_list(None)
    out = dict.fromkeys(("files", "bytes", "builtin_files", "builtin_bytes", "builtin_in_use", "builtin_removed"), 0)
    for row in rows:
        out["files"] += row["files"]
        out["bytes"] += row["bytes"]
        if row["_id"]["old"]:
            out["builtin_files"] += row["files"]
            out["builtin_bytes"] += row["bytes"]
            out["builtin_removed" if row["_id"]["gone"] else "builtin_in_use"] += row["files"]
    return out


async def move_one(row):
    """Returns (problem, bytes read back from Supabase). The pointer changes only after the copy matched."""
    name = "supabase_drive" if row.get("module") == "drive" else "supabase"
    source, target = DRIVERS["emergent"], DRIVERS[name]
    kind = row.get("content_type") or "application/octet-stream"
    if kind not in target.types:
        return "Supabase does not take this kind of file", 0
    data = await source.get(row["storage_path"])
    mark = hashlib.sha256(data).hexdigest()
    if data == MARKER or (row.get("sha256") and mark != row["sha256"]) or (row.get("size") and len(data) != row["size"]):
        return "The stored file does not match its own fingerprint", 0
    path = await target.put(row["storage_path"], data, kind)
    if hashlib.sha256(await target.get(path)).hexdigest() != mark:
        return "The copy in Supabase does not match", 0
    thumb = row.get("thumb_path")
    if thumb:
        small = await source.get(thumb)
        await target.put(thumb, small, "image/webp")
        if await target.get(thumb) != small:
            return "The preview copy in Supabase does not match", 0
    done = await raw_db.uploaded_files.update_one(
        {"_id": row["_id"], "driver": row.get("driver"), "storage_path": row["storage_path"]},
        {"$set": {"driver": name, "storage_path": path, "sha256": row.get("sha256") or mark,
                  "moved_from": {"driver": "emergent", "path": row["storage_path"], "thumb_path": thumb, "at": now()}}})
    return (None, len(data)) if done.modified_count else ("The file's record changed meanwhile", 0)


async def beat(job, **fields):
    await raw_db.storage_jobs.update_one({"id": job["id"]}, {"$set": {**fields, "beat_at": now()}})


async def run_move(job):
    cid = job["company_id"]
    rows = await raw_db.uploaded_files.find({"company_id": cid, **OLD}).sort("uploaded_at", 1).to_list(None)
    before = {"files": len(rows), "bytes": sum(int(r.get("size") or 0) for r in rows)}
    await beat(job, total=len(rows), done=0, before=before, register_before=await register(cid))
    moved, kept, failing = {"files": 0, "bytes": 0}, [], 0
    for index, row in enumerate(rows, 1):
        if failing >= STOP_AFTER:
            problem, size = "Not tried: the storage stopped answering", 0
        else:
            try:
                problem, size = await move_one(row)
                failing = 0
            except HTTPException as error:
                problem, size, failing = str(error.detail), 0, failing + 1
            except Exception as error:   # one bad file must not stop the rest
                problem, size, failing = type(error).__name__, 0, failing + 1
        if problem:
            kept.append({"id": row.get("id"), "name": row.get("original_name") or row.get("filename"),
                         "bytes": int(row.get("size") or 0), "reason": problem})
        else:
            moved["files"] += 1
            moved["bytes"] += size
        await beat(job, done=index, moved=moved)
    left = {"files": len(kept), "bytes": sum(item["bytes"] for item in kept)}
    return {"moved": moved, "left": left, "kept": kept[:200], "register_after": await register(cid),
            "equal": moved["files"] + left["files"] == before["files"] and moved["bytes"] + left["bytes"] == before["bytes"]}


def sample_file():
    out = io.BytesIO()
    Image.new("RGB", (16, 16), (13, 148, 136)).save(out, "PNG")
    return out.getvalue()


async def prove_delete(name, path):
    """save -> read -> delete -> read again must say "not there"."""
    storage, data, steps = DRIVERS[name], sample_file(), []
    try:
        await storage.put(path, data, "image/png")
        steps.append({"step": "save", "ok": True})
        steps.append({"step": "read", "ok": await storage.get(path) == data})
        if steps[-1]["ok"]:
            steps.append({"step": "delete", "ok": True, "how": await storage.erase(path)})
            steps.append({"step": "read_again", "ok": await storage.gone(path)})
    except HTTPException as error:
        steps.append({"step": "stopped", "ok": False, "note": str(error.detail)})
    passed = len(steps) == 4 and all(step["ok"] for step in steps)
    return {"storage": name, "label": storage.label, "result": steps[2]["how"] if passed else "failed", "steps": steps}


async def run_delete_test(job):
    cid, results = job["company_id"], []
    if supabase_config():
        results.append(await prove_delete("supabase", f"sitepe/{cid}/_selftest/{job['id']}.png"))
    else:
        results.append({"storage": "supabase", "label": DRIVERS["supabase"].label, "result": "not_connected", "steps": []})
    if os.environ.get("EMERGENT_LLM_KEY"):
        # One fixed place per company: the built-in storage keeps every path for ever.
        results.append(await prove_delete("emergent", f"sitepe/{cid}/_selftest/delete-test.png"))
    return {"results": results,
            "passed": results[0]["result"] == "deleted" and all(r["result"] in ("deleted", "blanked") for r in results)}


async def _run(job):
    try:
        result = await (run_move if job["kind"] == "move" else run_delete_test)(job)
        await beat(job, status="done", finished_at=now(), **result)
    except Exception as error:
        await beat(job, status="failed", finished_at=now(), error=f"{type(error).__name__}: {str(getattr(error, 'detail', error))[:300]}")


async def sweep(company_id, kind):
    """A run whose server went away stops beating: it is closed, so it can be started again."""
    stale = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    await raw_db.storage_jobs.update_many(
        {"company_id": company_id, "kind": kind, "status": "running", "beat_at": {"$lt": stale}},
        {"$set": {"status": "stopped", "finished_at": now(), "error": "The server restarted while this was running. Start it again: it carries on."}})


async def latest(company_id, kind):
    await sweep(company_id, kind)
    return await raw_db.storage_jobs.find_one({"company_id": company_id, "kind": kind}, {"_id": 0}, sort=[("started_at", -1)])


async def start(company_id, kind, user):
    await sweep(company_id, kind)
    job = {"id": str(uuid.uuid4()), "company_id": company_id, "kind": kind, "status": "running", "by": user["id"],
           "by_name": user.get("name"), "started_at": now(), "beat_at": now()}
    try:
        await raw_db.storage_jobs.insert_one(dict(job))
    except DuplicateKeyError:
        raise HTTPException(409, "Yeh kaam abhi chal raha hai. Poora hone dijiye.") from None
    # Its own empty context: the run outlives the request and must not write into the request's save journal.
    task = asyncio.get_running_loop().create_task(_run(job), context=contextvars.Context())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return job
