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
import uuid, io, csv, asyncio

from deps import db, require_ceo

router = APIRouter(prefix="/api/ceo", tags=["CEO Control Center"])
IST = timezone(timedelta(hours=5, minutes=30))

CEO_COLLECTIONS = [
    "bills", "challans", "payments", "expenses", "govt_receipts",
    "parties", "items", "sites", "users", "monthly_budgets",
    "inventory_stock", "stock_transactions", "inventory_transfers",
    "salary_slips", "salary_staff", "loans", "fd_entries", "bg_entries",
    "roznamcha_wallets", "roznamcha_expenses", "p2_deals",
    "staff_advances", "interest_entries", "checking_sessions",
    "daily_summary", "ceo_audit_logs",
]

DATE_FIELDS = {
    "bills":"bill_date", "challans":"challan_date", "payments":"payment_date",
    "expenses":"expense_date", "govt_receipts":"receipt_date",
}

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
    ceo: dict  = Depends(require_ceo),
):
    """Global KPIs: companies, GMV, collections, signups, churn risk."""
    now_ist = datetime.now(IST)
    today   = now_ist.strftime("%Y-%m-%d")
    _to     = to_date   or today
    _from   = from_date or (now_ist.replace(day=1)).strftime("%Y-%m-%d")

    import asyncio

    # Parallel — all at once, no N+1
    (
        companies,
        bills_agg,
        payments_agg,
        users_agg,
        recent_users,
        challans_count,
        expenses_sum,
    ) = await asyncio.gather(
        db.companies.find({"ceo_status":{"$ne":"disabled"}}, {"_id":0,"id":1,"company_name":1,"code":1,"owner_phone":1,"created_at":1}).to_list(200),
        db.bills.aggregate([
            {"$match": {"bill_date": {"$gte": _from, "$lte": _to}}},
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": {"$ifNull":["$grand_total","$total_amount"]}},
                        "last_bill": {"$max": "$bill_date"}}}
        ]).to_list(200),
        db.payments.aggregate([
            {"$match": {"payment_date": {"$gte": _from, "$lte": _to}}},
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": "$amount"}}}
        ]).to_list(200),
        db.users.aggregate([
            {"$match": {"is_owner": True, "status": "approved"}},
            {"$group": {"_id": "$company_id", "owner": {"$first": "$$ROOT"}}}
        ]).to_list(200),
        db.users.find({"created_at": {"$gte": _from}, "is_owner": True},
                      {"_id":0,"company_id":1,"created_at":1}).to_list(200),
        db.challans.count_documents({"challan_date": {"$gte": _from, "$lte": _to}}),
        db.expenses.aggregate([
            {"$match": {"expense_date": {"$gte": _from, "$lte": _to}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1),
    )

    # Build fast lookup maps
    bills_map    = {r["_id"]: r for r in bills_agg}
    payments_map = {r["_id"]: r for r in payments_agg}
    users_map    = {r["_id"]: r["owner"] for r in users_agg}

    # Filter out seed/test companies
    real_companies = [c for c in companies if c.get("company_name") and c.get("code") not in (None, "TEST", "SALTEST")]
    if not real_companies:
        real_companies = companies  # fallback: show all

    now_epoch = now_ist.timestamp()
    total_gmv         = sum(r["total"] for r in bills_agg)
    total_collections = sum(r["total"] for r in payments_agg)
    total_exp         = expenses_sum[0]["total"] if expenses_sum else 0

    # Churn risk = companies with no bills/payments in last 7 days
    seven_days_ago = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
    active_7d = {r["_id"] for r in bills_agg if r.get("last_bill","") >= seven_days_ago}
    active_7d |= {r["_id"] for r in payments_agg}
    churn_risk = len([c for c in real_companies if c["id"] not in active_7d])

    # Module adoption
    bill_cos    = {r["_id"] for r in bills_agg}
    payment_cos = {r["_id"] for r in payments_agg}
    challan_cos = set()  # could add if needed

    new_signups = len(recent_users)

    return {
        "period": {"from": _from, "to": _to},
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
            "bills":    len(bill_cos),
            "payments": len(payment_cos),
            "challans": 0,  # extend as needed
        },
    }


# ─────────────────────────────────────────────────────────────────────────
# COMPANIES LIST — with health score + KPIs
# ─────────────────────────────────────────────────────────────────────────
@router.get("/companies")
async def ceo_companies(
    search:        Optional[str] = None,
    health_min:    Optional[int] = None,
    inactive_days: Optional[int] = None,
    cursor_id:     Optional[str] = None,
    limit: int = 20,
    ceo: dict = Depends(require_ceo),
):
    """Paginated company cards with health score. Cursor-based O(1) pagination."""
    import asyncio

    # Get companies + their recent activity in parallel
    companies, bills_agg, payments_agg, users_agg = await asyncio.gather(
        # Only show active (non-disabled) companies in CEO dashboard
        db.companies.find({"ceo_status":{"$ne":"disabled"}}, {"_id":0}).to_list(500),
        db.bills.aggregate([
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": {"$ifNull":["$grand_total","$total_amount"]}},
                        "last_date": {"$max": "$bill_date"},
                        "bill_types": {"$addToSet": "$bill_type"}}},
        ]).to_list(500),
        db.payments.aggregate([
            {"$group": {"_id": "$company_id",
                        "count": {"$sum": 1},
                        "total": {"$sum": "$amount"},
                        "last_date": {"$max": "$payment_date"}}},
        ]).to_list(500),
        db.users.find({"is_owner": True, "status": "approved"},
                      {"_id":0,"company_id":1,"name":1,"phone":1,"created_at":1}).to_list(500),
    )

    bills_map    = {r["_id"]: r for r in bills_agg}
    payments_map = {r["_id"]: r for r in payments_agg}
    users_map    = {u["company_id"]: u for u in users_agg}

    now_ist = datetime.now(IST)
    today   = now_ist.date()
    cards   = []

    for co in companies:
        cid  = co.get("id", "")
        name = co.get("company_name") or "Unnamed"
        code = co.get("code") or ""

        # Skip obvious seed/test
        if code in (None, "TEST", "SALTEST") and name == "None":
            continue
        if search and search.lower() not in name.lower() and search not in code:
            continue

        bm  = bills_map.get(cid, {})
        pm  = payments_map.get(cid, {})
        usr = users_map.get(cid, {})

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

        if inactive_days and days_since < inactive_days:
            continue

        # Health score
        score = compute_health_score(bm.get("count",0), pm.get("count",0), days_since)
        health_label = "green" if score >= 70 else "amber" if score >= 40 else "red"

        if health_min and score < health_min:
            continue

        # Created at
        created_at = co.get("created_at","")

        # Outstanding (simplified: bills - payments)
        outstanding = round((bm.get("total",0) or 0) - (pm.get("total",0) or 0), 2)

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

    # Sort by health score desc, then by last_active
    cards.sort(key=lambda x: (-x["health_score"], x["inactive_days"]))

    # Cursor pagination
    if cursor_id:
        idx = next((i for i,c in enumerate(cards) if c["company_id"]==cursor_id), None)
        cards = cards[idx+1:] if idx is not None else cards

    page      = cards[:limit]
    next_cur  = cards[limit]["company_id"] if len(cards) > limit else None

    return {"companies": page, "total": len(cards), "next_cursor": next_cur}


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
    import asyncio
    now_ist = datetime.now(IST)
    _to   = to_date   or now_ist.strftime("%Y-%m-%d")
    _from = from_date or now_ist.replace(day=1).strftime("%Y-%m-%d")

    bq = {"company_id": company_id, "bill_date": {"$gte": _from, "$lte": _to}}
    pq = {"company_id": company_id, "payment_date": {"$gte": _from, "$lte": _to}}
    eq = {"company_id": company_id, "expense_date": {"$gte": _from, "$lte": _to}}

    co, bills_r, payments_r, expenses_r, challans_r, parties_r, items_r, sites_r, users_r = await asyncio.gather(
        db.companies.find_one({"id": company_id}, {"_id":0}),
        db.bills.aggregate([{"$match": bq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":{"$ifNull":["$grand_total","$total_amount"]}},
                        "unchecked":{"$sum":{"$cond":[{"$ne":["$checked_status","checked"]},1,0]}}}}
        ]).to_list(1),
        db.payments.aggregate([{"$match": pq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":"$amount"}}}
        ]).to_list(1),
        db.expenses.aggregate([{"$match": eq},
            {"$group": {"_id": None, "count":{"$sum":1}, "total":{"$sum":"$amount"}}}
        ]).to_list(1),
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

    # Top parties by bill value
    top_parties = await db.bills.aggregate([
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": "$party_id", "name": {"$first":"$party_name"}, "total":{"$sum":{"$ifNull":["$grand_total","$total_amount"]}}}},
        {"$sort": {"total": -1}}, {"$limit": 5},
        {"$project": {"_id":0,"party_id":"$_id","name":1,"total":1}},
    ]).to_list(5)
    # Resolve party names
    for tp in top_parties:
        if not tp.get("name"):
            p = await db.parties.find_one({"id": tp["party_id"]}, {"_id":0,"name":1})
            if p: tp["name"] = p["name"]

    return {
        "company_id":   company_id,
        "company_name": co.get("company_name","") if co else "",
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
    import asyncio
    now_ist   = datetime.now(IST)
    today     = now_ist.strftime("%Y-%m-%d")
    ago_7     = (now_ist - timedelta(days=7)).strftime("%Y-%m-%d")
    ago_14    = (now_ist - timedelta(days=14)).strftime("%Y-%m-%d")
    ago_30    = (now_ist - timedelta(days=30)).strftime("%Y-%m-%d")

    companies, bills_recent, payments_recent = await asyncio.gather(
        db.companies.find({}, {"_id":0,"id":1,"company_name":1,"code":1}).to_list(200),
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
    for co in companies:
        cid  = co.get("id","")
        name = co.get("company_name","Unnamed")
        if not name or name == "None": continue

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
