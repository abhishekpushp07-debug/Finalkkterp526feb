"""Iteration113: in-process business command rollback/idempotency proofs without public failpoints."""

from __future__ import annotations

import uuid

import pytest
from fastapi import HTTPException
from pymongo.errors import PyMongoError

from business_commands.context import request_context
from business_commands.journal import Journal, JournalDatabase
from business_commands.service import command_handler
from deps import raw_db


DOCS_COLL = "it113_bc_docs"
COUNTER_COLL = "it113_bc_counter"
pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _invoke(handler, *, user: dict, key: str, method: str = "POST", path: str = "/api/bills", **kwargs):
    token = request_context.set({"method": method, "path": path, "key": key})
    try:
        return await handler(user=user, **kwargs)
    finally:
        request_context.reset(token)


async def _cleanup(company_id: str, marker: str):
    await raw_db[DOCS_COLL].delete_many({"marker": marker})
    await raw_db[COUNTER_COLL].delete_many({"marker": marker})
    await raw_db.business_commands.delete_many({"company_id": company_id})
    await raw_db.business_locks.delete_many({"_id": company_id})
    await raw_db.business_read_versions.delete_many({"_id": company_id})


async def test_command_handler_rollback_restores_preimages_and_releases_lock():
    company_id = f"TESTBC-{uuid.uuid4().hex[:10]}"
    marker = f"iter113-rb-{uuid.uuid4().hex[:8]}"
    user = {"id": "iter113-user", "company_id": company_id}

    seed_id = f"seed-{uuid.uuid4().hex[:8]}"
    delete_id = f"del-{uuid.uuid4().hex[:8]}"
    insert_id = f"ins-{uuid.uuid4().hex[:8]}"
    counter_id = f"ctr-{uuid.uuid4().hex[:8]}"

    await raw_db[DOCS_COLL].insert_many([
        {"_id": seed_id, "company_id": company_id, "marker": marker, "value": 1},
        {"_id": delete_id, "company_id": company_id, "marker": marker, "value": 9},
    ])
    await raw_db[COUNTER_COLL].insert_one({"_id": counter_id, "company_id": company_id, "marker": marker, "next": 100})

    async def failing_operation(user: dict):
        journal_db = JournalDatabase(raw_db)
        await journal_db[DOCS_COLL].update_one({"_id": seed_id, "company_id": user["company_id"]}, {"$set": {"value": 2}})
        await journal_db[DOCS_COLL].insert_one({"_id": insert_id, "company_id": user["company_id"], "marker": marker, "value": 7})
        await journal_db[DOCS_COLL].delete_one({"_id": delete_id, "company_id": user["company_id"]})
        await journal_db[COUNTER_COLL].update_one({"_id": counter_id, "company_id": user["company_id"]}, {"$inc": {"next": 1}})
        raise HTTPException(409, "forced rollback path")

    handler = command_handler(failing_operation, raw_db)

    with pytest.raises(HTTPException) as err:
        await _invoke(handler, user=user, key=f"{marker}-k1")
    assert err.value.status_code == 409

    command = await raw_db.business_commands.find_one({"company_id": company_id}, {"_id": 0, "state": 1, "preimages": 1})
    assert command and command["state"] == "rolled_back"
    assert len(command.get("preimages", [])) >= 3
    assert await raw_db.business_locks.find_one({"_id": company_id}) is None

    seed_after = await raw_db[DOCS_COLL].find_one({"_id": seed_id}, {"_id": 0, "value": 1})
    deleted_after = await raw_db[DOCS_COLL].find_one({"_id": delete_id}, {"_id": 0, "value": 1})
    inserted_after = await raw_db[DOCS_COLL].find_one({"_id": insert_id}, {"_id": 0, "value": 1})
    counter_after = await raw_db[COUNTER_COLL].find_one({"_id": counter_id}, {"_id": 0, "next": 1})

    assert seed_after and seed_after["value"] == 1
    assert deleted_after and deleted_after["value"] == 9
    assert inserted_after is None
    assert counter_after and counter_after["next"] == 100

    await _cleanup(company_id, marker)


async def test_command_handler_duplicate_idempotency_replay_and_payload_conflict():
    company_id = f"TESTBC-{uuid.uuid4().hex[:10]}"
    marker = f"iter113-idem-{uuid.uuid4().hex[:8]}"
    user = {"id": "iter113-user", "company_id": company_id}
    counter_id = f"ctr-{uuid.uuid4().hex[:8]}"
    await raw_db[COUNTER_COLL].insert_one({"_id": counter_id, "company_id": company_id, "marker": marker, "next": 0})

    async def success_operation(user: dict, amount: int):
        journal_db = JournalDatabase(raw_db)
        await journal_db[COUNTER_COLL].update_one({"_id": counter_id, "company_id": user["company_id"]}, {"$inc": {"next": amount}})
        row = await raw_db[COUNTER_COLL].find_one({"_id": counter_id}, {"_id": 0, "next": 1})
        return {"counter": row["next"]}

    handler = command_handler(success_operation, raw_db)
    same_key = f"{marker}-replay"

    first = await _invoke(handler, user=user, key=same_key, amount=1)
    second = await _invoke(handler, user=user, key=same_key, amount=1)
    assert first == second == {"counter": 1}

    with pytest.raises(HTTPException) as err:
        await _invoke(handler, user=user, key=same_key, amount=2)
    assert err.value.status_code == 409

    persisted = await raw_db[COUNTER_COLL].find_one({"_id": counter_id}, {"_id": 0, "next": 1})
    assert persisted and persisted["next"] == 1

    await _cleanup(company_id, marker)


async def test_failure_during_rollback_sets_recovery_required_and_keeps_lock(monkeypatch):
    company_id = f"TESTBC-{uuid.uuid4().hex[:10]}"
    marker = f"iter113-rr-{uuid.uuid4().hex[:8]}"
    user = {"id": "iter113-user", "company_id": company_id}
    doc_id = f"doc-{uuid.uuid4().hex[:8]}"
    await raw_db[DOCS_COLL].insert_one({"_id": doc_id, "company_id": company_id, "marker": marker, "value": 1})

    async def fail_rollback(self):
        raise RuntimeError("mocked rollback failure")

    monkeypatch.setattr(Journal, "rollback", fail_rollback)

    async def operation(user: dict):
        journal_db = JournalDatabase(raw_db)
        await journal_db[DOCS_COLL].update_one({"_id": doc_id, "company_id": user["company_id"]}, {"$set": {"value": 2}})
        raise HTTPException(400, "forced app error for rollback path")

    handler = command_handler(operation, raw_db)

    with pytest.raises(HTTPException) as err:
        await _invoke(handler, user=user, key=f"{marker}-k")
    assert err.value.status_code == 503

    command = await raw_db.business_commands.find_one({"company_id": company_id}, {"_id": 0, "state": 1})
    lock = await raw_db.business_locks.find_one({"_id": company_id}, {"_id": 0, "command_id": 1})
    assert command and command["state"] == "recovery_required"
    assert lock and lock.get("command_id")

    await _cleanup(company_id, marker)


async def test_uncertain_pymongo_ack_does_not_blindly_compensate_and_keeps_lock():
    company_id = f"TESTBC-{uuid.uuid4().hex[:10]}"
    marker = f"iter113-uncertain-{uuid.uuid4().hex[:8]}"
    user = {"id": "iter113-user", "company_id": company_id}
    counter_id = f"ctr-{uuid.uuid4().hex[:8]}"
    await raw_db[COUNTER_COLL].insert_one({"_id": counter_id, "company_id": company_id, "marker": marker, "next": 50})

    class MockUncertainAck(PyMongoError):
        pass

    async def uncertain_operation(user: dict):
        journal_db = JournalDatabase(raw_db)
        await journal_db[COUNTER_COLL].update_one({"_id": counter_id, "company_id": user["company_id"]}, {"$inc": {"next": 1}})
        raise MockUncertainAck("MOCKED uncertain acknowledgement")

    handler = command_handler(uncertain_operation, raw_db)

    with pytest.raises(HTTPException) as err:
        await _invoke(handler, user=user, key=f"{marker}-k")
    assert err.value.status_code == 503
    assert "uncertain" in str(err.value.detail).lower()

    command = await raw_db.business_commands.find_one({"company_id": company_id}, {"_id": 0, "state": 1})
    lock = await raw_db.business_locks.find_one({"_id": company_id}, {"_id": 0, "command_id": 1})
    counter = await raw_db[COUNTER_COLL].find_one({"_id": counter_id}, {"_id": 0, "next": 1})

    assert command and command["state"] == "recovery_required"
    assert lock and lock.get("command_id")
    assert counter and counter["next"] == 51, "uncertain branch must not blindly roll back/compensate"

    await _cleanup(company_id, marker)
