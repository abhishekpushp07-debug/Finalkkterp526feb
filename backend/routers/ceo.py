"""
CEO Control Center API — /api/ceo/*
Only accessible with is_ceo=True JWT claim (phone 9971803250 + code 5524).
C0: Read + Safe Writes. C1: Drilldowns + Export + Lifecycle Actions.
Zero touch to existing collections logic.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
import io
import csv
import asyncio

from deps import db, require_ceo
from rejected_rule import counted
import emergency_lock

# Owner rule (plan 12 Dec, Phase 2): a company under Emergency Lock shows only its name in the CEO panel: no figures, no lists.
HIDDEN = {"figures_hidden": True}


async def hidden(company_id: str) -> bool:
    return await emergency_lock.is_locked(company_id)

router = APIRouter(prefix="/api/ceo", tags=["CEO Control Center"])
IST = timezone(timedelta(hours=5, minutes=30))

CEO_COLLECTIONS = [
    "bills", "challans", "payments", "expenses", "govt_receipts",
    "parties", "items", "sites", "users", "monthly_budgets",
    "inventory_stock", "stock_transactions", "inventory_transfers",
    "salary_slips", "salary_staff", "loans", "fd_entries", "bg_entries",
    "roznamcha_wallets", "roznamcha_expenses", "p2_deals",
    "staff_advances", "interest_entries", "checking_sessions",
    "daily_summary", "ceo_audit_logs", "wallet_access", "user_pins",
]

def _ist_now() -> str:
    return datetime.now(IST).isoformat()

async def _write_audit(action: str, company_id: str, ceo_name: str,
                       before: dict = None, after: dict = None, meta: dict = None):
    await db.ceo_audit_logs.insert_one({
        "id": str(uuid.uuid4()), "ts": _ist_now(),
        "actor": ceo_name, "actor_role": "ceo",
        "action": action, "company_id": company_id,
        "before": before or {}, "after": after or {},
        "meta": meta or {},
    })

# ── Health score formula ──────────────────────────────────────────────────
def compute_health_score(bills_count: int, payments_count: int, last_active_days: int) -> int:
    """
    usage_score   = min(bills_count + payments_count, 50) / 50 × 40
    activity_score= max(0, 30 - last_active_days) / 30 × 40
    data_quality  = 20 (base, reduced by issues)
    """
    usage    = min((bills_count + payments_count) / 50.0, 1.0) * 40
    activity = max(0, (30 - last_active_days) / 30.0) * 40
    quality  = 20
    return min(100, int(usage + activity + quality))


# ─────────────────────────────────────────────────────────────────────────
# CEO OVERVIEW — Global KPIs
# ─────────────────────────────────────────────────────────────────────────
@router.get("/overview")
async def ceo_overview(
    from_date: Optional[str] = None,
    to_date:   Optional[str] = None,
    segment:   Optional[str] = None,   # C2: all|healthy|atrisk|critical|inactive_7d|inactive_30d
    ceo: dict  = Depends(require_ceo),
):
    """Global KPIs with optional date range + company segment filter."""
    now_ist = datetime.now(IST)
    today   = now_ist.strftime("%Y-%m-%d")
    _to     = to_date   or today
    _from   = from_date or (now_ist.replace(day=1)).strftime("%Y-%m-%d")


    # C2: Segment filter — filter companies by health/activity before KPI aggregation
    all_companies = await db.companies.find(
        {"ceo_status": {"$not": {"$in": ["disabled","archived"]}}},
        {"_id":0,"id":1,"company_name":1}
    ).to_list(500)

    # Compute activity map for segment filtering
    seven_ago  = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
    thirty_ago = (now_ist - timedelta(days=30)).strftime("%Y-%m-%d")
    all_bills_recent = await db.bills.aggregate([
        {"$group": {"_id":"$company_id","last":{"$max":"$bill_date"},"count":{"$sum":1},"total":{"$sum":{"$ifNull":["$grand_total","$total_amount"]}}}}
    ]).to_list(500)
    all_pmts_recent = await db.payments.aggregate([
        {"$group": {"_id":"$company_id","last":{"$max":"$payment_date"},"pmt_total":{"$sum":"$amount"}}}
    ]).to_list(500)
    bills_map = {r["_id"]:r for r in all_bills_recent}
    pmts_map  = {r["_id"]:r for r in all_pmts_recent}

    # Apply segment filter
    if segment and segment != "all":
        filtered_ids = set()
        for co in all_companies:
            cid  = co["id"]
            bm   = bills_map.get(cid, {})
            last = bm.get("last", "")
            bc   = bm.get("count", 0)
            pm   = pmts_map.get(cid, {})
            score = compute_health_score(bc, pm.get("count",0) if hasattr(pm,"get") else 0, 999 if not last else max(0,(now_ist.date()-__import__('datetime').date.fromisoformat(last[:10])).days))
            if segment == "healthy"     and score >= 70: filtered_ids.add(cid)
            if segment == "atrisk"      and 40 <= score < 70: filtered_ids.add(cid)
            if segment == "critical"    and score < 40:  filtered_ids.add(cid)
            if segment == "inactive_7d" and last < seven_ago:  filtered_ids.add(cid)
            if segment == "inactive_30d"and last < thirty_ago: filtered_ids.add(cid)
    else:
        filtered_ids = {co["id"] for co in all_companies}

    # Build bill/payment match scoped to segment + date
    def _seg_match(date_field: str):
        q = {date_field: {"$gte": _from, "$lte": _to}}
        if segment and segment != "all":
            q["company_id"] = {"$in": list(filtered_ids)}
        return q

    closed = await emergency_lock.locked_ids()

    def open_match(date_field: str):   # R-BUG-368: only the locked companies leave the total (disabled / archived ones stay, like bills)
        q = _seg_match(date_field)
        if closed:
            q["company_id"] = {**q.get("company_id", {}), "$nin": list(closed)}
        return q

    # Parallel KPI aggregation (date + segment scoped)
    (
        companies,
        bills_agg,
        payments_agg,
        users_agg,
        recent_users,
        challans_agg,
        expenses_sum,
        govt_receipts_agg,
        salary_agg,
        ledger_agg,
    ) = await asyncio.gather(
        db.companies.find({"ceo_status":{"$ne":"disabled"}}, {"_id":0,"id":1,"name":1,"company_name":1,"code":1,"owner_phone":1,"created_at":1}).to_list(200),
        db.bills.aggregate(counted([
            {"$match": _seg_match("bill_date")},
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": {"$ifNull":["$grand_total","$total_amount"]}},
                        "last_bill": {"$max": "$bill_date"}}}
        ])).to_list(200),
        db.payments.aggregate(counted([
            {"$match": _seg_match("payment_date")},
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": "$amount"}}}
        ])).to_list(200),
        db.users.aggregate([
            {"$match": {"is_owner": True, "status": "approved"}},
            {"$group": {"_id": "$company_id", "owner": {"$first": "$$ROOT"}}}
        ]).to_list(200),
        db.users.find({"created_at": {"$gte": _from}, "is_owner": True},
                      {"_id":0,"company_id":1,"created_at":1}).to_list(200),
        db.challans.aggregate([
            {"$match": _seg_match("challan_date")},
            {"$group": {"_id": "$company_id", "count": {"$sum": 1}}}
        ]).to_list(200),
        db.expenses.aggregate(counted([
            {"$match": open_match("expense_date")},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ])).to_list(1),
        db.govt_receipts.aggregate(counted([
            {"$group": {"_id": "$company_id", "count": {"$sum": 1}}}
        ])).to_list(200),
        db.salary_slips.aggregate([
            {"$group": {"_id": "$company_id", "count": {"$sum": 1}}}
        ]).to_list(200),
        db.ledgers.aggregate([
            {"$group": {"_id": "$company_id", "count": {"$sum": 1}}}
        ]).to_list(200),
    )

    bills_agg, payments_agg, challans_agg, govt_receipts_agg, salary_agg, ledger_agg = (
        [r for r in rows if r["_id"] not in closed] for rows in (bills_agg, payments_agg, challans_agg, govt_receipts_agg, salary_agg, ledger_agg))

    # Build fast lookup maps
    bills_map    = {r["_id"]: r for r in bills_agg}

    # Filter out seed/test companies
    real_companies = [c for c in companies if (c.get("name") or c.get("company_name")) and c.get("code") not in (None, "TEST", "SALTEST")]
    if not real_companies:
        real_companies = companies  # fallback: show all

    total_gmv         = sum(r["total"] for r in bills_agg)
    total_collections = sum(r["total"] for r in payments_agg)
    total_exp         = expenses_sum[0]["total"] if expenses_sum else 0

    # Churn risk = companies with no bills/payments in last 7 days
    seven_days_ago = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
    active_7d = {r["_id"] for r in bills_agg if r.get("last_bill","") >= seven_days_ago}
    active_7d |= {r["_id"] for r in payments_agg}
    churn_risk = len([c for c in real_companies if c["id"] not in active_7d and c["id"] not in closed])

    # Module adoption — companies using each module
    bill_cos       = {r["_id"] for r in bills_agg}
    payment_cos    = {r["_id"] for r in payments_agg}
    challan_cos    = {r["_id"] for r in challans_agg}
    govt_rec_cos   = {r["_id"] for r in govt_receipts_agg}
    salary_cos     = {r["_id"] for r in salary_agg}
    ledger_cos     = {r["_id"] for r in ledger_agg}

    new_signups = len(recent_users)
    challans_count = sum(r.get("count",0) for r in challans_agg)

    return {
        "period": {"from": _from, "to": _to},
        "segment": segment or "all",
        "kpis": {
            "total_companies":  len(real_companies),
            "active_7d":        len(active_7d),
            "new_signups_mtd":  new_signups,
            "total_gmv_mtd":    round(total_gmv, 2),
            "total_collections_mtd": round(total_collections, 2),
            "total_expenses_mtd": round(total_exp, 2),
            "net_position":     round(total_collections - total_gmv, 2),
            "churn_risk_count": churn_risk,
            "challans_mtd":     challans_count,
        },
        "module_adoption": {
            "bills":        len(bill_cos),
            "payments":     len(payment_cos),
            "challans":     len(challan_cos),
            "govt_receipts":len(govt_rec_cos),
            "salary":       len(salary_cos),
            "ledger":       len(ledger_cos),
        },
    }


# ─────────────────────────────────────────────────────────────────────────
# COMPANIES LIST — with health score + KPIs
# ─────────────────────────────────────────────────────────────────────────
@router.get("/companies")
async def ceo_companies(
    search:        Optional[str] = None,
    health_min:    Optional[int] = None,
    health_max:    Optional[int] = None,      # NEW: upper bound for health score
    inactive_days: Optional[int] = None,
    active_within_days: Optional[int] = None, # NEW: only companies active in last N days
    outstanding_min: Optional[float] = None,  # NEW: min outstanding amount
    outstanding_max: Optional[float] = None,  # NEW: max outstanding amount
    module_filter: Optional[str] = None,      # NEW: filter by module usage (bills,payments,challans)
    created_after: Optional[str] = None,      # NEW: companies created after date
    created_before: Optional[str] = None,     # NEW: companies created before date
    sort_by: Optional[str] = None,            # NEW: health_score|outstanding|last_activity|created_at
    sort_order: Optional[str] = None,         # NEW: asc|desc
    status_filter: Optional[str] = None,      # C1: active|disabled|archived|all
    cursor_id:     Optional[str] = None,
    limit: int = 20,
    ceo: dict = Depends(require_ceo),
):
    """
    Paginated company cards with advanced filtering.
    - status_filter: active|disabled|archived|all (default: active)
    - health_min/max: filter by health score range (0-100)
    - inactive_days: only companies inactive for > N days
    - active_within_days: only companies active in last N days
    - outstanding_min/max: filter by outstanding amount range
    - module_filter: comma-separated (bills,payments,challans) - companies using these modules
    - sort_by: health_score|outstanding|last_activity|created_at
    """
    # Default to active only (CEO sees real companies, not test/disabled)
    _status = status_filter or "active"

    base_q: dict = {}
    if _status == "active":
        base_q["ceo_status"] = {"$not": {"$in": ["disabled","archived"]}}
    elif _status == "disabled":
        base_q["ceo_status"] = "disabled"
    elif _status == "archived":
        base_q["ceo_status"] = "archived"
    # "all" = no filter

    # Get companies + their recent activity in parallel
    companies, bills_agg, payments_agg, users_agg, challans_agg = await asyncio.gather(
        db.companies.find(base_q, {"_id":0}).to_list(500),
        db.bills.aggregate(counted([
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": {"$ifNull":["$grand_total","$total_amount"]}},
                        "last_date": {"$max": "$bill_date"},
                        "bill_types": {"$addToSet": "$bill_type"}}},
        ])).to_list(500),
        db.payments.aggregate(counted([
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": "$amount"},
                        "last_date": {"$max": "$payment_date"}}},
        ])).to_list(500),
        db.users.find({"is_owner": True, "status": "approved"},
                      {"_id":0,"company_id":1,"name":1,"phone":1,"created_at":1}).to_list(500),
        db.challans.aggregate([
            {"$group": {"_id": "$company_id", "count": {"$sum": 1}}}
        ]).to_list(500),
    )

    bills_map    = {r["_id"]: r for r in bills_agg}
    payments_map = {r["_id"]: r for r in payments_agg}
    users_map    = {u["company_id"]: u for u in users_agg}
    challans_map = {r["_id"]: r.get("count", 0) for r in challans_agg}

    # Parse module filter
    module_filters = set((module_filter or "").lower().split(",")) if module_filter else set()
    module_filters.discard("")

    now_ist = datetime.now(IST)
    today   = now_ist.date()
    cards   = []
    closed  = await emergency_lock.locked_ids()

    for co in companies:
        cid  = co.get("id", "")
        name = co.get("name") or co.get("company_name") or "Unnamed"   # signup stores the company's name in "name"
        code = co.get("code") or ""

        # Skip obvious seed/test
        if code in (None, "TEST", "SALTEST") and name == "None":
            continue
        if search and search.lower() not in name.lower() and search not in code:
            continue
        if cid in closed:
            cards.append({"company_id": cid, "company_name": name, "company_code": code, "owner_name": "", "owner_phone": "", "created_at": "",
                          "health_score": 0, "health_label": "", "last_active": None, "inactive_days": 0, "total_bills": 0, "bills_value": 0,
                          "total_payments": 0, "payments_value": 0, "outstanding": 0, **HIDDEN})
            continue

        bm  = bills_map.get(cid, {})
        pm  = payments_map.get(cid, {})
        usr = users_map.get(cid, {})
        challan_count = challans_map.get(cid, 0)

        # Last active
        last_dates = [d for d in [bm.get("last_date"), pm.get("last_date")] if d]
        last_active = max(last_dates) if last_dates else None
        if last_active:
            try:
                la_date     = datetime.strptime(last_active[:10], "%Y-%m-%d").date()
                days_since  = (today - la_date).days
            except Exception:
                days_since = 999
        else:
            days_since = 999

        # Inactive days filter (only inactive for > N days)
        if inactive_days and days_since < inactive_days:
            continue

        # Active within days filter (only active in last N days)
        if active_within_days and days_since > active_within_days:
            continue

        # Health score
        score = compute_health_score(bm.get("count",0), pm.get("count",0), days_since)
        health_label = "green" if score >= 70 else "amber" if score >= 40 else "red"

        # Health score range filter
        if health_min and score < health_min:
            continue
        if health_max and score > health_max:
            continue

        # Created at filter
        created_at = co.get("created_at","")
        if created_after and created_at and created_at < created_after:
            continue
        if created_before and created_at and created_at > created_before:
            continue

        # Outstanding (simplified: bills - payments)
        outstanding = round((bm.get("total",0) or 0) - (pm.get("total",0) or 0), 2)

        # Outstanding range filter
        if outstanding_min is not None and outstanding < outstanding_min:
            continue
        if outstanding_max is not None and outstanding > outstanding_max:
            continue

        # Module usage filter
        if module_filters:
            has_bills = bm.get("count", 0) > 0
            has_payments = pm.get("count", 0) > 0
            has_challans = challan_count > 0
            
            skip = False
            for mf in module_filters:
                if mf == "bills" and not has_bills:
                    skip = True; break
                elif mf == "payments" and not has_payments:
                    skip = True; break
                elif mf == "challans" and not has_challans:
                    skip = True; break
            if skip:
                continue

        cards.append({
            "company_id":    cid,
            "company_name":  name,
            "company_code":  code,
            "owner_name":    usr.get("name",""),
            "owner_phone":   co.get("owner_phone") or usr.get("phone",""),
            "created_at":    created_at,
            "health_score":  score,
            "health_label":  health_label,
            "last_active":   last_active,
            "inactive_days": days_since,
            "total_bills":   bm.get("count",0),
            "bills_value":   round(bm.get("total",0) or 0, 2),
            "total_payments":pm.get("count",0),
            "payments_value":round(pm.get("total",0) or 0, 2),
            "outstanding":   outstanding,
        })

    # Dynamic sorting
    sort_key = sort_by or "health_score"
    reverse = (sort_order or "desc").lower() != "asc"
    
    if sort_key == "health_score":
        cards.sort(key=lambda x: (x["health_score"], -x["inactive_days"]), reverse=reverse)
    elif sort_key == "outstanding":
        cards.sort(key=lambda x: abs(x["outstanding"]), reverse=reverse)
    elif sort_key == "last_activity":
        cards.sort(key=lambda x: x.get("last_active") or "", reverse=reverse)
    elif sort_key == "created_at":
        cards.sort(key=lambda x: x.get("created_at") or "", reverse=reverse)
    elif sort_key == "bills":
        cards.sort(key=lambda x: x.get("bills_value", 0), reverse=reverse)
    elif sort_key == "payments":
        cards.sort(key=lambda x: x.get("payments_value", 0), reverse=reverse)
    else:
        # Default: health score desc, then by inactive days
        cards.sort(key=lambda x: (-x["health_score"], x["inactive_days"]))

    # Cursor pagination
    if cursor_id:
        idx = next((i for i,c in enumerate(cards) if c["company_id"]==cursor_id), None)
        cards = cards[idx+1:] if idx is not None else cards

    page      = cards[:limit]
    next_cur  = cards[limit]["company_id"] if len(cards) > limit else None

    return {
        "companies": page,
        "total": len(cards),
        "next_cursor": next_cur,
        "status_filter": _status,
        "filters_applied": {
            "search": search,
            "health_min": health_min,
            "health_max": health_max,
            "inactive_days": inactive_days,
            "active_within_days": active_within_days,
            "outstanding_min": outstanding_min,
            "outstanding_max": outstanding_max,
            "module_filter": module_filter,
            "sort_by": sort_key,
            "sort_order": "desc" if reverse else "asc",
        }
    }


# ─────────────────────────────────────────────────────────────────────────
# COMPANY 360 — Detailed KPIs
# ─────────────────────────────────────────────────────────────────────────
@router.get("/company/{company_id}/kpis")
async def ceo_company_kpis(
    company_id: str,
    from_date: Optional[str] = None,
    to_date:   Optional[str] = None,
    ceo: dict  = Depends(require_ceo),
):
    """Per-company KPI snapshot — fast, parallel, no to_list(10k+)."""
    now_ist = datetime.now(IST)
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    if await hidden(company_id):
        co = await db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1, "company_name": 1, "code": 1, "ceo_status": 1}) or {}
        return {"company_id": company_id, "company_name": co.get("name") or co.get("company_name") or "", "company_code": co.get("code") or "",
                "company_status": co.get("ceo_status") or "active", "period": {"from": _from, "to": _to}, "financials": {}, "masters": {},
                "top_parties": [], **HIDDEN}

    bq = {"company_id": company_id, "bill_date": {"$gte": _from, "$lte": _to}}
    pq = {"company_id": company_id, "payment_date": {"$gte": _from, "$lte": _to}}
    eq = {"company_id": company_id, "expense_date": {"$gte": _from, "$lte": _to}}

    co, bills_r, payments_r, expenses_r, challans_r, parties_r, items_r, sites_r, users_r = await asyncio.gather(
        db.companies.find_one({"id": company_id}, {"_id":0}),
        db.bills.aggregate(counted([{"$match": bq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":{"$ifNull":["$grand_total","$total_amount"]}},
                        "unchecked":{"$sum":{"$cond":[{"$ne":["$checked_status","checked"]},1,0]}}}}
        ])).to_list(1),
        db.payments.aggregate(counted([{"$match": pq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":"$amount"}}}
        ])).to_list(1),
        db.expenses.aggregate(counted([{"$match": eq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":"$amount"}}}
        ])).to_list(1),
        db.challans.count_documents({"company_id": company_id, "challan_date": {"$gte": _from, "$lte": _to}}),
        db.parties.count_documents({"company_id": company_id}),
        db.items.count_documents({"company_id": company_id}),
        db.sites.find({"company_id": company_id}, {"_id":0,"id":1,"name":1,"is_office":1}).to_list(50),
        db.users.count_documents({"company_id": company_id, "status": "approved"}),
    )

    bills    = bills_r[0]    if bills_r    else {}
    payments = payments_r[0] if payments_r else {}
    expenses = expenses_r[0] if expenses_r else {}

    outstanding = round((bills.get("total",0) or 0) - (payments.get("total",0) or 0), 2)

    # Top parties by bill value — BATCH lookup (N+1 fix)
    top_parties = await db.bills.aggregate(counted([
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": "$party_id", "name": {"$first":"$party_name"}, "total":{"$sum":{"$ifNull":["$grand_total","$total_amount"]}}}},
        {"$sort": {"total": -1}}, {"$limit": 5},
        {"$project": {"_id":0,"party_id":"$_id","name":1,"total":1}},
    ])).to_list(5)
    top_parties = [{"party_id": tp.get("party_id"), "name": tp.get("name"), "total": tp.get("total", 0)} for tp in top_parties]

    # Batch-resolve missing party names via single $in query (NOT per-item find_one)
    missing_ids = [tp["party_id"] for tp in top_parties if not tp.get("name") and tp.get("party_id")]
    if missing_ids:
        party_map = {p["id"]: p["name"] for p in
                     await db.parties.find({"id": {"$in": missing_ids}}, {"_id":0,"id":1,"name":1}).to_list(20)}
        for tp in top_parties:
            if not tp.get("name") and tp.get("party_id") in party_map:
                tp["name"] = party_map[tp["party_id"]]

    return {
        "company_id":   company_id,
        "company_name": (co.get("name") or co.get("company_name") or "") if co else "",
        "period":       {"from": _from, "to": _to},
        "financials": {
            "bills_count":    bills.get("count",0),
            "bills_value":    round(bills.get("total",0) or 0, 2),
            "bills_unchecked":bills.get("unchecked",0),
            "payments_count": payments.get("count",0),
            "payments_value": round(payments.get("total",0) or 0, 2),
            "expenses_count": expenses.get("count",0),
            "expenses_value": round(expenses.get("total",0) or 0, 2),
            "challans_count": challans_r,
            "outstanding":    outstanding,
        },
        "masters": {
            "parties": parties_r,
            "items":   items_r,
            "sites":   len(sites_r),
            "users":   users_r,
            "sites_list": [{"id":s["id"],"name":s["name"],"is_office":s.get("is_office")} for s in sites_r],
        },
        "top_parties": top_parties,
    }


@router.get("/company/{company_id}/activity")
async def ceo_company_activity(
    company_id: str,
    limit: int = 20,
    ceo: dict   = Depends(require_ceo),
):
    """Recent activity timeline for a company."""
    if await hidden(company_id):
        return {"activities": [], **HIDDEN}
    activities = []
    for coll, date_field, label, amount_field in [
        ("bills",    "bill_date",    "Bill",    "grand_total"),
        ("payments", "payment_date", "Payment", "amount"),
        ("challans", "challan_date", "Challan", "grand_total"),
        ("expenses", "expense_date", "Expense", "amount"),
    ]:
        docs = await db[coll].find(
            {"company_id": company_id},
            {"_id":0,"id":1, date_field:1, amount_field:1, "checked_status":1,
             "bill_no":1,"payment_no":1,"challan_no":1,"expense_no":1,"party_name":1}
        ).sort(date_field, -1).limit(limit).to_list(limit)
        for d in docs:
            ref = d.get("bill_no") or d.get("payment_no") or d.get("challan_no") or d.get("expense_no") or d.get("id","?")[:8]
            activities.append({
                "type":    label,
                "date":    d.get(date_field,""),
                "ref":     ref,
                "amount":  round(d.get(amount_field, 0) or 0, 2),
                "status":  d.get("checked_status",""),
                "party":   d.get("party_name",""),
            })
    activities.sort(key=lambda x: x["date"], reverse=True)
    return {"activities": activities[:limit]}


# ─────────────────────────────────────────────────────────────────────────
# ALERTS — Churn risks, stuck onboarding, data issues
# ─────────────────────────────────────────────────────────────────────────
@router.get("/alerts")
async def ceo_alerts(
    severity: Optional[str] = None,  # low|medium|high|critical
    limit: int = 50,
    ceo: dict = Depends(require_ceo),
):
    """Auto-generated alerts from company activity patterns."""
    now_ist   = datetime.now(IST)
    today     = now_ist.strftime("%Y-%m-%d")
    ago_7     = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
    ago_14    = (now_ist - timedelta(days=14)).strftime("%Y-%m-%d")

    companies, bills_recent, payments_recent = await asyncio.gather(
        db.companies.find({}, {"_id":0,"id":1,"name":1,"company_name":1,"code":1}).to_list(200),
        db.bills.aggregate([
            {"$match": {"bill_date": {"$gte": ago_7}}},
            {"$group": {"_id": "$company_id", "count": {"$sum":1}}}
        ]).to_list(200),
        db.payments.aggregate([
            {"$match": {"payment_date": {"$gte": ago_7}}},
            {"$group": {"_id": "$company_id", "count": {"$sum":1}}}
        ]).to_list(200),
    )

    active_7d  = {r["_id"] for r in bills_recent} | {r["_id"] for r in payments_recent}
    all_bills  = await db.bills.aggregate([
        {"$group": {"_id":"$company_id","last":{"$max":"$bill_date"},"count":{"$sum":1}}}
    ]).to_list(200)
    bills_map = {r["_id"]:r for r in all_bills}

    alerts = []
    # Step 17 audit: a failed or missing night job is a platform alert (owner of the jobs = CEO panel).
    from routers.cron_jobs import CRON_JOBS
    since = (now_ist - timedelta(days=3)).strftime("%Y-%m-%d")
    for run in await db.cron_runs.find({"day": {"$gte": since}, "status": "failed"}, {"_id": 0}).to_list(50):
        alerts.append({"company_id": None, "company_name": "Platform", "type": "night_job_failed", "severity": "critical",
                       "message": f"{run['job']} failed on {run['day']}: {run.get('error', '')}", "created_at": run["day"]})
    yesterday = (now_ist - timedelta(days=1)).strftime("%Y-%m-%d")
    for job in CRON_JOBS.values():
        if not await db.cron_runs.find_one({"job": job, "status": "succeeded", "day": {"$gte": yesterday}}, {"_id": 1}):
            alerts.append({"company_id": None, "company_name": "Platform", "type": "night_job_missing", "severity": "high",
                           "message": f"{job} has not finished successfully since {yesterday}", "created_at": today})
    closed = await emergency_lock.locked_ids()   # a locked company gives no activity alert (its figures are not shown)
    for co in companies:
        cid  = co.get("id","")
        name = co.get("name") or co.get("company_name") or "Unnamed"
        if not name or name == "None" or cid in closed: continue

        bm = bills_map.get(cid, {})
        last_bill = bm.get("last","")
        bill_count = bm.get("count",0)

        # Churn risk — 14 days inactive
        if cid not in active_7d and last_bill and last_bill < ago_14:
            days_inactive = (now_ist.date() - datetime.strptime(last_bill[:10],"%Y-%m-%d").date()).days
            alerts.append({
                "company_id": cid, "company_name": name,
                "type": "churn_risk",
                "severity": "high" if days_inactive > 30 else "medium",
                "message": f"Inactive for {days_inactive} days (last bill: {last_bill[:10]})",
                "created_at": today,
            })

        # Stuck onboarding — signed up but 0 bills
        if bill_count == 0:
            alerts.append({
                "company_id": cid, "company_name": name,
                "type": "onboarding_stuck",
                "severity": "medium",
                "message": "No bills created yet — onboarding incomplete",
                "created_at": today,
            })

    if severity:
        alerts = [a for a in alerts if a["severity"] == severity]

    alerts.sort(key=lambda x: {"critical":4,"high":3,"medium":2,"low":1}.get(x["severity"],0), reverse=True)
    return {"alerts": alerts[:limit], "total": len(alerts)}


# ─────────────────────────────────────────────────────────────────────────
# SAFE WRITE — Tags, Notes, Status
# ─────────────────────────────────────────────────────────────────────────
class CeoCompanyUpdate(BaseModel):
    tags:   Optional[List[str]] = None
    notes:  Optional[str]       = None
    status: Optional[str]       = None  # active|disabled|archived
    plan:   Optional[str]       = None  # free|starter|pro

@router.patch("/company/{company_id}")
async def ceo_update_company(
    company_id: str,
    body: CeoCompanyUpdate,
    ceo: dict = Depends(require_ceo),
):
    """Safe write — only tags, notes, status, plan. Audit-logged. No data destructive."""
    allowed_status = {"active", "disabled", "archived", None}
    if body.status and body.status not in allowed_status:
        raise HTTPException(400, f"status must be one of {allowed_status}")

    update = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if body.tags   is not None: update["ceo_tags"]   = body.tags
    if body.notes  is not None: update["ceo_notes"]  = body.notes
    if body.status is not None: update["ceo_status"] = body.status
    if body.plan   is not None: update["ceo_plan"]   = body.plan

    result = await db.companies.update_one({"id": company_id}, {"$set": update})
    if result.matched_count == 0:
        # Try creating a profile record
        await db.ceo_company_profiles.update_one(
            {"company_id": company_id},
            {"$set": {**update, "company_id": company_id}},
            upsert=True
        )

    # Audit log (CEO action)
    await db.ceo_audit_logs.insert_one({
        "id": str(uuid.uuid4()),
        "ceo_user": ceo.get("name","CEO"),
        "action": "company_update",
        "company_id": company_id,
        "changes": update,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    return {"message": "Company updated", "company_id": company_id}


# ═══════════════════════════════════════════════════════════════════════════
# C1: COMPANY DRILLDOWNS (READ-ONLY)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/company/{company_id}/bills")
async def ceo_company_bills(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    limit: int = 50, cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
    ceo: dict = Depends(require_ceo),
):
    """CEO read-only bills drilldown for a company. Cursor paginated."""
    if await hidden(company_id):
        return {"bills": [], "next_cursor": {}, "total": 0, **HIDDEN}
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    q = {"company_id": company_id, "bill_date": {"$gte": _from, "$lte": _to}}
    if cursor_date and cursor_id:
        q["$or"] = [{"bill_date": {"$lt": cursor_date}},
                    {"bill_date": cursor_date, "_id": {"$lt": cursor_id}}]
        skip = 0
    else:
        skip = 0
    total = await db.bills.count_documents({"company_id": company_id,
                                            "bill_date": {"$gte": _from, "$lte": _to}})
    bills = await db.bills.find(q, {"_id": 1, "id":1, "bill_no":1, "bill_date":1,
                                    "party_name":1, "site_name":1, "grand_total":1,
                                    "total_amount":1, "checked_status":1, "bill_type":1}
    ).sort([("bill_date",-1),("_id",-1)]).skip(skip).limit(limit).to_list(limit)
    next_cursor = {}
    if bills:
        last = bills[-1]; raw_id = last.get("_id")
        next_cursor = {"cursor_date": last.get("bill_date",""), "cursor_id": str(raw_id) if raw_id else ""}
    for b in bills: b.pop("_id", None)
    return {"bills": bills, "total": total, "next_cursor": next_cursor,
            "period": {"from": _from, "to": _to}}


@router.get("/company/{company_id}/payments")
async def ceo_company_payments(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    limit: int = 50, ceo: dict = Depends(require_ceo),
):
    """CEO read-only payments drilldown."""
    if await hidden(company_id):
        return {"payments": [], "total": 0, **HIDDEN}
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    q = {"company_id": company_id, "payment_date": {"$gte": _from, "$lte": _to}}
    total = await db.payments.count_documents(q)
    payments = await db.payments.find(q, {"_id":0,"id":1,"payment_no":1,"payment_date":1,
                                          "party_name":1,"site_name":1,"amount":1,
                                          "is_cash":1,"checked_status":1,"payment_type":1}
    ).sort("payment_date",-1).limit(limit).to_list(limit)
    return {"payments": payments, "total": total, "period": {"from": _from, "to": _to}}


@router.get("/company/{company_id}/challans")
async def ceo_company_challans(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    limit: int = 50, ceo: dict = Depends(require_ceo),
):
    """CEO read-only challans drilldown."""
    if await hidden(company_id):
        return {"challans": [], "total": 0, **HIDDEN}
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    q = {"company_id": company_id, "challan_date": {"$gte": _from, "$lte": _to}}
    total = await db.challans.count_documents(q)
    challans = await db.challans.find(q, {"_id":0,"id":1,"challan_no":1,"company_challan_no":1,"vehicle_no":1,"challan_date":1,
                                          "party_name":1,"site_name":1,"grand_total":1,
                                          "total_amount":1,"challan_type":1}
    ).sort("challan_date",-1).limit(limit).to_list(limit)
    return {"challans": challans, "total": total, "period": {"from": _from, "to": _to}}


@router.get("/company/{company_id}/expenses")
async def ceo_company_expenses(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    limit: int = 50, ceo: dict = Depends(require_ceo),
):
    """CEO read-only expenses drilldown."""
    if await hidden(company_id):
        return {"expenses": [], "total": 0, **HIDDEN}
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    q = {"company_id": company_id, "expense_date": {"$gte": _from, "$lte": _to}}
    total = await db.expenses.count_documents(q)
    expenses = await db.expenses.find(q, {"_id":0,"id":1,"expense_no":1,"expense_date":1,
                                          "description":1,"category":1,"site_name":1,"amount":1}
    ).sort("expense_date",-1).limit(limit).to_list(limit)
    return {"expenses": expenses, "total": total, "period": {"from": _from, "to": _to}}


@router.get("/company/{company_id}/govt-receipts")
async def ceo_company_govt_receipts(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    limit: int = 50, ceo: dict = Depends(require_ceo),
):
    """CEO read-only govt receipts drilldown."""
    if await hidden(company_id):
        return {"receipts": [], "total": 0, **HIDDEN}
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    q = {"company_id": company_id, "receipt_date": {"$gte": _from, "$lte": _to}}
    total = await db.govt_receipts.count_documents(q)
    receipts = await db.govt_receipts.find(q, {"_id":0,"id":1,"receipt_no":1,"receipt_date":1,
                                                "description":1,"site_name":1,"amount":1,
                                                "receipt_type":1}
    ).sort("receipt_date",-1).limit(limit).to_list(limit)
    return {"receipts": receipts, "total": total, "period": {"from": _from, "to": _to}}


@router.get("/company/{company_id}/audit-log")
async def ceo_company_audit_log(
    company_id: str,
    limit: int = 50,
    ceo: dict = Depends(require_ceo),
):
    """CEO audit trail for a specific company."""
    if await hidden(company_id):   # R-BUG-364: a locked company shows its name only, no lists
        return {"logs": [], "total": 0, "company_id": company_id, **HIDDEN}
    logs = await db.ceo_audit_logs.find(
        {"company_id": company_id}, {"_id":0}
    ).sort("ts",-1).limit(limit).to_list(limit)
    return {"logs": logs, "total": len(logs), "company_id": company_id}


@router.get("/company/{company_id}/export/bills")
async def ceo_export_bills(
    company_id: str,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    ceo: dict = Depends(require_ceo),
):
    """CEO CSV export of all bills for a company (read-only)."""
    if await hidden(company_id):
        raise HTTPException(403, "Is company ke figures abhi nahi dikhte")
    now_ist = datetime.now(IST)
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    bills = await db.bills.find(
        {"company_id": company_id, "bill_date": {"$gte": _from, "$lte": _to}},
        {"_id":0,"bill_no":1,"bill_date":1,"party_name":1,"site_name":1,
         "grand_total":1,"total_amount":1,"checked_status":1,"bill_type":1,"remarks":1}
    ).sort("bill_date",-1).to_list(None)

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["bill_no","bill_date","party_name","site_name",
                                                  "grand_total","total_amount","checked_status","bill_type","remarks"])
    writer.writeheader()
    for b in bills: writer.writerow({k: b.get(k,"") for k in writer.fieldnames})
    output.seek(0)

    await _write_audit("export_bills", company_id, ceo.get("name","CEO"),
                       meta={"from": _from, "to": _to, "rows": len(bills)})
    return StreamingResponse(io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=bills_{company_id[:8]}_{_from}_{_to}.csv"})


# ═══════════════════════════════════════════════════════════════════════════
# C1: COMPANY LIFECYCLE ACTIONS (SAFE WRITE + AUDIT)
# ═══════════════════════════════════════════════════════════════════════════

class ActionRequest(BaseModel):
    reason:  Optional[str] = None
    confirm: Optional[str] = None   # typed confirmation for destructive actions


@router.post("/company/{company_id}/revoke-sessions")
async def ceo_revoke_sessions(
    company_id: str,
    body: ActionRequest,
    ceo: dict = Depends(require_ceo),
):
    """Force revoke all sessions for a company. Users will need to re-login."""
    result = await db.companies.update_one(
        {"id": company_id},
        {"$inc": {"session_version": 1}, "$set": {"sessions_revoked_at": _ist_now()}}
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Company not found")

    await _write_audit("sessions_revoke", company_id, ceo.get("name","CEO"),
                       meta={"reason": body.reason or "CEO revoked sessions"})
    return {"message": "All sessions revoked", "company_id": company_id,
            "action": "Users must re-login", "audit": "logged"}


@router.post("/company/{company_id}/reset-owner-pin")
async def ceo_reset_owner_pin(company_id: str, body: ActionRequest, ceo: dict = Depends(require_ceo)):
    """Owner lost the sign-in PIN: clear it so the owner makes a new one at the next sign-in. Only this panel can do it."""
    if not (body.reason or "").strip():
        raise HTTPException(400, "Reason is required")
    owners = await db.users.find({"company_id": company_id, "is_owner": True},
                                 {"_id": 0, "id": 1, "name": 1, "company_id": 1}).to_list(10)
    if not owners:
        raise HTTPException(404, "Company owner not found")
    import user_pin
    from deps import create_audit_log
    for owner in owners:
        await user_pin.reset(owner, ceo["user_id"], "ceo")
        await create_audit_log(company_id, "user_pin", owner["id"], "reset", ceo["user_id"], ceo.get("name", "SitePe CEO"),
                               after_data={"person": owner.get("name", ""), "event": "Owner sign-in PIN reset from the SitePe CEO panel"})
    names = [o.get("name", "") for o in owners]
    await _write_audit("owner_pin_reset", company_id, ceo.get("name", "CEO"), after={"owners": names}, meta={"reason": body.reason})
    return {"message": "Owner PIN reset. The owner creates a new PIN at the next sign-in.", "owners": names, "audit": "logged"}


@router.post("/company/{company_id}/disable")
async def ceo_disable_company(company_id: str, body: ActionRequest,
                               ceo: dict = Depends(require_ceo)):
    """Soft-disable: company cannot login, data preserved. Reversible."""
    co = await db.companies.find_one({"id": company_id}, {"_id":0})
    if not co: raise HTTPException(404, "Company not found")
    before = {"ceo_status": co.get("ceo_status","active")}
    await db.companies.update_one({"id": company_id},
        {"$set": {"ceo_status":"disabled","ceo_disabled_at":_ist_now(),
                  "ceo_disabled_reason": body.reason or "CEO disabled"}})
    await _write_audit("company_disable", company_id, ceo.get("name","CEO"),
                       before=before, after={"ceo_status":"disabled"}, meta={"reason":body.reason})
    return {"status":"disabled","company_id":company_id,"reversible":True,"audit":"logged"}


@router.post("/company/{company_id}/enable")
async def ceo_enable_company(company_id: str, body: ActionRequest,
                              ceo: dict = Depends(require_ceo)):
    """Re-enable a previously disabled company."""
    co = await db.companies.find_one({"id": company_id}, {"_id":0})
    if not co: raise HTTPException(404, "Company not found")
    before = {"ceo_status": co.get("ceo_status","disabled")}
    await db.companies.update_one({"id": company_id},
        {"$unset":{"ceo_status":"","ceo_disabled_at":"","ceo_disabled_reason":"","ceo_archive_date":""},
         "$set": {"ceo_enabled_at": _ist_now()}})
    await _write_audit("company_enable", company_id, ceo.get("name","CEO"),
                       before=before, after={"ceo_status":"active"})
    return {"status":"enabled","company_id":company_id}


@router.post("/company/{company_id}/archive")
async def ceo_archive_company(company_id: str, body: ActionRequest,
                               ceo: dict = Depends(require_ceo)):
    """Archive company: disabled + auto-delete scheduled after 90 days.
    Data is fully preserved until deletion date."""
    co = await db.companies.find_one({"id": company_id}, {"_id":0})
    if not co: raise HTTPException(404, "Company not found")
    delete_at = (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()
    before = {"ceo_status": co.get("ceo_status","active")}
    await db.companies.update_one({"id": company_id},
        {"$set": {"ceo_status":"archived", "ceo_archived_at":_ist_now(),
                  "ceo_auto_delete_at": delete_at,
                  "ceo_archive_reason": body.reason or "CEO archived"}})
    await _write_audit("company_archive", company_id, ceo.get("name","CEO"),
                       before=before,
                       after={"ceo_status":"archived","auto_delete_at":delete_at},
                       meta={"reason":body.reason,"auto_delete_days":90})
    return {"status":"archived","auto_delete_at":delete_at,
            "message":"Data preserved for 90 days then auto-deleted","audit":"logged"}


@router.post("/company/{company_id}/delete")
async def ceo_delete_company(company_id: str, body: ActionRequest,
                              ceo: dict = Depends(require_ceo)):
    """HARD DELETE all company data. Requires typed confirmation.
    Confirmation: body.confirm must equal "DELETE {company_id[:8]}"
    This action is IRREVERSIBLE. Audit log written before deletion.
    """
    co = await db.companies.find_one({"id": company_id}, {"_id":0})
    if not co: raise HTTPException(404, "Company not found")

    # Typed confirmation gate
    required_confirm = f"DELETE {company_id[:8]}"
    if not body.confirm or body.confirm.strip() != required_confirm:
        raise HTTPException(400,
            f"Confirmation required. Type exactly: {required_confirm}")

    # Count all data before deletion (for audit)
    counts = {}
    for coll in CEO_COLLECTIONS:
        try:
            n = await db[coll].count_documents({"company_id": company_id})
            if n > 0: counts[coll] = n
        except Exception:
            pass

    # Write audit BEFORE deletion (cannot write after)
    await _write_audit("company_hard_delete", company_id, ceo.get("name","CEO"),
                       before={"company": co, "data_counts": counts},
                       after={"deleted": True},
                       meta={"reason": body.reason, "confirmed": body.confirm,
                             "total_docs_deleted": sum(counts.values())})

    # Delete all data across all collections
    for coll in CEO_COLLECTIONS:
        try:
            await db[coll].delete_many({"company_id": company_id})
        except Exception:
            pass
    # Finally delete the company record
    await db.companies.delete_one({"id": company_id})

    return {
        "status": "deleted",
        "company_id": company_id,
        "collections_cleaned": list(counts.keys()),
        "docs_deleted": sum(counts.values()),
        "audit": "written_before_deletion",
        "irreversible": True,
    }


# ═══════════════════════════════════════════════════════════════════════════
# C1: AUDIT LOG VIEWER
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/audit-log")
async def ceo_audit_log(
    company_id: Optional[str] = None,
    limit: int = 50,
    ceo: dict = Depends(require_ceo),
):
    """CEO audit trail: every admin action with before/after."""
    closed = await emergency_lock.locked_ids()   # R-BUG-364: never a locked company's rows
    if company_id and company_id in closed:
        return {"logs": [], "total": 0, **HIDDEN}
    q = {"company_id": company_id} if company_id else ({"company_id": {"$nin": list(closed)}} if closed else {})
    logs = await db.ceo_audit_logs.find(q, {"_id":0}).sort("ts",-1).limit(limit).to_list(limit)
    return {"logs": logs, "total": len(logs)}


# ═══════════════════════════════════════════════════════════════════════════
# C1: COMPANIES LIST FILTERS (active/disabled/archived)
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# C2: BROADCAST MESSAGES — styled, targeted, audited
# ═══════════════════════════════════════════════════════════════════════════

BROADCAST_TYPES  = {"announcement", "offer", "warning", "tip", "maintenance"}
BROADCAST_TARGETS= {"all", "healthy", "atrisk", "critical", "inactive_7d", "inactive_30d", "specific"}

class BroadcastCreate(BaseModel):
    title:      str
    message:    str
    type:       str = "announcement"    # announcement|offer|warning|tip|maintenance
    target:     str = "all"             # all|healthy|atrisk|critical|inactive_7d|inactive_30d|specific
    company_ids: Optional[List[str]] = None   # only when target=specific
    cta_label:  Optional[str] = None
    cta_url:    Optional[str] = None
    expires_at: Optional[str] = None
    emoji:      Optional[str] = None


@router.post("/broadcasts")
async def ceo_create_broadcast(body: BroadcastCreate, ceo: dict = Depends(require_ceo)):
    """
    Create + send a styled broadcast to targeted companies.
    Stored in ceo_broadcasts collection. Companies read it via /api/ceo/broadcasts/inbox/{id}.
    Fully audited.
    """
    if body.type not in BROADCAST_TYPES:
        raise HTTPException(400, f"type must be one of: {BROADCAST_TYPES}")
    if body.target not in BROADCAST_TARGETS:
        raise HTTPException(400, f"target must be one of: {BROADCAST_TARGETS}")
    if body.target == "specific" and not body.company_ids:
        raise HTTPException(400, "company_ids required when target=specific")

    # Compute recipient list
    if body.target == "specific":
        recipients = body.company_ids or []
    elif body.target == "all":
        cos = await db.companies.find({"ceo_status":{"$nin":["disabled","archived"]}},
                                      {"_id":0,"id":1}).to_list(500)
        recipients = [c["id"] for c in cos]
    else:
        # Health/activity-based targeting — same logic as segment filter
        now_ist = datetime.now(IST)
        seven_ago  = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
        thirty_ago = (now_ist - timedelta(days=30)).strftime("%Y-%m-%d")
        cos = await db.companies.find({"ceo_status":{"$nin":["disabled","archived"]}},
                                      {"_id":0,"id":1}).to_list(500)
        bills_map = {r["_id"]:r for r in await db.bills.aggregate([
            {"$group":{"_id":"$company_id","last":{"$max":"$bill_date"},"count":{"$sum":1}}}
        ]).to_list(500)}
        pmts_map = {r["_id"]:r for r in await db.payments.aggregate([
            {"$group":{"_id":"$company_id","count":{"$sum":1}}}
        ]).to_list(500)}
        recipients = []
        for co in cos:
            cid = co["id"]
            bm  = bills_map.get(cid,{}); last = bm.get("last",""); bc = bm.get("count",0)
            pm  = pmts_map.get(cid,{})
            days_since = max(0, (now_ist.date() - __import__('datetime').date.fromisoformat(last[:10])).days) if last else 999
            score = compute_health_score(bc, pm.get("count",0), days_since)
            if body.target == "healthy"      and score >= 70:          recipients.append(cid)
            if body.target == "atrisk"       and 40 <= score < 70:     recipients.append(cid)
            if body.target == "critical"     and score < 40:            recipients.append(cid)
            if body.target == "inactive_7d"  and last < seven_ago:      recipients.append(cid)
            if body.target == "inactive_30d" and last < thirty_ago:     recipients.append(cid)

    broadcast_id = str(uuid.uuid4())
    doc = {
        "id":          broadcast_id,
        "title":       body.title,
        "message":     body.message,
        "type":        body.type,
        "target":      body.target,
        "emoji":       body.emoji or ("📢" if body.type=="announcement" else "🎁" if body.type=="offer" else "⚠️" if body.type=="warning" else "💡"),
        "cta_label":   body.cta_label,
        "cta_url":     body.cta_url,
        "expires_at":  body.expires_at,
        "recipients":  recipients,
        "recipient_count": len(recipients),
        "created_at":  _ist_now(),
        "created_by":  ceo.get("name","CEO"),
        "read_by":     [],
    }
    await db.ceo_broadcasts.insert_one(doc)
    doc.pop("_id", None)
    await _write_audit("broadcast_create", "ALL", ceo.get("name","CEO"),
                       meta={"broadcast_id": broadcast_id, "title": body.title,
                             "type": body.type, "target": body.target,
                             "recipient_count": len(recipients)})
    return {"message": "Broadcast sent", "broadcast_id": broadcast_id,
            "recipient_count": len(recipients), "recipients_sample": recipients[:3]}


@router.get("/broadcasts")
async def ceo_list_broadcasts(
    limit: int = 20,
    ceo: dict = Depends(require_ceo),
):
    """List all CEO broadcasts."""
    broadcasts = await db.ceo_broadcasts.find({}, {"_id":0}).sort("created_at",-1).limit(limit).to_list(limit)
    return {"broadcasts": broadcasts, "total": len(broadcasts)}


@router.get("/broadcasts/inbox/{company_id}")
async def ceo_broadcast_inbox(company_id: str, ceo: dict = Depends(require_ceo)):
    """Get broadcasts sent to a specific company (for Company 360 view)."""
    broadcasts = await db.ceo_broadcasts.find(
        {"$or": [{"recipients": company_id}, {"target": "all"}]},
        {"_id":0,"id":1,"title":1,"message":1,"type":1,"emoji":1,"created_at":1,"cta_label":1,"cta_url":1}
    ).sort("created_at",-1).limit(10).to_list(10)
    return {"broadcasts": broadcasts, "company_id": company_id}


@router.delete("/broadcasts/{broadcast_id}")
async def ceo_delete_broadcast(broadcast_id: str, ceo: dict = Depends(require_ceo)):
    """Delete a broadcast. Audited."""
    bc = await db.ceo_broadcasts.find_one({"id": broadcast_id}, {"_id":0})
    if not bc: raise HTTPException(404, "Broadcast not found")
    await db.ceo_broadcasts.delete_one({"id": broadcast_id})
    await _write_audit("broadcast_delete", "ALL", ceo.get("name","CEO"),
                       before={"title": bc.get("title"), "type": bc.get("type")})
    return {"message": "Broadcast deleted", "broadcast_id": broadcast_id}


# ═══════════════════════════════════════════════════════════════════════════
# REPORT MIGRATION MONITORING (Shadow Mode)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/reports/shadow-metrics")
async def ceo_shadow_metrics(ceo: dict = Depends(require_ceo)):
    """Get shadow mode metrics for report migration monitoring."""
    try:
        from report_shadow import get_shadow_metrics
        metrics = get_shadow_metrics()
        
        # Summary stats
        total_runs = sum(m.get("runs", 0) for m in metrics.values())
        total_matches = sum(m.get("matches", 0) for m in metrics.values())
        total_mismatches = sum(m.get("mismatches", 0) for m in metrics.values())
        gate_ready = [k for k, v in metrics.items() if v.get("gate_ready")]
        
        return {
            "summary": {
                "total_runs": total_runs,
                "total_matches": total_matches,
                "total_mismatches": total_mismatches,
                "overall_match_rate": f"{round(total_matches/max(1,total_runs)*100)}%",
                "reports_gate_ready": len(gate_ready),
                "gate_ready_list": gate_ready,
            },
            "by_report": metrics,
        }
    except Exception as e:
        return {"error": str(e), "summary": {}, "by_report": {}}


class SpeedSwitchIn(BaseModel):
    state: str


@router.get("/speed-switch")
async def ceo_speed_switch(ceo: dict = Depends(require_ceo)):
    """Plan 10 Dec: the after-save speed bundle — state, the quiet check so far, the shared store's measured distance."""
    import prewarm
    import shared_state
    import speed_rollout
    from deps import raw_db
    return {**await speed_rollout.snapshot(raw_db), "shared_store": shared_state.status(), "keep_ready": dict(prewarm.stats)}


@router.post("/speed-switch")
async def ceo_set_speed_switch(body: SpeedSwitchIn, ceo: dict = Depends(require_ceo)):
    """Super admin, no restart: DISABLED / SHADOW (fresh check) / CANARY (test companies) / ENABLED (only after the check passed)."""
    import speed_rollout
    from deps import raw_db
    if body.state not in speed_rollout.STATES:
        raise HTTPException(400, "Galat switch")
    if await speed_rollout.set_state(raw_db, body.state, f"super admin ({ceo.get('name')})") is None:
        raise HTTPException(409, "Abhi sab par chalu nahi ho sakta: 3 din, 200 milaan aur 0 paisa farak pehle poore hone chahiye")
    return await speed_rollout.snapshot(raw_db)


@router.get("/reports/feature-flags")
async def ceo_feature_flags(ceo: dict = Depends(require_ceo)):
    """Get all feature flag states for audit/monitoring."""
    try:
        from feature_flags import get_flag_status
        flags = get_flag_status()
        
        # Group by state
        by_state = {}
        for flag, info in flags.items():
            state = info.get("state", "DISABLED")
            by_state.setdefault(state, []).append({"flag": flag, **info})
        
        return {
            "total_flags": len(flags),
            "by_state": by_state,
            "all_flags": flags,
        }
    except Exception as e:
        return {"error": str(e), "total_flags": 0, "by_state": {}, "all_flags": {}}

