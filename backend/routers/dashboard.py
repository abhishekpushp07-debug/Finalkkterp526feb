"""Dashboard router: Stats, Recent Activity, Analytics - with optional filters"""
from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import asyncio
from datetime import date as Date

from deps import db, get_current_user, require_not_ceo
from cache import report_cache, cache_key
from feature_flags import flag_enabled
from materialization import get_summary_range, rebuild_range, summary_range_is_verified
from transaction_queries import site_scope
from supplier_settlement import external_bill_query
from ledger_periods import validate_period
from challan_numbers import amount as entry_total
from rejected_rule import counted, counting_for

router = APIRouter(prefix="/api", tags=["Dashboard"])


def _date_1y_ago():
    return (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")


def _date_today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _parse_multi(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


@router.get("/dashboard/stats")
async def get_dashboard_stats(
    site_ids: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(require_not_ceo)   # ← CEO explicitly blocked (403)
):
    cid = user["company_id"]
    fd = from_date or _date_1y_ago()
    td = to_date or _date_today()
    try:
        if Date.fromisoformat(fd) > Date.fromisoformat(td):
            raise ValueError("reversed range")
    except ValueError:
        raise HTTPException(400, "Invalid dashboard date range")
    sites = site_scope(user, site_ids or None).get("site_id", {}).get("$in", [])

    # ── FF_DASHBOARD_MATERIALIZED: use daily_summary (Safety Lock A) ──────
    if (flag_enabled("FF_DASHBOARD_MATERIALIZED")
            and await summary_range_is_verified(cid, fd, td, sites)):
        ck_m = cache_key("dash:stats:mat", cid, sites=sites, fd=fd, td=td)
        async def compute_materialized():
            totals, days_found = await get_summary_range(cid, fd, td, sites)
            result_mat = {
            "challans": {"total": totals["challans"]["count"], "unchecked": totals["challans"]["unchecked"], "total_amount": totals["challans"]["total"]},
            "bills":    {"total": totals["bills"]["count"],    "unchecked": totals["bills"]["unchecked"],    "total_amount": totals["bills"]["total"]},
            "payments": {"total": totals["payments"]["count"], "unchecked": totals["payments"]["unchecked"], "total_amount": totals["payments"]["total"]},
            "expenses": {"total": totals["expenses"]["count"], "unchecked": totals["expenses"]["unchecked"], "total_amount": totals["expenses"]["total"]},
            "receipts": {"total_amount": totals["receipts"]["total"]},
            "pending_users": await db.users.count_documents({"company_id": cid, "status": "pending"}),
            "total_unchecked": totals["challans"]["unchecked"] + totals["bills"]["unchecked"] + totals["payments"]["unchecked"] + totals["expenses"]["unchecked"],
            "period": {"from": fd, "to": td},
            "_source": "materialized",
            "_summary_days": days_found,
            }

        # Lock B: dual-run mode — compare materialized vs live (log diff only, don't fail)
        # Keep dual-run for 7 days after enabling flag, then disable by setting to DISABLED
            if flag_enabled("FF_DASHBOARD_DUAL_RUN_CHECK"):
                live_result = await _compute_live_stats(cid, fd, td, sites)
                _check_drift(result_mat, live_result, cid, fd)
            return result_mat
        return await report_cache.get_or_compute(ck_m, cid, compute_materialized, ttl=120)

    # ── Default: live aggregation path (source of truth) ─────────────────
    ck = cache_key("dash:stats:external:v3", cid, sites=sites, fd=fd, td=td)
    return await report_cache.get_or_compute(ck, cid, lambda: _compute_live_stats(cid, fd, td, sites), ttl=60)


async def _compute_live_stats(cid: str, fd: str, td: str, sites: list):
    """Live aggregation from canonical collections (source of truth — never remove)."""
    def _q(date_field):
        q = {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}
        if sites:
            q["site_id"] = {"$in": sites}
        return q

    async def aggregate(collection, date_field, value):
        query = _q(date_field)
        if collection == "bills": query.update(external_bill_query())
        else: query = counting_for(collection, query)
        waiting = {"$in": ["$checked_status", ["unchecked", "flagged"]]}
        if collection == "challans":   # a converted challan is checked through its bill (the Checking queue skips it too)
            waiting = {"$and": [waiting, {"$ne": ["$status", "converted"]}]}
        rows = await db[collection].aggregate([{"$match": query}, {"$group": {
            "_id": None, "count": {"$sum": 1}, "total": {"$sum": value},
            "unchecked": {"$sum": {"$cond": [waiting, 1, 0]}},
        }}]).to_list(1)
        return rows[0] if rows else {"count": 0, "total": 0, "unchecked": 0}

    challans, bills, payments, expenses, receipts = await asyncio.gather(
        aggregate("challans", "challan_date", {"$ifNull": ["$grand_total", "$total_amount"]}),
        aggregate("bills", "bill_date", {"$ifNull": ["$grand_total", "$total_amount"]}),
        aggregate("payments", "payment_date", "$amount"),
        aggregate("expenses", "expense_date", "$amount"),
        aggregate("govt_receipts", "receipt_date", "$net_amount"),
    )

    pending_users = await db.users.count_documents({"company_id": cid, "status": "pending"})

    return {
        "challans": {"total": challans["count"], "unchecked": challans["unchecked"], "total_amount": challans["total"]},
        "bills":    {"total": bills["count"], "unchecked": bills["unchecked"], "total_amount": bills["total"]},
        "payments": {"total": payments["count"], "unchecked": payments["unchecked"], "total_amount": payments["total"]},
        "expenses": {"total": expenses["count"], "unchecked": expenses["unchecked"], "total_amount": expenses["total"]},
        "receipts": {"total_amount": receipts["total"]},
        "pending_users": pending_users,
        "total_unchecked": sum(row["unchecked"] for row in (challans, bills, payments, expenses)),
        "period": {"from": fd, "to": td},
        "_source": "canonical",
        "inclusion_policy": "External invoices only; unchecked entries remain provisional. Internal transfers are not purchases.",
    }


def _check_drift(mat: dict, live: dict, cid: str, period_fd: str):
    """Lock B: log any mismatch between materialized and live. Never raises."""
    import logging
    logger = logging.getLogger("erp.materialization.drift")
    for module in ["bills", "challans", "payments", "expenses"]:
        mat_v = mat.get(module, {})
        live_v = live.get(module, {})
        for field in ["total", "unchecked"]:
            mv = mat_v.get(field if field=="total" else field, mat_v.get("total_amount",0) if field=="total" else mat_v.get("unchecked",0))
            lv = live_v.get(field if field=="total" else field, live_v.get("total_amount",0) if field=="total" else live_v.get("unchecked",0))
            if abs((mv or 0) - (lv or 0)) > 1:  # tolerance = 1 (rounding)
                logger.warning(f"DRIFT company={cid} fd={period_fd} module={module} field={field} mat={mv} live={lv}")


@router.get("/dashboard/recent-activity")
async def get_recent_activity(limit: int = 10, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    scope = {"company_id": cid, **site_scope(user)}   # a site-limited person sees only his own sites' entries
    import asyncio as _aio

    # STEP 8 FIX: Parallel fetches instead of sequential
    challans_t, bills_t, payments_t = await _aio.gather(
        db.challans.find(scope, {"_id": 0, "id": 1, "challan_no": 1, "created_at": 1, "status": 1, "total_amount": 1, "grand_total": 1}).sort("created_at", -1).limit(5).to_list(5),
        db.bills.find(scope, {"_id": 0, "id": 1, "bill_no": 1, "created_at": 1, "total_amount": 1, "grand_total": 1}).sort("created_at", -1).limit(5).to_list(5),
        db.payments.find(scope, {"_id": 0, "id": 1, "payment_no": 1, "created_at": 1, "amount": 1}).sort("created_at", -1).limit(5).to_list(5),
    )

    activities = []
    for c in challans_t:
        activities.append({"type": "challan", "id": c["id"], "title": f"Challan {c['challan_no']}", "status": c["status"], "amount": entry_total(c), "created_at": c["created_at"]})
    for b in bills_t:
        activities.append({"type": "bill", "id": b["id"], "title": f"Bill {b['bill_no']}", "amount": entry_total(b), "created_at": b["created_at"]})
    for p in payments_t:
        activities.append({"type": "payment", "id": p["id"], "title": f"Payment {p['payment_no']}", "amount": p["amount"], "created_at": p["created_at"]})
    activities.sort(key=lambda x: x["created_at"], reverse=True)
    return {"activities": activities[:limit]}


@router.get("/dashboard/analytics")
async def get_dashboard_analytics(
    site_ids: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_types: Optional[str] = None,
    bill_types: Optional[str] = None,
    checked_status: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    fd = from_date or _date_1y_ago()
    td = to_date or _date_today()
    validate_period(fd, td)
    sites_filter = site_scope(user, site_ids or None).get("site_id", {}).get("$in", [])
    pt_filter = _parse_multi(party_types)
    bt_filter = _parse_multi(bill_types)

    def _base_q(date_field):
        q = {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}
        if sites_filter:
            q["site_id"] = {"$in": sites_filter}
        if checked_status and checked_status != "all":
            q["checked_status"] = checked_status
        if date_field == "bill_date":
            q.update(external_bill_query())
            if pt_filter: q["party_type"] = {"$in": pt_filter}
            if bt_filter: q["bill_type"] = {"$in": [b for b in bt_filter if b != "site_transfer_bill"]}
        return q

    import asyncio as _aio
    sq = {"company_id": cid}
    if sites_filter: sq["id"] = {"$in": sites_filter}
    sites_list = await db.sites.find(sq, {"_id": 0, "id": 1, "name": 1}).limit(501).to_list(501)
    if len(sites_list) > 500:
        raise HTTPException(413, "Select up to500 sites for this chart; company balances remain available")
    site_name_map = {s["id"]: s["name"][:20] for s in sites_list}
    valid_site_ids = [s["id"] for s in sites_list if not sites_filter or s["id"] in sites_filter]

    # STEP 8 FIX: Single aggregation per collection instead of N per-site queries
    # Bills by site
    bills_match = {**_base_q("bill_date"), "site_id": {"$in": valid_site_ids}}
    exp_match = {**_base_q("expense_date"), "site_id": {"$in": valid_site_ids}}
    pay_match = {**_base_q("payment_date"), "site_id": {"$in": valid_site_ids}}

    bills_by_site_t, exp_by_site_t, pay_by_site_t = await _aio.gather(
        db.bills.aggregate([{"$match": bills_match}, {"$group": {"_id": "$site_id", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(500),
        db.expenses.aggregate(counted([{"$match": exp_match}, {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}])).to_list(500),
        db.payments.aggregate(counted([{"$match": pay_match}, {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}])).to_list(500),
    )
    b_map = {r["_id"]: r["total"] for r in bills_by_site_t}
    e_map = {r["_id"]: r["total"] for r in exp_by_site_t}
    p_map = {r["_id"]: r["total"] for r in pay_by_site_t}
    site_spending = []
    for sid in valid_site_ids:
        b, e, p = b_map.get(sid, 0), e_map.get(sid, 0), p_map.get(sid, 0)
        if b > 0 or e > 0 or p > 0:
            site_spending.append({"name": site_name_map.get(sid, "?"), "bills": b, "expenses": e, "payments": p})
    site_spending.sort(key=lambda x: x["bills"] + x["expenses"], reverse=True)

    # STEP 8 FIX: Monthly trend — single $group by month substring instead of 12×4 queries
    # Use $substr on date string field (ISO format YYYY-MM-DD)
    async def _monthly_agg(coll, date_field, sum_field):
        pipeline = [
            {"$match": counting_for(coll.name, _base_q(date_field))},
            {"$addFields": {"_ym": {"$substr": [f"${date_field}", 0, 7]}}},
            {"$group": {"_id": "$_ym", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]} if date_field == "bill_date" else f"${sum_field}"}}},
        ]
        if sites_filter:
            pipeline[0]["$match"]["site_id"] = {"$in": sites_filter}
        return {r["_id"]: r["total"] for r in await coll.aggregate(pipeline).to_list(120)}

    first_month = Date.fromisoformat(fd).replace(day=1)
    last_month = Date.fromisoformat(td).replace(day=1)
    month_count = (last_month.year - first_month.year) * 12 + last_month.month - first_month.month + 1
    if month_count > 120:
        raise HTTPException(400, "Select up to10 years for the monthly chart")

    b_monthly, p_monthly, r_monthly, e_monthly = await _aio.gather(
        _monthly_agg(db.bills, "bill_date", "total_amount"),
        _monthly_agg(db.payments, "payment_date", "amount"),
        _monthly_agg(db.govt_receipts, "receipt_date", "net_amount"),
        _monthly_agg(db.expenses, "expense_date", "amount"),
    )

    monthly_data = []
    for i in range(month_count):
        offset = first_month.year * 12 + first_month.month - 1 + i
        month_start = Date(offset // 12, offset % 12 + 1, 1)
        ms = month_start.strftime("%Y-%m-%d")
        ym = month_start.strftime("%Y-%m")
        label = month_start.strftime("%b %y")
        monthly_data.append({
            "month": label,
            "bills": b_monthly.get(ym, 0),
            "payments": p_monthly.get(ym, 0),
            "receipts": r_monthly.get(ym, 0),
            "expenses": e_monthly.get(ym, 0),
        })

    # Expense categories
    ex_q = _base_q("expense_date")
    expense_cats = await db.expenses.aggregate(counted([{"$match": ex_q}, {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}])).to_list(50)
    category_data = sorted([{"name": c["_id"] or "Other", "value": c["total"], "count": c["count"]} for c in expense_cats if c["total"] > 0], key=lambda x: x["value"], reverse=True)

    # Party distribution
    bl_q = _base_q("bill_date")
    if pt_filter:
        bl_q["party_type"] = {"$in": pt_filter}
    party_dist = await db.bills.aggregate([{"$match": bl_q}, {"$group": {"_id": "$party_type", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}}]).to_list(100)
    party_data = [{"name": (p["_id"] or "other").replace("_", " ").title(), "value": p["total"], "count": p["count"]} for p in party_dist]

    # Top parties by amount
    top_parties_agg = await db.bills.aggregate([
        {"$match": _base_q("bill_date")},
        {"$group": {"_id": "$party_id", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}},
        {"$sort": {"total": -1}},
        {"$limit": 8}
    ]).to_list(8)
    _tp_ids = [tp["_id"] for tp in top_parties_agg if tp["_id"]]
    _tp_pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": _tp_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _tp_ids else {}
    top_parties = [{"name": _tp_pm.get(tp["_id"], "Unknown")[:18], "amount": tp["total"], "bills": tp["count"]} for tp in top_parties_agg if tp["_id"]]

    return {
        "site_spending": site_spending,
        "monthly_trend": monthly_data,
        "expense_categories": category_data,
        "party_distribution": party_data,
        "top_parties": top_parties,
        "period": {"from": fd, "to": td}
    }
