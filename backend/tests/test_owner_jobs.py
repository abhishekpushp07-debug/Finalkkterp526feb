"""5.4 background jobs after review (R-BUG-548 / 549 / 555 / 567 / 573): the same work is given back, the last job is found again,
a kept answer follows today's rights. Runs only on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018)."""
import os
import sys
import uuid
from datetime import UTC, datetime, timedelta

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_owner_jobs"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")

from fastapi import HTTPException  # noqa: E402

from owner_app import jobs, registry  # noqa: E402

OWNER = {"id": "o1", "company_id": "c1", "is_owner": True, "permission_keys": []}
STAFF = {"id": "s1", "company_id": "c1", "is_owner": False, "permission_keys": []}
REPORT = "register.salary"


async def row(user: dict, kind: str, what: dict, status: str = "running", minutes: int = 0, **more: object) -> str:
    job_id = str(uuid.uuid4())
    seen = (datetime.now(UTC) - timedelta(minutes=minutes)).isoformat()
    await jobs.JOBS.replace_one(jobs.slot(user, kind), {**jobs.slot(user, kind), "id": job_id, "what": what, "status": status, "done": 0, "total": 3,
                                                         "result": None, "file": None, "error": None, "started_at": seen, "seen_at": seen, **more}, upsert=True)
    return job_id


@pytest.mark.asyncio(loop_scope="module")
async def test_same_work_is_given_back_and_found_again() -> None:
    first = await row(OWNER, "check", {"reports": "phone"})
    assert await jobs.running_same(OWNER, "check", {"reports": "phone"}) == first   # a second tap keeps the running check
    assert (await jobs.latest(OWNER, "check"))["id"] == first
    await row(OWNER, "check", {"reports": "phone"}, minutes=5)   # stopped with its server: a new start is allowed
    assert await jobs.running_same(OWNER, "check", {"reports": "phone"}) is None
    assert (await jobs.latest(OWNER, "check"))["status"] == "failed"
    await row(OWNER, "excel", {"report": REPORT, "query": {"month": "2026-11"}})
    assert await jobs.running_same(OWNER, "excel", {"report": REPORT, "query": {"month": "2026-12"}}) is None   # other filters = other work
    with pytest.raises(HTTPException) as nope:
        await jobs.latest(OWNER, "zip")
    assert nope.value.status_code == 404


@pytest.mark.asyncio(loop_scope="module")
async def test_a_kept_answer_follows_todays_rights() -> None:
    assert registry.allowed(OWNER, registry.REPORTS[REPORT]) and not registry.allowed(STAFF, registry.REPORTS[REPORT])
    result = {"ok": True, "reports": [{"report": {"id": REPORT}, "ok": True}]}
    await row(STAFF, "check", {"reports": "phone"}, status="done", result=result)
    assert (await jobs.latest(STAFF, "check"))["result"]["reports"] == []   # the right was taken away: that report is not shown
    await row(OWNER, "check", {"reports": "phone"}, status="done", result=result)
    assert len((await jobs.latest(OWNER, "check"))["result"]["reports"]) == 1
    file_id = await row(STAFF, "pdf", {"report": REPORT, "query": {}}, status="done", file={"bytes": b"x", "media": "application/pdf", "name": "a"})
    with pytest.raises(HTTPException) as closed:
        await jobs.file(STAFF, file_id)
    assert closed.value.status_code == 403
