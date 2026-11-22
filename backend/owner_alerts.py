"""Red alert for the owner: an entry that was already checked got changed or removed afterwards.
Rows are made from the audit events of the same save, so nothing is ever missed or counted twice."""
import logging
import uuid

from employee_activity import ENTRY_LABELS, NOISE_FIELDS, _short, _summary

logger = logging.getLogger(__name__)
AMOUNTS = ("grand_total", "total_amount", "net_amount", "amount", "amount_total", "principal_amount", "bg_amount", "bill_amount", "amount_received")
GONE = ("cancelled", "reversed", "deleted", "void", "voided")
MAX_CHANGES = 12
LABELS = {**ENTRY_LABELS, "uploaded_files": "Drive file"}


def _amount(values):
    return next((values[f] for f in AMOUNTS if isinstance((values or {}).get(f), (int, float))), None)


def checked_change(event):
    """The alert row of one audit event, or None when the event is not a change of a checked entry."""
    old, new = event.get("old_values") or {}, event.get("new_values")
    if old.get("checked_status") != "checked":
        return None
    removed = (event.get("action") == "deleted" or bool(new and new.get("is_deleted") is True and old.get("is_deleted") is not True)
               or bool(new and new.get("status") in GONE and old.get("status") != new.get("status")))
    fields = [(k, v) for k, v in (event.get("changed_fields") or {}).items() if k.split(".")[0] not in NOISE_FIELDS and not k.startswith("_")]
    # A checked entry that only got a side effect (a payment marking its bill paid) keeps its check: that is not an edit.
    if not removed and (not fields or (new or {}).get("checked_status") == "checked"):
        return None
    module, doc = event["module_name"], new or old
    summary = _summary(event)
    if module == "uploaded_files":   # a Company Drive file: its name is the entry
        summary["name"] = old.get("original_name")
    return {"id": str(uuid.uuid4()), "company_id": event["company_id"], "kind": "checked_entry_changed", "change": "removed" if removed else "edited",
            "module": module, "label": LABELS.get(module) or module.replace("_", " ").capitalize(), "record_id": event.get("record_id"),
            "number": summary["number"], "name": summary["name"], "parent_id": summary["parent_id"],
            "amount_old": _amount(old), "amount_new": None if removed else _amount(new),
            "site_id": event.get("site_id") or doc.get("source_site_id") or doc.get("office_site_id"),
            "changes": [{"field": k, "old": _short((v or {}).get("old")), "new": _short((v or {}).get("new"))} for k, v in fields[:MAX_CHANGES]],
            "more_changes": max(0, len(fields) - MAX_CHANGES),
            "user_id": event.get("user_id"), "user_name": event.get("user_name") or "", "checked_by": old.get("checked_by"), "checked_at": old.get("checked_at"),
            "audit_id": event["id"], "command_id": event.get("command_id"), "created_at": event["created_at"], "seen": False}


async def record_checked_changes(raw, events, context):
    """Called right after the audit rows of a save are written. An alert must never stop a save."""
    try:
        if ((context or {}).get("resolved_user") or {}).get("is_owner"):
            return   # the owner's own change needs no alert to the owner
        rows = [row for row in map(checked_change, events) if row]
        if rows:
            await raw.owner_alerts.insert_many(rows)
    except Exception:
        logger.exception("OWNER_ALERT_FAILED")
