"""Rejected badge: how many entries of each module were finally Rejected in the last 30 days (IST), dated by the entry's own
date, only modules this person may see and only his sites. Read-only counts; Rejected entries count nowhere else."""
import asyncio
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException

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


def window():
    end = today_ist()
    return (date.fromisoformat(end) - timedelta(days=DAYS)).isoformat(), end


def wanted_for(user):
    wanted = [(m, MODULES[m][0], MODULES[m][1], old_query(user, m)) for m in MODULES]
    wanted += [(k, c["label"], c["date"], new_query(user, k)) for k, c in checking_types.TYPES.items() if k in RULE_ON and k not in MODULES]
    return [w for w in wanted if w[3] is not None]


def rejected_filter(query, field, start, end):
    return {**query, "is_deleted": {"$ne": True}, "checked_status": "rejected", field: {"$gte": start, "$lte": end}}


async def rejected_counts(user):
    start, end = window()
    wanted = wanted_for(user)
    found = await asyncio.gather(*(db[m].count_documents(rejected_filter(q, f, start, end)) for m, _, f, q in wanted))
    return {"from": start, "to": end, "days": DAYS,
            "modules": [{"key": m, "label": label, "count": n} for (m, label, _, _), n in zip(wanted, found, strict=True)]}


@router.get("/rejected-counts")
async def get_rejected_counts(user: dict = Depends(get_current_user)):
    return await rejected_counts(user)


# The pill's own entries (pages whose list has no Rejected filter): number field, kind field, amount field, parent link.
ROWS = {
    "fd_master": ("fd_number", None, "principal_amount", "id"),
    "fd_cash_movements": ("fd_number", "movement_type", "amount", "fd_id"),
    "bg_master": ("bg_number", None, "bg_amount", "id"),
    "bg_charges": ("bg_number", "charge_type", "total_amount", "bg_id"),
    "loan_disbursements_v2": (None, "event_type", "amount", "loan_id"),
    "loan_payments_v2": (None, "event_type", "amount_total", "loan_id"),
    "loan_rate_events": (None, None, "interest_rate", "loan_id"),
    "p2_deals": ("deal_no", None, "bill_amount", "id"),
    "p2_receipts": ("receipt_no", None, "amount_received", "p2_deal_id"),
}
LIMIT = 200


async def names_of(coll, company_id, ids, fields):
    docs = await db[coll].find({"company_id": company_id, "id": {"$in": list(ids)}}, {"_id": 0, "id": 1, **{f: 1 for f in fields}}).to_list(len(ids))
    return {d["id"]: d for d in docs}


async def shape(module, docs, company_id, field):
    no, kind, amount, parent = ROWS[module]
    site_ids = {d.get("site_id") or d.get("office_site_id") for d in docs} - {None, ""}
    sites = await names_of("sites", company_id, site_ids, ["name"]) if site_ids else {}
    loans = await names_of("loans_v2", company_id, {d.get("loan_id") for d in docs}, ["loan_name", "loan_no"]) if module.startswith("loan_") else {}
    deals = await names_of("p2_deals", company_id, {d.get("p2_deal_id") for d in docs}, ["deal_no"]) if module == "p2_receipts" else {}
    rows = []
    for d in docs:
        loan = loans.get(d.get("loan_id")) or {}
        number = d.get(no) if no else " · ".join(x for x in (loan.get("loan_name"), loan.get("loan_no")) if x)
        if module == "p2_receipts":
            number = " · ".join(x for x in ((deals.get(d.get("p2_deal_id")) or {}).get("deal_no"), number) if x)
        site = d.get("site_name") or d.get("office_site_name") or (sites.get(d.get("site_id") or d.get("office_site_id")) or {}).get("name")
        what = "reversal" if module == "p2_receipts" and d.get("reverses_receipt_id") else (d.get(kind) or "") if kind else ""
        rows.append({"id": d["id"], "date": d.get(field), "no": number or "", "kind": what,
                     "amount": d.get(amount), "amount_kind": "rate" if module == "loan_rate_events" else "money",
                     "site": site or "", "reason": d.get("checker_comment") or "", "parent_id": d.get(parent) or ""})
    return rows


@router.get("/rejected-counts/{module}")
async def get_rejected_rows(module: str, user: dict = Depends(get_current_user)):
    """The entries behind one pill: same window, same walls, same query as its count (first 200, newest first)."""
    hit = next((w for w in wanted_for(user) if w[0] == module), None) if module in ROWS else None
    if not hit:
        raise HTTPException(404, "No Rejected list for this module")
    start, end = window()
    q = rejected_filter(hit[3], hit[2], start, end)
    count, docs = await asyncio.gather(db[module].count_documents(q), db[module].find(q, {"_id": 0}).sort([(hit[2], -1), ("id", 1)]).to_list(LIMIT))
    return {"from": start, "to": end, "days": DAYS, "module": module, "label": hit[1], "count": count,
            "rows": await shape(module, docs, user["company_id"], hit[2])}
