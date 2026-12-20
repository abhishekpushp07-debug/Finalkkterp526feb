"""KPI Pack — Fast-path endpoint for dashboard.
One request returns Phase-1 KPIs + lightweight analytics.
Replaces 3 separate calls (stats + activity + analytics) with 1 call.
N+1 per-site / per-month loops replaced by single $group aggregations.
"""
import asyncio
import time
import logging
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta

from deps import db, require_not_ceo
from site_status import counted_sites
from cache import report_cache, cache_key
from transaction_queries import site_scope
from supplier_settlement import external_bill_query
from ledger_periods import validate_period
from challan_numbers import amount as entry_total
from rejected_rule import counted, counting

router = APIRouter(prefix="/api", tags=["KPI"])
logger = logging.getLogger("erp.kpi")

MIN_DATE = "2020-01-01"


def _parse_multi(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def _date_1y_ago():
    return (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")


def _date_today():
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # 1F.2 the India date


@router.get("/kpi/pack")
async def get_kpi_pack(
    site_ids: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(require_not_ceo),
):
    """Phase 1 KPI Pack — all dashboard KPIs in one call.
    Returns: stats + recent_activity + site_spending + expense_categories + party_distribution + top_parties.
    Query budget: ~20-25 queries (vs 60+ in old N+1 path).
    """
    t0 = time.perf_counter()
    cid = user["company_id"]
    fd = from_date or _date_1y_ago()
    td = to_date or _date_today()
    validate_period(fd, td)
    scope = site_scope(user, site_ids)
    sites = scope.get("site_id", {}).get("$in", [])

    ck = cache_key("kpi:pack:connected-v2", cid, sites=sites, fd=fd, td=td, actor=user["id"])
    cached = await report_cache.get(ck)
    if cached:
        cached["_cached"] = True
        return cached

    # Build base query helper
    def _q(date_field):
        q = {"company_id": cid, date_field: {"$gte": fd, "$lte": td}}
        if sites:
            q["site_id"] = {"$in": sites}
        if date_field == "bill_date":
            q.update(external_bill_query())
        return q

    # ── Run ALL queries in parallel ──────────────────────────────────────
    async def _stats():
        """Core counts + totals — 11 queries."""
        ch_q, bl_q, py_q, ex_q, rc_q = counting(_q("challan_date")), _q("bill_date"), counting(_q("payment_date")), counting(_q("expense_date")), _q("receipt_date")
        (
            ch_total, ch_unchk, ch_amt,
            bl_total, bl_unchk, bl_amt,
            py_total, py_unchk, py_amt,
            ex_total, ex_unchk, ex_amt,
            rc_amt, pending_users
        ) = await asyncio.gather(
            db.challans.count_documents(ch_q),
            db.challans.count_documents({**ch_q, "checked_status": "unchecked", "status": {"$ne": "converted"}}),   # converted: checked via its bill
            db.challans.aggregate([{"$match": ch_q}, {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(1),
            db.bills.count_documents(bl_q),
            db.bills.count_documents({**bl_q, "checked_status": "unchecked"}),
            db.bills.aggregate([{"$match": bl_q}, {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(1),
            db.payments.count_documents(py_q),
            db.payments.count_documents({**py_q, "checked_status": "unchecked"}),
            db.payments.aggregate([{"$match": py_q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]).to_list(1),
            db.expenses.count_documents(ex_q),
            db.expenses.count_documents({**ex_q, "checked_status": "unchecked"}),
            db.expenses.aggregate([{"$match": ex_q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]).to_list(1),
            db.govt_receipts.aggregate(counted([{"$match": rc_q}, {"$group": {"_id": None, "t": {"$sum": "$net_amount"}}}])).to_list(1),
            db.users.count_documents({"company_id": cid, "status": "pending"}),
        )
        return {
            "challans": {"total": ch_total, "unchecked": ch_unchk, "total_amount": ch_amt[0]["t"] if ch_amt else 0},
            "bills":    {"total": bl_total, "unchecked": bl_unchk, "total_amount": bl_amt[0]["t"] if bl_amt else 0},
            "payments": {"total": py_total, "unchecked": py_unchk, "total_amount": py_amt[0]["t"] if py_amt else 0},
            "expenses": {"total": ex_total, "unchecked": ex_unchk, "total_amount": ex_amt[0]["t"] if ex_amt else 0},
            "receipts": {"total_amount": rc_amt[0]["t"] if rc_amt else 0},
            "pending_users": pending_users,
            "total_unchecked": ch_unchk + bl_unchk + py_unchk + ex_unchk,
            "period": {"from": fd, "to": td},
        }

    async def _recent_activity():
        """Top 10 recent items — 3 queries."""
        ch, bl, py = await asyncio.gather(
            db.challans.find(_q("challan_date"), {"_id": 0, "id": 1, "challan_no": 1, "created_at": 1, "status": 1, "total_amount": 1, "grand_total": 1}).sort("created_at", -1).limit(5).to_list(5),
            db.bills.find(_q("bill_date"), {"_id": 0, "id": 1, "bill_no": 1, "created_at": 1, "total_amount": 1, "grand_total": 1}).sort("created_at", -1).limit(5).to_list(5),
            db.payments.find(_q("payment_date"), {"_id": 0, "id": 1, "payment_no": 1, "created_at": 1, "amount": 1}).sort("created_at", -1).limit(5).to_list(5),
        )
        acts = []
        for c in ch: acts.append({"type": "challan", "id": c["id"], "title": f"Challan {c['challan_no']}", "status": c.get("status",""), "amount": entry_total(c), "created_at": c["created_at"]})
        for b in bl: acts.append({"type": "bill", "id": b["id"], "title": f"Bill {b['bill_no']}", "amount": entry_total(b), "created_at": b["created_at"]})
        for p in py: acts.append({"type": "payment", "id": p["id"], "title": f"Payment {p['payment_no']}", "amount": p["amount"], "created_at": p["created_at"]})
        acts.sort(key=lambda x: x["created_at"], reverse=True)
        return acts[:10]

    async def _site_spending():
        """Site spending — 3 $group queries (not N×3)."""
        site_q = counted_sites({"company_id": cid})
        if sites:
            site_q["id"] = {"$in": sites}
        all_sites = await db.sites.find(site_q, {"_id": 0, "id": 1, "name": 1}).to_list(200)
        sm = {s["id"]: s["name"] for s in all_sites}
        site_ids_list = list(sm.keys())
        if not site_ids_list:
            return []

        bl_match = {**_q("bill_date"), "site_id": {"$in": site_ids_list}}
        ex_match = counting({"company_id": cid, "expense_date": {"$gte": fd, "$lte": td}, "site_id": {"$in": site_ids_list}})
        py_match = counting({"company_id": cid, "payment_date": {"$gte": fd, "$lte": td}, "site_id": {"$in": site_ids_list}})

        bl_grp, ex_grp, py_grp = await asyncio.gather(
            db.bills.aggregate([{"$match": bl_match}, {"$group": {"_id": "$site_id", "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(200),
            db.expenses.aggregate([{"$match": ex_match}, {"$group": {"_id": "$site_id", "t": {"$sum": "$amount"}}}]).to_list(200),
            db.payments.aggregate([{"$match": py_match}, {"$group": {"_id": "$site_id", "t": {"$sum": "$amount"}}}]).to_list(200),
        )
        bl_m = {r["_id"]: r["t"] for r in bl_grp}
        ex_m = {r["_id"]: r["t"] for r in ex_grp}
        py_m = {r["_id"]: r["t"] for r in py_grp}

        result = []
        for sid, sname in sm.items():
            b, e, p = bl_m.get(sid, 0), ex_m.get(sid, 0), py_m.get(sid, 0)
            if b > 0 or e > 0 or p > 0:
                result.append({"name": sname[:20], "bills": b, "expenses": e, "payments": p})
        result.sort(key=lambda x: x["bills"] + x["expenses"], reverse=True)
        return result

    async def _monthly_trend():
        """Monthly trend — 4 $group queries (not 12×4=48)."""
        bl_match = _q("bill_date")
        py_match = counting({"company_id": cid, "payment_date": {"$gte": fd, "$lte": td}})
        rc_match = {"company_id": cid, "receipt_date": {"$gte": fd, "$lte": td}}
        ex_match = counting({"company_id": cid, "expense_date": {"$gte": fd, "$lte": td}})
        if sites:
            for m in [bl_match, py_match, rc_match, ex_match]:
                m["site_id"] = {"$in": sites}

        def _month_group(date_field):
            return [
                {"$addFields": {"_ym": {"$substr": [f"${date_field}", 0, 7]}}},
                {"$group": {"_id": "$_ym", "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]} if "bill" in date_field else ("$net_amount" if "receipt" in date_field else "$amount")}}},
                {"$sort": {"_id": 1}},
            ]

        bl_grp, py_grp, rc_grp, ex_grp = await asyncio.gather(
            db.bills.aggregate([{"$match": bl_match}] + _month_group("bill_date")).to_list(24),
            db.payments.aggregate([{"$match": py_match}] + _month_group("payment_date")).to_list(24),
            db.govt_receipts.aggregate(counted([{"$match": rc_match}] + _month_group("receipt_date"))).to_list(24),
            db.expenses.aggregate([{"$match": ex_match}] + _month_group("expense_date")).to_list(24),
        )
        bl_m = {r["_id"]: r["t"] for r in bl_grp}
        py_m = {r["_id"]: r["t"] for r in py_grp}
        rc_m = {r["_id"]: r["t"] for r in rc_grp}
        ex_m = {r["_id"]: r["t"] for r in ex_grp}

        # Build monthly labels
        all_months = sorted(set(list(bl_m.keys()) + list(py_m.keys()) + list(rc_m.keys()) + list(ex_m.keys())))
        result = []
        for ym in all_months:
            try:
                dt = datetime.strptime(ym, "%Y-%m")
                label = dt.strftime("%b %y")
            except Exception:
                label = ym
            result.append({
                "month": label,
                "bills": bl_m.get(ym, 0),
                "payments": py_m.get(ym, 0),
                "receipts": rc_m.get(ym, 0),
                "expenses": ex_m.get(ym, 0),
            })
        return result

    async def _expense_categories():
        """Expense categories — 1 query."""
        ex_q = counting(_q("expense_date"))
        cats = await db.expenses.aggregate([
            {"$match": ex_q},
            {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        ]).to_list(50)
        return sorted(
            [{"name": c["_id"] or "Other", "value": c["total"], "count": c["count"]} for c in cats if c["total"] > 0],
            key=lambda x: x["value"], reverse=True
        )

    async def _party_distribution():
        """Party type distribution — 1 query."""
        bl_q = _q("bill_date")
        dist = await db.bills.aggregate([
            {"$match": bl_q},
            {"$group": {"_id": "$party_type", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}},
            {"$sort": {"total": -1, "_id": 1}},
        ]).to_list(10)
        return [{"name": (p["_id"] or "other").replace("_", " ").title(), "value": p["total"], "count": p["count"]} for p in dist]

    async def _top_parties():
        """Top 8 parties by bill amount — 2 queries."""
        bl_q = _q("bill_date")
        agg = await db.bills.aggregate([
            {"$match": bl_q},
            {"$group": {"_id": "$party_id", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}},
            {"$sort": {"total": -1, "_id": 1}},
            {"$limit": 8},
        ]).to_list(8)
        pids = [tp["_id"] for tp in agg if tp["_id"]]
        pm = {}
        if pids:
            pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": pids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)}
        return [{"id": tp["_id"], "name": pm.get(tp["_id"], "Unknown")[:18], "amount": tp["total"], "bills": tp["count"]} for tp in agg if tp["_id"]]

    # ── Execute ALL in parallel ──────────────────────────────────────────
    stats, activity, site_spend, monthly, exp_cats, party_dist, top_p = await asyncio.gather(
        _stats(),
        _recent_activity(),
        _site_spending(),
        _monthly_trend(),
        _expense_categories(),
        _party_distribution(),
        _top_parties(),
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    logger.info(f"PERF kpi_pack company={cid} elapsed_ms={elapsed_ms} sites={len(sites)} fd={fd} td={td}")

    result = {
        **stats,
        "activities": activity,
        "site_spending": site_spend,
        "monthly_trend": monthly,
        "expense_categories": exp_cats,
        "party_distribution": party_dist,
        "top_parties": top_p,
        "_perf": {"elapsed_ms": elapsed_ms, "query_budget": "~25"},
        "_cached": False,
    }

    await report_cache.set(ck, result, ttl=300)
    return result
