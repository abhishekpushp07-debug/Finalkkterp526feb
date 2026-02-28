"""
Company Report v1 — Section Endpoints (KPI #31-45)
S10A-KPI31-45: monthly_trend, outstanding, expense_analysis, stock_overview

Born-versioned. Feature-flagged. Tenant-isolated. No N+1.
Auth required. Security headers on every response.

Collections accessed:
  bills, payments, expenses, challans, inventory_stock, items, parties

P0 Locks applied:
  - site_id uniform filter
  - party_type canonical semantics (direct on bills/payments/challans, allowed_ids on expenses)
  - Status exclusions: bills excl site_transfer_bill, challans excl converted
  - Money round(2), counts int
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import JSONResponse
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
import re
import time
import logging

from deps import db, get_current_user
from feature_flags import flag_enabled

router = APIRouter(
    prefix="/api/report/company/v1/section",
    tags=["company-report-sections-v1"],
)

logger = logging.getLogger("report_sections_v1")

_SECURITY_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Vary": "Authorization, Cookie, X-Client",
}

_IST = ZoneInfo("Asia/Kolkata")

# ─────────────────── Helpers ───────────────────

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _must_date(s: str) -> str:
    if not s or not _DATE_RE.match(s):
        raise HTTPException(400, f"Invalid date: {s} (expected YYYY-MM-DD)")
    return s


def _fy_start() -> str:
    """Financial year start (Apr 1) in IST."""
    today = datetime.now(_IST).date()
    yr = today.year if today.month >= 4 else today.year - 1
    return f"{yr}-04-01"


def _today_ist() -> str:
    return datetime.now(_IST).date().isoformat()


def _r2(x: Any) -> float:
    try:
        return round(float(x or 0), 2)
    except Exception:
        return 0.0


def _i0(x: Any) -> int:
    try:
        return int(x or 0)
    except Exception:
        return 0


def _month_key(field: str) -> Dict[str, Any]:
    """$substr expression to extract YYYY-MM from a date string."""
    return {"$substr": [f"${field}", 0, 7]}


async def _allowed_party_ids(company_id: str, party_type: str) -> List[str]:
    """Precompute party_ids for a given party_type. +1 query."""
    return await db.parties.distinct("id", {"company_id": company_id, "party_type": party_type})


async def _agg(coll: str, pipeline: List[Dict]) -> List[Dict]:
    return await db[coll].aggregate(pipeline).to_list(length=None)


def _gate_check(flag_name: str):
    """Raise 404 if feature flag is not enabled."""
    if not flag_enabled(flag_name):
        raise HTTPException(404, "Endpoint not enabled")


def _build_meta(t0: float, dbq: int, filters: Dict) -> Dict:
    return {
        "perf_ms": round((time.perf_counter() - t0) * 1000, 1),
        "db_queries": dbq,
        "filters": filters,
    }


# ═══════════════════════════════════════════════════════
# 31-33  MONTHLY TREND
# ═══════════════════════════════════════════════════════

@router.get("/monthly_trend")
async def monthly_trend(
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    site_id: Optional[str] = Query(None),
    party_type: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    _gate_check("FF_REPORT_SECTIONS_V1")
    t0 = time.perf_counter()
    cid = user["company_id"]
    dbq = 0

    fd = _must_date(from_date) if from_date else _fy_start()
    td = _must_date(to_date) if to_date else _today_ist()

    # ── Bills pipeline (KPI #30 month_billed + #33 month_bill_count) ──
    b_match: Dict[str, Any] = {
        "company_id": cid,
        "bill_date": {"$gte": fd, "$lte": td},
        "bill_type": {"$ne": "site_transfer_bill"},
    }
    if site_id:
        b_match["site_id"] = site_id
    if party_type:
        b_match["party_type"] = party_type

    b_pipe = [
        {"$match": b_match},
        {"$group": {"_id": _month_key("bill_date"), "billed": {"$sum": "$grand_total"}, "cnt": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]

    # ── Payments pipeline (KPI #31 month_paid) ──
    p_match: Dict[str, Any] = {
        "company_id": cid,
        "payment_date": {"$gte": fd, "$lte": td},
    }
    if site_id:
        p_match["site_id"] = site_id
    if party_type:
        p_match["party_type"] = party_type

    p_pipe = [
        {"$match": p_match},
        {"$group": {"_id": _month_key("payment_date"), "paid": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}},
    ]

    # ── Expenses pipeline (KPI #32 month_expenses) ──
    e_match: Dict[str, Any] = {
        "company_id": cid,
        "expense_date": {"$gte": fd, "$lte": td},
    }
    if site_id:
        e_match["site_id"] = site_id
    if party_type:
        ids = await _allowed_party_ids(cid, party_type)
        e_match["party_id"] = {"$in": ids}
        dbq += 1

    e_pipe = [
        {"$match": e_match},
        {"$group": {"_id": _month_key("expense_date"), "expenses": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}},
    ]

    b_rows, p_rows, e_rows = (
        await _agg("bills", b_pipe),
        await _agg("payments", p_pipe),
        await _agg("expenses", e_pipe),
    )
    dbq += 3

    # Merge by month key
    merged: Dict[str, Dict[str, Any]] = {}
    for r in b_rows:
        m = r["_id"]
        merged.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        merged[m]["month_billed"] = _r2(r["billed"])
        merged[m]["month_bill_count"] = _i0(r["cnt"])
    for r in p_rows:
        m = r["_id"]
        merged.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        merged[m]["month_paid"] = _r2(r["paid"])
    for r in e_rows:
        m = r["_id"]
        merged.setdefault(m, {"month": m, "month_billed": 0.0, "month_paid": 0.0, "month_expenses": 0.0, "month_bill_count": 0})
        merged[m]["month_expenses"] = _r2(r["expenses"])

    rows = [merged[k] for k in sorted(merged)]

    return JSONResponse(
        content={
            "rows": rows,
            "_meta": _build_meta(t0, dbq, {"from": fd, "to": td, "site_id": site_id, "party_type": party_type}),
        },
        headers=_SECURITY_HEADERS,
    )


# ═══════════════════════════════════════════════════════
# 34-37  OUTSTANDING (cumulative ≤ to_date)
# ═══════════════════════════════════════════════════════

@router.get("/outstanding")
async def outstanding(
    to_date: Optional[str] = Query(None, alias="to"),
    site_id: Optional[str] = Query(None),
    party_type: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    _gate_check("FF_REPORT_SECTIONS_V1")
    t0 = time.perf_counter()
    cid = user["company_id"]
    dbq = 0

    td = _must_date(to_date) if to_date else _today_ist()

    # Bills cumulative (from=ignored)
    b_match: Dict[str, Any] = {
        "company_id": cid,
        "bill_date": {"$lte": td},
        "bill_type": {"$ne": "site_transfer_bill"},
    }
    if site_id:
        b_match["site_id"] = site_id
    if party_type:
        b_match["party_type"] = party_type

    b_pipe = [
        {"$match": b_match},
        {"$group": {"_id": "$party_type", "os_billed": {"$sum": "$grand_total"}, "os_bill_count": {"$sum": 1}}},
    ]

    # Payments cumulative
    p_match: Dict[str, Any] = {
        "company_id": cid,
        "payment_date": {"$lte": td},
    }
    if site_id:
        p_match["site_id"] = site_id
    if party_type:
        p_match["party_type"] = party_type

    p_pipe = [
        {"$match": p_match},
        {"$group": {"_id": "$party_type", "os_paid": {"$sum": "$amount"}}},
    ]

    b_rows, p_rows = await _agg("bills", b_pipe), await _agg("payments", p_pipe)
    dbq += 2

    # Merge by party_type
    out: Dict[str, Dict[str, Any]] = {}
    for r in b_rows:
        t = r["_id"] or "unknown"
        out.setdefault(t, {"party_type": t, "os_billed": 0.0, "os_paid": 0.0, "os_bill_count": 0})
        out[t]["os_billed"] = _r2(r["os_billed"])
        out[t]["os_bill_count"] = _i0(r["os_bill_count"])
    for r in p_rows:
        t = r["_id"] or "unknown"
        out.setdefault(t, {"party_type": t, "os_billed": 0.0, "os_paid": 0.0, "os_bill_count": 0})
        out[t]["os_paid"] = _r2(r["os_paid"])

    rows = []
    for obj in out.values():
        obj["os_outstanding"] = _r2(obj["os_billed"] - obj["os_paid"])
        rows.append(obj)

    rows.sort(key=lambda x: (-x["os_outstanding"], x["party_type"]))

    return JSONResponse(
        content={
            "rows": rows,
            "_meta": _build_meta(t0, dbq, {"to": td, "site_id": site_id, "party_type": party_type}),
        },
        headers=_SECURITY_HEADERS,
    )


# ═══════════════════════════════════════════════════════
# 38-41  EXPENSE ANALYSIS (per category)
# ═══════════════════════════════════════════════════════

@router.get("/expense_analysis")
async def expense_analysis(
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    site_id: Optional[str] = Query(None),
    party_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user),
):
    _gate_check("FF_REPORT_SECTIONS_V1")
    t0 = time.perf_counter()
    cid = user["company_id"]
    dbq = 0

    fd = _must_date(from_date) if from_date else _fy_start()
    td = _must_date(to_date) if to_date else _today_ist()

    match: Dict[str, Any] = {
        "company_id": cid,
        "expense_date": {"$gte": fd, "$lte": td},
    }
    if site_id:
        match["site_id"] = site_id
    if party_type:
        ids = await _allowed_party_ids(cid, party_type)
        match["party_id"] = {"$in": ids}
        dbq += 1

    pipe = [
        {"$match": match},
        {"$group": {"_id": "$category", "exp_total": {"$sum": "$amount"}, "exp_count": {"$sum": 1}}},
        {"$sort": {"exp_total": -1, "_id": 1}},
        {"$limit": limit},
    ]
    raw = await _agg("expenses", pipe)
    dbq += 1

    rows = []
    grand = 0.0
    for r in raw:
        cat = r["_id"] or "Uncategorized"
        total = _r2(r["exp_total"])
        cnt = _i0(r["exp_count"])
        grand += total
        rows.append({"exp_category": cat, "exp_total": total, "exp_count": cnt})

    return JSONResponse(
        content={
            "rows": rows,
            "exp_grand_total": _r2(grand),
            "_meta": _build_meta(t0, dbq, {"from": fd, "to": td, "site_id": site_id, "party_type": party_type}),
        },
        headers=_SECURITY_HEADERS,
    )


# ═══════════════════════════════════════════════════════
# 42-45  STOCK OVERVIEW (per item, point-in-time)
# ═══════════════════════════════════════════════════════

@router.get("/stock_overview")
async def stock_overview(
    site_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user),
):
    _gate_check("FF_REPORT_SECTIONS_V1")
    t0 = time.perf_counter()
    cid = user["company_id"]
    dbq = 0

    # ── Primary source: inventory_stock (authoritative) ──
    inv_match: Dict[str, Any] = {"company_id": cid}
    if site_id:
        inv_match["site_id"] = site_id

    if site_id:
        # Per-site: direct find, no aggregation needed
        inv_pipe = [
            {"$match": inv_match},
            {"$sort": {"quantity": -1}},
            {"$limit": limit},
            {"$project": {"_id": 0, "item_id": 1, "item_name": 1, "quantity": 1, "unit": 1}},
        ]
    else:
        # All sites: aggregate across sites per item_id
        inv_pipe = [
            {"$match": inv_match},
            {"$group": {
                "_id": "$item_id",
                "qty": {"$sum": "$quantity"},
                "item_name": {"$first": "$item_name"},
                "unit": {"$first": "$unit"},
            }},
            {"$sort": {"qty": -1}},
            {"$limit": limit},
        ]

    inv_rows = await _agg("inventory_stock", inv_pipe)
    dbq += 1

    if inv_rows:
        rows = []
        for r in inv_rows:
            if site_id:
                name = r.get("item_name", "")
                qty = r.get("quantity", 0)
                unit = r.get("unit", "")
            else:
                name = r.get("item_name", "")
                qty = r.get("qty", 0)
                unit = r.get("unit", "")
            rows.append({
                "stock_item_name": name or "Unknown",
                "stock_qty": _r2(qty),
                "stock_unit": unit or "",
                "stock_source": "inventory_stock",
            })
        return JSONResponse(
            content={
                "rows": rows,
                "_meta": _build_meta(t0, dbq, {"site_id": site_id}),
            },
            headers=_SECURITY_HEADERS,
        )

    # ── Fallback: challans-derived (only unbilled challans) ──
    ch_match: Dict[str, Any] = {
        "company_id": cid,
        "status": {"$ne": "converted"},
    }
    if site_id:
        ch_match["site_id"] = site_id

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
        {"$limit": limit},
    ]
    ch_rows = await _agg("challans", ch_pipe)
    dbq += 1

    rows = []
    for r in ch_rows:
        rows.append({
            "stock_item_name": r.get("name") or "Unknown",
            "stock_qty": _r2(r.get("qty")),
            "stock_unit": r.get("unit") or "",
            "stock_source": "challans_derived",
        })

    return JSONResponse(
        content={
            "rows": rows,
            "_meta": _build_meta(t0, dbq, {"site_id": site_id}),
        },
        headers=_SECURITY_HEADERS,
    )
