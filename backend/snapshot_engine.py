"""
STEP 9G — Snapshot Framework v1
Materialized snapshot infrastructure for heavy report pre-computation.
Feature flag: snapshot_v1 (default DISABLED)

Collections:
  - report_snapshots_daily_v1: daily granularity aggregates
  - report_snapshots_monthly_v1: monthly granularity aggregates

Each doc: company_id, site_id, period_start, period_end, version,
          computed_at, checksum, payload
"""
import hashlib
import json
import logging
import time
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional

from deps import db
from rejected_rule import counted, counting_for

logger = logging.getLogger("snapshot")

IST = timezone(timedelta(hours=5, minutes=30))

# ── Snapshot Registry ────────────────────────────────────────────────────
SNAPSHOT_REGISTRY = {
    "daily_financials": {
        "version": 1,
        "granularity": "daily",
        "collection": "report_snapshots_daily_v1",
        "dimensions": ["company_id", "site_id"],
        "sources": ["bills", "payments", "expenses"],
        "description": "Daily bills total, payments total, expenses total per site",
    },
    "daily_challans": {
        "version": 1,
        "granularity": "daily",
        "collection": "report_snapshots_daily_v1",
        "dimensions": ["company_id", "site_id"],
        "sources": ["challans"],
        "description": "Daily challan count and total per site",
    },
    "monthly_summary": {
        "version": 1,
        "granularity": "monthly",
        "collection": "report_snapshots_monthly_v1",
        "dimensions": ["company_id", "site_id"],
        "sources": ["bills", "payments", "expenses", "challans"],
        "description": "Monthly aggregated financials per site",
    },
    "monthly_party_dues": {
        "version": 1,
        "granularity": "monthly",
        "collection": "report_snapshots_monthly_v1",
        "dimensions": ["company_id"],
        "sources": ["bills", "payments", "parties"],
        "description": "Monthly party-level dues (billed - paid) per company",
    },
    "daily_outstanding": {
        "version": 1,
        "granularity": "daily",
        "collection": "report_snapshots_daily_v1",
        "dimensions": ["company_id"],
        "sources": ["bills", "payments", "parties"],
        "description": "Daily outstanding payables/receivables snapshot",
    },
}


def _checksum(payload: dict) -> str:
    """Deterministic checksum for idempotency verification."""
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _snap_id(snap_type: str, company_id: str, period_start: str,
             site_id: Optional[str] = None) -> str:
    """Deterministic doc ID for upserts."""
    site_part = f"_s_{site_id[:8]}" if site_id else "_all"
    return f"snap_{snap_type}_co_{company_id[:8]}_{period_start}{site_part}"


# ── Pipeline Builders ────────────────────────────────────────────────────

async def _agg_sum(collection: str, match: dict, sum_field: str) -> float:
    """Sum a field across matching docs."""
    pipeline = [{"$match": counting_for(collection, match)}, {"$group": {"_id": None, "total": {"$sum": f"${sum_field}"}}}]
    r = await db[collection].aggregate(pipeline).to_list(1)
    return r[0]["total"] if r else 0.0


async def _agg_count(collection: str, match: dict) -> int:
    return await db[collection].count_documents(counting_for(collection, match))


async def _build_daily_financials(company_id: str, date: str,
                                  site_id: Optional[str] = None) -> dict:
    """Build daily financial snapshot for a company+site+date."""
    match_base = {"company_id": company_id}
    if site_id:
        match_base["site_id"] = site_id

    bills_match = {**match_base, "bill_date": date}
    pay_match = {**match_base, "payment_date": date}
    exp_match = {**match_base, "expense_date": date}

    bills_total, bills_count, pay_total, pay_count, exp_total, exp_count = await asyncio.gather(
        _agg_sum("bills", bills_match, "grand_total"),
        _agg_count("bills", bills_match),
        _agg_sum("payments", pay_match, "amount"),
        _agg_count("payments", pay_match),
        _agg_sum("expenses", exp_match, "amount"),
        _agg_count("expenses", exp_match),
    )
    return {
        "bills_total": bills_total, "bills_count": bills_count,
        "payments_total": pay_total, "payments_count": pay_count,
        "expenses_total": exp_total, "expenses_count": exp_count,
    }


async def _build_daily_challans(company_id: str, date: str,
                                site_id: Optional[str] = None) -> dict:
    match = {"company_id": company_id, "challan_date": date}
    if site_id:
        match["site_id"] = site_id
    total, count = await asyncio.gather(
        _agg_sum("challans", match, "total_amount"),
        _agg_count("challans", match),
    )
    return {"challans_total": total, "challans_count": count}


async def _build_daily_outstanding(company_id: str, date: str) -> dict:
    """Outstanding snapshot: sum of all bills - sum of all payments up to date."""
    bills_match = {"company_id": company_id, "bill_date": {"$lte": date}}
    pay_match = {"company_id": company_id, "payment_date": {"$lte": date}}
    bills_total, pay_total = await asyncio.gather(
        _agg_sum("bills", bills_match, "grand_total"),
        _agg_sum("payments", pay_match, "amount"),
    )
    return {
        "total_billed": bills_total,
        "total_paid": pay_total,
        "outstanding": round(bills_total - pay_total, 2),
    }


async def _build_monthly_summary(company_id: str, year_month: str,
                                 site_id: Optional[str] = None) -> dict:
    """Monthly summary: aggregate all daily financials for a month."""
    from_date = f"{year_month}-01"
    # End of month
    y, m = int(year_month[:4]), int(year_month[5:7])
    if m == 12:
        to_date = f"{y + 1}-01-01"
    else:
        to_date = f"{y}-{m + 1:02d}-01"

    match_base = {"company_id": company_id}
    if site_id:
        match_base["site_id"] = site_id

    bills_match = {**match_base, "bill_date": {"$gte": from_date, "$lt": to_date}}
    pay_match = {**match_base, "payment_date": {"$gte": from_date, "$lt": to_date}}
    exp_match = {**match_base, "expense_date": {"$gte": from_date, "$lt": to_date}}
    ch_match = {**match_base, "challan_date": {"$gte": from_date, "$lt": to_date}}

    bt, bc, pt, pc, et, ec, ct, cc = await asyncio.gather(
        _agg_sum("bills", bills_match, "grand_total"),
        _agg_count("bills", bills_match),
        _agg_sum("payments", pay_match, "amount"),
        _agg_count("payments", pay_match),
        _agg_sum("expenses", exp_match, "amount"),
        _agg_count("expenses", exp_match),
        _agg_sum("challans", ch_match, "total_amount"),
        _agg_count("challans", ch_match),
    )
    return {
        "bills_total": bt, "bills_count": bc,
        "payments_total": pt, "payments_count": pc,
        "expenses_total": et, "expenses_count": ec,
        "challans_total": ct, "challans_count": cc,
    }


async def _build_monthly_party_dues(company_id: str, year_month: str) -> dict:
    """Monthly party dues: top parties by outstanding amount."""
    from_date = f"{year_month}-01"
    y, m = int(year_month[:4]), int(year_month[5:7])
    to_date = f"{y + 1}-01-01" if m == 12 else f"{y}-{m + 1:02d}-01"

    pipeline = [
        {"$match": {"company_id": company_id, "bill_date": {"$gte": from_date, "$lt": to_date}}},
        {"$group": {"_id": "$party_id", "billed": {"$sum": "$grand_total"}, "count": {"$sum": 1}}},
        {"$sort": {"billed": -1}},
        {"$limit": 50},
    ]
    top_billers = await db.bills.aggregate(counted(pipeline)).to_list(50)
    return {
        "top_billers": [{"party_id": r["_id"], "billed": r["billed"], "count": r["count"]}
                        for r in top_billers],
        "total_parties_with_bills": len(top_billers),
    }


# ── Snapshot Builder Dispatch ────────────────────────────────────────────
BUILDERS = {
    "daily_financials": _build_daily_financials,
    "daily_challans": _build_daily_challans,
    "daily_outstanding": _build_daily_outstanding,
    "monthly_summary": _build_monthly_summary,
    "monthly_party_dues": _build_monthly_party_dues,
}


async def build_snapshot(snap_type: str, company_id: str, period_start: str,
                         site_id: Optional[str] = None) -> dict:
    """Build and store a single snapshot. Idempotent (same inputs = same checksum)."""
    from feature_flags import flag_enabled
    if not flag_enabled("snapshot_v1"):
        return {"skipped": True, "reason": "snapshot_v1 flag is DISABLED"}

    reg = SNAPSHOT_REGISTRY.get(snap_type)
    if not reg:
        return {"error": f"Unknown snapshot type: {snap_type}"}

    builder = BUILDERS.get(snap_type)
    if not builder:
        return {"error": f"No builder for: {snap_type}"}

    t0 = time.perf_counter()

    # Build payload
    if snap_type in ("daily_outstanding", "monthly_party_dues"):
        payload = await builder(company_id, period_start)
    else:
        payload = await builder(company_id, period_start, site_id)

    build_ms = (time.perf_counter() - t0) * 1000
    cs = _checksum(payload)
    doc_id = _snap_id(snap_type, company_id, period_start, site_id)

    doc = {
        "id": doc_id,
        "snap_type": snap_type,
        "version": reg["version"],
        "company_id": company_id,
        "site_id": site_id,
        "period_start": period_start,
        "period_end": period_start,  # same for daily; adjusted for monthly below
        "computed_at": datetime.now(timezone.utc).isoformat(),
        "checksum": cs,
        "build_ms": round(build_ms, 1),
        "payload": payload,
    }

    # Adjust period_end for monthly
    if reg["granularity"] == "monthly":
        y, m = int(period_start[:4]), int(period_start[5:7])
        if m == 12:
            doc["period_end"] = f"{y + 1}-01-01"
        else:
            doc["period_end"] = f"{y}-{m + 1:02d}-01"

    # Upsert (idempotent)
    coll = db[reg["collection"]]
    await coll.update_one({"id": doc_id}, {"$set": doc}, upsert=True)

    logger.info(f"SNAP|{snap_type}|{company_id[:8]}|{period_start}|{build_ms:.0f}ms|cs={cs}")
    return {"id": doc_id, "checksum": cs, "build_ms": round(build_ms, 1), "payload": payload}


async def run_snapshots_for_company(company_id: str, date: str,
                                    types: list = None) -> list:
    """Run all (or specified) snapshot types for a company on a date. Rate-limited."""
    results = []
    target_types = types or list(SNAPSHOT_REGISTRY.keys())

    for snap_type in target_types:
        reg = SNAPSHOT_REGISTRY[snap_type]

        if reg["granularity"] == "daily":
            r = await build_snapshot(snap_type, company_id, date)
            results.append({"type": snap_type, "date": date, **r})
        elif reg["granularity"] == "monthly":
            year_month = date[:7]  # e.g., "2026-01"
            r = await build_snapshot(snap_type, company_id, year_month)
            results.append({"type": snap_type, "month": year_month, **r})

        # Rate limit: 50ms pause between snapshot types
        await asyncio.sleep(0.05)

    return results


async def run_snapshots_all_companies(date: str, types: list = None) -> list:
    """Run snapshots for ALL companies. Rate-limited."""
    companies = await db.companies.find({}, {"_id": 0, "id": 1}).to_list(100)
    all_results = []
    for co in companies:
        r = await run_snapshots_for_company(co["id"], date, types)
        all_results.extend(r)
        await asyncio.sleep(0.1)  # 100ms between companies
    return all_results
