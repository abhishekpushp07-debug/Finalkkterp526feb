"""Slow website reads (3 s or more): counted per company, week (IST, Monday) and address, for one line in the Monday team mail."""
import asyncio
import contextlib
import re
from datetime import date, datetime, timedelta, timezone
from html import escape

from motor.motor_asyncio import AsyncIOMotorDatabase

IST = timezone(timedelta(hours=5, minutes=30))
SLOW_MS = 3000
SKIP = ("/api/owner-app/v1/check",)   # the Report check is a self-test, not a report
ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_running = set()


def week_of(day: date) -> str:
    return (day - timedelta(days=day.weekday())).isoformat()


async def _count(raw_db: AsyncIOMotorDatabase, company_id: str, path: str, ms: float) -> None:
    with contextlib.suppress(Exception):   # counting must never touch the answer
        await raw_db.slow_reads.update_one({"company_id": company_id, "week": week_of(datetime.now(IST).date()), "path": ID.sub("{id}", path)},
                                           {"$inc": {"count": 1}, "$max": {"worst_ms": round(ms), "at": datetime.now(IST)}}, upsert=True)


def note(raw_db: AsyncIOMotorDatabase, context: dict, ms: float) -> None:
    """After a GET is answered: a slow read of a company's own page is counted (inner owner-app reads count under their outer read)."""
    if ms < SLOW_MS or context.get("method") != "GET" or not context.get("company_id") or context.get("app_inner") or context.get("inner_read") \
            or context.get("path", "").startswith(SKIP):
        return
    task = asyncio.ensure_future(_count(raw_db, context["company_id"], context["path"], ms))
    _running.add(task)
    task.add_done_callback(_running.discard)


async def week_line(raw_db: AsyncIOMotorDatabase, company_id: str, monday: date) -> str:
    rows = await raw_db.slow_reads.find({"company_id": company_id, "week": monday.isoformat()}, {"_id": 0}).sort("count", -1).to_list(3)
    if not rows:
        return ""
    parts = "; ".join(f"{escape(r['path'].removeprefix('/api'))} {r['count']} baar (sabse dheema {r['worst_ms'] / 1000:.1f} s)" for r in rows)
    return f'<p style="margin:16px 0 0;font-size:13px;color:#475569">Is hafte jo reports 3 s se zyada me khule: {parts}.</p>'
