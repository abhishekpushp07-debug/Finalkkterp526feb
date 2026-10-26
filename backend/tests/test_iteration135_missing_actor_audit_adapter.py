"""Iteration135: missing-actor global-audit adapter checks on JournalDatabase writes."""

from __future__ import annotations

import uuid

import pytest

from business_commands.context import request_context
from business_commands.journal import JournalDatabase
from deps import raw_db
import global_audit.service as audit_service


pytestmark = pytest.mark.asyncio(loop_scope="session")


# Module focus: JournalDatabase auto-audit behavior for system/public/authenticated contexts.


async def _cleanup(company_id: str, *collections: str):
    for coll in collections:
        await raw_db[coll].delete_many({"company_id": company_id})
    await raw_db.audit_logs.delete_many({"company_id": company_id})


async def _events(company_id: str, module_name: str):
    return await raw_db.audit_logs.find(
        {"company_id": company_id, "module_name": module_name, "audit_version": 2},
        {"_id": 0},
    ).sort("created_at", 1).to_list(50)


async def test_system_actor_update_delete_outside_request_context_tracks_diffs():
    company_id = f"IT135-SYS-{uuid.uuid4().hex[:8]}"
    collection = "it135_system_docs"
    doc_id = f"sys-{uuid.uuid4().hex[:8]}"
    marker = f"iter135-sys-{uuid.uuid4().hex[:6]}"
    jdb = JournalDatabase(raw_db)

    try:
        await jdb[collection].insert_one(
            {
                "id": doc_id,
                "company_id": company_id,
                "marker": marker,
                "status": "draft",
                "amount": 10,
            }
        )
        await jdb[collection].update_one({"id": doc_id, "company_id": company_id}, {"$set": {"status": "posted", "amount": 20}})
        await jdb[collection].delete_one({"id": doc_id, "company_id": company_id})

        events = await _events(company_id, collection)
        assert len(events) >= 3

        updated = next(e for e in events if e.get("action") == "updated")
        deleted = next(e for e in events if e.get("action") == "deleted")

        assert updated["actor_type"] == "system"
        assert updated["user_name"] == "System"
        assert updated["changed_fields"]["status"] == {"old": "draft", "new": "posted"}
        assert updated["changed_fields"]["amount"] == {"old": 10, "new": 20}

        assert deleted["actor_type"] == "system"
        assert deleted["old_values"]["id"] == doc_id
        assert deleted["new_values"] is None
        assert deleted["audit_version"] == 2
    finally:
        await _cleanup(company_id, collection)


async def test_path_only_signup_context_labels_public_workflow_not_authenticated_user():
    company_id = f"IT135-PUB-{uuid.uuid4().hex[:8]}"
    collection = "it135_signup_like_profiles"
    doc_id = f"pub-{uuid.uuid4().hex[:8]}"
    marker = f"iter135-pub-{uuid.uuid4().hex[:6]}"
    jdb = JournalDatabase(raw_db)

    token = request_context.set({"method": "POST", "path": "/api/auth/signup/employee"})
    try:
        await jdb[collection].insert_one(
            {
                "id": doc_id,
                "company_id": company_id,
                "marker": marker,
                "name": "Synthetic Employee",
                "phone": f"9{uuid.uuid4().int % 10**9:09d}",
            }
        )
    finally:
        request_context.reset(token)

    try:
        events = await _events(company_id, collection)
        assert len(events) == 1
        created = events[0]

        assert created["action"] == "created"
        assert created["actor_type"] == "public_workflow"
        assert created["user_id"] == "public_workflow"
        assert created["user_name"] == "Public registration workflow"
    finally:
        await _cleanup(company_id, collection)


async def test_authenticated_context_keeps_authenticated_actor_and_redacts_secrets():
    company_id = f"IT135-AUTH-{uuid.uuid4().hex[:8]}"
    collection = "it135_auth_docs"
    doc_id = f"auth-{uuid.uuid4().hex[:8]}"
    marker = f"iter135-auth-{uuid.uuid4().hex[:6]}"
    jdb = JournalDatabase(raw_db)

    token = request_context.set(
        {
            "method": "PUT",
            "path": "/api/projects",
            "actor": {"id": "actor-135", "name": "Iter135 Actor", "company_id": company_id},
        }
    )
    try:
        await jdb[collection].insert_one(
            {
                "id": doc_id,
                "company_id": company_id,
                "marker": marker,
                "api_key": "old-secret",
                "status": "new",
            }
        )
        await jdb[collection].update_one(
            {"id": doc_id, "company_id": company_id},
            {"$set": {"api_key": "new-secret", "status": "active"}},
        )
    finally:
        request_context.reset(token)

    try:
        events = await _events(company_id, collection)
        updated = next(e for e in events if e.get("action") == "updated")

        assert updated["actor_type"] == "authenticated_user"
        assert updated["user_id"] == "actor-135"
        assert updated["user_name"] == "Iter135 Actor"
        assert updated["changed_fields"]["api_key"] == {"old": "[REDACTED]", "new": "[REDACTED]"}
        assert updated["changed_fields"]["status"] == {"old": "new", "new": "active"}
    finally:
        await _cleanup(company_id, collection)


async def test_noop_update_does_not_create_extra_audit_event():
    company_id = f"IT135-NOOP-{uuid.uuid4().hex[:8]}"
    collection = "it135_noop_docs"
    doc_id = f"noop-{uuid.uuid4().hex[:8]}"
    marker = f"iter135-noop-{uuid.uuid4().hex[:6]}"
    jdb = JournalDatabase(raw_db)

    try:
        await jdb[collection].insert_one(
            {
                "id": doc_id,
                "company_id": company_id,
                "marker": marker,
                "value": 11,
            }
        )
        before_count = await raw_db.audit_logs.count_documents({"company_id": company_id, "module_name": collection, "audit_version": 2})

        await jdb[collection].update_one({"id": doc_id, "company_id": company_id}, {"$set": {"value": 11}})

        after_count = await raw_db.audit_logs.count_documents({"company_id": company_id, "module_name": collection, "audit_version": 2})
        assert before_count == after_count
    finally:
        await _cleanup(company_id, collection)


async def test_emit_single_failure_during_batch_update_rolls_back_sources_and_removes_partial_audits(monkeypatch):
    company_id = f"IT135-ROLL-{uuid.uuid4().hex[:8]}"
    collection = "it135_batch_docs"
    marker = f"iter135-roll-{uuid.uuid4().hex[:6]}"
    jdb = JournalDatabase(raw_db)

    seed = [
        {"id": f"r1-{uuid.uuid4().hex[:6]}", "company_id": company_id, "marker": marker, "qty": 1},
        {"id": f"r2-{uuid.uuid4().hex[:6]}", "company_id": company_id, "marker": marker, "qty": 2},
    ]
    await raw_db[collection].insert_many(seed)
    await raw_db.audit_logs.delete_many({"company_id": company_id})

    original_emit_single = audit_service.emit_single
    state = {"calls": 0}

    async def fail_on_second_call(*args, **kwargs):
        state["calls"] += 1
        if state["calls"] == 2:
            raise RuntimeError("MOCKED emit_single failure on second row")
        return await original_emit_single(*args, **kwargs)

    monkeypatch.setattr(audit_service, "emit_single", fail_on_second_call)

    with pytest.raises(RuntimeError, match="MOCKED emit_single failure"):
        await jdb[collection].update_many({"company_id": company_id, "marker": marker}, {"$set": {"qty": 99}})

    try:
        rows = await raw_db[collection].find({"company_id": company_id, "marker": marker}, {"_id": 0, "id": 1, "qty": 1}).to_list(10)
        by_id = {row["id"]: row["qty"] for row in rows}
        assert by_id[seed[0]["id"]] == 1
        assert by_id[seed[1]["id"]] == 2

        events = await _events(company_id, collection)
        assert events == []
    finally:
        await _cleanup(company_id, collection)
