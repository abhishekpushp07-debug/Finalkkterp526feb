"""Shared read-only report boundaries; unknown history is never manufactured."""
from collections import defaultdict
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from deps import db
from transaction_queries import site_scope
from access_control.report_reader import report_context, report_reader
from supplier_report_sources import period_bounds
from supplier_settlement import money


class SourceReport(BaseModel):
    report_name: str
    report_contract: str = "source-positions-v165"
    basis: str
    period: dict
    sections: dict[str, Any]


def requested_sites(site_ids=None):
    return site_ids or (report_context.get() or {}).get("requested")


def scoped(user, site_ids=None):
    return {"company_id": user["company_id"], **site_scope(user, requested_sites(site_ids))}


def reader(user, site_ids=None):
    return report_reader(db, user, requested_sites(site_ids))


async def complete(collection, query, limit=10000, projection=None):
    rows = await db[collection].find(query, projection or {"_id": 0}).limit(limit + 1).to_list(limit + 1)
    if len(rows) > limit:
        raise HTTPException(409, "Source report exceeds the complete review batch; narrow the site/date filters. No partial total returned.")
    return rows


def group(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[row.get(key)].append(row)
    return result


def inside(day, start, end):
    return bool(day and (not start or day >= start) and day <= end)


def known_sum(rows, key):
    return money(sum(row[key] for row in rows if row.get(key) is not None))


def report(name, start, end, summary, *, basis, **sections):
    return SourceReport(report_name=name, basis=basis,
        period={"from": start or "All recorded history", "to": end},
        sections={"summary": summary, **sections}).model_dump()


def detailed(payload, page=1, limit=25, section="positions"):
    if page < 1 or not 1 <= limit <= 200:
        raise HTTPException(400, "Page must be positive; limit must be between1 and200")
    rows = payload["sections"].get(section, [])
    # Full source report/export remains available; cards are its requested page.
    return {**payload, "cards": rows[(page - 1) * limit:page * limit], "total": len(rows),
        "page": page, "pages": max(1, (len(rows) + limit - 1) // limit), "summary": payload["sections"]["summary"]}