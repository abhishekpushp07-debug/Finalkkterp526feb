"""Report check: does a report open, and do its figures tie back to the website address they come from?"""
import asyncio
import inspect
from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import HTTPException

from . import first50, kit, lists, registry
from .inner import Reader

EITHER = {"quick.people.transactions": "party_types"}   # the website asks for a party type or parties: a sample check picks a party type


async def one(reader: Reader, user: dict, report_id: str, query: dict | None = None) -> dict:
    """query = the filters on the person's screen: a report whose check takes them is checked with exactly those (`filters_checked`)."""
    spec = registry.find(report_id)
    test = registry.CHECKS.get(report_id)
    takes = bool(test) and "query" in inspect.signature(test).parameters
    out = {"report": {"id": spec["id"], "name": spec["name"], "group": spec["group"]}, "opens": False, "ok": False, "nothing_to_compare": False, "checks": [], "error": None,
           "filters_checked": takes, "checked_at": datetime.now(UTC).isoformat()}
    if not registry.allowed(user, spec):
        raise HTTPException(403, "This report is not in your access.")
    asks = {}

    async def run(rid: str, q: dict) -> dict:
        section, asks[rid] = await registry.run(reader, user, rid, q)
        return section
    run.asks = asks
    try:
        section = await run(report_id, (query or {}) if takes else {}) if not spec.get("child_of") else None
        out["opens"] = True
        out["checks"] = [c for c in await (test(run, reader, query or {}) if takes else test(run, reader)) if c] if test else []
        out["checks"] += [c for link in first_levels(section) for c in await level(run, reader, link)]   # R-BUG-318: the next level is checked too
        # R-BUG-318: nothing compared is never "OK" (a deeper level that only opened is not a comparison; 0 = 0 everywhere = nothing to compare)
        compared = [c for c in out["checks"] if not c.get("opens_only")]
        out["nothing_to_compare"] = not any(something(c.get("left")) or something(c.get("right")) for c in compared)
        out["ok"] = not out["nothing_to_compare"] and all(c["ok"] for c in out["checks"])
    except HTTPException as error:
        if error.status_code in (401, 423):
            raise
        out["error"], out["error_status"] = str(error.detail), error.status_code
    except Exception as error:   # noqa: BLE001  a check must never bring the app down: say what failed
        out["error"] = f"This report could not be read: {type(error).__name__}"
    return out


def something(value: object) -> bool:   # a figure that is really there: not empty, not 0
    return value if isinstance(value, bool) else abs(value) >= 0.005 if isinstance(value, (int, float)) else value not in (None, "", [], {})


DEEPER, SPREAD = 3, 6   # up to 3 different deeper reports, up to 6 rows in all, so a check stays quick


def first_levels(section: dict | None) -> list[dict]:
    """R-BUG-318: each different deeper report on the screen (up to 3), its rows taken from across the list (first, middle, last), up to 6 in all."""
    seen = {}
    for block in (section or {}).get("blocks") or []:
        for row in (block.get("rows") or []) + (block.get("items") or []):
            link = row.get("_open") if isinstance(row, dict) else None
            if isinstance(link, dict) and link.get("report") in registry.REPORTS:
                seen.setdefault(link["report"], []).append(link)
    spread = [[links[i] for i in dict.fromkeys((0, len(links) // 2, len(links) - 1))] for links in list(seen.values())[:DEEPER]]
    return [rows[i] for i in range(3) for rows in spread if i < len(rows)][:SPREAD]


async def level(run: Callable, reader: Reader, link: dict) -> list:
    """A deeper report opens with its row's filters and runs its own check (a level closed to this person is left out)."""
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
        return [] if error.status_code == 403 else [{"name": f"Next level opens: {child['name']}", "ok": False, "left": str(error.detail)[:200], "right": "opens", "note": ""}]


async def sample(reader: Reader, spec: dict) -> dict[str, str] | None:   # the first active name of each list it needs (None: a list is empty; closed / broken raises)
    picks = {}
    for f in (f for f in spec["filters"] if f.get("required") or EITHER.get(spec["id"]) == f["key"]):
        items = (await lists.read(reader, f["list"], {"limit": "50"}))["items"]
        if not items:
            return None
        picks[f["key"]] = next((i for i in items if not i.get("inactive")), items[0])["id"]
    return picks


async def every(reader: Reader, user: dict, reports: tuple = first50.FIRST_50, tick: Callable | None = None) -> dict:
    """The phone's first 50 (5.4 background: all of PHONE, 105 in 5.5, jobs.py) and their other forms; each report's levels inside it. `tick(task)`: one report done."""
    wanted = (*reports, *(v for k in reports for v in first50.DIKHAO.get(k, ())))
    ids = [rid for rid in wanted if (spec := registry.REPORTS.get(rid)) and spec.get("read") and registry.allowed(user, spec)]
    gate = asyncio.Semaphore(4)   # a few reports at a time; the answer keeps the list order

    async def checked(report_id: str) -> dict:
        async with gate:
            row = await one(reader, user, report_id)
            refused = row.pop("error_status", None) == 400   # R-BUG-466: only a refusal (asks for a pick) is re-checked with a sample; a 502 stays a failure
            try:
                picks = await sample(reader, registry.REPORTS[report_id]) if refused else {}   # refuses without a pick: checked with a sample pick
            except HTTPException as error:   # a pick list closed to this person: nothing to pick; R-BUG-466: a broken one fails the check
                if error.status_code in (401, 423):
                    raise
                return {**row, "nothing_to_pick": True, "pick_closed": True} if error.status_code == 403 else {**row, "error": f"{row['error']} · pick list: {error.detail}"}
            if picks:
                return {**await one(reader, user, report_id, picks), "picked": picks}
            return {**row, "nothing_to_pick": True} if picks is None else row
    tasks = [asyncio.ensure_future(checked(rid)) for rid in ids]
    for task in tasks if tick else ():
        task.add_done_callback(tick)
    try:
        rows = await asyncio.gather(*tasks)
    except BaseException:   # signed out / company busy: stop the other checks too
        for task in tasks:
            task.cancel()
        raise
    return summary(list(rows))


def summary(rows: list) -> dict:
    """R-BUG-318: a report with nothing to compare is listed apart (neither fails the whole nor counts as an OK); R-BUG-579: made again from
    the rows a kept answer still shows."""
    done = [r for r in rows if not r.get("nothing_to_pick") and (not r.get("nothing_to_compare") or r.get("error"))]
    return {"ok": bool(done) and all(r["ok"] for r in done), "reports": rows, "nothing_to_check": not rows,   # 5.1: none of the 50 is in this person's rights
            "nothing_to_compare": [r["report"]["id"] for r in rows if r.get("nothing_to_compare") and not r.get("error")],
            "nothing_to_pick": [r["report"]["id"] for r in rows if r.get("nothing_to_pick")]}
