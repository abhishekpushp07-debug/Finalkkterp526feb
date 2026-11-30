"""Report check: does a report open, and do its figures tie back to the website address they come from?"""
from datetime import datetime, timezone

from fastapi import HTTPException

from . import registry


async def one(reader, user, report_id):
    spec = registry.find(report_id)
    out = {"report": {"id": spec["id"], "name": spec["name"], "group": spec["group"]}, "opens": False, "ok": False, "checks": [], "error": None,
           "checked_at": datetime.now(timezone.utc).isoformat()}
    if not registry.allowed(user, spec):
        raise HTTPException(403, "This report is not in your access.")

    async def run(rid, query):
        return (await registry.run(reader, user, rid, query))[0]
    try:
        await run(report_id, {}) if not spec.get("child_of") else None
        out["opens"] = True
        test = registry.CHECKS.get(report_id)
        out["checks"] = [c for c in await test(run, reader) if c] if test else []
        out["ok"] = all(c["ok"] for c in out["checks"])
    except HTTPException as error:
        if error.status_code in (401, 423):
            raise
        out["error"] = str(error.detail)
    except Exception as error:   # a check must never bring the app down: say what failed
        out["error"] = f"This report could not be read: {type(error).__name__}"
    return out


async def every(reader, user):
    rows = []
    for report_id, spec in registry.REPORTS.items():
        if spec.get("read") and not spec.get("child_of") and registry.allowed(user, spec):
            rows.append(await one(reader, user, report_id))
    return {"ok": all(r["ok"] for r in rows), "reports": rows}
