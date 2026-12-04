"""
STEP 10A — Company Report v1: Canonical Backend Contract
/api/report/company/v1/*

World-best: progressive sections, snapshot-first, async export, budget-tracked.
Used by BOTH Web ERP + Mobile App. Backend is the only source of truth.
"""
import hashlib
import json
import time
import uuid
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException

from deps import db, get_current_user, get_payable_party_types
from rejected_rule import counted, counting, counting_for

logger = logging.getLogger("company_report")

router = APIRouter(prefix="/api/report/company/v1", tags=["CompanyReport"])

# ── Section Registry ─────────────────────────────────────────────────────
SECTIONS = [
    {"id": "cost_breakup", "title": "Cost Breakup", "budget_class": "HEAVY"},
    {"id": "party_summary", "title": "Party Summary", "budget_class": "HEAVY"},
    {"id": "site_comparison", "title": "Site Comparison", "budget_class": "HEAVY"},
    {"id": "monthly_trend", "title": "Monthly Trend", "budget_class": "MED"},
    {"id": "outstanding", "title": "Outstanding", "budget_class": "HEAVY"},
    {"id": "expense_analysis", "title": "Expense Analysis", "budget_class": "MED"},
    {"id": "stock_overview", "title": "Stock Overview", "budget_class": "HEAVY"},
]

SECTION_IDS = {s["id"] for s in SECTIONS}


# ── Filter Normalization ─────────────────────────────────────────────────
def _normalize_filters(company_id: str, site_id: Optional[str],
                       from_date: Optional[str], to_date: Optional[str],
                       party_type: Optional[str], q: Optional[str]) -> dict:
    """Normalize and hash filters. Same inputs => same hash."""
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))

    # Default date range: current FY
    if not from_date or not to_date:
        if now.month >= 4:
            fy_start = f"{now.year}-04-01"
        else:
            fy_start = f"{now.year - 1}-04-01"
        from_date = from_date or fy_start
        to_date = to_date or now.strftime("%Y-%m-%d")

    normalized = {
        "company_id": company_id,
        "site_id": site_id or None,
        "from": from_date,
        "to": to_date,
        "party_type": party_type or None,
        "q": (q or "").strip().lower() or None,
    }
    raw = json.dumps(normalized, sort_keys=True)
    filters_hash = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return normalized, filters_hash


# ── Snapshot-First Logic ─────────────────────────────────────────────────
async def _try_snapshot_summary(company_id: str, from_date: str, to_date: str,
                                site_id: Optional[str]) -> Optional[dict]:
    """Try to compose summary from daily/monthly snapshots. Returns None if unavailable."""
    from feature_flags import flag_enabled
    if not flag_enabled("snapshot_v1"):
        return None

    try:
        match = {"company_id": company_id, "snap_type": "daily_financials",
                 "period_start": {"$gte": from_date, "$lte": to_date}}
        if site_id:
            match["site_id"] = site_id
        snaps = await db.report_snapshots_daily_v1.find(
            match, {"_id": 0, "payload": 1, "period_start": 1}
        ).to_list(400)

        if not snaps:
            return None

        totals = {"bills_total": 0, "bills_count": 0, "payments_total": 0,
                  "payments_count": 0, "expenses_total": 0, "expenses_count": 0}
        for s in snaps:
            p = s.get("payload", {})
            for k in totals:
                totals[k] += p.get(k, 0)
        return totals
    except Exception:
        return None


# ── Live Query Aggregation ───────────────────────────────────────────────
async def _live_summary_totals(company_id: str, from_date: str, to_date: str,
                               site_id: Optional[str], party_type: Optional[str]) -> dict:
    """Compute canonical totals via live DB queries."""
    base = {"company_id": company_id}
    if site_id:
        base["site_id"] = site_id

    bills_match = {**base, "bill_date": {"$gte": from_date, "$lte": to_date}}
    pay_match = {**base, "payment_date": {"$gte": from_date, "$lte": to_date}}
    exp_match = {**base, "expense_date": {"$gte": from_date, "$lte": to_date}}
    ch_match = {**base, "challan_date": {"$gte": from_date, "$lte": to_date}}

    if party_type:
        bills_match["party_type"] = party_type
        pay_match["party_type"] = party_type

    async def _sum(coll, match, field):
        pipe = [{"$match": counting_for(coll, match)}, {"$group": {"_id": None, "t": {"$sum": f"${field}"}, "c": {"$sum": 1}}}]
        r = await db[coll].aggregate(pipe).to_list(1)
        return (r[0]["t"], r[0]["c"]) if r else (0.0, 0)

    (bt, bc), (pt, pc), (et, ec), (ct, cc) = await asyncio.gather(
        _sum("bills", bills_match, "grand_total"),
        _sum("payments", pay_match, "amount"),
        _sum("expenses", exp_match, "amount"),
        _sum("challans", ch_match, "grand_total"),
    )
    return {
        "bills_total": round(bt, 2), "bills_count": bc,
        "payments_total": round(pt, 2), "payments_count": pc,
        "expenses_total": round(et, 2), "expenses_count": ec,
        "challans_total": round(ct, 2), "challans_count": cc,
        "net_outstanding": round(bt - pt, 2),
    }


# ── Meta Builder ─────────────────────────────────────────────────────────
def _meta(t0: float, query_count: int, db_ms: float, resp: dict) -> dict:
    return {
        "request_id": uuid.uuid4().hex[:12],
        "server_time_ms": round((time.perf_counter() - t0) * 1000, 1),
        "db_time_ms": round(db_ms, 1),
        "query_count": query_count,
        "resp_bytes": len(json.dumps(resp, default=str)),
    }


# ══════════════════════════════════════════════════════════════════════════
# A) SUMMARY (FAST)
# ══════════════════════════════════════════════════════════════════════════
@router.get("/summary")
async def company_report_summary(
    site_id: Optional[str] = None,
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    party_type: Optional[str] = None,
    q: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Company Report Summary — canonical totals + section list."""
    t0 = time.perf_counter()
    company_id = user["company_id"]

    filters, filters_hash = _normalize_filters(
        company_id, site_id, from_date, to_date, party_type, q)

    # Try snapshot-first
    db_t0 = time.perf_counter()
    snapshot_totals = await _try_snapshot_summary(
        company_id, filters["from"], filters["to"], filters["site_id"])
    snapshot_used = snapshot_totals is not None

    if snapshot_used:
        totals = snapshot_totals
        totals["net_outstanding"] = round(
            totals.get("bills_total", 0) - totals.get("payments_total", 0), 2)
        query_count = 1
    else:
        totals = await _live_summary_totals(
            company_id, filters["from"], filters["to"],
            filters["site_id"], filters["party_type"])
        query_count = 4

    db_ms = (time.perf_counter() - db_t0) * 1000

    sections = [
        {**s, "status": "ready"} for s in SECTIONS
    ]

    resp = {
        "filters": filters,
        "filters_hash": filters_hash,
        "range": {"from": filters["from"], "to": filters["to"]},
        "snapshot_used": snapshot_used,
        "totals": totals,
        "sections": sections,
        "export": {"supported": True, "recommended": "async"},
    }
    resp["meta"] = _meta(t0, query_count, db_ms, resp)
    return resp


# ══════════════════════════════════════════════════════════════════════════
# B) SECTION (PROGRESSIVE)
# ══════════════════════════════════════════════════════════════════════════
@router.get("/section/{section_id}")
async def company_report_section(
    section_id: str,
    site_id: Optional[str] = None,
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    party_type: Optional[str] = None,
    q: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Progressive section fetch — each section independent."""
    if section_id not in SECTION_IDS:
        raise HTTPException(404, f"Unknown section: {section_id}")

    t0 = time.perf_counter()
    company_id = user["company_id"]
    filters, filters_hash = _normalize_filters(
        company_id, site_id, from_date, to_date, party_type, q)

    db_t0 = time.perf_counter()
    data, query_count = await _build_section(
        section_id, company_id, filters)
    db_ms = (time.perf_counter() - db_t0) * 1000

    resp = {
        "filters_hash": filters_hash,
        "section_id": section_id,
        "snapshot_used": False,
        "data": data,
    }
    resp["meta"] = _meta(t0, query_count, db_ms, resp)

    from fastapi.responses import JSONResponse
    return JSONResponse(
        content=resp,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Vary": "Authorization, Cookie, X-Client",
        },
    )


async def _build_section(section_id: str, company_id: str, f: dict) -> tuple:
    """Dispatch to section builder. Returns (data, query_count)."""
    builders = {
        "cost_breakup": _section_cost_breakup,
        "party_summary": _section_party_summary,
        "site_comparison": _section_site_comparison,
        "monthly_trend": _section_monthly_trend,
        "outstanding": _section_outstanding,
        "expense_analysis": _section_expense_analysis,
        "stock_overview": _section_stock_overview,
    }
    builder = builders.get(section_id)
    if not builder:
        return {"error": "Not implemented"}, 0
    return await builder(company_id, f)


async def _section_cost_breakup(cid: str, f: dict) -> tuple:
    """Bills broken down by cost components."""
    match = {"company_id": cid, "bill_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]
    if f.get("party_type"):
        match["party_type"] = f["party_type"]

    pipe = [
        {"$match": counting(match)},
        {"$group": {
            "_id": None,
            "material_total": {"$sum": "$total_amount"},
            "labour_total": {"$sum": "$labour_charge"},
            "transport_total": {"$sum": "$transport_charge"},
            "other_total": {"$sum": "$other_charge"},
            "gst_total": {"$sum": "$gst_amount"},
            "discount_total": {"$sum": "$discount_amount"},
            "grand_total": {"$sum": "$grand_total"},
            "count": {"$sum": 1},
        }},
    ]
    r = await db.bills.aggregate(pipe).to_list(1)
    if r:
        d = r[0]
        d.pop("_id", None)
    else:
        d = {"material_total": 0, "labour_total": 0, "transport_total": 0,
             "other_total": 0, "gst_total": 0, "discount_total": 0,
             "grand_total": 0, "count": 0}
    return d, 1


async def _section_party_summary(cid: str, f: dict) -> tuple:
    """Top parties by billed amount."""
    match = {"company_id": cid, "bill_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]
    if f.get("party_type"):
        match["party_type"] = f["party_type"]

    bill_pipe = [
        {"$match": counting(match)},
        {"$group": {"_id": "$party_id", "billed": {"$sum": "$grand_total"},
                    "bill_count": {"$sum": 1}}},
        {"$sort": {"billed": -1}}, {"$limit": 50},
    ]
    pay_match = {"company_id": cid, "payment_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("site_id"):
        pay_match["site_id"] = f["site_id"]
    if f.get("party_type"):
        pay_match["party_type"] = f["party_type"]

    pay_pipe = [
        {"$match": pay_match},
        {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"},
                    "pay_count": {"$sum": 1}}},
    ]

    top_bills, pay_agg, party_map = await asyncio.gather(
        db.bills.aggregate(bill_pipe).to_list(50),
        db.payments.aggregate(counted(pay_pipe)).to_list(1000),
        db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(None),
    )
    pmap = {p["id"]: p for p in party_map}
    pay_map = {r["_id"]: r for r in pay_agg}

    parties = []
    for b in top_bills:
        pid = b["_id"]
        p = pmap.get(pid, {})
        pm = pay_map.get(pid, {})
        parties.append({
            "party_id": pid,
            "name": p.get("name", "Unknown"),
            "party_type": p.get("party_type", ""),
            "billed": round(b["billed"], 2),
            "paid": round(pm.get("paid", 0), 2),
            "outstanding": round(b["billed"] - pm.get("paid", 0), 2),
            "bill_count": b["bill_count"],
            "pay_count": pm.get("pay_count", 0),
        })
    return {"parties": parties, "total_parties": len(parties)}, 3


async def _section_site_comparison(cid: str, f: dict) -> tuple:
    """Site-wise bill/payment/expense breakdown."""
    match_base = {"company_id": cid}
    bill_match = {**match_base, "bill_date": {"$gte": f["from"], "$lte": f["to"]}}
    pay_match = {**match_base, "payment_date": {"$gte": f["from"], "$lte": f["to"]}}
    exp_match = {**match_base, "expense_date": {"$gte": f["from"], "$lte": f["to"]}}

    grp = {"_id": "$site_id"}
    bill_pipe = [{"$match": counting(bill_match)},
                 {"$group": {**grp, "billed": {"$sum": "$grand_total"}, "cnt": {"$sum": 1}}}]
    pay_pipe = [{"$match": pay_match},
                {"$group": {**grp, "paid": {"$sum": "$amount"}, "cnt": {"$sum": 1}}}]
    exp_pipe = [{"$match": exp_match},
                {"$group": {**grp, "spent": {"$sum": "$amount"}, "cnt": {"$sum": 1}}}]

    bills_by_site, pays_by_site, exps_by_site, sites = await asyncio.gather(
        db.bills.aggregate(bill_pipe).to_list(200),
        db.payments.aggregate(counted(pay_pipe)).to_list(200),
        db.expenses.aggregate(counted(exp_pipe)).to_list(200),
        db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(200),
    )
    smap = {s["id"]: s["name"] for s in sites}
    bmap = {r["_id"]: r for r in bills_by_site}
    pmap = {r["_id"]: r for r in pays_by_site}
    emap = {r["_id"]: r for r in exps_by_site}

    all_sids = set(list(bmap.keys()) + list(pmap.keys()) + list(emap.keys()))
    rows = []
    for sid in all_sids:
        rows.append({
            "site_id": sid,
            "site_name": smap.get(sid, "Unknown"),
            "billed": round(bmap.get(sid, {}).get("billed", 0), 2),
            "paid": round(pmap.get(sid, {}).get("paid", 0), 2),
            "expenses": round(emap.get(sid, {}).get("spent", 0), 2),
            "bill_count": bmap.get(sid, {}).get("cnt", 0),
        })
    rows.sort(key=lambda x: x["billed"], reverse=True)
    return {"sites": rows}, 4


async def _section_monthly_trend(cid: str, f: dict) -> tuple:
    """Monthly billing/payment/expense trends.
    FF_REPORT_SECTIONS_V1 ON: P0-locked (excl site_transfer_bill, party_type semantics, security).
    FF_REPORT_SECTIONS_V1 OFF: Legacy behavior (backward compatible).
    """
    from feature_flags import flag_enabled
    if not flag_enabled("FF_REPORT_SECTIONS_V1"):
        return await _section_monthly_trend_legacy(cid, f)

    match_base = {"company_id": cid}
    if f.get("site_id"):
        match_base["site_id"] = f["site_id"]

    # ── Bills: excl site_transfer_bill ──
    b_match = {**match_base, "bill_date": {"$gte": f["from"], "$lte": f["to"]},
               "bill_type": {"$ne": "site_transfer_bill"}}
    if f.get("party_type"):
        b_match["party_type"] = f["party_type"]

    b_pipe = [
        {"$match": counting(b_match)},
        {"$group": {"_id": {"$substr": ["$bill_date", 0, 7]},
                    "billed": {"$sum": "$grand_total"}, "cnt": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]

    # ── Payments: direct party_type ──
    p_match = {**match_base, "payment_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("party_type"):
        p_match["party_type"] = f["party_type"]

    p_pipe = [
        {"$match": p_match},
        {"$group": {"_id": {"$substr": ["$payment_date", 0, 7]},
                    "paid": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}},
    ]

    # ── Expenses: allowed_party_ids if party_type ──
    e_match = {**match_base, "expense_date": {"$gte": f["from"], "$lte": f["to"]}}
    dbq = 3
    if f.get("party_type"):
        ids = await db.parties.distinct("id", {"company_id": cid, "party_type": f["party_type"]})
        e_match["party_id"] = {"$in": ids}
        dbq += 1

    e_pipe = [
        {"$match": e_match},
        {"$group": {"_id": {"$substr": ["$expense_date", 0, 7]},
                    "expenses": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}},
    ]

    bills_m, pays_m, exps_m = await asyncio.gather(
        db.bills.aggregate(b_pipe).to_list(24),
        db.payments.aggregate(counted(p_pipe)).to_list(24),
        db.expenses.aggregate(counted(e_pipe)).to_list(24),
    )

    months: dict = {}
    for r in bills_m:
        m = r["_id"]
        months.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        months[m]["month_billed"] = round(r["billed"], 2)
        months[m]["month_bill_count"] = r["cnt"]
    for r in pays_m:
        m = r["_id"]
        months.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        months[m]["month_paid"] = round(r["paid"], 2)
    for r in exps_m:
        m = r["_id"]
        months.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        months[m]["month_expenses"] = round(r["expenses"], 2)

    rows = [months[k] for k in sorted(months)]
    return {"rows": rows}, dbq


async def _section_monthly_trend_legacy(cid: str, f: dict) -> tuple:
    """Legacy monthly trend (pre-P0-lock)."""
    match_base = {"company_id": cid}
    if f.get("site_id"):
        match_base["site_id"] = f["site_id"]

    async def _monthly(coll, date_field, amount_field, date_from, date_to):
        pipe = [
            {"$match": counting_for(coll, {**match_base, date_field: {"$gte": date_from, "$lte": date_to}})},
            {"$group": {"_id": {"$substr": [f"${date_field}", 0, 7]},
                        "total": {"$sum": f"${amount_field}"}, "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ]
        return await db[coll].aggregate(pipe).to_list(24)

    bills_m, pays_m, exps_m = await asyncio.gather(
        _monthly("bills", "bill_date", "grand_total", f["from"], f["to"]),
        _monthly("payments", "payment_date", "amount", f["from"], f["to"]),
        _monthly("expenses", "expense_date", "amount", f["from"], f["to"]),
    )

    months = {}
    for r in bills_m:
        months.setdefault(r["_id"], {})["billed"] = round(r["total"], 2)
        months[r["_id"]]["bill_count"] = r["count"]
    for r in pays_m:
        months.setdefault(r["_id"], {})["paid"] = round(r["total"], 2)
    for r in exps_m:
        months.setdefault(r["_id"], {})["expenses"] = round(r["total"], 2)

    trend = [{"month": m, **months[m]} for m in sorted(months.keys())]
    return {"months": trend}, 3


async def _section_outstanding(cid: str, f: dict) -> tuple:
    """Receivables and payables snapshot (cumulative ≤ to_date).
    FF_REPORT_SECTIONS_V1 ON: P0-locked (excl site_transfer_bill, proper party_types).
    FF_REPORT_SECTIONS_V1 OFF: Legacy behavior.
    """
    from feature_flags import flag_enabled
    if not flag_enabled("FF_REPORT_SECTIONS_V1"):
        return await _section_outstanding_legacy(cid, f)

    match_base = {"company_id": cid}
    if f.get("site_id"):
        match_base["site_id"] = f["site_id"]

    # Cumulative ≤ to_date (from IGNORED for outstanding)
    bill_match = {**match_base, "bill_date": {"$lte": f["to"]},
                  "bill_type": {"$ne": "site_transfer_bill"}}
    pay_match = {**match_base, "payment_date": {"$lte": f["to"]}}

    if f.get("party_type"):
        bill_match["party_type"] = f["party_type"]
        pay_match["party_type"] = f["party_type"]

    b_pipe = [
        {"$match": counting(bill_match)},
        {"$group": {"_id": "$party_type", "os_billed": {"$sum": "$grand_total"}, "os_bill_count": {"$sum": 1}}},
    ]
    p_pipe = [
        {"$match": pay_match},
        {"$group": {"_id": "$party_type", "os_paid": {"$sum": "$amount"}}},
    ]

    bills_by_type, pays_by_type = await asyncio.gather(
        db.bills.aggregate(b_pipe).to_list(10),
        db.payments.aggregate(counted(p_pipe)).to_list(10),
    )

    bmap = {r["_id"]: r for r in bills_by_type}
    pmap = {r["_id"]: r for r in pays_by_type}

    all_types = set(bmap.keys()) | set(pmap.keys())
    rows = []
    for pt in sorted(all_types):
        if pt is None:
            continue
        billed = round(bmap.get(pt, {}).get("os_billed", 0), 2)
        paid = round(pmap.get(pt, {}).get("os_paid", 0), 2)
        rows.append({
            "party_type": pt,
            "os_billed": billed,
            "os_paid": paid,
            "os_outstanding": round(billed - paid, 2),
            "os_bill_count": bmap.get(pt, {}).get("os_bill_count", 0),
        })
    rows.sort(key=lambda x: (-x["os_outstanding"], x["party_type"]))
    return {"rows": rows}, 2


async def _section_outstanding_legacy(cid: str, f: dict) -> tuple:
    """Legacy outstanding (pre-P0-lock)."""
    match_base = {"company_id": cid}
    if f.get("site_id"):
        match_base["site_id"] = f["site_id"]

    bill_match = {**match_base, "bill_date": {"$lte": f["to"]}}
    pay_match = {**match_base, "payment_date": {"$lte": f["to"]}}

    async def _by_type(coll, match, sum_field):
        pipe = [
            {"$match": counting_for(coll, match)},
            {"$group": {"_id": "$party_type", "total": {"$sum": f"${sum_field}"}, "count": {"$sum": 1}}},
        ]
        return await db[coll].aggregate(pipe).to_list(10)

    bills_by_type, pays_by_type = await asyncio.gather(
        _by_type("bills", bill_match, "grand_total"),
        _by_type("payments", pay_match, "amount"),
    )

    bmap = {r["_id"]: r for r in bills_by_type}
    pmap = {r["_id"]: r for r in pays_by_type}

    result = {}
    # FIX D014: Dynamic party types instead of hardcoded list (which included non-existent "customer", "sub_contractor")
    payable_types = await get_payable_party_types(cid)
    all_types = set(list(bmap.keys()) + list(pmap.keys()) + payable_types)
    for pt in all_types:
        billed = bmap.get(pt, {}).get("total", 0)
        paid = pmap.get(pt, {}).get("total", 0)
        result[pt] = {
            "billed": round(billed, 2),
            "paid": round(paid, 2),
            "outstanding": round(billed - paid, 2),
            "bill_count": bmap.get(pt, {}).get("count", 0),
        }
    return result, 2


async def _section_expense_analysis(cid: str, f: dict) -> tuple:
    """Expenses by category.
    FF_REPORT_SECTIONS_V1 ON: P0-locked (party_type via allowed_party_ids, limit 50, sorting).
    FF_REPORT_SECTIONS_V1 OFF: Legacy behavior.
    """
    from feature_flags import flag_enabled
    if not flag_enabled("FF_REPORT_SECTIONS_V1"):
        return await _section_expense_analysis_legacy(cid, f)

    match = {"company_id": cid, "expense_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]
    dbq = 1
    if f.get("party_type"):
        ids = await db.parties.distinct("id", {"company_id": cid, "party_type": f["party_type"]})
        match["party_id"] = {"$in": ids}
        dbq += 1

    pipe = [
        {"$match": match},
        {"$group": {"_id": "$category", "exp_total": {"$sum": "$amount"}, "exp_count": {"$sum": 1}}},
        {"$sort": {"exp_total": -1, "_id": 1}},
        {"$limit": 50},
    ]
    cats = await db.expenses.aggregate(counted(pipe)).to_list(50)

    rows = []
    grand = 0.0
    for r in cats:
        total = round(r["exp_total"], 2)
        grand += total
        rows.append({"exp_category": r["_id"] or "Uncategorized", "exp_total": total, "exp_count": r["exp_count"]})

    return {"rows": rows, "exp_grand_total": round(grand, 2)}, dbq


async def _section_expense_analysis_legacy(cid: str, f: dict) -> tuple:
    """Legacy expense analysis (pre-P0-lock)."""
    match = {"company_id": cid, "expense_date": {"$gte": f["from"], "$lte": f["to"]}}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]

    pipe = [
        {"$match": match},
        {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        {"$sort": {"total": -1}},
    ]
    cats = await db.expenses.aggregate(counted(pipe)).to_list(100)
    categories = [{"category": r["_id"] or "Uncategorized",
                   "total": round(r["total"], 2), "count": r["count"]} for r in cats]
    grand = sum(c["total"] for c in categories)
    return {"categories": categories, "grand_total": round(grand, 2)}, 1


async def _section_stock_overview(cid: str, f: dict) -> tuple:
    """Stock summary from inventory.
    FF_REPORT_SECTIONS_V1 ON: P0-locked (inventory_stock, converted challan exclusion, source enum).
    FF_REPORT_SECTIONS_V1 OFF: Legacy behavior.
    """
    from feature_flags import flag_enabled
    if not flag_enabled("FF_REPORT_SECTIONS_V1"):
        return await _section_stock_overview_legacy(cid, f)

    match = {"company_id": cid}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]
    dbq = 1

    if f.get("site_id"):
        inv_pipe = [
            {"$match": match},
            {"$sort": {"quantity": -1}},
            {"$limit": 50},
            {"$project": {"_id": 0, "item_name": 1, "quantity": 1, "unit": 1}},
        ]
    else:
        inv_pipe = [
            {"$match": match},
            {"$group": {
                "_id": "$item_id",
                "qty": {"$sum": "$quantity"},
                "item_name": {"$first": "$item_name"},
                "unit": {"$first": "$unit"},
            }},
            {"$sort": {"qty": -1}},
            {"$limit": 50},
        ]

    inv_rows = await db.inventory_stock.aggregate(inv_pipe).to_list(50)

    if inv_rows:
        rows = []
        for r in inv_rows:
            if f.get("site_id"):
                name, qty, unit = r.get("item_name", ""), r.get("quantity", 0), r.get("unit", "")
            else:
                name, qty, unit = r.get("item_name", ""), r.get("qty", 0), r.get("unit", "")
            rows.append({
                "stock_item_name": name or "Unknown",
                "stock_qty": round(float(qty or 0), 2),
                "stock_unit": unit or "",
                "stock_source": "inventory_stock",
            })
        rows.sort(key=lambda x: (-x["stock_qty"], x["stock_item_name"]))
        return {"rows": rows}, dbq

    # Fallback: challans-derived (only unbilled — excl converted)
    ch_match = counting({**match, "status": {"$ne": "converted"}})
    ch_pipe = [
        {"$match": ch_match},
        {"$unwind": "$line_items"},
        {"$group": {
            "_id": "$line_items.item_id",
            "qty": {"$sum": "$line_items.quantity"},
            "unit": {"$first": "$line_items.unit"},
            "name": {"$first": "$line_items.item_name"},
        }},
        {"$sort": {"qty": -1}},
        {"$limit": 50},
    ]
    ch_rows = await db.challans.aggregate(ch_pipe).to_list(50)
    dbq += 1

    rows = []
    for r in ch_rows:
        rows.append({
            "stock_item_name": r.get("name") or "Unknown",
            "stock_qty": round(float(r.get("qty", 0)), 2),
            "stock_unit": r.get("unit") or "",
            "stock_source": "challans_derived",
        })
    return {"rows": rows}, dbq


async def _section_stock_overview_legacy(cid: str, f: dict) -> tuple:
    """Legacy stock overview (pre-P0-lock)."""
    match = {"company_id": cid}
    if f.get("site_id"):
        match["site_id"] = f["site_id"]

    try:
        stocks = await db.stock_status.find(
            match, {"_id": 0, "item_id": 1, "item_name": 1, "site_id": 1,
                    "current_qty": 1, "unit": 1}
        ).sort("current_qty", -1).limit(50).to_list(50)
    except Exception:
        stocks = []

    if not stocks:
        ch_match = counting({**match, "challan_date": {"$gte": f["from"], "$lte": f["to"]}})
        pipe = [
            {"$match": ch_match},
            {"$unwind": "$line_items"},
            {"$group": {"_id": "$line_items.item_id",
                        "item_name": {"$first": "$line_items.item_name"},
                        "total_qty": {"$sum": "$line_items.quantity"},
                        "unit": {"$first": "$line_items.unit"}}},
            {"$sort": {"total_qty": -1}},
            {"$limit": 50},
        ]
        stocks = await db.challans.aggregate(pipe).to_list(50)
        return {"source": "challans_derived", "items": stocks}, 1

    return {"source": "stock_status", "items": stocks}, 1


# ══════════════════════════════════════════════════════════════════════════
# C) EXPORT (ASYNC JOB)
# ══════════════════════════════════════════════════════════════════════════
from pydantic import BaseModel


class ExportRequest(BaseModel):
    site_id: Optional[str] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    party_type: Optional[str] = None
    q: Optional[str] = None


@router.post("/export")
async def create_export_job(
    body: ExportRequest,
    user: dict = Depends(get_current_user),
):
    """Create async export job for company report."""
    t0 = time.perf_counter()
    company_id = user["company_id"]

    filters, filters_hash = _normalize_filters(
        company_id, body.site_id, body.from_date, body.to_date,
        body.party_type, body.q)

    from report_jobs import create_job
    result = await create_job(
        company_id=company_id,
        job_type="company_report_export",
        params={"filters": filters, "filters_hash": filters_hash},
        created_by=user["id"],
    )

    resp = {
        "filters_hash": filters_hash,
        **result,
    }
    resp["meta"] = _meta(t0, 1, 0, resp)
    return resp


@router.get("/export/{job_id}")
async def get_export_status(
    job_id: str,
    user: dict = Depends(get_current_user),
):
    """Check export job status."""
    t0 = time.perf_counter()
    from report_jobs import get_job
    job = await get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["company_id"] != user["company_id"]:
        raise HTTPException(403, "Access denied")

    resp = {
        "job_id": job["job_id"],
        "status": job["status"],
        "progress": job["progress"],
        "result_path": job.get("result_path"),
        "error": job.get("error"),
    }
    resp["meta"] = _meta(t0, 1, 0, resp)
    return resp
