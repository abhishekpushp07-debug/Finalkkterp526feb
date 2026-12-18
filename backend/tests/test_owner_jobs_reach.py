"""R-BUG-594 / 602: a finished Check everything keeps the widest reach seen while it ran (queue, every WATCH seconds, end), so an answer made
with a wallet right given and taken back during the run is not shown. Runs only on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018)."""
import asyncio
import os
import sys
import uuid

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_owner_jobs_reach"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")

from owner_app import file_reach, job_watch, jobs

STAFF = {"id": "s602", "company_id": f"c602-{uuid.uuid4()}", "is_owner": False, "permission_keys": []}


@pytest.mark.asyncio(loop_scope="module")
async def test_check_answer_keeps_the_wallets_it_read(monkeypatch: pytest.MonkeyPatch) -> None:
    first = iter((True,))
    async def every(reader: object, user: dict, ids: tuple, tick: object) -> dict:
        await asyncio.sleep(job_watch.WATCH + 0.5)   # the reach is read again while this runs
        return {"ok": True, "reports": []}
    async def live(reader: object) -> dict:   # a wallet balance given at the start of the run and taken back before it ends
        return {**await file_reach.of(STAFF), **({"wallets": {"use": ["w1"], "balance": ["w1"]}} if next(first, False) else {})}
    monkeypatch.setattr(jobs.check, "every", every)
    monkeypatch.setattr(jobs.file_reach, "live", live)
    job_id = await jobs.start_check(object(), STAFF)
    async with asyncio.timeout(10):
        while not ((doc := await jobs.JOBS.find_one({"id": job_id}, {"_id": 0})) and doc["status"] == "done"):
            await asyncio.sleep(0.1)
    assert doc["reach"]["wallets"] == {"use": ["w1"], "balance": ["w1"]}
    shown = await jobs.latest(STAFF, "check")   # the grant is gone now: the answer is not shown
    assert shown["status"] == "failed" and shown["result"] is None and "wallet" in shown["error"]
