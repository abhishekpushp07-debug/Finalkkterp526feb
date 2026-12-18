"""R-BUG-595 / 605 / 592: a slow fix-up never writes over a newer closing day, an Owner's ask that stopped after its day is finished (not dropped),
and the staff-closure history line is written again if its first write failed. Throwaway MongoDB of scripts/scratch_mongo.sh only."""
import os
import sys
from contextlib import suppress
from datetime import UTC, datetime, timedelta

import httpx
import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_account_close"
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
os.chdir("/app/backend")
from test_account_close import PIN, company, head

import account_staff
import company_closing
import server
from deps import raw_db


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)


@pytest.mark.asyncio(loop_scope="module")
async def test_a_slow_fix_up_never_writes_over_a_newer_day() -> None:
    cid, code, owner, _, _ = await company()
    o = head(cid, owner)
    async with client() as c:
        a = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        await raw_db.company_emergency.update_one({"_id": cid}, {"$unset": {"closes_at": "", "close_ask": ""}})   # A's day was lost
        seen = (await raw_db.company_emergency.find_one({"_id": cid})).get("close_ask")   # a fix-up reads the row ...
        await c.post("/api/account/close/cancel", headers=o)   # ... the Owner takes A back and asks B meanwhile
        b = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        assert await company_closing.set_day(cid, a, seen) is False   # ... the fix-up's write for A finds B's day: nothing written
        await company_closing.clear_day(cid, a["id"])
        await company_closing.reconcile(cid)
        row = await raw_db.company_emergency.find_one({"_id": cid})
        assert (row["close_ask"], row["closes_at"]) == (b["id"], b["closes_at"])
        assert (await c.get("/api/account/close", headers=o)).json()["ask"]["id"] == b["id"]


@pytest.mark.asyncio(loop_scope="module")
async def test_an_ask_that_stopped_after_its_day_is_finished() -> None:
    cid, _, owner, _, _ = await company()
    o = head(cid, owner)
    closes = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    req = {"id": "stopped-ask-" + cid[:8], "company_id": cid, "user_id": owner, "user_name": "TEST owner", "kind": "company", "status": "closing",
           "reason": "Kaam band", "asked_at": company_closing.now(), "asked_via": "app", "closes_at": closes}
    await company_closing.set_day(cid, req)   # the day was written, then the request stopped before the ask was saved
    async with client() as c:
        assert (await c.get("/api/account/close", headers=o)).json()["ask"] is None   # still being saved: left alone
        old = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
        await raw_db.company_emergency.update_one({"_id": cid}, {"$set": {"close_set_at": old}})
        got = (await c.get("/api/account/close", headers=o)).json()
        assert got["ask"]["id"] == req["id"] and got["ask"]["status"] == "closing" and got["company"]["closes_at"] == closes
        assert await raw_db.audit_logs.count_documents({"entity_id": req["id"], "action": "ask"}) == 1
        assert (await c.post("/api/account/close/cancel", headers=o)).json()["company"]["closes_at"] is None   # and the Owner can take it back


@pytest.mark.asyncio(loop_scope="module")
async def test_a_failed_history_write_is_written_again(monkeypatch: pytest.MonkeyPatch) -> None:
    cid, _, owner, staff, _ = await company()
    o, s = head(cid, owner), head(cid, staff)
    write, failed = account_staff.create_audit_log, []

    async def once_broken(*args: object, **kwargs: object) -> None:
        if not failed:
            failed.append(True)
            raise RuntimeError("audit write lost")
        await write(*args, **kwargs)
    monkeypatch.setattr(account_staff, "create_audit_log", once_broken)
    async with client() as c:
        ask = (await c.post("/api/account/close", headers=s, json={"pin": PIN})).json()["ask"]
        with suppress(RuntimeError):   # the history write fails: the request fails (500), the approval stays half way
            assert (await c.post(f"/api/account/close/requests/{ask['id']}/approve", headers=o, json={"pin": PIN})).status_code >= 500
        assert failed and (await raw_db.account_closures.find_one({"id": ask["id"]}))["status"] == "approving"
        assert (await c.get("/api/account/close/requests", headers=o)).json()["asks"] == []   # the Owner's next look finishes it
        assert await raw_db.audit_logs.count_documents({"entity_id": ask["id"], "action": "approve"}) == 1
        assert (await raw_db.account_closures.find_one({"id": ask["id"]}))["status"] == "approved"
