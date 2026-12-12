"""Redacted source-change history, emitted from durable preimages before commit."""
from datetime import datetime, timezone
import asyncio
import re
import uuid
from bson import ObjectId
from fastapi import HTTPException

EXCLUDED = {"audit_logs", "master_audit_trails", "business_commands", "business_locks", "business_read_versions", "number_series", "request_logs", "performance_metrics", "verification_audits", "checking_open_events", "checking_sessions", "cache_versions"}
SECRET = re.compile(r"password|secret|token|credential|api[_-]?key|private[_-]?key|authorization|cookie", re.I)


def auditable(collection):
    return collection not in EXCLUDED and not any(s in collection for s in ("cache", "materialized", "daily_summary", "monthly_summary", "rollup", "metrics"))


def clean(value):
    if isinstance(value, dict):
        return {k: "[REDACTED]" if SECRET.search(k) else clean(v) for k, v in value.items() if k != "_id"}
    if isinstance(value, (list, tuple)): return [clean(v) for v in value]
    if isinstance(value, (datetime, ObjectId)): return value.isoformat() if isinstance(value, datetime) else str(value)
    if isinstance(value, bytes): return "[BINARY OMITTED]"
    return value


def changed(before, after, prefix=""):
    result = {}
    for key in sorted(set((before or {}).keys()) | set((after or {}).keys())):
        old, new = (before or {}).get(key), (after or {}).get(key)
        path = f"{prefix}.{key}" if prefix else key
        if old == new: continue
        if isinstance(old, dict) and isinstance(new, dict): result.update(changed(old, new, path))
        else: result[path] = {"old": old, "new": new}
    return result


def from_app(context):
    """Pipeline v4: a save made through the owner app "धर्म" (its own in-server call): history says "App se"."""
    if not (context or {}).get("app_inner"):
        return False
    from owner_app.phone import INNER
    return context["app_inner"] == INNER


def make_event(collection, before, after, context, command_id=None):
    if not auditable(collection): return None
    actor = (context or {}).get("actor") or (context or {}).get("resolved_user")
    actor_type = "authenticated_user"
    if not actor:
        company_id = (after or before or {}).get("company_id")
        if not company_id: return None
        actor_type = "public_workflow" if (context or {}).get("path") else "system"
        actor = {"id": actor_type, "name": "Public registration workflow" if actor_type == "public_workflow" else "System", "company_id": company_id}
    if not actor.get("company_id"): return None
    if before and before.get("company_id") and after is not None and after.get("company_id") != before["company_id"]:
        raise HTTPException(403, "A source record's company cannot be changed or removed")
    raw_diff = changed(before, after)
    before, after = clean(before), clean(after)
    diff = changed(before, after)
    for path in raw_diff:
        if SECRET.search(path): diff[path] = {"old": "[REDACTED]", "new": "[REDACTED]"}
    if not diff: return None
    doc = after or before or {}
    if doc.get("company_id", actor["company_id"]) != actor["company_id"]:
        raise HTTPException(403, "Source mutation attempted outside the current company")
    soft_deleted = bool(before and after and (context or {}).get("method") == "DELETE" and (
        (after.get("status") in ("inactive", "deleted", "archived") and before.get("status") != after.get("status")) or
        (after.get("is_deleted") is True and before.get("is_deleted") is not True)))
    return {"id": str(uuid.uuid4()), "company_id": actor["company_id"], "audit_version": 2,
        "user_id": actor["id"], "user_name": actor.get("name", ""), "action": "created" if before is None else "deleted" if after is None or soft_deleted else "updated",
        "actor_type": actor_type, **({"via": "app", **({"via_phone": context["app_phone"]} if context.get("app_phone") else {})} if from_app(context) else {}),
        "deletion_mode": "soft" if soft_deleted else "physical" if after is None else None,
        "module_name": collection, "collection": collection, "record_id": str(doc.get("id") or doc.get("user_id") or doc.get("role_id") or ""),
        "site_id": doc.get("site_id"), "old_values": before, "new_values": after, "changed_fields": diff,
        "ip_address": (context or {}).get("peer_ip"), "request_id": (context or {}).get("request_id"),
        "command_id": command_id, "created_at": datetime.now(timezone.utc).isoformat()}


async def emit_journal_changes(journal, context):
    steps = [step for step in list(journal.steps) if auditable(step["collection"])]
    afters = await asyncio.gather(*(journal.db[step["collection"]].find_one({"_id": step["document_id"]}) for step in steps))
    events = []
    for step, after in zip(steps, afters):
        event = make_event(step["collection"], step["before"], after, context, journal.command_id)
        if event:
            if not event["record_id"]: event["record_id"] = str(step["document_id"])
            events.append(event)
    if events:
        await journal.db.audit_logs.insert_many(events)
        # Owner's red alert (checked entry changed): written only after the save commits, so a rolled-back save leaves none.
        from owner_alerts import record_checked_changes
        context.setdefault("after_commit", []).append(lambda: record_checked_changes(journal.db, events, context))


async def emit_single(raw_db, collection, before, after, context, sink=None):
    event = make_event(collection, before, after, context)
    if event:
        await raw_db.audit_logs.insert_one(event)
        if sink is not None: sink.append(event)
        return event["id"]
    return None