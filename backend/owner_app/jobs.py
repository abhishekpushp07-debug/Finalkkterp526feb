"""5.4 (App Agent: "Check everything aur Export background me"): a long Check everything (all 105 phone reports and their forms) or a big
Excel / PDF runs on the server after the phone's request has returned; the phone asks how far it is and takes the answer or file when done.
One job per person per kind (check / excel / pdf): a start while the same work still runs gives that job back (R-BUG-548), other work still
running is refused (R-BUG-580); otherwise it replaces the person's last one, so answers and files never pile up. GET /jobs/latest/{kind} finds it again after the app was closed (R-BUG-555).
Nothing touches the company's books: a job row lives in its own collection (owner_app_jobs), readable only by the person who started it."""
import asyncio
from collections.abc import Awaitable, Callable

from bson import Binary
from fastapi import HTTPException

from . import check, file_reach, files, first50, registry
from .job_slot import JOBS, active, claim, slot, stamp

BEAT = 20                      # seconds between "still working" marks
MOST_BYTES = 15_000_000        # a file larger than this is not kept (the phone is asked to narrow the dates)
GATE = asyncio.Semaphore(2)    # at most two background jobs at a time on one server; the rest wait their turn (status "queued")
COMPANY: dict = {}             # R-BUG-557: one job at a time per company, so one company never takes both places
RUNNING: set = set()           # keeps each running job alive until it ends
HIDE = {"_id": 0, "file.bytes": 0}


async def note(job_id: str, **fields: object) -> None:
    await JOBS.update_one({"id": job_id}, {"$set": {**fields, "seen_at": stamp()}})


async def beat(job_id: str) -> None:
    while True:
        await asyncio.sleep(BEAT)
        await note(job_id)


def launch(job_id: str, company_id: str, work: Callable[[], Awaitable[dict]]) -> None:
    async def run() -> None:
        alive = asyncio.ensure_future(beat(job_id))   # R-BUG-549: "still here" marks while waiting in the queue too
        try:
            async with COMPANY.setdefault(company_id, asyncio.Semaphore(1)), GATE:
                await note(job_id, status="running")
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
    """Check everything: the 105 (first 50 + Naye 25 + Aur kaam 30) and their forms this person may open; `done` / `total` = reports checked."""
    job_id, fresh = await claim(user, "check", {"reports": "phone"})
    if not fresh:
        return job_id
    wanted = (*first50.PHONE, *(v for k in first50.PHONE for v in first50.DIKHAO.get(k, ())))
    await note(job_id, total=sum(1 for r in wanted if (s := registry.REPORTS.get(r)) and s.get("read") and registry.allowed(user, s)))
    count = [0]

    def tick(_task: object) -> None:   # R-BUG-573: the count only goes up, whatever order the writes land in
        count[0] += 1
        asyncio.ensure_future(JOBS.update_one({"id": job_id}, {"$max": {"done": count[0]}, "$set": {"seen_at": stamp()}}))

    async def work() -> dict:   # R-BUG-573: the finished row says every report checked, whatever the counter writes still in flight
        result = await check.every(reader, user, first50.PHONE, tick)
        return {"result": result, "done": len(result["reports"]), "reach": await reach_at_end(job_id, reader)}   # R-BUG-602
    launch(job_id, user["company_id"], work)
    return job_id


async def reach_at_end(job_id: str, reader: object) -> dict | None:
    """R-BUG-594 / 602: the wider of the reach when queued and when the work ends; a right the work used stays needed to see its answer."""
    queued = (await JOBS.find_one({"id": job_id}, {"_id": 0, "reach": 1}) or {}).get("reach")
    return file_reach.widest(queued, await file_reach.live(reader)) if queued else None


async def start_file(reader: object, user: dict, report_id: str, fmt: str, query: dict) -> str:
    """One report's Excel / PDF with the filters on screen (files.py: every row, its tiles and footers)."""
    job_id, fresh = await claim(user, fmt, {"report": report_id, "query": query})
    if not fresh:
        return job_id

    async def work() -> dict:
        content, media, name = await files.make(reader, user, report_id, fmt, query)
        if len(content) > MOST_BYTES:
            raise HTTPException(409, "File bahut badi ban rahi hai. Tareekh ya site chhoti karke dobara banaiye.")
        return {"file": {"bytes": Binary(content), "media": media, "name": name, "size": len(content)}, "reach": await reach_at_end(job_id, reader)}
    launch(job_id, user["company_id"], work)
    return job_id


def may_open(user: dict, report_id: str) -> bool:
    spec = registry.REPORTS.get(report_id)
    return bool(spec) and registry.allowed(user, spec)


async def rights_now(user: dict, doc: dict) -> dict:
    """R-BUG-567: a kept answer or file shows only what this person may open today (rights taken away since: not shown)."""
    if doc["kind"] == "check" and doc.get("result") and (reason := file_reach.lost(await file_reach.of(user), doc.get("reach"))):
        doc.update(status="failed", result=None, error=f"{reason} Check everything dobara chalaiye.")   # R-BUG-602: wallet / balance figures inside
    if doc["kind"] == "check" and doc.get("result"):   # R-BUG-579: the whole answer is made again from the rows still shown
        doc["result"] = check.summary([r for r in doc["result"].get("reports") or [] if may_open(user, r["report"]["id"])])
    elif doc["kind"] != "check" and not (may_open(user, doc["what"]["report"]) and (user.get("is_owner") or user.get("is_super_admin")
                                                                                    or files.RIGHT in user.get("permission_keys", []))):
        raise HTTPException(403, "Is report ya uski Excel / PDF ka haq ab aapke paas nahi hai.")
    return doc


async def shown(user: dict, doc: dict | None) -> dict:
    if not doc:
        raise HTTPException(404, "Yeh kaam nahi mila (naya kaam shuru hone par purana hat jaata hai). Dobara shuru kijiye.")
    if doc["status"] in ("queued", "running") and not active(doc):
        doc.update(status="failed", error="Server beech me ruk gaya, kaam poora nahi hua. Dobara shuru kijiye.")
    return await rights_now(user, doc)


async def status(user: dict, job_id: str) -> dict:
    return await shown(user, await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": user["id"]}, HIDE))


async def latest(user: dict, kind: str) -> dict:
    """R-BUG-555: this person's last job of this kind (check / excel / pdf), to pick up after the app was closed."""
    if kind not in ("check", "excel", "pdf"):
        raise HTTPException(404, "Not Found")
    return await shown(user, await JOBS.find_one(slot(user, kind), HIDE))


async def file(user: dict, job_id: str) -> tuple[bytes, str, str]:
    doc = await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": user["id"], "kind": {"$in": ["excel", "pdf"]}}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Yeh file nahi mili. Dobara banaiye.")
    await file_reach.still(user, await rights_now(user, doc))   # R-BUG-567 / 584: every right and site the file was made with
    if doc["status"] != "done" or not doc.get("file"):
        raise HTTPException(409, "File abhi taiyaar nahi hui." if doc["status"] in ("queued", "running") else doc.get("error") or "File nahi bani.")
    return bytes(doc["file"]["bytes"]), doc["file"]["media"], doc["file"]["name"]
