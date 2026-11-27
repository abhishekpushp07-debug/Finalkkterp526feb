"""Audit A12: after-commit work (dashboard day counters, the owner's checked-entry alert) is repairable when it fails or
the server stops between "saved" and "done". Fabricated rows under a fake company id only; all removed by id at the end."""
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402,F401
from business_commands import recovery  # noqa: E402
from business_commands.projections import repair  # noqa: E402
from deps import raw_db  # noqa: E402

CID = f"TEST279-A12-{uuid.uuid4().hex[:6]}"
BUCKET = f"co_{CID[:8]}_d_2026-11-27_s_x"


def event(command_id):
    return {"id": f"{CID}-ev", "company_id": CID, "audit_version": 2, "command_id": command_id, "module_name": "bills", "record_id": "b1",
            "action": "updated", "old_values": {"checked_status": "checked", "grand_total": 100}, "new_values": {"checked_status": "unchecked", "grand_total": 120},
            "changed_fields": {"grand_total": {"old": 100, "new": 120}}, "user_id": "u1", "user_name": "Staff", "created_at": "2026-11-27T10:00:00+00:00"}


@pytest.fixture(scope="module")
def run():
    from tests.inprocess_loop import LOOP
    yield lambda make: LOOP.run_until_complete(make())

    async def clean():
        await raw_db.business_commands.delete_many({"company_id": CID})
        await raw_db.business_locks.delete_many({"_id": CID})
        await raw_db.daily_summary.delete_many({"company_id": CID})
        await raw_db.audit_logs.delete_many({"company_id": CID})
        await raw_db.owner_alerts.delete_many({"company_id": CID})
        await raw_db.business_read_versions.delete_many({"_id": CID})
    LOOP.run_until_complete(clean())


def seed(command_id):
    async def go():
        await raw_db.daily_summary.update_one({"_id": BUCKET}, {"$set": {"company_id": CID, "date": "2026-11-27", "verified_snapshot_version": 3}}, upsert=True)
        await raw_db.business_commands.insert_one({"_id": command_id, "company_id": CID, "state": "succeeded", "projections": "pending",
                                                   "projection_keys": [BUCKET], "actor_is_owner": False})
        await raw_db.audit_logs.insert_one(event(command_id))
    return go


def test_repair_fails_closed_and_makes_the_alert_once(run):
    cmd = f"{CID}-c1"
    run(seed(cmd))
    assert run(lambda: repair(raw_db, CID, cmd))
    bucket = run(lambda: raw_db.daily_summary.find_one({"_id": BUCKET}))
    assert "verified_snapshot_version" not in bucket and bucket["needs_rebuild"]          # reports read the live entries again
    assert run(lambda: raw_db.owner_alerts.count_documents({"company_id": CID, "audit_id": f"{CID}-ev"})) == 1
    assert run(lambda: raw_db.business_commands.find_one({"_id": cmd}))["projections"] == "repaired"
    assert not run(lambda: repair(raw_db, CID, cmd))                                       # done once, never twice
    run(lambda: raw_db.business_commands.update_one({"_id": cmd}, {"$set": {"projections": "pending"}}))
    run(lambda: repair(raw_db, CID, cmd))
    assert run(lambda: raw_db.owner_alerts.count_documents({"company_id": CID, "audit_id": f"{CID}-ev"})) == 1   # no duplicate alert


def test_server_stop_after_commit_is_repaired_by_lock_recovery(run):
    cmd = f"{CID}-c2"
    run(lambda: raw_db.audit_logs.delete_many({"company_id": CID}))
    run(lambda: raw_db.owner_alerts.delete_many({"company_id": CID}))
    run(seed(cmd))
    old = datetime.now(timezone.utc) - timedelta(minutes=5)
    run(lambda: raw_db.business_locks.insert_one({"_id": CID, "command_id": cmd, "lease_until": old, "acquired_at": old.isoformat()}))
    lock = run(lambda: raw_db.business_locks.find_one({"_id": CID}))
    assert run(lambda: recovery.recover(raw_db, CID, lock))
    assert run(lambda: raw_db.business_locks.find_one({"_id": CID})) is None                 # company free
    command = run(lambda: raw_db.business_commands.find_one({"_id": cmd}))
    assert command["state"] == "succeeded" and command["projections"] == "repaired"          # the save is kept, not undone
    assert run(lambda: raw_db.owner_alerts.count_documents({"company_id": CID})) == 1
