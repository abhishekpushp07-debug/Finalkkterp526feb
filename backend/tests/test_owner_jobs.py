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
    import asyncio
    first = await row(OWNER, "check", {"reports": "phone"})
    assert await jobs.claim(OWNER, "check", {"reports": "phone"}) == (first, False)   # a second tap keeps the running check
    assert (await jobs.latest(OWNER, "check"))["id"] == first
    await row(OWNER, "check", {"reports": "phone"}, minutes=5)   # stopped with its server: a new start is allowed
    assert (await jobs.latest(OWNER, "check"))["status"] == "failed"
    assert (await jobs.claim(OWNER, "check", {"reports": "phone"}))[1] is True
    running = await row(OWNER, "excel", {"report": REPORT, "query": {"month": "2026-11"}})
    with pytest.raises(HTTPException) as busy:   # R-BUG-580: other filters while one runs: refused, the running one stays
        await jobs.claim(OWNER, "excel", {"report": REPORT, "query": {"month": "2026-12"}})
    assert busy.value.status_code == 409 and (await jobs.latest(OWNER, "excel"))["id"] == running
    await row(OWNER, "pdf", {"report": REPORT, "query": {}}, status="done")
    both = await asyncio.gather(*(jobs.claim(OWNER, "pdf", {"report": REPORT, "query": {"x": 1}}) for _ in range(5)))   # R-BUG-548: five taps at once
    assert len({job_id for job_id, _ in both}) == 1 and sum(fresh for _, fresh in both) == 1
    with pytest.raises(HTTPException) as nope:
        await jobs.latest(OWNER, "zip")
    assert nope.value.status_code == 404


@pytest.mark.asyncio(loop_scope="module")
async def test_a_kept_answer_follows_todays_rights() -> None:
    assert registry.allowed(OWNER, registry.REPORTS[REPORT]) and not registry.allowed(STAFF, registry.REPORTS[REPORT])
    result = {"ok": True, "reports": [{"report": {"id": REPORT}, "ok": True}]}
    await row(STAFF, "check", {"reports": "phone"}, status="done", result=result, reach=await jobs.file_reach.of(STAFF))
    kept = (await jobs.latest(STAFF, "check"))["result"]   # the right was taken away: that report is not shown, and the whole is made again (R-BUG-579)
    assert kept["reports"] == [] and kept["ok"] is False and kept["nothing_to_check"] is True
    narrower = {**STAFF, "id": "s9", "permission_keys": ["finance.salary.view"]}   # R-BUG-602: a right taken away since: the kept answer is not shown at all
    await row(narrower, "check", {"reports": "phone"}, status="done", result=result, reach=await jobs.file_reach.of(narrower))
    gone = await jobs.latest({**narrower, "permission_keys": []}, "check")
    assert gone["result"] is None and gone["status"] == "failed" and "dobara" in gone["error"]
    await row(OWNER, "check", {"reports": "phone"}, status="done", result=result)
    assert len((await jobs.latest(OWNER, "check"))["result"]["reports"]) == 1
    file_id = await row(STAFF, "pdf", {"report": REPORT, "query": {}}, status="done", file={"bytes": b"x", "media": "application/pdf", "name": "a"})
    with pytest.raises(HTTPException) as closed:
        await jobs.file(STAFF, file_id)
    assert closed.value.status_code == 403


@pytest.mark.asyncio(loop_scope="module")
async def test_a_kept_file_needs_every_right_and_site_it_was_made_with() -> None:
    keys = ["finance.salary.view", "reports.export.export", "finance.bill.create"]
    maker = {**STAFF, "id": "s2", "permission_keys": keys, "assigned_site_ids": ["A", "B"]}
    made = await jobs.file_reach.of(maker)
    file_id = await row(maker, "excel", {"report": REPORT, "query": {}}, status="done", reach=made, file={"bytes": b"x", "media": "m", "name": "n"})
    assert (await jobs.file(maker, file_id))[0] == b"x"
    assert (await jobs.file({**maker, "permission_keys": [*keys, "more.right"], "assigned_site_ids": ["A", "B", "C"]}, file_id))[0] == b"x"   # wider: still fine
    for now in ({**maker, "permission_keys": keys[:2]}, {**maker, "assigned_site_ids": ["A"]}, {**maker, "assigned_site_ids": ["A", "C"]}):
        with pytest.raises(HTTPException) as narrower:
            await jobs.file(now, file_id)
        assert narrower.value.status_code == 403 and "Nayi file" in narrower.value.detail
    wide = {**maker, "id": "s3", "assigned_site_ids": []}   # all sites when made; one site now = narrower
    wide_id = await row(wide, "pdf", {"report": REPORT, "query": {}}, status="done", reach=await jobs.file_reach.of(wide), file={"bytes": b"y", "media": "m", "name": "n"})
    with pytest.raises(HTTPException):
        await jobs.file({**wide, "assigned_site_ids": ["A"]}, wide_id)
    old_id = await row(maker, "pdf", {"report": REPORT, "query": {}}, status="done", file={"bytes": b"z", "media": "m", "name": "n"})   # made before reach was kept
    with pytest.raises(HTTPException):
        await jobs.file(maker, old_id)
    assert (await jobs.file({**OWNER, "id": "s2", "company_id": "c1"}, old_id))[0] == b"z"   # the Owner sees everything anyway
    from deps import raw_db
    await raw_db.wallet_access.update_one({"company_id": "c1", "user_id": "s4"}, {"$set": {"wallet_ids": ["w1", "w2"], "balance_wallet_ids": ["w1"]}}, upsert=True)
    cash = {**maker, "id": "s4"}
    cash_id = await row(cash, "excel", {"report": REPORT, "query": {}}, status="done", reach=await jobs.file_reach.of(cash), file={"bytes": b"w", "media": "m", "name": "n"})
    assert (await jobs.file(cash, cash_id))[0] == b"w"
    await raw_db.wallet_access.update_one({"company_id": "c1", "user_id": "s4"}, {"$set": {"balance_wallet_ids": []}})   # R-BUG-590: balance taken away
    with pytest.raises(HTTPException) as wallet:
        await jobs.file(cash, cash_id)
    assert "wallet" in wallet.value.detail
