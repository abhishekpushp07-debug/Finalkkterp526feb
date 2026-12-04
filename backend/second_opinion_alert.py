"""Owner's red strip (owner choice 2026-12: only the app's red banner, no mail): entries that have waited in 2nd Opinion for more
than 2 days. Read live behind the banner (like the backup strip), so it is there every day until a second checker decides."""
import asyncio
import time
from datetime import datetime, timedelta, timezone

from deps import raw_db

WAIT = timedelta(days=2)
CLASSIC = ("challans", "bills", "payments", "expenses", "govt_receipts", "staff_advances", "salary_slips", "roznamcha_expenses")
KEEP_SECONDS = 300
_kept = {}


async def _count(collection, query):
    try:
        return await raw_db[collection].count_documents(query, maxTimeMS=3000)
    except Exception:
        return 0


async def second_opinion_alert(company_id):
    """{"count", "oldest"} of entries waiting in 2nd Opinion for more than 2 days, or None."""
    kept = _kept.get(company_id)
    if kept and kept[0] > time.monotonic():
        return kept[1]
    import checking_types
    cutoff = (datetime.now(timezone.utc) - WAIT).isoformat()
    # an older flag (before 2nd Opinion) has no flagged_at: its last change is when it started waiting
    query = {"company_id": company_id, "checked_status": "flagged", "$or": [{"flagged_at": {"$lt": cutoff}},
             {"flagged_at": {"$exists": False}, "updated_at": {"$lt": cutoff}}]}
    names = list(dict.fromkeys([*CLASSIC, *checking_types.TYPES]))
    queries = [{"$and": [query, checking_types.TYPES.get(name, {}).get("filter") or {}]} for name in names]   # only what Checking lists
    counts = await asyncio.gather(*(_count(name, q) for name, q in zip(names, queries)))
    total = sum(counts)
    value = None
    if total:
        rows = await asyncio.gather(*(raw_db[name].find(q, {"_id": 0, "flagged_at": 1, "updated_at": 1}).limit(500).to_list(500)
                                      for name, q, n in zip(names, queries, counts) if n))
        value = {"count": total, "oldest": min(r.get("flagged_at") or r.get("updated_at") or cutoff for batch in rows for r in batch)[:10]}
    _kept[company_id] = (time.monotonic() + KEEP_SECONDS, value)
    return value
