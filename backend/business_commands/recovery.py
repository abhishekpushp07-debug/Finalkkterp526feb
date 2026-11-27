"""A11: a save whose server died must not lock its company forever.

The holder renews a lease on the company lock while it runs and stops writing on its own
if it could not renew for FENCE seconds. Only after LEASE seconds without renewal may another
request take the lock over: it undoes the save from the preimages that were made durable
BEFORE every write (same restore as Journal.rollback), marks the save rolled back and frees
the company. One conditional state change decides who undoes the save, never both.
"""
import asyncio
import logging
import os
import socket
import time
import uuid
from datetime import datetime, timedelta, timezone

from pymongo.write_concern import WriteConcern

logger = logging.getLogger("erp.commands")

LEASE = 120
HEARTBEAT = 10
FENCE = 60
LEGACY = 900
INSTANCE = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:6]}"
OPEN_STATES = ["running", "rolling_back", "recovery_required", "recovering"]
INTERRUPTED = "Save was interrupted (server stopped) and fully undone. Nothing from it was kept; please save again."
LOCK_FIELDS = {"_id": 0, "command_id": 1, "lease_until": 1, "acquired_at": 1}


def utcnow():
    return datetime.now(timezone.utc)


def new_lease():
    return utcnow() + timedelta(seconds=LEASE)


def moment(value):
    """A stored time (BSON date or ISO text, with or without zone) as aware UTC; anything else = None."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def lapsed(lock, now=None):
    now = now or utcnow()
    lease = moment(lock.get("lease_until"))
    if lease is not None:
        return lease < now
    started = moment(lock.get("acquired_at"))
    return started is not None and now - started > timedelta(seconds=LEGACY)


async def keep_alive(raw_db, cid, command_id, journal):
    """Holder side: renew the lease; a lost lock makes the journal refuse every further write."""
    while True:
        await asyncio.sleep(HEARTBEAT)
        try:
            renewed = await raw_db.business_locks.update_one(
                {"_id": cid, "command_id": command_id, "recovering": {"$exists": False}},
                {"$set": {"lease_until": new_lease()}})
        except Exception:
            continue
        if renewed.matched_count != 1:
            journal.lost = True
            return
        journal.renewed_at = time.monotonic()


async def recover(raw_db, cid, lock):
    """True when the company lock is free afterwards. Never touches a lock whose lease is alive."""
    now = utcnow()
    if not lock or not lapsed(lock, now):
        return False
    command_id = lock["command_id"]
    stale = [{"lease_until": {"$lt": now}}]
    if moment(lock.get("lease_until")) is None:
        # legacy lock (no lease) or an unreadable one: claim it only while it is still exactly as read
        stale.append({"lease_until": lock.get("lease_until")})
    claimed = await raw_db.business_locks.find_one_and_update(
        {"_id": cid, "command_id": command_id, "$or": stale},
        {"$set": {"lease_until": new_lease(), "recovering": INSTANCE, "recovery_started_at": now.isoformat()}})
    if not claimed:
        return False
    commands = raw_db.business_commands.with_options(write_concern=WriteConcern(w="majority", j=True))
    try:
        command = await commands.find_one_and_update(
            {"_id": command_id, "state": {"$in": OPEN_STATES}}, {"$set": {"state": "recovering"}},
            projection={"preimages": 1, "state": 1})
        steps = (command or {}).get("preimages") or []
        for step in reversed(steps):
            collection = raw_db[step["collection"]]
            if step["before"] is None:
                await collection.delete_one({"_id": step["document_id"]})
            else:
                await collection.replace_one({"_id": step["document_id"]}, step["before"], upsert=True)
        if command:
            await raw_db.audit_logs.delete_many({"audit_version": 2, "command_id": command_id})
            await commands.update_one({"_id": command_id, "state": "recovering"}, {"$set": {
                "state": "rolled_back", "error_status": 409, "error_message": INTERRUPTED, "finished_at": utcnow().isoformat(),
                "recovered_by": INSTANCE, "recovered_from": command["state"]}})
            await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}}, upsert=True)
            from cache import report_cache
            await report_cache.invalidate_company(cid)
        else:
            # A12: the save had committed; the server stopped before its after-commit work. Keep the save, repair the rest.
            from .projections import repair
            await repair(raw_db, cid, command_id)
        await raw_db.business_locks.delete_one({"_id": cid, "command_id": command_id})
    except Exception:
        logger.exception("BUSINESS_LOCK_RECOVERY_FAILED company=%s command=%s", cid, command_id)
        return False
    logger.warning("BUSINESS_LOCK_RECOVERED company=%s command=%s from=%s undone_writes=%d",
                   cid, command_id, (command or {}).get("state", "no-save-record"), len(steps))
    return True


async def sweep(raw_db):
    """Startup: free companies whose save died with an earlier server (idle companies included)."""
    freed = 0
    async for lock in raw_db.business_locks.find({}, {**LOCK_FIELDS, "_id": 1}).limit(10000):
        if lapsed(lock) and await recover(raw_db, lock["_id"], lock):
            freed += 1
    if freed:
        logger.warning("BUSINESS_LOCK_SWEEP freed=%d", freed)
    return freed


async def sweep_forever(raw_db):
    while True:
        try:
            await sweep(raw_db)
        except Exception:
            logger.exception("BUSINESS_LOCK_SWEEP_FAILED")
        await asyncio.sleep(LEASE)
