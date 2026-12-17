"""The person's job slot (owner_app/jobs.py): one row per person per kind (check / excel / pdf) in owner_app_jobs, taken in one atomic step."""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import raw_db

from . import file_reach

JOBS = raw_db.owner_app_jobs
STALE = timedelta(minutes=3)   # a job not heard from for this long stopped with its server: the phone starts it again
NAMES, MADE = {"check": "Check everything", "excel": "Excel", "pdf": "PDF"}, []


def stamp() -> str:
    return datetime.now(UTC).isoformat()


def slot(user: dict, kind: str) -> dict:
    return {"company_id": user["company_id"], "user_id": user["id"], "kind": kind}


def active(doc: dict | None) -> bool:
    return bool(doc) and doc["status"] in ("queued", "running") and datetime.fromisoformat(doc["seen_at"]) >= datetime.now(UTC) - STALE


async def claim(user: dict, kind: str, what: dict) -> tuple[str, bool]:
    """One atomic step takes the person's slot for this kind when it is free (finished, stopped or none yet): (new id, True). The same work
    still running: (its id, False) (R-BUG-548, a second tap). Other work still running: refused, so a running job is never thrown away (R-BUG-580)."""
    if not MADE:
        await JOBS.create_index([("company_id", 1), ("user_id", 1), ("kind", 1)], unique=True)
        await JOBS.create_index("id", name="job_id")   # R-BUG-581: progress and "still here" marks find the row by id
        MADE.append(True)
    fresh = {"id": str(uuid.uuid4()), "what": what, "reach": await file_reach.of(user), "status": "queued", "done": 0, "total": 0, "result": None,
             "file": None, "error": None, "error_status": None, "started_at": stamp(), "finished_at": None, "seen_at": stamp()}
    free = {"$or": [{"status": {"$nin": ["queued", "running"]}}, {"seen_at": {"$lt": (datetime.now(UTC) - STALE).isoformat()}}]}
    for _ in range(2):   # the running one may end between the two steps: then the slot is free on the second go
        if await JOBS.find_one_and_update({**slot(user, kind), **free}, {"$set": fresh}, projection={"_id": 1}):
            return fresh["id"], True
        try:
            await JOBS.insert_one({**slot(user, kind), **fresh})
            return fresh["id"], True
        except DuplicateKeyError:
            doc = await JOBS.find_one(slot(user, kind), {"_id": 0, "id": 1, "what": 1, "status": 1, "seen_at": 1})
        if active(doc) and doc["what"] == what:
            return doc["id"], False
        if active(doc):
            raise HTTPException(409, f"Aapki ek {NAMES[kind]} abhi ban rahi hai. Uske poora hone ke baad nayi shuru kijiye.")
    raise HTTPException(409, "Kaam shuru nahi ho paya, dobara try kijiye.")
