"""Report check: does a report open, and do its figures tie back to the website address they come from?"""
import asyncio
import inspect
from datetime import UTC, datetime

from fastapi import HTTPException

from . import registry


async def one(reader, user, report_id, query: dict | None = None):
    """query = the filters on the person's screen: a report whose check takes them is checked with exactly those (`filters_checked`)."""
    spec = registry.find(report_id)
    test = registry.CHECKS.get(report_id)
    takes = bool(test) and "query" in inspect.signature(test).parameters
    out = {"report": {"id": spec["id"], "name": spec["name"], "group": spec["group"]}, "opens": False, "ok": False, "checks": [], "error": None,
           "filters_checked": takes, "checked_at": datetime.now(UTC).isoformat()}
    if not registry.allowed(user, spec):
        raise HTTPException(403, "This report is not in your access.")
    asks = {}

    async def run(rid: str, q: dict):
        section, asks[rid] = await registry.run(reader, user, rid, q)
        return section
    run.asks = asks
    try:
        await run(report_id, (query or {}) if takes else {}) if not spec.get("child_of") else None
        out["opens"] = True
        out["checks"] = [c for c in await (test(run, reader, query or {}) if takes else test(run, reader)) if c] if test else []
        out["ok"] = all(c["ok"] for c in out["checks"])
    except HTTPException as error:
        if error.status_code in (401, 423):
            raise
        out["error"] = str(error.detail)
    except Exception as error:   # noqa: BLE001  a check must never bring the app down: say what failed
        out["error"] = f"This report could not be read: {type(error).__name__}"
    return out


async def every(reader, user):
    ids = [rid for rid, spec in registry.REPORTS.items() if spec.get("read") and not spec.get("child_of") and registry.allowed(user, spec)]
    gate = asyncio.Semaphore(4)   # a few reports at a time; the answer keeps the list order

    async def checked(report_id):
        async with gate:
            return await one(reader, user, report_id)
    tasks = [asyncio.ensure_future(checked(rid)) for rid in ids]
    try:
        rows = await asyncio.gather(*tasks)
    except BaseException:   # signed out / company busy: stop the other checks too
        for task in tasks:
            task.cancel()
        raise
    return {"ok": all(r["ok"] for r in rows), "reports": list(rows)}
