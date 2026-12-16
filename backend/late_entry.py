"""Phase 2 (Owner 2026-12-16): Checking marks an entry written on a later day than its own ("2 din baad likhi"), with the real time it
was written. Read only (the entry's own day and its created_at, India time); nothing is saved. Not for entries whose day is not a one-day
entry's day (salary slips, openings, FD / BG terms, rate changes, Drive files)."""
from datetime import date, datetime, timezone

from entry_window import IST

DAY_KEYS = ("bill_date", "challan_date", "payment_date", "_date", "advance_date", "expense_date", "receipt_date", "entry_date")
NOT_ENTRY = frozenset(("salary_slips", "opening_balances", "uploaded_files", "fd_master", "bg_master", "loan_rate_events"))


def written_day(created: object) -> date | None:
    try:
        at = created if isinstance(created, datetime) else datetime.fromisoformat(str(created).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).astimezone(IST).date()


def late_days(entry: dict) -> int:
    day = next((str(entry[k])[:10] for k in DAY_KEYS if entry.get(k)), None)
    wrote = written_day(entry["created_at"]) if entry.get("created_at") and entry.get("_module") not in NOT_ENTRY else None
    try:
        return max(0, (wrote - date.fromisoformat(day)).days) if wrote and day else 0
    except ValueError:
        return 0


def mark_late(entries: list) -> list:
    for e in entries:
        if n := late_days(e):
            e["late_days"], e["written_at"] = n, e["created_at"]
    return entries


def late_tag(entry: dict) -> dict | None:
    """The phone's Checking card: the same tag as the website's ("2 din baad likhi" and when it was written)."""
    n = entry.get("late_days")
    return {"days": n, "text": f"{n} din baad likhi", "written_at": entry.get("written_at")} if n else None
