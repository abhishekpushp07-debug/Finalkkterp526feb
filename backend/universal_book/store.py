"""Book jobs: a book is prepared in the background and kept; its PDF and Excel are drawn from the kept book.

Only this package's own collections are written (universal_book_jobs / _parts / _views); business data is only read.
Nothing is ever deleted: a person keeps a few book places, and a new book is written over that person's oldest one.
A saved view that is removed is only marked as removed.
"""
import asyncio
import gzip
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from business_commands.context import request_context
from deps import raw_db

from . import book, pdf, xlsx

logger = logging.getLogger("universal_book")
JOBS, PARTS, VIEWS = raw_db.universal_book_jobs, raw_db.universal_book_parts, raw_db.universal_book_views
SLICE, PAGES_PER_PART, PLACES, AT_ONCE = 8_000_000, 40, 3, 2
STALE = timedelta(minutes=20)
FILES = {"pdf": ("application/pdf", "pdf"), "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")}
GONE = "This book is no longer kept. Prepare it again."
MONTHLY = "monthly"   # the keeper of the automatic monthly books: every Owner / Super Admin of the company may open them
running, indexed = set(), False


def now():
    return datetime.now(timezone.utc)


def aware(moment):
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


async def ready():
    global indexed
    if indexed:
        return
    await asyncio.gather(PARTS.create_index([("place", 1), ("name", 1), ("index", 1)], unique=True),
                         JOBS.create_index([("company_id", 1), ("user_id", 1), ("place", 1)], unique=True), JOBS.create_index("id"),
                         VIEWS.create_index([("company_id", 1), ("name_key", 1)], unique=True))
    indexed = True


def pack(value):
    return gzip.compress(json.dumps(value, separators=(",", ":"), default=str).encode(), 5)


def unpack(data):
    return json.loads(gzip.decompress(data))


def place_of(job):
    return f"{job['user_id']}:{job['place']}"


async def put(job, name, data):
    """Write one named piece of a book over whatever that place held before."""
    batch, cuts = str(uuid.uuid4()), range(0, max(len(data), 1), SLICE)
    for index, at in enumerate(cuts):
        key = {"place": place_of(job), "name": name, "index": index}
        await PARTS.replace_one(key, {**key, "job_id": job["id"], "company_id": job["company_id"], "batch": batch, "of": len(cuts),
                                      "data": data[at:at + SLICE], "written": now()}, upsert=True)


async def get(job, name):
    rows = await PARTS.find({"place": place_of(job), "name": name, "job_id": job["id"], "company_id": job["company_id"]},
                            {"_id": 0, "data": 1, "batch": 1, "of": 1}).sort("index", 1).to_list(None)
    rows = [row for row in rows if row["batch"] == rows[0]["batch"]]
    if not rows or len(rows) != rows[0]["of"]:
        raise HTTPException(404, GONE)
    return b"".join(row["data"] for row in rows)


async def mark(job, **changes):
    await JOBS.update_one({"id": job["id"]}, {"$set": {**changes, "updated": now()}})


def active(job):
    return job["status"] in ("queued", "running") and aware(job["updated"]) > now() - STALE


async def revision(company_id):
    """The company's save counter, read when no save is in progress."""
    for _ in range(20):
        if not await raw_db.business_locks.find_one({"_id": company_id}, {"_id": 1}):
            break
        await asyncio.sleep(0.5)
    row = await raw_db.business_read_versions.find_one({"_id": company_id}, {"_id": 0, "revision": 1})
    return (row or {}).get("revision", 0)


async def keep(job, data):
    outline = []
    for section in data["sections"]:
        pages = section.pop("entities")
        await put(job, f"section:{section['key']}", pack(section))
        for index in range(0, len(pages), PAGES_PER_PART):
            await put(job, f"pages:{section['key']}:{index // PAGES_PER_PART}", pack(pages[index:index + PAGES_PER_PART]))
        outline.append({"key": section["key"], "title": section["title"], "tagline": section["tagline"], "used": section["used"], "entity_label": section["entity_label"],
                        "error": section.get("error"), "pages": [{"title": p["title"], "subtitle": p["subtitle"], "tag": p["tag"]} for p in pages]})
    await put(job, "outline", pack(outline))
    return [{"key": s["key"], "title": s["title"], "pages": len(s["pages"])} for s in outline]


async def whole(job):
    """The kept book, put back together for the PDF and Excel writers."""
    sections = []
    for entry in unpack(await get(job, "outline")):
        section = unpack(await get(job, f"section:{entry['key']}"))
        section["entities"] = []
        for index in range(0, len(entry["pages"]), PAGES_PER_PART):
            section["entities"] += unpack(await get(job, f"pages:{entry['key']}:{index // PAGES_PER_PART}"))
        sections.append(section)
    return {"meta": job["meta"], "sections": sections}


async def prepare(job, user, state):
    company_id = job["company_id"]
    try:
        await mark(job, status="running", step="Reading the company's figures")
        for _ in range(3):
            before = await revision(company_id)
            request_context.set({"path": "/api/universal-report/jobs", "method": "GET", "company_id": company_id, "read_revision": before})
            data = await book.build(user, state)
            settled = await revision(company_id) == before
            if settled:
                break
            await mark(job, step="Entries were saved meanwhile; reading again")
        data["meta"]["stable"] = settled
        await mark(job, step="Putting the book together")
        sections = await keep(job, data)
        await mark(job, status="done", step="", meta=data["meta"], sections=sections)
    except HTTPException as error:
        await mark(job, status="failed", error=str(error.detail))
    except Exception:
        logger.exception("universal book %s failed", job["id"])
        await mark(job, status="failed", error="The book could not be prepared. Please try again.")


def launch(work):
    task = asyncio.create_task(work)
    running.add(task)
    task.add_done_callback(running.discard)


async def free_place(mine):
    """An unused place, or the place of this person's oldest book that is not being prepared right now."""
    kept = await JOBS.find(mine, {"_id": 0, "place": 1, "status": 1, "updated": 1}).sort("created", 1).to_list(None)
    unused = [n for n in range(PLACES) if n not in {job["place"] for job in kept}]
    if unused:
        return unused[0]
    idle = [job["place"] for job in kept if not active(job)]
    if not idle:
        raise HTTPException(429, "Your earlier books are still being prepared. Wait for one to finish.")
    return idle[0]


async def start(user, state):
    await ready()
    mine = {"company_id": user["company_id"], "user_id": user["id"]}
    busy = await JOBS.count_documents({"company_id": user["company_id"], "status": {"$in": ["queued", "running"]}, "updated": {"$gt": now() - STALE}})
    if busy >= AT_ONCE:
        raise HTTPException(429, "Two books are already being prepared for this company. Wait for one to finish.")
    place = await free_place(mine)
    job = {"id": str(uuid.uuid4()), **mine, "place": place, "user_name": user.get("name") or "", "state": state.model_dump(), "status": "queued",
           "step": "Waiting to start", "error": "", "meta": None, "sections": [], "files": {}, "created": now(), "updated": now()}
    await JOBS.replace_one({**mine, "place": place}, dict(job), upsert=True)
    launch(prepare(job, user, state))
    return public(job)


async def keep_monthly(user, state, month):
    """The automatic book of one month (YYYY-MM): prepared here and now, in a place of its own, so three months stay kept."""
    await ready()
    mine = {"company_id": user["company_id"], "user_id": MONTHLY, "place": int(month[5:]) % PLACES}
    job = {"id": str(uuid.uuid4()), **mine, "month": month, "user_name": user.get("name") or "", "state": state.model_dump(), "status": "queued",
           "step": "Waiting to start", "error": "", "meta": None, "sections": [], "files": {}, "created": now(), "updated": now()}
    await JOBS.replace_one(mine, dict(job), upsert=True)
    await prepare(job, user, state)
    return await JOBS.find_one({"id": job["id"]}, {"_id": 0})


async def monthly_book(company_id, month):
    return await JOBS.find_one({"company_id": company_id, "user_id": MONTHLY, "month": month, "status": "done"}, {"_id": 0})


async def monthly_books(company_id):
    """The automatic monthly books still kept, newest first."""
    rows = await JOBS.find({"company_id": company_id, "user_id": MONTHLY, "status": "done"},
                           {"_id": 0, "id": 1, "month": 1, "meta.period": 1, "meta.generated_at": 1}).sort("month", -1).to_list(PLACES)
    return [{"id": r["id"], "month": r["month"], "period": r["meta"]["period"]["text"], "prepared": r["meta"]["generated_at"]} for r in rows]


async def find(user, job_id):
    job = await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": {"$in": [user["id"], MONTHLY]}}, {"_id": 0})
    if not job:
        raise HTTPException(404, GONE)
    if job["status"] in ("queued", "running") and not active(job):
        job.update(status="failed", error="Preparing this book was interrupted. Please prepare it again.")
        await mark(job, status="failed", error=job["error"])
    return job


def public(job):
    return {**{k: job[k] for k in ("id", "state", "status", "step", "error", "meta", "sections")}, "month": job.get("month"),
            "files": {fmt: {k: v for k, v in entry.items() if k != "started"} for fmt, entry in (job.get("files") or {}).items()},
            "created": aware(job["created"]).isoformat()}


async def draw(job, fmt):
    try:
        data = await whole(job)
        if fmt == "pdf":
            content, pages = await asyncio.to_thread(pdf.render, data)
        else:
            content, pages = await asyncio.to_thread(xlsx.render, data), None
        await put(job, f"file:{fmt}", content)
        await mark(job, **{f"files.{fmt}": {"status": "done", "size": len(content), "pages": pages}})
    except Exception:
        logger.exception("universal book %s: %s failed", job["id"], fmt)
        await mark(job, **{f"files.{fmt}": {"status": "failed", "error": "This file could not be made. Please try again."}})


async def make_file(user, job_id, fmt):
    if fmt not in FILES:
        raise HTTPException(404, "Unknown file type")
    job = await find(user, job_id)
    if job["status"] != "done":
        raise HTTPException(409, "The book is not ready yet")
    entry = (job.get("files") or {}).get(fmt) or {}
    fresh = entry.get("status") == "running" and aware(entry["started"]) > now() - STALE
    if entry.get("status") != "done" and not fresh:
        entry = {"status": "running", "started": now()}
        await mark(job, **{f"files.{fmt}": entry})
        launch(draw(job, fmt))
    return {k: v for k, v in entry.items() if k != "started"}


async def file_of(user, job_id, fmt):
    job = await find(user, job_id)
    if ((job.get("files") or {}).get(fmt) or {}).get("status") != "done":
        raise HTTPException(409, "This file is not ready yet")
    meta = job["meta"]
    name = "".join(c if c.isalnum() else "-" for c in meta["company"]).strip("-") or "company"
    return await get(job, f"file:{fmt}"), FILES[fmt][0], f"Universal-Report-{name}-{meta['as_of']}.{FILES[fmt][1]}"


async def outline(user, job_id):
    job = await find(user, job_id)
    if job["status"] != "done":
        raise HTTPException(409, "The book is not ready yet")
    return job, unpack(await get(job, "outline"))


async def section(user, job_id, key):
    job, entries = await outline(user, job_id)
    if key not in {entry["key"] for entry in entries}:
        raise HTTPException(404, "This chapter is not in the book")
    return unpack(await get(job, f"section:{key}"))


async def page(user, job_id, key, index):
    job, entries = await outline(user, job_id)
    entry = next((e for e in entries if e["key"] == key), None)
    if not entry or not 0 <= index < len(entry["pages"]):
        raise HTTPException(404, "This page is not in the book")
    return unpack(await get(job, f"pages:{key}:{index // PAGES_PER_PART}"))[index % PAGES_PER_PART]


async def views(user):
    return await VIEWS.find({"company_id": user["company_id"], "removed": {"$ne": True}},
                            {"_id": 0, "id": 1, "name": 1, "state": 1, "saved_by": 1, "saved_at": 1}).sort("name_key", 1).to_list(200)


async def save_view(user, name, state):
    await ready()
    name = " ".join(name.split())
    if not name:
        raise HTTPException(400, "Give the view a name")
    key = {"company_id": user["company_id"], "name_key": name.lower()}
    if not await VIEWS.find_one({**key, "removed": {"$ne": True}}, {"_id": 1}) and len(await views(user)) >= 100:
        raise HTTPException(400, "100 saved views is the limit. Remove one you no longer use.")
    await VIEWS.update_one(key, {"$set": {"name": name, "state": state.model_dump(), "saved_by": user.get("name") or "", "saved_at": now().isoformat(), "removed": False},
                                 "$setOnInsert": {"id": str(uuid.uuid4())}}, upsert=True)
    return await views(user)


async def remove_view(user, view_id):
    """Removing a saved view only hides it; the record stays."""
    result = await VIEWS.update_one({"company_id": user["company_id"], "id": view_id, "removed": {"$ne": True}},
                                    {"$set": {"removed": True, "removed_by": user.get("name") or "", "removed_at": now().isoformat()}})
    if not result.matched_count:
        raise HTTPException(404, "This saved view no longer exists")
    return await views(user)
