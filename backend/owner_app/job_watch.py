"""R-BUG-594 / 602: a background job's reach (rights, sites, wallets) watched while it runs, so its answer or file is shown only to whom
could see everything the work read."""
import asyncio
from collections.abc import Awaitable, Callable
from contextlib import suppress

from fastapi import HTTPException

from . import file_reach
from .job_slot import JOBS

WATCH = 2   # seconds between reads of the person's reach while a job runs


async def watched(job_id: str, reader: object, work: Callable[[], Awaitable[dict]]) -> dict:
    """R-BUG-594 / 602: while the work runs the person's reach is read again every WATCH seconds; the widest seen (queue, run, end) is kept,
    so a right the work used stays needed to see its answer or file, even one given and taken back while it ran."""
    seen = [(await JOBS.find_one({"id": job_id}, {"_id": 0, "reach": 1}) or {}).get("reach")]

    async def watch() -> None:
        while True:
            with suppress(HTTPException):   # signed out meanwhile: the read at the end says so
                seen[0] = file_reach.widest(seen[0], await file_reach.live(reader))
            await asyncio.sleep(WATCH)
    eye = asyncio.ensure_future(watch()) if seen[0] else None
    try:
        out = await work()
    finally:
        if eye:
            eye.cancel()
    return {**out, "reach": file_reach.widest(seen[0], await file_reach.live(reader)) if seen[0] else None}
