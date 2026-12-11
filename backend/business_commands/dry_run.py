"""The owner app's "Jaanch" (pipeline v4): a save runs in full through the website's own path, is read back, and is undone.
Only a one-time token made inside this server turns it on; nothing of the save stays (the lock, journal and caches end as after any undone save)."""
import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

logger = logging.getLogger("erp.commands")


class DryRun(Exception):
    def __init__(self, result, saved):
        super().__init__("dry run")
        self.result, self.saved = result, saved


class DryRunDone(Exception):
    """Carries the answer past the route's own response model (a Jaanch answer is not a saved entry)."""

    def __init__(self, payload):
        super().__init__("dry run done")
        self.payload = payload


async def dry_run_answer(request, exc):
    return JSONResponse(exc.payload, headers={"Cache-Control": "no-store", "X-Dry-Run": "undone"})


async def would_save(journal):
    """Every document the save wrote, as it would be stored (read before the undo)."""
    from global_audit.service import clean
    out = []
    for step in list(journal.steps):
        after = await journal.db[step["collection"]].find_one({"_id": step["document_id"]})
        out.append({"collection": step["collection"], "before": clean(step["before"]), "after": clean(after)})
    return out


async def undo_dry_run(raw_db, journal, cid, command_id, context, lease, dry):
    from .recovery import INTERRUPTED
    context.pop("after_commit", None)
    stamp = datetime.now(timezone.utc).isoformat()
    try:
        owned = await journal.commands.update_one({"_id": command_id, "state": "running"}, {"$set": {"state": "rolling_back"}})
        if owned.matched_count != 1:
            raise HTTPException(409, INTERRUPTED)
        await journal.rollback()
        await journal.commands.update_one({"_id": command_id}, {"$set": {
            "state": "rolled_back", "dry_run": True, "error_status": 200, "error_message": "Jaanch: nothing was saved", "finished_at": stamp}})
    except HTTPException:
        raise
    except Exception:
        logger.error("BUSINESS_RECOVERY_REQUIRED command=%s (jaanch)", command_id)
        try:
            await journal.commands.update_one({"_id": command_id, "state": "rolling_back"}, {"$set": {"state": "recovery_required"}})
        except Exception:   # noqa: BLE001  the lock stays; recovery undoes it
            pass
        raise HTTPException(503, "Save needs operator recovery. Company changes are locked; do not enter this transaction again.") from None
    context["command_state"] = "rolled_back"
    lease.cancel()
    await raw_db.business_locks.delete_one({"_id": cid, "command_id": command_id})
    from cache import report_cache
    await report_cache.invalidate_company(cid)
    raise DryRunDone(jsonable_encoder({"dry_run": True, "result": dry.result, "saved": dry.saved}, custom_encoder={}))
