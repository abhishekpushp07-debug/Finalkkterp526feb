"""
Daily Summary Materialization Engine
Source-of-truth: bills/challans/payments/expenses/govt_receipts (never this module)
This module: ONLY manages daily_summary cache for dashboard speed.

Safety rules:
  - Reports endpoints NEVER read from daily_summary
  - FF_DASHBOARD_MATERIALIZED starts DISABLED
  - Dual-run mode compares live vs cached before full switch
  - Nightly rebuild ensures drift never compounds
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
import asyncio
from deps import db
import logging

logger = logging.getLogger("erp.materialization")

IST = timezone(timedelta(hours=5, minutes=30))


def _ist_today() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")

def _ist_date(date_str: str) -> str:
    """Normalize any date string to IST YYYY-MM-DD."""
    if not date_str:
        return _ist_today()
    return date_str[:10]  # take first 10 chars (handles ISO strings too)

def _summary_id(company_id: str, date: str, site_id: Optional[str] = None) -> str:
    """Deterministic _id for upserts."""
    site_part = f"_s_{site_id}" if site_id else "_all"
    return f"co_{company_id[:8]}_d_{date}{site_part}"


# ── Incremental update helpers ────────────────────────────────────────────

async def _inc_summary(company_id: str, date: str, inc_fields: dict, site_id: Optional[str] = None):
    """
    Atomic $inc update to daily_summary for a given company+date.
    Never raises — errors are logged but don't break the main flow.
    """
    try:
        doc_id = _summary_id(company_id, date, site_id)
        await db.daily_summary.update_one(
            {"_id": doc_id, "company_id": company_id, "date": date},
            {
                "$setOnInsert": {
                    "_id": doc_id,
                    "company_id": company_id,
                    "date": date,
                    "site_id": site_id,
                    "source": "incremental",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                "$inc": inc_fields,
                "$set": {"updated_at": datetime.now(timezone.utc).isoformat()},
            },
            upsert=True,
        )
        from cache import report_cache
        await report_cache.invalidate_company(company_id)
    except Exception as e:
        logger.warning(f"daily_summary inc failed ({company_id} {date}): {e}")


# ── Module-specific helpers ───────────────────────────────────────────────

async def on_bill_create(company_id: str, site_id: str, date: str, total: float, grand_total: float):
    await _inc_summary(company_id, _ist_date(date), {
        "kpis.bills.count": 1,
        "kpis.bills.total": grand_total if grand_total is not None else total,
        "kpis.bills.unchecked": 1,
    }, site_id)
    # Also update company-wide (site_id=None)
    await _inc_summary(company_id, _ist_date(date), {
        "kpis.bills.count": 1,
        "kpis.bills.total": grand_total if grand_total is not None else total,
        "kpis.bills.unchecked": 1,
    })

async def on_bill_update(company_id: str, site_id: str, date: str, old_total: float, new_total: float, old_checked: str, new_checked: str):
    delta_total = new_total - old_total
    delta_unc = (1 if new_checked in ("unchecked","flagged") else 0) - (1 if old_checked in ("unchecked","flagged") else 0)
    inc = {"kpis.bills.total": delta_total}
    if delta_unc != 0: inc["kpis.bills.unchecked"] = delta_unc
    if delta_total != 0 or delta_unc != 0:
        await _inc_summary(company_id, _ist_date(date), inc, site_id)
        await _inc_summary(company_id, _ist_date(date), inc)

async def on_bill_delete(company_id: str, site_id: str, date: str, total: float, checked_status: str):
    inc = {"kpis.bills.count": -1, "kpis.bills.total": -total}
    if checked_status in ("unchecked","flagged"):
        inc["kpis.bills.unchecked"] = -1
    await _inc_summary(company_id, _ist_date(date), inc, site_id)
    await _inc_summary(company_id, _ist_date(date), inc)


async def on_challan_create(company_id: str, site_id: str, date: str, total: float):
    await _inc_summary(company_id, _ist_date(date), {"kpis.challans.count":1,"kpis.challans.total":total,"kpis.challans.unchecked":1}, site_id)
    await _inc_summary(company_id, _ist_date(date), {"kpis.challans.count":1,"kpis.challans.total":total,"kpis.challans.unchecked":1})

async def on_payment_create(company_id: str, site_id: str, date: str, amount: float):
    await _inc_summary(company_id, _ist_date(date), {"kpis.payments.count":1,"kpis.payments.total":amount,"kpis.payments.unchecked":1}, site_id)
    await _inc_summary(company_id, _ist_date(date), {"kpis.payments.count":1,"kpis.payments.total":amount,"kpis.payments.unchecked":1})

async def on_expense_create(company_id: str, site_id: str, date: str, amount: float):
    await _inc_summary(company_id, _ist_date(date), {"kpis.expenses.count":1,"kpis.expenses.total":amount,"kpis.expenses.unchecked":1}, site_id)
    await _inc_summary(company_id, _ist_date(date), {"kpis.expenses.count":1,"kpis.expenses.total":amount,"kpis.expenses.unchecked":1})

async def on_receipt_create(company_id: str, site_id: str, date: str, amount: float):
    await _inc_summary(company_id, _ist_date(date), {"kpis.receipts.count":1,"kpis.receipts.total":amount}, site_id)
    await _inc_summary(company_id, _ist_date(date), {"kpis.receipts.count":1,"kpis.receipts.total":amount})

async def on_checked_status_change(module: str, company_id: str, site_id: str, date: str, old_status: str, new_status: str):
    """When operator verifies/rejects/flags — update unchecked counter."""
    was_pending = old_status in ("unchecked","flagged")
    is_pending  = new_status in ("unchecked","flagged")
    if was_pending == is_pending:
        return
    delta = 1 if is_pending else -1
    inc = {f"kpis.{module}.unchecked": delta}
    await _inc_summary(company_id, _ist_date(date), inc, site_id)
    await _inc_summary(company_id, _ist_date(date), inc)


# ── Read helpers ──────────────────────────────────────────────────────────

async def get_summary_range(company_id: str, from_date: str, to_date: str, site_ids: list = None):
    """
    Read daily_summary docs for date range, return summed KPIs.
    O(date_range_days) — typically 1–365 docs, all indexed.
    """
    query = {"company_id": company_id, "site_id": {"$in": site_ids} if site_ids else None,
             "date": {"$gte": from_date, "$lte": to_date}}

    totals = {
        "bills":    {"count":0,"total":0.0,"unchecked":0},
        "challans": {"count":0,"total":0.0,"unchecked":0},
        "payments": {"count":0,"total":0.0,"unchecked":0},
        "expenses": {"count":0,"total":0.0,"unchecked":0},
        "receipts": {"count":0,"total":0.0},
    }

    group = {"_id": None, "dates": {"$addToSet": "$date"}}
    for module, fields in totals.items():
        for field in fields:
            group[f"{module}_{field}"] = {"$sum": {"$ifNull": [f"$kpis.{module}.{field}", 0]}}
    rows = await db.daily_summary.aggregate([{"$match": query}, {"$group": group}, {"$project": {"_id": 0}}]).to_list(1)
    if not rows:
        return totals, 0
    for module, fields in totals.items():
        for field in fields:
            totals[module][field] = rows[0][f"{module}_{field}"]
    return totals, len(rows[0]["dates"])


# ── Backfill / nightly rebuild ────────────────────────────────────────────

async def rebuild_day(company_id: str, date: str):
    """
    Full rebuild for one day — aggregates from canonical collections.
    Called by nightly job and backfill script.
    NEVER touch reports — this is a pure write to daily_summary only.
    """
    specs = [("bills", "bill_date", {"$ifNull": ["$grand_total", "$total_amount"]}, "bills"),
             ("challans", "challan_date", {"$ifNull": ["$grand_total", "$total_amount"]}, "challans"),
             ("payments", "payment_date", "$amount", "payments"),
             ("expenses", "expense_date", "$amount", "expenses"),
             ("govt_receipts", "receipt_date", "$net_amount", "receipts")]

    async def aggregate(collection, field, amount, key):
        rows = await db[collection].aggregate([
            {"$match": {"company_id": company_id, field: date}},
            {"$group": {"_id": "$site_id", "count": {"$sum": 1}, "total": {"$sum": amount},
                        "unchecked": {"$sum": {"$cond": [{"$in": ["$checked_status", ["unchecked", "flagged"]]}, 1, 0]}}}},
        ]).to_list(None)
        return key, rows

    groups = await asyncio.gather(*(aggregate(*spec) for spec in specs))
    sites = {None, *(await db.daily_summary.distinct("site_id", {"company_id": company_id, "date": date}))}
    for _, rows in groups:
        sites.update(row["_id"] for row in rows)
    all_totals = None
    for site in sites:
        kpis = {}
        for key, rows in groups:
            selected = rows if site is None else [row for row in rows if row["_id"] == site]
            kpis[key] = {metric: sum(row[metric] for row in selected) for metric in ("count", "total", "unchecked")}
        await db.daily_summary.update_one({"_id": _summary_id(company_id, date, site)}, {"$set": {
            "company_id": company_id, "date": date, "site_id": site, "kpis": kpis,
            "source": "source_rebuild", "updated_at": datetime.now(timezone.utc).isoformat(),
        }}, upsert=True)
        if site is None:
            all_totals = kpis
    from cache import report_cache
    await report_cache.invalidate_company(company_id)
    return {"date": date, "bills": all_totals["bills"]["count"], "payments": all_totals["payments"]["count"]}


async def rebuild_range(company_id: str, from_date: str, to_date: str):
    """Rebuild all days in range — used for backfill and nightly heal."""
    from datetime import date as _date
    start = _date.fromisoformat(from_date)
    end   = _date.fromisoformat(to_date)
    rebuilt = 0
    cur = start
    while cur <= end:
        await rebuild_day(company_id, cur.isoformat())
        cur += timedelta(days=1)
        rebuilt += 1
    return rebuilt
