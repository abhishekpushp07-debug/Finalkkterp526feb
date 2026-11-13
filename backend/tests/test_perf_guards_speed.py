"""Speed refactor guards: one-round-trip read guard, concurrent lock claim, post-commit counters, fresh-id inserts.

In-process against the preview MongoDB using isolated TESTPERF-* company ids (cleaned up after each test).
"""
from __future__ import annotations

import uuid

import pytest
from bson import ObjectId
from fastapi import HTTPException

from business_commands.context import request_context
from business_commands.journal import JournalDatabase
from business_commands.service import command_handler, guard_company_access, read_was_disturbed
from deps import raw_db

DOCS = "perf_guard_docs"
pytestmark = pytest.mark.asyncio(loop_scope="session")


def _company():
    return f"TESTPERF-{uuid.uuid4().hex[:10]}"


async def _cleanup(cid):
    await raw_db[DOCS].delete_many({"company_id": cid})
    await raw_db.business_commands.delete_many({"company_id": cid})
    await raw_db.business_locks.delete_many({"_id": cid})
    await raw_db.business_read_versions.delete_many({"_id": cid})
    await raw_db.daily_summary.delete_many({"company_id": cid})


async def _invoke(handler, *, user, key, **kwargs):
    token = request_context.set({"method": "POST", "path": "/api/bills", "key": key})
    try:
        return await handler(user=user, **kwargs)
    finally:
        request_context.reset(token)


async def _get_guard(cid):
    context = {"method": "GET", "path": "/api/bills", "key": None}
    token = request_context.set(context)
    try:
        await guard_company_access(raw_db, {"company_id": cid})
    finally:
        request_context.reset(token)
    return context


async def test_get_guard_reads_revision_and_detects_later_save():
    cid = _company()
    try:
        await raw_db.business_read_versions.insert_one({"_id": cid, "revision": 7})
        context = await _get_guard(cid)
        assert context["read_revision"] == 7
        assert await read_was_disturbed(raw_db, context) is False
        await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}})
        assert await read_was_disturbed(raw_db, context) is True
        await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": -1}})
        await raw_db.business_locks.insert_one({"_id": cid, "command_id": "running-save"})
        assert await read_was_disturbed(raw_db, context) is True
    finally:
        await _cleanup(cid)


async def test_get_guard_new_company_and_held_lock():
    cid = _company()
    try:
        context = await _get_guard(cid)
        assert context["read_revision"] == 0 and await read_was_disturbed(raw_db, context) is False
        await raw_db.business_commands.insert_one({"_id": "cmd-run", "company_id": cid, "state": "running"})
        await raw_db.business_locks.insert_one({"_id": cid, "command_id": "cmd-run"})
        with pytest.raises(HTTPException) as err:
            await _get_guard(cid)
        assert err.value.status_code == 423
        await raw_db.business_commands.update_one({"_id": "cmd-run"}, {"$set": {"state": "succeeded"}})
        await _get_guard(cid)
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
    finally:
        await raw_db.business_commands.delete_many({"_id": "cmd-run"})
        await _cleanup(cid)


async def test_foreign_lock_blocks_new_save_but_not_replay_and_is_never_released():
    cid = _company()
    user = {"id": "perf-user", "company_id": cid}
    try:
        async def save(user, amount):
            await JournalDatabase(raw_db)[DOCS].insert_one({"company_id": user["company_id"], "amount": amount})
            return {"amount": amount}
        handler = command_handler(save, raw_db)
        assert await _invoke(handler, user=user, key="k-replay", amount=5) == {"amount": 5}
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
        await raw_db.business_locks.insert_one({"_id": cid, "command_id": "someone-else"})
        assert await _invoke(handler, user=user, key="k-replay", amount=5) == {"amount": 5}
        with pytest.raises(HTTPException) as err:
            await _invoke(handler, user=user, key="k-new", amount=6)
        assert err.value.status_code == 423
        assert (await raw_db.business_locks.find_one({"_id": cid}))["command_id"] == "someone-else"
        await raw_db.business_locks.delete_one({"_id": cid})
        assert await _invoke(handler, user=user, key="k-replay", amount=5) == {"amount": 5}
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
        assert await raw_db[DOCS].count_documents({"company_id": cid}) == 1
        revision = (await raw_db.business_read_versions.find_one({"_id": cid}))["revision"]
        assert revision == 1
    finally:
        await _cleanup(cid)


async def test_dashboard_counters_apply_after_commit_and_skip_rolled_back_saves():
    from materialization import _inc_site_and_company, _summary_id
    cid = _company()
    user = {"id": "perf-user", "company_id": cid}
    try:
        async def save(user, fail):
            before = await raw_db.daily_summary.find({"company_id": cid}, {"_id": 0}).to_list(5)
            await _inc_site_and_company(cid, "2026-11-10", {"kpis.bills.count": 1, "kpis.bills.total": 10}, "site-a")
            assert await raw_db.daily_summary.find({"company_id": cid}, {"_id": 0}).to_list(5) == before
            if fail:
                raise HTTPException(409, "forced")
            return {"ok": True}
        handler = command_handler(save, raw_db)
        with pytest.raises(HTTPException):
            await _invoke(handler, user=user, key="k-fail", fail=True)
        assert await raw_db.daily_summary.count_documents({"company_id": cid}) == 0
        await _invoke(handler, user=user, key="k-ok", fail=False)
        await _invoke(handler, user=user, key="k-ok2", fail=False)
        site = await raw_db.daily_summary.find_one({"_id": _summary_id(cid, "2026-11-10", "site-a")})
        whole = await raw_db.daily_summary.find_one({"_id": _summary_id(cid, "2026-11-10", None)})
        assert site["kpis"]["bills"] == {"count": 2, "total": 20}
        assert whole["kpis"]["bills"] == {"count": 2, "total": 20}
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
    finally:
        await _cleanup(cid)


async def test_caller_supplied_existing_id_still_rejected_and_preserved_on_rollback():
    cid = _company()
    user = {"id": "perf-user", "company_id": cid}
    existing = ObjectId()
    try:
        await raw_db[DOCS].insert_one({"_id": existing, "company_id": cid, "amount": 1})

        async def save(user):
            await JournalDatabase(raw_db)[DOCS].insert_one({"company_id": cid, "amount": 2})
            await JournalDatabase(raw_db)[DOCS].insert_one({"_id": existing, "company_id": cid, "amount": 3})
            return {}
        handler = command_handler(save, raw_db)
        with pytest.raises(HTTPException) as err:
            await _invoke(handler, user=user, key="k-dup")
        assert err.value.status_code in (409, 503)
        rows = await raw_db[DOCS].find({"company_id": cid}).to_list(10)
        assert [r["amount"] for r in rows] == [1]
    finally:
        await _cleanup(cid)


async def test_fresh_insert_rolls_back():
    cid = _company()
    user = {"id": "perf-user", "company_id": cid}
    try:
        async def save(user):
            await JournalDatabase(raw_db)[DOCS].insert_many([{"company_id": cid, "amount": 1}, {"company_id": cid, "amount": 2}])
            raise HTTPException(409, "forced")
        with pytest.raises(HTTPException):
            await _invoke(command_handler(save, raw_db), user=user, key="k-many")
        assert await raw_db[DOCS].count_documents({"company_id": cid}) == 0
    finally:
        await _cleanup(cid)
