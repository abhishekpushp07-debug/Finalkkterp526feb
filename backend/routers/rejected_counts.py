"""Rejected badge: how many entries of each module were finally Rejected in the last 30 days (IST), dated by the entry's own
date, only modules this person may see and only his sites. Read-only counts; Rejected entries count nowhere else."""
import asyncio
from datetime import date, timedelta

from fastapi import APIRouter, Depends

import checking_types
from access_control.record_scope import SOURCES, can_view
from access_control.salary_scope import salary_scope
from control_sources import MODULES, today_ist
from deps import db, get_current_user
from financial_report_common import scoped
from rejected_rule import RULE_ON

router = APIRouter(prefix="/api", tags=["Checking"])
DAYS = 30


def old_query(user, module):
    if not can_view(user, SOURCES[module]):
        return None
    base = {"company_id": user["company_id"], **salary_scope(user)} if module == "salary_slips" else scoped(user)
    return {**base, **({"status": {"$ne": "converted"}} if module == "challans" else {})}


def new_query(user, kind):
    cfg = checking_types.TYPES[kind]
    if not checking_types.can(user, cfg["view"]):
        return None
    mine = checking_types.sites_of(user)
    if mine and not cfg.get("site"):
        return None
    return {"company_id": user["company_id"], **(cfg.get("filter") or {}), **({cfg["site"]: {"$in": mine}} if mine else {})}


async def rejected_counts(user):
    end = today_ist()
    start = (date.fromisoformat(end) - timedelta(days=DAYS)).isoformat()
    wanted = [(m, MODULES[m][0], MODULES[m][1], old_query(user, m)) for m in MODULES]
    wanted += [(k, c["label"], c["date"], new_query(user, k)) for k, c in checking_types.TYPES.items() if k in RULE_ON and k not in MODULES]
    wanted = [w for w in wanted if w[3] is not None]

    async def one(module, field, query):
        return await db[module].count_documents({**query, "is_deleted": {"$ne": True}, "checked_status": "rejected",
                                                 field: {"$gte": start, "$lte": end}})
    found = await asyncio.gather(*(one(m, f, q) for m, _, f, q in wanted))
    return {"from": start, "to": end, "days": DAYS,
            "modules": [{"key": m, "label": label, "count": n} for (m, label, _, _), n in zip(wanted, found, strict=True)]}


@router.get("/rejected-counts")
async def get_rejected_counts(user: dict = Depends(get_current_user)):
    return await rejected_counts(user)
