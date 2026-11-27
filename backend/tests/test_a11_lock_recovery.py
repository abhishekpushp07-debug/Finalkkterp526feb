"""A11: a save whose server died must not lock its company forever (lease + fenced takeover).
Writes only: scratch collection a11_probe, fake business_locks/business_commands rows for ST7301 (removed at the end)
and one unchanged re-save of the ST7301 Lock Test Site haazri contact (values kept as they are)."""
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from shared_loop import LOOP  # noqa: E402

CID = "c3e85d16-fede-4ce2-ab36-468fde877400"  # ST7301 synthetic
LOCK_SITE = "d4ba400d-26f2-4eac-9137-0e13b9629c50"
TAG = f"a11-{uuid.uuid4().hex[:8]}"
INTERRUPTED = "Save was interrupted (server stopped) and fully undone. Nothing from it was kept; please save again."


@pytest.fixture(scope="module")
def db():
    cfg = dotenv_values("/app/backend/.env")
    database = MongoClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]
    assert database.business_locks.find_one({"_id": CID}) is None, "ST7301 has a real save in progress; rerun later"
    yield database
    database.business_locks.delete_many({"_id": CID, "command_id": {"$regex": f"^{TAG}"}})
    database.business_commands.delete_many({"_id": {"$regex": f"^{TAG}"}})
    database.a11_probe.delete_many({"tag": TAG})
    database.audit_logs.delete_many({"command_id": {"$regex": f"^{TAG}"}})


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def utc(seconds=0):
    return datetime.now(timezone.utc) + timedelta(seconds=seconds)


def dead_save(db, name, state="running", lease=-5, acquired=None, legacy=False):
    """Leave behind what a killed worker leaves: lock + command with durable preimages + half-done writes."""
    cmd = f"{TAG}-{name}"
    x, y = f"{cmd}-x", f"{cmd}-y"
    original = {"_id": x, "tag": TAG, "company_id": CID, "v": "original"}
    db.a11_probe.insert_one(dict(original))
    db.business_commands.insert_one({"_id": cmd, "company_id": CID, "creator_id": "test", "operation": "/api/test-a11", "method": "POST",
                                     "payload_hash": "x", "state": state, "created_at": utc().isoformat(),
                                     "preimages": [{"collection": "a11_probe", "document_id": x, "before": original},
                                                   {"collection": "a11_probe", "document_id": y, "before": None}]})
    db.a11_probe.update_one({"_id": x}, {"$set": {"v": "half-saved"}})
    db.a11_probe.insert_one({"_id": y, "tag": TAG, "company_id": CID, "v": "new"})
    db.audit_logs.insert_one({"id": cmd, "audit_version": 2, "command_id": cmd, "company_id": CID, "tag": TAG})
    lock = {"_id": CID, "command_id": cmd, "creator_id": "test", "acquired_at": (acquired or utc()).isoformat(), "holder": "dead-worker"}
    if not legacy:
        lock["lease_until"] = utc(lease)
    db.business_locks.insert_one(lock)
    return cmd, x, y


def assert_undone(db, cmd, x, y, was):
    assert db.business_locks.find_one({"_id": CID}) is None
    assert db.a11_probe.find_one({"_id": x})["v"] == "original"
    assert db.a11_probe.find_one({"_id": y}) is None
    c = db.business_commands.find_one({"_id": cmd})
    assert c["state"] == "rolled_back" and c["error_message"] == INTERRUPTED and c["recovered_from"] == was
    assert db.audit_logs.find_one({"command_id": cmd}) is None


def test_dead_running_save_is_undone_and_company_freed(db, owner):
    cmd, x, y = dead_save(db, "dead")
    r = owner.get(f"{BASE_URL}/api/sites", timeout=60)
    assert r.status_code == 200, r.text[:300]
    assert_undone(db, cmd, x, y, "running")


def test_live_lock_is_never_taken(db, owner):
    cmd, x, y = dead_save(db, "live", lease=90)
    try:
        r = owner.get(f"{BASE_URL}/api/sites", timeout=60)
        assert r.status_code == 423
        w = owner.put(f"{BASE_URL}/api/labour-register/haazri/contacts", json={"site_id": LOCK_SITE, "enabled": False}, timeout=60)
        assert w.status_code == 423
        assert db.a11_probe.find_one({"_id": x})["v"] == "half-saved"  # nothing undone while the holder may be alive
        assert db.business_commands.find_one({"_id": cmd})["state"] == "running"
    finally:
        db.business_locks.delete_one({"_id": CID, "command_id": cmd})


def test_uncertain_save_is_undone_after_its_lease(db, owner):
    cmd, x, y = dead_save(db, "uncertain", state="recovery_required")
    r = owner.get(f"{BASE_URL}/api/labour-register/haazri/contacts", timeout=60)  # any request of the company triggers it
    assert r.status_code == 200, r.text[:300]
    assert_undone(db, cmd, x, y, "recovery_required")


def test_old_lock_without_lease(db, owner):
    cmd, x, y = dead_save(db, "legacy-young", legacy=True, acquired=utc(-60))
    try:
        assert owner.get(f"{BASE_URL}/api/sites", timeout=60).status_code == 423
    finally:
        db.business_locks.delete_one({"_id": CID, "command_id": cmd})
    cmd, x, y = dead_save(db, "legacy-old", legacy=True, acquired=utc(-1200))
    assert owner.get(f"{BASE_URL}/api/sites", timeout=60).status_code == 200
    assert_undone(db, cmd, x, y, "running")


def test_real_save_still_succeeds_and_releases(db, owner):
    before = db.site_haazri_contacts.find_one({"company_id": CID, "site_id": LOCK_SITE}, {"_id": 0, "history": 0})
    body = {k: before.get(k) for k in ("employee_user_id", "contact_name", "contact_phone", "contact_email")}
    r = owner.put(f"{BASE_URL}/api/labour-register/haazri/contacts", json={"site_id": LOCK_SITE, **body, "enabled": before["enabled"]}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    assert db.business_locks.find_one({"_id": CID}) is None
    last = db.business_commands.find_one({"company_id": CID, "operation": "/api/labour-register/haazri/contacts"}, sort=[("created_at", -1)])
    assert last["state"] == "succeeded"
    after = db.site_haazri_contacts.find_one({"company_id": CID, "site_id": LOCK_SITE}, {"_id": 0, "history": 0})
    assert {k: after.get(k) for k in body} == body and after["enabled"] == before["enabled"]


def test_holder_renews_and_stops_when_taken_over(db, monkeypatch):
    from deps import raw_db
    from business_commands import recovery
    from business_commands.journal import Journal
    fake, cmd = f"{TAG}-company", f"{TAG}-hb"
    db.business_locks.insert_one({"_id": fake, "command_id": cmd, "lease_until": utc(5)})
    monkeypatch.setattr(recovery, "HEARTBEAT", 0.05)
    journal = Journal(raw_db, cmd)
    first = db.business_locks.find_one({"_id": fake})["lease_until"]

    async def run():
        task = LOOP.create_task(recovery.keep_alive(raw_db, fake, cmd, journal))
        import asyncio
        await asyncio.sleep(0.3)
        renewed = (await raw_db.business_locks.find_one({"_id": fake}))["lease_until"]
        await raw_db.business_locks.update_one({"_id": fake}, {"$set": {"recovering": "other-server"}})
        await asyncio.sleep(0.3)
        return renewed, task.done()
    try:
        renewed, stopped = LOOP.run_until_complete(run())
    finally:
        db.business_locks.delete_one({"_id": fake})
    assert renewed > first and stopped and journal.lost
    with pytest.raises(Exception) as err:
        LOOP.run_until_complete(journal.remember("a11_probe", "z", None))
    assert getattr(err.value, "status_code", None) == 503


def test_fence_before_takeover(monkeypatch):
    from deps import raw_db
    from business_commands import recovery
    from business_commands.journal import Journal
    assert recovery.FENCE < recovery.LEASE
    journal = Journal(raw_db, f"{TAG}-fence")
    journal.renewed_at = time.monotonic() - recovery.FENCE - 1
    with pytest.raises(Exception) as err:
        LOOP.run_until_complete(journal.remember("a11_probe", "z", None))
    assert getattr(err.value, "status_code", None) == 503
    assert recovery.lapsed({"lease_until": utc(-1)}) and not recovery.lapsed({"lease_until": utc(30)})
    assert recovery.lapsed({"lease_until": utc(-1).replace(tzinfo=None)})
    assert not recovery.lapsed({"acquired_at": None})
    assert recovery.lapsed({"acquired_at": utc(-1200).replace(tzinfo=None)}) and not recovery.lapsed({"acquired_at": utc(-60)})
    assert not recovery.lapsed({"acquired_at": "not-a-date"})
    # BSON dates, ISO text with a zone and unreadable values never raise
    assert recovery.lapsed({"acquired_at": utc(-1200)}) and not recovery.lapsed({"acquired_at": utc(-60)})
    assert recovery.lapsed({"acquired_at": utc(-1200).isoformat().replace("+00:00", "Z")})
    assert recovery.lapsed({"lease_until": utc(-1).isoformat()}) and not recovery.lapsed({"lease_until": utc(30).isoformat()})
    assert recovery.lapsed({"lease_until": 12345, "acquired_at": utc(-1200)}) and not recovery.lapsed({"lease_until": [], "acquired_at": 7})
