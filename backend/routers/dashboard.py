"""Dashboard router: Stats, Recent Activity, Analytics - with optional filters"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from deps import db, get_current_user, require_not_ceo
from cache import report_cache, cache_key
from feature_flags import flag_enabled
from materialization import get_summary_range, rebuild_range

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
    sites = _parse_multi(site_ids)

    # ── FF_DASHBOARD_MATERIALIZED: use daily_summary (Safety Lock A) ──────
    if flag_enabled("FF_DASHBOARD_MATERIALIZED"):
        ck_m = cache_key("dash:stats:mat", cid, sites=sites, fd=fd, td=td)
        cached_m = await report_cache.get(ck_m)
        if cached_m:
            return cached_m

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

        await report_cache.set(ck_m, result_mat, ttl=120)
        return result_mat

    # ── Default: live aggregation path (source of truth) ─────────────────
    ck = cache_key("dash:stats", cid, sites=sites, fd=fd, td=td)
    cached = await report_cache.get(ck)
    if cached:
        return cached

    result = await _compute_live_stats(cid, fd, td, sites)
    await report_cache.set(ck, result, ttl=60)
    return result


async def _compute_live_stats(cid: str, fd: str, td: str, sites: list):
    """Live aggregation from canonical collections (source of truth — never remove)."""
    def _q(date_field):
        q = {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}
        if sites:
            q["site_id"] = {"$in": sites}
        return q

    ch_q = _q("challan_date")
    total_challans = await db.challans.count_documents(ch_q)
    unchecked_challans = await db.challans.count_documents({**ch_q, "checked_status": "unchecked"})
    ch_amt = await db.challans.aggregate([{"$match": ch_q}, {"$group": {"_id": None, "total": {"$sum": "$grand_total"}}}]).to_list(1)

    bl_q = _q("bill_date")
    total_bills = await db.bills.count_documents(bl_q)
    unchecked_bills = await db.bills.count_documents({**bl_q, "checked_status": "unchecked"})
    bl_amt = await db.bills.aggregate([{"$match": bl_q}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1)

    py_q = _q("payment_date")
    total_payments = await db.payments.count_documents(py_q)
    unchecked_payments = await db.payments.count_documents({**py_q, "checked_status": "unchecked"})
    py_amt = await db.payments.aggregate([{"$match": py_q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)

    ex_q = _q("expense_date")
    total_expenses = await db.expenses.count_documents(ex_q)
    unchecked_expenses = await db.expenses.count_documents({**ex_q, "checked_status": "unchecked"})
    ex_amt = await db.expenses.aggregate([{"$match": ex_q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)

    rc_q = _q("receipt_date")
    rc_amt = await db.govt_receipts.aggregate([{"$match": rc_q}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1)

    pending_users = await db.users.count_documents({"company_id": cid, "status": "pending"})

    return {
        "challans": {"total": total_challans, "unchecked": unchecked_challans, "total_amount": ch_amt[0]["total"] if ch_amt else 0},
        "bills":    {"total": total_bills,    "unchecked": unchecked_bills,    "total_amount": bl_amt[0]["total"] if bl_amt else 0},
        "payments": {"total": total_payments, "unchecked": unchecked_payments, "total_amount": py_amt[0]["total"] if py_amt else 0},
        "expenses": {"total": total_expenses, "unchecked": unchecked_expenses, "total_amount": ex_amt[0]["total"] if ex_amt else 0},
        "receipts": {"total_amount": rc_amt[0]["total"] if rc_amt else 0},
        "pending_users": pending_users,
        "total_unchecked": unchecked_challans + unchecked_bills + unchecked_payments + unchecked_expenses,
        "period": {"from": fd, "to": td},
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
    import asyncio as _aio

    # STEP 8 FIX: Parallel fetches instead of sequential
    challans_t, bills_t, payments_t = await _aio.gather(
        db.challans.find({"company_id": cid}, {"_id": 0, "id": 1, "challan_no": 1, "created_at": 1, "status": 1, "total_amount": 1}).sort("created_at", -1).limit(5).to_list(5),
        db.bills.find({"company_id": cid}, {"_id": 0, "id": 1, "bill_no": 1, "created_at": 1, "total_amount": 1}).sort("created_at", -1).limit(5).to_list(5),
        db.payments.find({"company_id": cid}, {"_id": 0, "id": 1, "payment_no": 1, "created_at": 1, "amount": 1}).sort("created_at", -1).limit(5).to_list(5),
    )

    activities = []
    for c in challans_t:
        activities.append({"type": "challan", "id": c["id"], "title": f"Challan {c['challan_no']}", "status": c["status"], "amount": c.get("total_amount", 0), "created_at": c["created_at"]})
    for b in bills_t:
        activities.append({"type": "bill", "id": b["id"], "title": f"Bill {b['bill_no']}", "amount": b["total_amount"], "created_at": b["created_at"]})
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
    sites_filter = _parse_multi(site_ids)
    pt_filter = _parse_multi(party_types)
    bt_filter = _parse_multi(bill_types)

    def _base_q(date_field):
        q = {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}
        if sites_filter:
            q["site_id"] = {"$in": sites_filter}
        if checked_status and checked_status != "all":
            q["checked_status"] = checked_status
        return q

    import asyncio as _aio
    sites_list = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(200)
    site_name_map = {s["id"]: s["name"][:20] for s in sites_list}
    valid_site_ids = [s["id"] for s in sites_list if not sites_filter or s["id"] in sites_filter]

    # STEP 8 FIX: Single aggregation per collection instead of N per-site queries
    # Bills by site
    bills_match = {"company_id": cid, "site_id": {"$in": valid_site_ids}, "bill_date": {"$gte": fd, "$lte": td}}
    if bt_filter: bills_match["bill_type"] = {"$in": bt_filter}
    exp_match = {"company_id": cid, "site_id": {"$in": valid_site_ids}, "expense_date": {"$gte": fd, "$lte": td}}
    pay_match = {"company_id": cid, "site_id": {"$in": valid_site_ids}, "payment_date": {"$gte": fd, "$lte": td}}

    bills_by_site_t, exp_by_site_t, pay_by_site_t = await _aio.gather(
        db.bills.aggregate([{"$match": bills_match}, {"$group": {"_id": "$site_id", "total": {"$sum": "$total_amount"}}}]).to_list(500),
        db.expenses.aggregate([{"$match": exp_match}, {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}]).to_list(500),
        db.payments.aggregate([{"$match": pay_match}, {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}]).to_list(500),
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
            {"$match": {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}},
            {"$addFields": {"_ym": {"$substr": [f"${date_field}", 0, 7]}}},
            {"$group": {"_id": "$_ym", "total": {"$sum": f"${sum_field}"}}},
        ]
        if sites_filter:
            pipeline[0]["$match"]["site_id"] = {"$in": sites_filter}
        return {r["_id"]: r["total"] for r in await coll.aggregate(pipeline).to_list(24)}

    b_monthly, p_monthly, r_monthly, e_monthly = await _aio.gather(
        _monthly_agg(db.bills, "bill_date", "total_amount"),
        _monthly_agg(db.payments, "payment_date", "amount"),
        _monthly_agg(db.govt_receipts, "receipt_date", "net_amount"),
        _monthly_agg(db.expenses, "expense_date", "amount"),
    )

    monthly_data = []
    now = datetime.now(timezone.utc)
    for i in range(11, -1, -1):
        d = now - timedelta(days=30 * i)
        month_start = d.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        ms = month_start.strftime("%Y-%m-%d")
        ym = month_start.strftime("%Y-%m")
        label = month_start.strftime("%b %y")
        if ms < fd or ms > td:
            continue
        monthly_data.append({
            "month": label,
            "bills": b_monthly.get(ym, 0),
            "payments": p_monthly.get(ym, 0),
            "receipts": r_monthly.get(ym, 0),
            "expenses": e_monthly.get(ym, 0),
        })

    # Expense categories
    ex_q = _base_q("expense_date")
    expense_cats = await db.expenses.aggregate([{"$match": ex_q}, {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}]).to_list(50)
    category_data = sorted([{"name": c["_id"] or "Other", "value": c["total"], "count": c["count"]} for c in expense_cats if c["total"] > 0], key=lambda x: x["value"], reverse=True)

    # Party distribution
    bl_q = _base_q("bill_date")
    if pt_filter:
        bl_q["party_type"] = {"$in": pt_filter}
    party_dist = await db.bills.aggregate([{"$match": bl_q}, {"$group": {"_id": "$party_type", "total": {"$sum": "$total_amount"}, "count": {"$sum": 1}}}]).to_list(10)
    party_data = [{"name": (p["_id"] or "other").replace("_", " ").title(), "value": p["total"], "count": p["count"]} for p in party_dist]

    # Top parties by amount
    top_parties_agg = await db.bills.aggregate([
        {"$match": _base_q("bill_date")},
        {"$group": {"_id": "$party_id", "total": {"$sum": "$total_amount"}, "count": {"$sum": 1}}},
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
