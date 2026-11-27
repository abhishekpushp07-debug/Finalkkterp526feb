"""Audit A12: work a save does right after it commits (dashboard day counters, the owner's checked-entry alert) must not be
lost when that step fails or the server stops between "saved" and "done". The save record carries a pending marker and the
day buckets it touches; repair makes those buckets fail closed (reports read the live entries), re-makes any missing owner
alert from the save's own audit rows (each alert once, by audit id) and moves the company's read version on."""
import logging

logger = logging.getLogger("erp.commands")


async def repair(raw_db, cid, command_id):
    command = await raw_db.business_commands.find_one(
        {"_id": command_id, "company_id": cid, "state": "succeeded", "projections": {"$in": ["pending", "failed"]}},
        {"projection_keys": 1, "actor_is_owner": 1})
    if not command:
        return False
    keys = command.get("projection_keys") or []
    if keys:
        await raw_db.daily_summary.update_many({"_id": {"$in": keys}, "company_id": cid},
                                               {"$unset": {"verified_snapshot_version": ""}, "$set": {"needs_rebuild": True}})
    if not command.get("actor_is_owner"):
        from owner_alerts import checked_change
        events = await raw_db.audit_logs.find({"command_id": command_id, "company_id": cid, "audit_version": 2}, {"_id": 0}).to_list(None)
        rows = [row for row in map(checked_change, events) if row]
        have = set(await raw_db.owner_alerts.distinct("audit_id", {"company_id": cid, "audit_id": {"$in": [r["audit_id"] for r in rows]}})) if rows else set()
        missing = [r for r in rows if r["audit_id"] not in have]
        if missing:
            await raw_db.owner_alerts.insert_many(missing)
    await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}}, upsert=True)
    from cache import report_cache
    await report_cache.invalidate_company(cid)
    await raw_db.business_commands.update_one({"_id": command_id}, {"$set": {"projections": "repaired"}})
    logger.warning("BUSINESS_PROJECTIONS_REPAIRED company=%s command=%s buckets=%d", cid, command_id, len(keys))
    return True
