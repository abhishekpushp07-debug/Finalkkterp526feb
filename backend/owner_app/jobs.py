"""5.4 (App Agent: "Check everything aur Export background me"): a long Check everything (all 75 phone reports and their forms) or a big
Excel / PDF runs on the server after the phone's request has returned; the phone asks how far it is and takes the answer or file when done.
One job per person per kind (check / excel / pdf): a new start replaces that person's last one, so answers and files never pile up.
Nothing touches the company's books: a job row lives in its own collection (owner_app_jobs), readable only by the person who started it."""
import asyncio
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from bson import Binary
from fastapi import HTTPException

from deps import raw_db

from . import check, files, first50, registry

JOBS = raw_db.owner_app_jobs
STALE = timedelta(minutes=3)   # a job not heard from for this long stopped with its server: the phone starts it again
BEAT = 20                      # seconds between "still working" marks
MOST_BYTES = 15_000_000        # a file larger than this is not kept (the phone is asked to narrow the dates)
GATE = asyncio.Semaphore(2)    # at most two background jobs at a time on one server; the rest wait their turn (status "queued")
RUNNING: set = set()           # keeps each running job alive until it ends
HIDE = {"_id": 0, "file.bytes": 0}


def stamp() -> str:
    return datetime.now(UTC).isoformat()


def slot(user: dict, kind: str) -> dict:
    return {"company_id": user["company_id"], "user_id": user["id"], "kind": kind}


async def note(job_id: str, **fields: object) -> None:
    await JOBS.update_one({"id": job_id}, {"$set": {**fields, "seen_at": stamp()}})


async def begin(user: dict, kind: str, what: dict) -> str:
    """A fresh row for this person and kind, replacing the last one; its old task, if still running, writes to an id that is gone."""
    job_id = str(uuid.uuid4())
    await JOBS.create_index([("company_id", 1), ("user_id", 1), ("kind", 1)], unique=True)
    await JOBS.replace_one(slot(user, kind), {**slot(user, kind), "id": job_id, "what": what, "status": "queued", "done": 0, "total": 0, "result": None,
                                              "file": None, "error": None, "started_at": stamp(), "finished_at": None, "seen_at": stamp()}, upsert=True)
    return job_id


async def beat(job_id: str) -> None:
    while True:
        await asyncio.sleep(BEAT)
        await note(job_id)


def launch(job_id: str, work: Callable[[], Awaitable[dict]]) -> None:
    async def run() -> None:
        async with GATE:
            alive = asyncio.ensure_future(beat(job_id))
            await note(job_id, status="running")
            try:
                await note(job_id, status="done", finished_at=stamp(), **await work())
            except HTTPException as error:
                await note(job_id, status="failed", finished_at=stamp(), error=str(error.detail), error_status=error.status_code)
            except Exception as error:   # noqa: BLE001  a background job says what failed; it never dies silently
                await note(job_id, status="failed", finished_at=stamp(), error=f"Kaam poora nahi hua ({type(error).__name__}). Dobara shuru kijiye.")
            finally:
                alive.cancel()
    task = asyncio.ensure_future(run())
    RUNNING.add(task)
    task.add_done_callback(RUNNING.discard)


async def start_check(reader: object, user: dict) -> str:
    """Check everything: the 75 (first 50 + Naye 25) and their forms that this person may open; `done` / `total` = reports checked."""
    job_id = await begin(user, "check", {"reports": "phone"})
    wanted = (*first50.PHONE, *(v for k in first50.PHONE for v in first50.DIKHAO.get(k, ())))
    await note(job_id, total=sum(1 for r in wanted if (s := registry.REPORTS.get(r)) and s.get("read") and registry.allowed(user, s)))
    count = [0]

    def tick(_task: object) -> None:
        count[0] += 1
        asyncio.ensure_future(note(job_id, done=count[0]))

    async def work() -> dict:
        return {"result": await check.every(reader, user, first50.PHONE, tick)}
    launch(job_id, work)
    return job_id


async def start_file(reader: object, user: dict, report_id: str, fmt: str, query: dict) -> str:
    """One report's Excel / PDF with the filters on screen (files.py: every row, its tiles and footers)."""
    job_id = await begin(user, fmt, {"report": report_id, "query": query})

    async def work() -> dict:
        content, media, name = await files.make(reader, user, report_id, fmt, query)
        if len(content) > MOST_BYTES:
            raise HTTPException(409, "File bahut badi ban rahi hai. Tareekh ya site chhoti karke dobara banaiye.")
        return {"file": {"bytes": Binary(content), "media": media, "name": name, "size": len(content)}}
    launch(job_id, work)
    return job_id


async def status(user: dict, job_id: str) -> dict:
    doc = await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": user["id"]}, HIDE)
    if not doc:
        raise HTTPException(404, "Yeh kaam nahi mila (naya kaam shuru hone par purana hat jaata hai). Dobara shuru kijiye.")
    if doc["status"] in ("queued", "running") and datetime.fromisoformat(doc["seen_at"]) < datetime.now(UTC) - STALE:
        doc.update(status="failed", error="Server beech me ruk gaya, kaam poora nahi hua. Dobara shuru kijiye.")
    return doc


async def file(user: dict, job_id: str) -> tuple[bytes, str, str]:
    doc = await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": user["id"], "kind": {"$in": ["excel", "pdf"]}}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Yeh file nahi mili. Dobara banaiye.")
    if doc["status"] != "done" or not doc.get("file"):
        raise HTTPException(409, "File abhi taiyaar nahi hui." if doc["status"] in ("queued", "running") else doc.get("error") or "File nahi bani.")
    return bytes(doc["file"]["bytes"]), doc["file"]["media"], doc["file"]["name"]
