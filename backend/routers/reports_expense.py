"""
Expense Reports Router - 10 Dynamic Filterable Expense Reports
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/expense-reports", tags=["Expense Reports"])


def parse_multi(val: Optional[str]) -> list:
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def apply_multi(query: dict, field: str, values: list):
    if values:
        query[field] = {"$in": values}


def apply_date_range(query: dict, field: str, df: Optional[str], dt: Optional[str]):
    if df:
        query[field] = {"$gte": df}
    if dt:
        query.setdefault(field, {})["$lte"] = dt


async def _site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def _party_map(cid):
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)
    return {p["id"]: p["name"] for p in parties}


def _safe_div(a, b):
    return round(a / b, 2) if b else 0


# ── 1. Expense Summary ──

@router.get("/summary")
async def expense_summary(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)
    total = sum(e.get("amount", 0) for e in expenses)
    cash_total = sum(e.get("amount", 0) for e in expenses if e.get("is_cash"))
    bank_total = total - cash_total

    by_category = defaultdict(lambda: {"count": 0, "amount": 0})
    for e in expenses:
        cat = e.get("category", "Uncategorized")
        by_category[cat]["count"] += 1
        by_category[cat]["amount"] += e.get("amount", 0)

    by_site = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for e in expenses:
        sid = e.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += e.get("amount", 0)

    return {
        "report_name": "Expense Summary",
        "summary": {"total_expenses": len(expenses), "total_amount": total, "avg_expense": _safe_div(total, len(expenses)), "cash": cash_total, "bank": bank_total},
        "by_category": sorted([{"category": k, **v} for k, v in by_category.items()], key=lambda x: x["amount"], reverse=True),
        "by_site": sorted([{"site_id": k, **v} for k, v in by_site.items()], key=lambda x: x["amount"], reverse=True),
    }


# ── 2. Category-wise Expense Breakdown ──

@router.get("/by-category")
async def expense_by_category(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    total = sum(e.get("amount", 0) for e in expenses)

    by_cat = defaultdict(lambda: {"count": 0, "amount": 0, "cash": 0, "bank": 0})
    for e in expenses:
        cat = e.get("category", "Uncategorized")
        by_cat[cat]["count"] += 1
        by_cat[cat]["amount"] += e.get("amount", 0)
        if e.get("is_cash"):
            by_cat[cat]["cash"] += e.get("amount", 0)
        else:
            by_cat[cat]["bank"] += e.get("amount", 0)

    data = sorted([{"category": k, **v, "pct": _safe_div(v["amount"] * 100, total)} for k, v in by_cat.items()], key=lambda x: x["amount"], reverse=True)
    return {"report_name": "Category-wise Expense Breakdown", "total": total, "data": data}


# ── 3. Site-wise Expense Comparison ──

@router.get("/by-site")
async def expense_by_site(
    categories: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)
    total = sum(e.get("amount", 0) for e in expenses)

    by_site = defaultdict(lambda: {"name": "", "count": 0, "amount": 0, "categories": set()})
    for e in expenses:
        sid = e.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += e.get("amount", 0)
        by_site[sid]["categories"].add(e.get("category", ""))

    data = sorted([{"site_id": k, "name": v["name"], "count": v["count"], "amount": v["amount"], "unique_categories": len(v["categories"]), "pct": _safe_div(v["amount"] * 100, total)} for k, v in by_site.items()], key=lambda x: x["amount"], reverse=True)
    return {"report_name": "Site-wise Expense Comparison", "total": total, "data": data}


# ── 4. Monthly Expense Trend ──

@router.get("/monthly-trend")
async def expense_monthly_trend(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)

    monthly = defaultdict(lambda: {"count": 0, "amount": 0, "cash": 0, "bank": 0})
    for e in expenses:
        month = (e.get("expense_date") or "")[:7]
        if month:
            monthly[month]["count"] += 1
            monthly[month]["amount"] += e.get("amount", 0)
            if e.get("is_cash"):
                monthly[month]["cash"] += e.get("amount", 0)
            else:
                monthly[month]["bank"] += e.get("amount", 0)

    data = [{"month": k, **v} for k, v in sorted(monthly.items())]
    return {"report_name": "Monthly Expense Trend", "data": data, "total": sum(e.get("amount", 0) for e in expenses)}


# ── 5. Cash vs Bank Expense Analysis ──

@router.get("/cash-vs-bank")
async def expense_cash_vs_bank(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    cash_exp = [e for e in expenses if e.get("is_cash")]
    bank_exp = [e for e in expenses if not e.get("is_cash")]

    return {
        "report_name": "Cash vs Bank Expense Analysis",
        "summary": {
            "cash": {"count": len(cash_exp), "amount": sum(e.get("amount", 0) for e in cash_exp)},
            "bank": {"count": len(bank_exp), "amount": sum(e.get("amount", 0) for e in bank_exp)},
        },
        "by_category_cash": sorted([{"category": k, **v} for k, v in _group_by_category(cash_exp).items()], key=lambda x: x["amount"], reverse=True),
        "by_category_bank": sorted([{"category": k, **v} for k, v in _group_by_category(bank_exp).items()], key=lambda x: x["amount"], reverse=True),
    }


def _group_by_category(expenses):
    groups = defaultdict(lambda: {"count": 0, "amount": 0})
    for e in expenses:
        cat = e.get("category", "Uncategorized")
        groups[cat]["count"] += 1
        groups[cat]["amount"] += e.get("amount", 0)
    return groups


# ── 6. Top Expenses ──

@router.get("/top-expenses")
async def top_expenses(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).sort("amount", -1).limit(limit).to_list(limit)
    sm = await _site_map(cid)

    data = [{"expense_no": e.get("expense_no"), "date": e.get("expense_date"), "category": e.get("category"), "description": e.get("description", ""), "amount": e.get("amount", 0), "site": sm.get(e.get("site_id"), "Unknown"), "mode": "Cash" if e.get("is_cash") else "Bank", "checked": e.get("checked_status", "unchecked")} for e in expenses]
    return {"report_name": "Top Expenses", "data": data}


# ── 7. Expense Checking Status ──

@router.get("/checking-status")
async def expense_checking_status(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    checked = [e for e in expenses if e.get("checked_status") == "checked"]
    unchecked = [e for e in expenses if e.get("checked_status") != "checked"]

    return {
        "report_name": "Expense Checking Status",
        "summary": {
            "checked": {"count": len(checked), "amount": sum(e.get("amount", 0) for e in checked)},
            "unchecked": {"count": len(unchecked), "amount": sum(e.get("amount", 0) for e in unchecked)},
            "verification_rate": _safe_div(len(checked) * 100, len(expenses)),
        },
        "unchecked_list": [{"expense_no": e.get("expense_no"), "date": e.get("expense_date"), "category": e.get("category"), "amount": e.get("amount", 0), "site": sm.get(e.get("site_id"), "Unknown")} for e in unchecked[:30]],
    }


# ── 8. Expense by Party ──

@router.get("/by-party")
async def expense_by_party(
    sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    with_party = [e for e in expenses if e.get("party_id")]

    by_party = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for e in with_party:
        pid = e["party_id"]
        by_party[pid]["name"] = pm.get(pid, "Unknown")
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += e.get("amount", 0)

    data = sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True)
    no_party_count = len(expenses) - len(with_party)
    no_party_amount = sum(e.get("amount", 0) for e in expenses if not e.get("party_id"))

    return {"report_name": "Expense by Party", "data": data, "no_party": {"count": no_party_count, "amount": no_party_amount}}


# ── 9. Daily Expense Report ──

@router.get("/daily")
async def expense_daily(
    sites: Optional[str] = None, categories: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "category", parse_multi(categories))
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)

    daily = defaultdict(lambda: {"count": 0, "amount": 0})
    for e in expenses:
        day = e.get("expense_date", "")[:10]
        if day:
            daily[day]["count"] += 1
            daily[day]["amount"] += e.get("amount", 0)

    data = [{"date": k, **v} for k, v in sorted(daily.items(), reverse=True)]
    return {"report_name": "Daily Expense Report", "data": data[:60], "total_days": len(daily)}


# ── 10. Expense Budget vs Actual ──

@router.get("/budget-vs-actual")
async def expense_budget_vs_actual(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_date_range(q, "expense_date", date_from, date_to)

    expenses = await db.expenses.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)
    projects = await db.projects.find({"company_id": cid}, {"_id": 0}).to_list(100)

    by_site = defaultdict(lambda: {"name": "", "amount": 0})
    for e in expenses:
        sid = e.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, "Unknown")
        by_site[sid]["amount"] += e.get("amount", 0)

    total_wo = sum(p.get("work_order_value", 0) for p in projects)
    total_expenses = sum(e.get("amount", 0) for e in expenses)

    return {
        "report_name": "Expense Budget vs Actual",
        "summary": {"total_work_orders": total_wo, "total_expenses": total_expenses, "expense_ratio": _safe_div(total_expenses * 100, total_wo)},
        "by_site": sorted([{"site_id": k, **v} for k, v in by_site.items()], key=lambda x: x["amount"], reverse=True),
    }


# ── Catalog ──

@router.get("/catalog")
async def expense_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 10,
        "section_name": "Expense Reports",
        "reports": [
            {"id": 1, "name": "Expense Summary", "endpoint": "/summary", "description": "Overall expense overview with category and site breakdown"},
            {"id": 2, "name": "Category-wise Breakdown", "endpoint": "/by-category", "description": "Detailed expense breakdown by category with percentages"},
            {"id": 3, "name": "Site-wise Comparison", "endpoint": "/by-site", "description": "Compare expenses across different sites"},
            {"id": 4, "name": "Monthly Trend", "endpoint": "/monthly-trend", "description": "Month-over-month expense trend analysis"},
            {"id": 5, "name": "Cash vs Bank", "endpoint": "/cash-vs-bank", "description": "Split expenses by payment mode"},
            {"id": 6, "name": "Top Expenses", "endpoint": "/top-expenses", "description": "Largest expense transactions"},
            {"id": 7, "name": "Checking Status", "endpoint": "/checking-status", "description": "Verified vs unverified expenses"},
            {"id": 8, "name": "By Party", "endpoint": "/by-party", "description": "Expenses grouped by vendor/party"},
            {"id": 9, "name": "Daily Report", "endpoint": "/daily", "description": "Day-by-day expense register"},
            {"id": 10, "name": "Budget vs Actual", "endpoint": "/budget-vs-actual", "description": "Expense comparison against project budgets"},
        ]
    }
