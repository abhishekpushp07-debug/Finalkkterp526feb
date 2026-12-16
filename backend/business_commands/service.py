import asyncio
import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from contextlib import suppress
from functools import wraps

from bson import ObjectId
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.routing import APIRoute
from pymongo.errors import DuplicateKeyError, PyMongoError

from cache import report_cache
from .context import active_journal, dry_runs, inner_reads, is_command_path, request_context
from .dry_run import DryRun, undo_dry_run, would_save
from .journal import Journal
from .recovery import INSTANCE, INTERRUPTED, LOCK_FIELDS, keep_alive, lapsed, new_lease, recover

logger = logging.getLogger("erp.commands")


def now():
    return datetime.now(timezone.utc).isoformat()


async def guard_company_access(raw_db, user, read=None):
    """`read` = {"revision", "lock"} already read (revision first, lock second) in the user's round trip (ONE_TRIP_ACCESS_V1)."""
    context = request_context.get()
    if not context or not user.get("company_id"):
        return
    if context["path"].startswith(("/api/auth/", "/api/business-commands")):
        return
    context["company_id"] = user["company_id"]
    if read is not None:
        if context["method"] == "GET":
            context["read_revision"] = read["revision"]
        lock = read["lock"]
    elif context["method"] == "GET":
        # Order matters: a save takes the lock BEFORE bumping the revision, so the revision is read
        # first and the lock second ($unionWith runs its sub-read after the first): one round trip.
        rows = await raw_db.business_read_versions.aggregate([
            {"$match": {"_id": user["company_id"]}}, {"$project": {"_id": 0, "revision": 1}},
            {"$unionWith": {"coll": "business_locks", "pipeline": [
                {"$match": {"_id": user["company_id"]}}, {"$project": {"_id": 0, "command_id": 1, "lease_until": 1, "acquired_at": 1, "locked": {"$literal": True}}}]}},
        ]).to_list(3)
        context["read_revision"] = next((row.get("revision", 0) for row in rows if not row.get("locked")), 0)
        lock = next((row for row in rows if row.get("locked")), None)
    else:
        lock = await raw_db.business_locks.find_one(
            {"_id": user["company_id"]}, LOCK_FIELDS)
    if not lock:
        return
    if context.get("inner_read") and inner_reads.get(context["inner_read"]) == lock["command_id"]:
        # The save that holds the lock is reading its own company: nothing else can change it meanwhile.
        context["own_lock"] = True
        return
    command = await raw_db.business_commands.find_one(
        {"_id": lock["command_id"]}, {"_id": 0, "state": 1, "projections": 1})
    if command and command["state"] in ("succeeded", "rolled_back"):
        projections = command.get("projections")
        if command["state"] == "succeeded" and projections == "pending" and not lapsed(lock):
            # R-BUG-156: the saver is still writing its dashboard figures: its lock is never taken away. Wait a moment; else retry.
            projections = await settle(raw_db, user["company_id"], lock["command_id"])
            if projections == "released":
                if context["method"] == "GET":
                    context["read_revision"] = (await raw_db.business_read_versions.find_one(
                        {"_id": user["company_id"]}, {"_id": 0, "revision": 1}) or {}).get("revision", 0)
                return
            if projections == "pending":
                raise HTTPException(423, "A company save is finishing its dashboard figures. Retry in a moment.", headers={"Retry-After": "1"})
        # A12: a committed save whose after-commit step failed (or whose server stopped in it) is repaired before its lock goes.
        if command["state"] == "succeeded" and (projections == "failed" or (projections == "pending" and lapsed(lock))):
            from .projections import repair
            try:
                await repair(raw_db, user["company_id"], lock["command_id"])
            except Exception:
                logger.error("BUSINESS_PROJECTION_REPAIR_FAILED company=%s command=%s", user["company_id"], lock["command_id"], exc_info=True)
                raise HTTPException(423, "A company save is finishing its dashboard figures. Retry in a moment.", headers={"Retry-After": "2"}) from None
            if context["method"] == "GET":
                context["read_revision"] = (await raw_db.business_read_versions.find_one(
                    {"_id": user["company_id"]}, {"_id": 0, "revision": 1}) or {}).get("revision", 0)
        # Cleanup after a lost release acknowledgement is safe only for a
        # terminal command. Never steal a running/recovery-required lock.
        await raw_db.business_locks.delete_one(
            {"_id": user["company_id"], "command_id": lock["command_id"]})
        return
    # A11: the holder stopped renewing its lease (server died) -> undo that save from its preimages.
    if await recover(raw_db, user["company_id"], lock):
        if context["method"] == "GET":
            context["read_revision"] = (await raw_db.business_read_versions.find_one(
                {"_id": user["company_id"]}, {"_id": 0, "revision": 1}) or {}).get("revision", 0)
        return
    raise HTTPException(423, "A company save is in progress or needs recovery. No partial figures are available.",
                        headers={"Retry-After": "2", "X-Business-Command-ID": lock["command_id"]})


async def settle(raw_db, cid, command_id, tries=15):
    """R-BUG-156: up to 1.5 s for a committed save to finish its dashboard figures: 'released' (lock gone) or its projections state."""
    state = "pending"
    for _ in range(tries):
        await asyncio.sleep(0.1)
        if not await raw_db.business_locks.find_one({"_id": cid, "command_id": command_id}, {"_id": 1}):
            return "released"
        state = ((await raw_db.business_commands.find_one({"_id": command_id}, {"_id": 0, "projections": 1})) or {}).get("projections")
        if state != "pending":
            return state
    return state


async def read_was_disturbed(raw_db, context):
    """After a GET: True if a save held the lock or bumped the revision since the read began.
    Lock first, then revision ($unionWith runs its sub-read after the lock read): one round trip."""
    cid = context["company_id"]
    rows = await raw_db.business_locks.aggregate([
        {"$match": {"_id": cid}}, {"$project": {"_id": 0, "busy": {"$literal": True}}},
        {"$unionWith": {"coll": "business_read_versions",
                        "pipeline": [{"$match": {"_id": cid}}, {"$project": {"_id": 0, "revision": 1}}]}},
    ]).to_list(3)
    busy = any(row.get("busy") for row in rows)
    revision = next((row.get("revision", 0) for row in rows if not row.get("busy")), 0)
    return busy or revision != context.get("read_revision", 0)


def app_values(context) -> dict:
    """Phase 2 A3: a phone save's own app-values fingerprint, written with the command itself (same step), so a retry after any stop finds it.
    Only from the owner app's own in-server call."""
    value = context.get("app_values")
    if not value or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        return {}
    from global_audit.service import from_app
    return {"app_values": value} if from_app(context) else {}


def command_handler(fn, raw_db, route_path: str | None = None):
    @wraps(fn)
    async def execute(**kwargs):
        if active_journal.get():
            return await fn(**kwargs)
        context = request_context.get()
        user = kwargs.get("user") or (context or {}).get("resolved_user")
        if not user or not user.get("company_id") or not context:
            raise HTTPException(503, "Safe command context is unavailable")
        cid = user["company_id"]
        context.setdefault("actor", {k: user.get(k) for k in ("id", "name", "company_id")})
        key = context.get("key") or str(uuid.uuid4())
        if len(key) > 128 or any(ord(c) < 33 or ord(c) > 126 for c in key):
            raise HTTPException(400, "Invalid Idempotency-Key")
        identity = f"{cid}:{user['id']}:{context['method']}:{context['path']}:{key}"
        command_id = hashlib.sha256(identity.encode()).hexdigest()
        context["command_id"] = command_id
        from starlette.requests import Request
        from starlette.datastructures import UploadFile
        payload = jsonable_encoder({k: v for k, v in kwargs.items() if k != "user" and not isinstance(v, (Request, UploadFile))})
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        journal = Journal(raw_db, command_id)
        # Replay lookup BEFORE claiming: a replay must never hold the company lock, even briefly.
        prior = await journal.commands.find_one({"_id": command_id})
        if prior:
            if prior["payload_hash"] != digest:
                raise HTTPException(409, "This save key was already used for different values")
            if prior["state"] == "succeeded":
                context["command_state"] = "succeeded"
                return prior["result"]
            if prior["state"] == "rolled_back":
                context["command_state"] = "rolled_back"
                raise HTTPException(prior.get("error_status", 409), prior.get("error_message", "Save was rolled back; start a new save"))
            raise HTTPException(423, "This save is still pending or requires recovery; do not create a duplicate")
        from entry_window import check_changed, check_new   # owner 2026-12-16: an entry's day is today or the 3 days before (Owner / Super Admin: any)
        check_new(user, context["method"], route_path or context["path"], payload)
        try:
            await raw_db.business_locks.insert_one({"_id": cid, "command_id": command_id,
                                                     "creator_id": user["id"], "acquired_at": now(),
                                                     "lease_until": new_lease(), "holder": INSTANCE})
        except DuplicateKeyError:
            holder = await raw_db.business_locks.find_one({"_id": cid}, {"_id": 0, "command_id": 1})
            if (holder or {}).get("command_id") == command_id:
                raise HTTPException(423, "This save is still pending or requires recovery; do not create a duplicate",
                                    headers={"Retry-After": "2"}) from None
            raise HTTPException(423, "Another company save is in progress. Retry this same save shortly.",
                                headers={"Retry-After": "2"}) from None
        # Revision bump starts right after the lock (as before) and overlaps the durable command insert.
        bump = asyncio.ensure_future(raw_db.business_read_versions.update_one(
            {"_id": cid}, {"$inc": {"revision": 1}}, upsert=True))
        try:
            await journal.commands.insert_one({"_id": command_id, "company_id": cid,
                "creator_id": user["id"], "operation": context["path"], "method": context["method"],
                "payload_hash": digest, "state": "running", "created_at": now(), "preimages": [], **app_values(context)})
        except Exception:
            await asyncio.gather(bump, return_exceptions=True)
            await raw_db.business_locks.delete_one({"_id": cid, "command_id": command_id})
            raise
        token = active_journal.set(journal)
        lease = asyncio.ensure_future(keep_alive(raw_db, cid, command_id, journal))
        try:
            await bump
            from company_masters import ready   # R-BUG-477/483: an older company's masters are made inside its first allowed save (lock held, journaled)
            result = await ready(cid) or await fn(**kwargs)
            check_changed(user, context["method"], route_path or context["path"], payload, journal.steps)
            journal.assert_owner()
            if context.get("dry_run") and context["dry_run"] in dry_runs:
                raise DryRun(result, await would_save(journal))
            from global_audit.service import emit_journal_changes
            await emit_journal_changes(journal, context)
            encoded = jsonable_encoder(result, custom_encoder={ObjectId: str})
            # A12: after-commit work still to do is written down with the success, so a stop before it is repairable.
            marks = {"projections": "pending", "projection_keys": sorted(set(context.get("projection_keys") or [])),
                     "actor_is_owner": bool(user.get("is_owner"))} if context.get("after_commit") else {}
            done = await journal.commands.update_one({"_id": command_id, "state": "running"}, {"$set": {
                "state": "succeeded", "result": encoded, "finished_at": now(), **marks}})
            if done.matched_count != 1:
                raise HTTPException(409, INTERRUPTED)
            context["command_state"] = "succeeded"
        except DryRun as dry:
            return await undo_dry_run(raw_db, journal, cid, command_id, context, lease, dry)
        except Exception as exc:
            context.pop("after_commit", None)
            if isinstance(exc, DuplicateKeyError):
                logger.warning("BUSINESS_DUPLICATE_KEY command=%s fields=%s", command_id, list((exc.details or {}).get("keyPattern", {})))
            if not isinstance(exc, (HTTPException, PyMongoError)):
                logger.exception("BUSINESS_COMMAND_ERROR command=%s operation=%s", command_id, context["path"])
            if isinstance(exc, PyMongoError) and not isinstance(exc, DuplicateKeyError):
                # A lost database acknowledgement is NOT proof a write failed.
                # Never compensate blindly, release the lock or announce success.
                logger.error("BUSINESS_DATABASE_OUTCOME_UNCERTAIN command=%s", command_id)
                with suppress(Exception):
                    await journal.commands.update_one({"_id": command_id, "state": "running"}, {"$set": {"state": "recovery_required"}})
                context["command_state"] = "recovery_required"
                raise HTTPException(503, "Database outcome is uncertain. Save is locked for operator recovery; do not duplicate it.") from None
            try:
                # Exactly one side undoes a save: this request or the lock recovery (A11), never both.
                owned = await journal.commands.update_one({"_id": command_id, "state": "running"}, {"$set": {"state": "rolling_back"}})
                if owned.matched_count != 1:
                    context["command_state"] = "rolled_back"
                    raise HTTPException(409, INTERRUPTED)
                await journal.rollback()
                status = exc.status_code if isinstance(exc, HTTPException) else 503
                detail = exc.detail if isinstance(exc, HTTPException) else "Save failed and was rolled back. No business change was completed."
                await journal.commands.update_one({"_id": command_id}, {"$set": {
                    "state": "rolled_back", "error_status": status, "error_message": detail,
                    "finished_at": now()}})
                context["command_state"] = "rolled_back"
                lease.cancel()
                await raw_db.business_locks.delete_one({"_id": cid, "command_id": command_id})
                await report_cache.invalidate_company(cid)
            except HTTPException:
                raise
            except Exception:
                logger.error("BUSINESS_RECOVERY_REQUIRED command=%s", command_id)
                with suppress(Exception):
                    await journal.commands.update_one({"_id": command_id, "state": "rolling_back"}, {"$set": {"state": "recovery_required"}})
                raise HTTPException(503, "Save needs operator recovery. Company changes are locked; do not enter this transaction again.") from None
            if isinstance(exc, HTTPException):
                raise
            raise HTTPException(503, detail) from None
        finally:
            active_journal.reset(token)
            if context.get("command_state") != "succeeded":
                # Failed, uncertain or cancelled mid-save: stop renewing; a lock left behind lapses and recovery undoes it.
                lease.cancel()
        # Derived dashboard counters: applied once after commit, before the lock is released.
        try:
            jobs = context.pop("after_commit", [])
            if jobs:
                outcomes = await asyncio.gather(*(job() for job in jobs), return_exceptions=True)
                if any(isinstance(o, BaseException) for o in outcomes):
                    logger.error("BUSINESS_AFTER_COMMIT_FAILED command=%s", command_id)
                    from .projections import repair
                    await repair(raw_db, cid, command_id)
                else:
                    await journal.commands.update_one({"_id": command_id}, {"$set": {"projections": "done"}})
            await report_cache.invalidate_company(cid)
            await raw_db.business_locks.delete_one({"_id": cid, "command_id": command_id})
            import prewarm
            prewarm.after_save(cid)   # speed pocket 7c: the screens opened lately are made ready again in the background
        except Exception:
            # The save is committed (state "succeeded"): it must answer success, or a retry with a fresh key would save it twice.
            # Pending counters stay marked for the A12 repair, caches follow the bumped revision, a left lock is cleared as terminal.
            logger.error("BUSINESS_AFTER_COMMIT_CLEANUP_FAILED command=%s", command_id, exc_info=True)
            with suppress(Exception):   # the next request on this company repairs it before the lock goes (guard_company_access)
                await journal.commands.update_one({"_id": command_id, "projections": "pending"}, {"$set": {"projections": "failed"}})
        finally:
            lease.cancel()
        return encoded
    return execute


async def system_save(raw_db, user, path, key, fn, tries=30, wait=2, **kwargs):
    """Plan 12 Dec A1: a night job's write as one company save, exactly like a button press (company lock, journal, revision bump,
    undone as a whole if the server stops). It waits up to a minute for another save of the company; the same key never saves twice."""
    for attempt in range(tries):
        token = request_context.set({"path": path, "method": "POST", "key": key, "request_id": key,
                                     "company_id": user["company_id"], "resolved_user": user})
        try:
            return await command_handler(fn, raw_db)(user=user, **kwargs)
        except HTTPException as error:
            if error.status_code != 423 or attempt == tries - 1:
                raise
        finally:
            request_context.reset(token)
        await asyncio.sleep(wait)


def install_command_routes(app, raw_db):
    from access_control.catalog import POLICIES
    for route in app.routes:
        eligible = isinstance(route, APIRoute) and any(POLICIES.get((m, route.path), {}).get("kind") == "business" and POLICIES[(m, route.path)]["action"] not in ("view", "export") for m in route.methods)
        if (isinstance(route, APIRoute) and not getattr(route, "business_journal_installed", False) and (is_command_path(route.path) or eligible)
                and set(route.methods) & {"POST", "PUT", "PATCH", "DELETE"}):
            route.dependant.call = command_handler(route.dependant.call, raw_db, route.path)
            route.business_journal_installed = True