"""Report check: does a report open, and do its figures tie back to the website address they come from?"""
import asyncio
import inspect
from datetime import UTC, datetime

from fastapi import HTTPException

from . import kit, registry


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
        section = await run(report_id, (query or {}) if takes else {}) if not spec.get("child_of") else None
        out["opens"] = True
        out["checks"] = [c for c in await (test(run, reader, query or {}) if takes else test(run, reader)) if c] if test else []
        out["checks"] += await deeper(run, reader, section)
        # R-BUG-318: nothing compared is never "OK" (a deeper level that only opened is not a comparison)
        out["ok"] = any(not c.get("opens_only") for c in out["checks"]) and all(c["ok"] for c in out["checks"])
    except HTTPException as error:
        if error.status_code in (401, 423):
            raise
        out["error"] = str(error.detail)
    except Exception as error:   # noqa: BLE001  a check must never bring the app down: say what failed
        out["error"] = f"This report could not be read: {type(error).__name__}"
    return out


DEEPER = 3   # different deeper reports checked per report (the first row of each), so a check stays quick


def first_levels(section: dict | None) -> list[dict]:
    """The first row's link of each different deeper report on the screen (R-BUG-318: not only the first one)."""
    seen = {}
    for block in (section or {}).get("blocks") or []:
        for row in (block.get("rows") or []) + (block.get("items") or []):
            link = row.get("_open") if isinstance(row, dict) else None
            if isinstance(link, dict) and link.get("report") in registry.REPORTS and link["report"] not in seen:
                seen[link["report"]] = link
    return list(seen.values())[:DEEPER]


async def deeper(run, reader, section: dict | None) -> list:
    """R-BUG-318: the next level is checked too: for each different deeper report (up to 3) its first row opens it with that row's filters,
    and the deeper report's own check runs when it has one (a level this person may not open is left out, like the app hides it)."""
    out = []
    for link in first_levels(section):
        out += await level(run, reader, link)
    return out


async def level(run, reader, link: dict) -> list:
    child = registry.REPORTS[link["report"]]
    test = registry.CHECKS.get(link["report"])
    try:
        if test and "query" in inspect.signature(test).parameters:
            return [{**c, "name": f"{child['name']} → {c['name']}"} for c in await test(run, reader, link["params"]) if c]
        sub = await run(link["report"], link["params"])
        return [{**kit.checked(f"Next level opens: {child['name']}", len(sub.get("blocks") or []) > 0, True), "opens_only": True}]
    except HTTPException as error:
        if error.status_code in (401, 423):
            raise
        if error.status_code == 403:
            return []
        return [{"name": f"Next level opens: {child['name']}", "ok": False, "left": str(error.detail)[:200], "right": "opens", "note": ""}]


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
