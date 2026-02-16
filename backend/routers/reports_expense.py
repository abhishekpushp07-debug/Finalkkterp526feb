"""
Expense Reports Router — CORRECTED: Total Company Expenses per site/project.
Combines: Supplier Bills (accrual) + Non-supplier Payments (cash) + Daily Kharch (entries).
NOT just daily kharch entries.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone
from collections import defaultdict

from deps import db, get_current_user
from profit_engine import calculate_profit, calculate_profit_by_site, get_payment_type_config
from cache import report_cache, cache_key

router = APIRouter(prefix="/api/expense-reports", tags=["Expense Reports"])


def _parse(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


async def _site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def _party_map(cid):
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(5000)
    return {p["id"]: p for p in parties}


def _safe_div(a, b):
    return round(a / b, 2) if b else 0


# ── 1. Total Expense Summary (ALL 3 sources) ──
@router.get("/summary")
async def expense_summary(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    checked: Optional[str] = None, user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    ck = cache_key("rpt:exp-summary", cid, sites=sites, df=date_from, dt=date_to, chk=checked)
    cached = await report_cache.get(ck)
    if cached:
        return cached
    s = _parse(sites)
    p = await calculate_profit(user["company_id"], site_ids=s or None, date_from=date_from, date_to=date_to, checked=checked or "all")
    site_data = await calculate_profit_by_site(user["company_id"], date_from=date_from, date_to=date_to, checked=checked or "all")
    if s:
        site_data = [sd for sd in site_data if sd["site_id"] in s]

    result = {
        "report_name": "Total Expense Summary",
        "summary": {
            "supplier_bills_accrual": p["expenses"]["supplier_bills"],
            "non_supplier_payments_cash": p["expenses"]["non_supplier_payments"],
            "daily_kharch": p["expenses"]["daily_kharch"],
            "total_expense": p["expenses"]["total"],
            "direct_cost": p["cost_breakdown"]["direct_cost"],
            "overhead": p["cost_breakdown"]["overhead"],
            "interest": p["cost_breakdown"]["interest"],
        },
        "by_site": [{"site": sd["site_name"], "supplier_bills": sd["supplier_bills"], "non_supplier_payments": sd["non_supplier_payments"], "daily_kharch": sd["daily_kharch"], "total": sd["total_expense"]} for sd in site_data if sd["total_expense"] > 0],
        "note": "Supplier expense = Bills (accrual). Others = Payments (cash). Daily Kharch = entries. Challans excluded."
    }
    await report_cache.set(ck, result, ttl=90)
    return result


# ── 2. Site-wise Expense Comparison ──
@router.get("/by-site")
async def expense_by_site(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    checked: Optional[str] = None, user: dict = Depends(get_current_user)
):
    site_data = await calculate_profit_by_site(user["company_id"], date_from=date_from, date_to=date_to, checked=checked or "all")
    total = sum(sd["total_expense"] for sd in site_data)
    data = [{"site": sd["site_name"], "supplier_bills": sd["supplier_bills"], "non_supplier_payments": sd["non_supplier_payments"], "daily_kharch": sd["daily_kharch"], "total": sd["total_expense"], "pct": _safe_div(sd["total_expense"] * 100, total)} for sd in site_data if sd["total_expense"] > 0]
    return {"report_name": "Site-wise Expense Comparison", "total": total, "data": sorted(data, key=lambda x: x["total"], reverse=True)}


# ── 3. Category-wise (Direct Cost vs Overhead vs Interest) ──
@router.get("/by-category")
async def expense_by_category(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    checked: Optional[str] = None, user: dict = Depends(get_current_user)
):
    s = _parse(sites)
    p = await calculate_profit(user["company_id"], site_ids=s or None, date_from=date_from, date_to=date_to, checked=checked or "all")
    total = p["expenses"]["total"]
    data = [
        {"category": "Supplier Bills (Material/Services)", "amount": p["expenses"]["supplier_bills"], "type": "accrual", "pct": _safe_div(p["expenses"]["supplier_bills"] * 100, total)},
        {"category": "Labour/Subcontractor Payments", "amount": 0, "type": "cash", "pct": 0},
        {"category": "Daily Kharch (Fuel/Travel/Petty)", "amount": p["expenses"]["daily_kharch"], "type": "entry", "pct": _safe_div(p["expenses"]["daily_kharch"] * 100, total)},
        {"category": "Overhead (Staff/Rent/Admin)", "amount": 0, "type": "cash", "pct": 0},
        {"category": "Interest", "amount": p["cost_breakdown"]["interest"], "type": "cash", "pct": _safe_div(p["cost_breakdown"]["interest"] * 100, total)},
    ]
    # Compute labour/subcontractor vs overhead from non-supplier payments
    direct_payments = p["cost_breakdown"]["direct_cost"] - p["expenses"]["supplier_bills"]
    overhead_payments = p["cost_breakdown"]["overhead"] - p["expenses"]["daily_kharch"]
    data[1]["amount"] = max(0, direct_payments)
    data[1]["pct"] = _safe_div(direct_payments * 100, total)
    data[3]["amount"] = max(0, overhead_payments)
    data[3]["pct"] = _safe_div(overhead_payments * 100, total)
    return {"report_name": "Expense by Category", "total": total, "data": [d for d in data if d["amount"] > 0]}


# ── 4. Monthly Expense Trend (ALL sources) ──
@router.get("/monthly-trend")
async def expense_monthly_trend(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    s = _parse(sites)
    # Get raw data for monthly bucketing
    bq = {"company_id": cid, "party_type": "supplier"}
    pq = {"company_id": cid, "payment_type": {"$ne": "supplier_payment"}}
    eq = {"company_id": cid}
    if s:
        bq["site_id"] = {"$in": s}
        pq["site_id"] = {"$in": s}
        eq["site_id"] = {"$in": s}
    if date_from:
        bq["bill_date"] = {"$gte": date_from}; pq["payment_date"] = {"$gte": date_from}; eq["expense_date"] = {"$gte": date_from}
    if date_to:
        bq.setdefault("bill_date", {})["$lte"] = date_to; pq.setdefault("payment_date", {})["$lte"] = date_to; eq.setdefault("expense_date", {})["$lte"] = date_to

    bills = await db.bills.find(bq, {"_id": 0, "bill_date": 1, "grand_total": 1, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find(pq, {"_id": 0, "payment_date": 1, "amount": 1}).to_list(10000)
    expenses = await db.expenses.find(eq, {"_id": 0, "expense_date": 1, "amount": 1}).to_list(10000)

    monthly = defaultdict(lambda: {"supplier_bills": 0, "payments": 0, "daily_kharch": 0, "total": 0})
    for b in bills:
        m = (b.get("bill_date") or "")[:7]
        if m:
            amt = b.get("grand_total", b.get("total_amount", 0))
            monthly[m]["supplier_bills"] += amt
            monthly[m]["total"] += amt
    for p in payments:
        m = (p.get("payment_date") or "")[:7]
        if m:
            monthly[m]["payments"] += p.get("amount", 0)
            monthly[m]["total"] += p.get("amount", 0)
    for e in expenses:
        m = (e.get("expense_date") or "")[:7]
        if m:
            monthly[m]["daily_kharch"] += e.get("amount", 0)
            monthly[m]["total"] += e.get("amount", 0)
    data = [{"month": k, **v} for k, v in sorted(monthly.items())]
    return {"report_name": "Monthly Expense Trend", "data": data}


# ── 5. Cash vs Accrual Split ──
@router.get("/cash-vs-accrual")
async def expense_cash_vs_accrual(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    checked: Optional[str] = None, user: dict = Depends(get_current_user)
):
    s = _parse(sites)
    p = await calculate_profit(user["company_id"], site_ids=s or None, date_from=date_from, date_to=date_to, checked=checked or "all")
    return {
        "report_name": "Cash vs Accrual Expense Split",
        "summary": {
            "accrual_supplier_bills": {"amount": p["expenses"]["supplier_bills"], "note": "Bills raised by suppliers (may not be paid yet)"},
            "cash_non_supplier_payments": {"amount": p["expenses"]["non_supplier_payments"], "note": "Actual payments to labour/subcon/staff/etc"},
            "cash_daily_kharch": {"amount": p["expenses"]["daily_kharch"], "note": "Fuel, travel, petty cash entries"},
            "total": p["expenses"]["total"],
        }
    }


# ── 6. Top Expenses ──
@router.get("/top-expenses")
async def top_expenses(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    limit: int = 30, user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    s = _parse(sites)
    pm = await _party_map(cid)
    sm = await _site_map(cid)
    items = []
    # Supplier bills
    bq = {"company_id": cid, "party_type": "supplier"}
    if s: bq["site_id"] = {"$in": s}
    if date_from: bq["bill_date"] = {"$gte": date_from}
    if date_to: bq.setdefault("bill_date", {})["$lte"] = date_to
    for b in await db.bills.find(bq, {"_id": 0}).sort("grand_total", -1).limit(limit).to_list(limit):
        items.append({"ref": b.get("bill_no"), "date": b.get("bill_date"), "source": "Supplier Bill", "party": pm.get(b.get("party_id"), {}).get("name", ""), "site": sm.get(b.get("site_id"), ""), "amount": b.get("grand_total", b.get("total_amount", 0))})
    # Non-supplier payments
    pq = {"company_id": cid, "payment_type": {"$ne": "supplier_payment"}}
    if s: pq["site_id"] = {"$in": s}
    if date_from: pq["payment_date"] = {"$gte": date_from}
    if date_to: pq.setdefault("payment_date", {})["$lte"] = date_to
    for p in await db.payments.find(pq, {"_id": 0}).sort("amount", -1).limit(limit).to_list(limit):
        items.append({"ref": p.get("payment_no"), "date": p.get("payment_date"), "source": p.get("payment_type", "").replace("_", " ").title(), "party": pm.get(p.get("party_id"), {}).get("name", ""), "site": sm.get(p.get("site_id"), ""), "amount": p.get("amount", 0)})
    # Daily kharch
    eq = {"company_id": cid}
    if s: eq["site_id"] = {"$in": s}
    if date_from: eq["expense_date"] = {"$gte": date_from}
    if date_to: eq.setdefault("expense_date", {})["$lte"] = date_to
    for e in await db.expenses.find(eq, {"_id": 0}).sort("amount", -1).limit(limit).to_list(limit):
        items.append({"ref": e.get("expense_no"), "date": e.get("expense_date"), "source": f"Daily Kharch ({e.get('category', '')})", "party": "", "site": sm.get(e.get("site_id"), ""), "amount": e.get("amount", 0)})
    items.sort(key=lambda x: x["amount"], reverse=True)
    return {"report_name": "Top Expenses (All Sources)", "data": items[:limit]}


# ── 7. Party-wise Expense ──
@router.get("/by-party")
async def expense_by_party(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    s = _parse(sites)
    pm = await _party_map(cid)
    by_party = defaultdict(lambda: {"name": "", "type": "", "bills": 0, "payments": 0, "total": 0})
    # Supplier bills
    bq = {"company_id": cid, "party_type": "supplier"}
    if s: bq["site_id"] = {"$in": s}
    if date_from: bq["bill_date"] = {"$gte": date_from}
    if date_to: bq.setdefault("bill_date", {})["$lte"] = date_to
    for b in await db.bills.find(bq, {"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1}).to_list(10000):
        pid = b.get("party_id", "")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["type"] = "Supplier"
        by_party[pid]["bills"] += b.get("grand_total", b.get("total_amount", 0))
        by_party[pid]["total"] += b.get("grand_total", b.get("total_amount", 0))
    # Non-supplier payments
    pq = {"company_id": cid, "payment_type": {"$ne": "supplier_payment"}}
    if s: pq["site_id"] = {"$in": s}
    if date_from: pq["payment_date"] = {"$gte": date_from}
    if date_to: pq.setdefault("payment_date", {})["$lte"] = date_to
    for p in await db.payments.find(pq, {"_id": 0, "party_id": 1, "amount": 1, "party_type": 1}).to_list(10000):
        pid = p.get("party_id", "")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["type"] = (p.get("party_type") or "other").replace("_", " ").title()
        by_party[pid]["payments"] += p.get("amount", 0)
        by_party[pid]["total"] += p.get("amount", 0)
    data = sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["total"], reverse=True)
    return {"report_name": "Party-wise Expense", "data": data}


# ── 8. Checking Status ──
@router.get("/checking-status")
async def expense_checking(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    s = _parse(sites)
    checked_bills = 0; unchecked_bills = 0; checked_pay = 0; unchecked_pay = 0
    bq = {"company_id": cid, "party_type": "supplier"}
    if s: bq["site_id"] = {"$in": s}
    if date_from: bq["bill_date"] = {"$gte": date_from}
    if date_to: bq.setdefault("bill_date", {})["$lte"] = date_to
    for b in await db.bills.find(bq, {"_id": 0, "grand_total": 1, "total_amount": 1, "checked_status": 1}).to_list(10000):
        amt = b.get("grand_total", b.get("total_amount", 0))
        if b.get("checked_status") == "checked": checked_bills += amt
        else: unchecked_bills += amt
    pq = {"company_id": cid, "payment_type": {"$ne": "supplier_payment"}}
    if s: pq["site_id"] = {"$in": s}
    if date_from: pq["payment_date"] = {"$gte": date_from}
    if date_to: pq.setdefault("payment_date", {})["$lte"] = date_to
    for p in await db.payments.find(pq, {"_id": 0, "amount": 1, "checked_status": 1}).to_list(10000):
        if p.get("checked_status") == "checked": checked_pay += p.get("amount", 0)
        else: unchecked_pay += p.get("amount", 0)
    return {
        "report_name": "Expense Verification Status",
        "summary": {
            "checked_supplier_bills": checked_bills, "unchecked_supplier_bills": unchecked_bills,
            "checked_payments": checked_pay, "unchecked_payments": unchecked_pay,
            "total_checked": checked_bills + checked_pay, "total_unchecked": unchecked_bills + unchecked_pay,
        }
    }


# ── 9. Daily Expense Report ──
@router.get("/daily")
async def expense_daily(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    s = _parse(sites)
    daily = defaultdict(lambda: {"supplier_bills": 0, "payments": 0, "daily_kharch": 0, "total": 0})
    bq = {"company_id": cid, "party_type": "supplier"}
    if s: bq["site_id"] = {"$in": s}
    if date_from: bq["bill_date"] = {"$gte": date_from}
    if date_to: bq.setdefault("bill_date", {})["$lte"] = date_to
    for b in await db.bills.find(bq, {"_id": 0, "bill_date": 1, "grand_total": 1, "total_amount": 1}).to_list(10000):
        d = (b.get("bill_date") or "")[:10]
        if d: daily[d]["supplier_bills"] += b.get("grand_total", b.get("total_amount", 0)); daily[d]["total"] += b.get("grand_total", b.get("total_amount", 0))
    pq = {"company_id": cid, "payment_type": {"$ne": "supplier_payment"}}
    if s: pq["site_id"] = {"$in": s}
    if date_from: pq["payment_date"] = {"$gte": date_from}
    if date_to: pq.setdefault("payment_date", {})["$lte"] = date_to
    for p in await db.payments.find(pq, {"_id": 0, "payment_date": 1, "amount": 1}).to_list(10000):
        d = (p.get("payment_date") or "")[:10]
        if d: daily[d]["payments"] += p.get("amount", 0); daily[d]["total"] += p.get("amount", 0)
    eq = {"company_id": cid}
    if s: eq["site_id"] = {"$in": s}
    if date_from: eq["expense_date"] = {"$gte": date_from}
    if date_to: eq.setdefault("expense_date", {})["$lte"] = date_to
    for e in await db.expenses.find(eq, {"_id": 0, "expense_date": 1, "amount": 1}).to_list(10000):
        d = (e.get("expense_date") or "")[:10]
        if d: daily[d]["daily_kharch"] += e.get("amount", 0); daily[d]["total"] += e.get("amount", 0)
    data = [{"date": k, **v} for k, v in sorted(daily.items(), reverse=True)]
    return {"report_name": "Daily Expense Report", "data": data[:90]}


# ── 10. Budget vs Actual ──
@router.get("/budget-vs-actual")
async def expense_budget(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    site_data = await calculate_profit_by_site(cid, date_from=date_from, date_to=date_to)
    projects = await db.projects.find({"company_id": cid}, {"_id": 0}).to_list(100)
    total_wo = sum(p.get("work_order_value", 0) for p in projects)
    total_exp = sum(sd["total_expense"] for sd in site_data)
    return {
        "report_name": "Expense Budget vs Actual",
        "summary": {"total_work_orders": total_wo, "total_expense": total_exp, "utilization_pct": _safe_div(total_exp * 100, total_wo)},
        "by_site": [{"site": sd["site_name"], "expense": sd["total_expense"], "supplier_bills": sd["supplier_bills"], "payments": sd["non_supplier_payments"], "daily_kharch": sd["daily_kharch"]} for sd in site_data if sd["total_expense"] > 0]
    }


# ── Catalog ──
@router.get("/catalog")
async def expense_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 10,
        "section_name": "Expense Reports (Total Company Expenses)",
        "reports": [
            {"id": 1, "name": "Total Expense Summary", "endpoint": "/summary", "description": "All expenses: Supplier Bills + Non-supplier Payments + Daily Kharch"},
            {"id": 2, "name": "Site-wise Comparison", "endpoint": "/by-site", "description": "Total expense per site across all sources"},
            {"id": 3, "name": "Category Breakdown", "endpoint": "/by-category", "description": "Direct Cost vs Overhead vs Interest split"},
            {"id": 4, "name": "Monthly Trend", "endpoint": "/monthly-trend", "description": "Month-over-month expense trend (all sources)"},
            {"id": 5, "name": "Cash vs Accrual Split", "endpoint": "/cash-vs-accrual", "description": "Supplier bills (accrual) vs Payments (cash) vs Daily Kharch"},
            {"id": 6, "name": "Top Expenses", "endpoint": "/top-expenses", "description": "Largest expenses across all sources"},
            {"id": 7, "name": "Party-wise Expense", "endpoint": "/by-party", "description": "Expenses grouped by party (suppliers + others)"},
            {"id": 8, "name": "Verification Status", "endpoint": "/checking-status", "description": "Checked vs unchecked expense transactions"},
            {"id": 9, "name": "Daily Report", "endpoint": "/daily", "description": "Day-by-day expense register (all sources)"},
            {"id": 10, "name": "Budget vs Actual", "endpoint": "/budget-vs-actual", "description": "Expense against project work order values"},
        ]
    }
