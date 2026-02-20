"""
Comprehensive Reports Router - 60 Reports across 5 Sections
Each report queries real data from MongoDB collections.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from collections import defaultdict
import os, io

from profit_engine import calculate_profit, calculate_profit_by_site
from cache import report_cache, cache_key

router = APIRouter(prefix="/api/reports", tags=["Reports"])

mongo_url = os.environ.get('MONGO_URL')
db_name = os.environ.get('DB_NAME')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

security = HTTPBearer(auto_error=False)


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    from auth import decode_access_token
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await db.users.find_one({"id": payload.get("user_id")}, {"_id": 0})
    if not user or user.get("status") != "approved":
        raise HTTPException(status_code=401, detail="User not found or not approved")
    return user


def parse_date(date_str: str):
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except Exception:
        return datetime.strptime(date_str, '%Y-%m-%d')


def get_date_range(period: str = None, from_date: str = None, to_date: str = None):
    now = datetime.now(timezone.utc)
    if from_date and to_date:
        return parse_date(from_date), parse_date(to_date)
    ranges = {
        'today': now.replace(hour=0, minute=0, second=0, microsecond=0),
        'week': now - timedelta(days=7),
        'month': now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        'quarter': now.replace(month=((now.month - 1) // 3) * 3 + 1, day=1, hour=0, minute=0, second=0, microsecond=0),
        'year': now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0),
    }
    if period == 'fy':
        start = now.replace(month=4, day=1, hour=0, minute=0, second=0, microsecond=0) if now.month >= 4 else now.replace(year=now.year - 1, month=4, day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
    return ranges.get(period, now - timedelta(days=30)), now


# ── Lookup helpers ──────────────────────────────────────────────

async def _party_map(company_id: str) -> dict:
    parties = await db.parties.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(5000)
    return {p["id"]: p for p in parties}


async def _site_map(company_id: str) -> dict:
    sites = await db.sites.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1, "project_id": 1}).to_list(500)
    return {s["id"]: s for s in sites}


async def _project_map(company_id: str) -> dict:
    projects = await db.projects.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1, "work_order_value": 1}).to_list(100)
    return {p["id"]: p for p in projects}


def _group_by(items, key, amount_key="total_amount"):
    groups = defaultdict(lambda: {"count": 0, "amount": 0})
    for item in items:
        k = item.get(key, "unknown")
        groups[k]["count"] += 1
        val = item.get(amount_key, 0)
        if isinstance(val, (int, float)):
            groups[k]["amount"] += val
    return dict(groups)


def _monthly_bucket(items, date_key, amount_key="total_amount"):
    buckets = defaultdict(float)
    for item in items:
        month = (item.get(date_key) or "")[:7]
        if month:
            buckets[month] += item.get(amount_key, 0)
    return [{"month": k, "amount": v} for k, v in sorted(buckets.items())]


def _safe_div(a, b):
    return round(a / b, 2) if b else 0


def _date_filter(date_field, start, end):
    return {date_field: {"$gte": start.isoformat()[:10], "$lte": end.isoformat()[:10]}}


# ══════════════════════════════════════════════════════════════
# SECTION 1: FINANCIAL REPORTS (1-12)
# ══════════════════════════════════════════════════════════════

@router.get("/financial/summary")
async def financial_summary(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 1: Financial Summary Dashboard — CORRECTED with profit engine"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    sites_list = [site_id] if site_id else None

    # Cache (90s TTL)
    ck = cache_key("rpt:fin-summary", cid, period=period, fd=from_date, td=to_date, sid=site_id)
    cached = await report_cache.get(ck)
    if cached:
        return cached

    # Use profit engine for correct P&L
    profit = await calculate_profit(cid, site_ids=sites_list, date_from=sd.isoformat()[:10], date_to=ed.isoformat()[:10])

    # Additional cashflow data
    q = {"company_id": cid}
    if site_id: q["site_id"] = site_id
    payments = await db.payments.find({**q, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    t_pay = sum(p.get("amount", 0) for p in payments)

    # Site-wise P&L using profit engine
    site_pnl = await calculate_profit_by_site(cid, date_from=sd.isoformat()[:10], date_to=ed.isoformat()[:10])
    site_pnl_data = [{"site_name": s["site_name"], "income": s["revenue"], "supplier_bills": s["supplier_bills"], "non_supplier_payments": s["non_supplier_payments"], "daily_kharch": s["daily_kharch"], "total_expense": s["total_expense"], "profit": s["net_profit"]} for s in site_pnl if s["revenue"] or s["total_expense"]]

    result = {
        "report_name": "Financial Summary Dashboard",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "overview": {
                "revenue": profit["revenue"]["total"],
                "revenue_basis": profit["revenue"]["basis"],
                "supplier_bills_expense": profit["expenses"]["supplier_bills"],
                "non_supplier_payments_expense": profit["expenses"]["non_supplier_payments"],
                "daily_kharch": profit["expenses"]["daily_kharch"],
                "total_expense": profit["expenses"]["total"],
                "gross_profit": profit["profit"]["gross_profit"],
                "net_profit": profit["profit"]["net_profit"],
                "total_payments_cashflow": t_pay,
                "challan_total_NOT_expense": profit.get("diagnostic", {}).get("challan_total_NOT_expense", 0),
            },
            "cost_breakdown": profit["cost_breakdown"],
            "cash_flow": {"inflow": profit["revenue"]["total"], "outflow": t_pay + profit["expenses"]["daily_kharch"], "net_flow": profit["revenue"]["total"] - t_pay - profit["expenses"]["daily_kharch"]},
            "payables": {"total_supplier_bills": profit["expenses"]["supplier_bills"], "total_supplier_payments": profit["cashflow_only"]["supplier_payments"], "supplier_dues": profit["expenses"]["supplier_bills"] - profit["cashflow_only"]["supplier_payments"]},
            "site_wise_pnl": sorted(site_pnl_data, key=lambda x: x["profit"], reverse=True),
            "profit_margins": profit["profit"],
            "counts": profit.get("counts", {}),
            "insights": [
                f"Revenue: ₹{profit['revenue']['total']:,.0f} ({profit['revenue']['basis']} basis)",
                f"Total expense for profit: ₹{profit['expenses']['total']:,.0f}",
                f"Supplier bills (accrual): ₹{profit['expenses']['supplier_bills']:,.0f}",
                f"Non-supplier payments (cash): ₹{profit['expenses']['non_supplier_payments']:,.0f}",
                f"Daily kharch: ₹{profit['expenses']['daily_kharch']:,.0f}",
                f"Challans: ₹{profit.get('diagnostic', {}).get('challan_total_NOT_expense', 0):,.0f} (NOT counted as expense)",
                f"Net profit: ₹{profit['profit']['net_profit']:,.0f} ({profit['profit']['net_margin_pct']}%)"
            ]
        }
    }
    await report_cache.set(ck, result, ttl=90)
    return result


@router.get("/financial/bills-analysis")
async def bills_analysis(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 2: Bills Analysis — canonical grand_total, site_transfer_bill shown separately"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("bill_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    bills = await db.bills.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    # Exclude internal transfers for P&L totals; keep for type breakdown
    external_bills = [b for b in bills if b.get("bill_type") != "site_transfer_bill"]
    # Use canonical grand_total (includes tax & extra charges)
    total = sum(b.get("grand_total", b.get("total_amount", 0)) for b in external_bills)
    tax = sum(b.get("tax_amount", 0) for b in external_bills)
    subtotal = sum(b.get("subtotal", 0) for b in external_bills)
    transfers_total = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "site_transfer_bill")

    by_type = defaultdict(lambda: {"count": 0, "amount": 0})
    for b in bills:
        k = b.get("bill_type", "other")
        by_type[k]["count"] += 1
        by_type[k]["amount"] += b.get("grand_total", b.get("total_amount", 0))

    by_party = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for b in external_bills:
        pid = b.get("party_id", "unknown")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += b.get("grand_total", b.get("total_amount", 0))

    by_site = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for b in external_bills:
        sid = b.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += b.get("grand_total", b.get("total_amount", 0))

    checked = len([b for b in bills if b.get("checked_status") == "checked"])

    return {
        "report_name": "Bills Analysis Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_bills": len(bills), "external_bills_total": total, "internal_transfers": transfers_total, "avg_bill": _safe_div(total, len(external_bills)), "total_tax": tax, "subtotal": subtotal},
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True)[:20],
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "checked_status": {"checked": checked, "unchecked": len(bills) - checked},
            "tax_analysis": {"taxable": subtotal, "tax": tax, "effective_rate": _safe_div(tax * 100, subtotal)},
            "top_bills": [{"bill_no": b.get("bill_no"), "party": pm.get(b.get("party_id"), {}).get("name", ""), "amount": b.get("grand_total", b.get("total_amount", 0)), "date": b.get("bill_date"), "type": b.get("bill_type")} for b in sorted(external_bills, key=lambda x: x.get("grand_total", x.get("total_amount", 0)), reverse=True)[:10]],
            "monthly_trend": _monthly_bucket(external_bills, "bill_date", "grand_total"),
            "insights": [f"External bills: {len(external_bills)} worth ₹{total:,.0f} (excl. transfers)", f"Tax component: ₹{tax:,.0f}", f"Checking: {checked}/{len(bills)} verified"]
        }
    }


@router.get("/financial/payments-analysis")
async def payments_analysis(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 3: Payments Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("payment_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    total = sum(p.get("amount", 0) for p in payments)
    cash = [p for p in payments if p.get("is_cash")]
    bank = [p for p in payments if not p.get("is_cash")]

    by_type = _group_by(payments, "payment_type", "amount")
    by_party = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for p in payments:
        pid = p.get("party_id", "unknown")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += p.get("amount", 0)

    return {
        "report_name": "Payments Analysis Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_payments": len(payments), "total_amount": total, "avg_payment": _safe_div(total, len(payments))},
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "by_mode": {"cash": {"count": len(cash), "amount": sum(p.get("amount", 0) for p in cash)}, "bank": {"count": len(bank), "amount": sum(p.get("amount", 0) for p in bank)}},
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True)[:20],
            "top_payments": [{"payment_no": p.get("payment_no"), "party": pm.get(p.get("party_id"), {}).get("name", ""), "amount": p.get("amount", 0), "date": p.get("payment_date"), "mode": "Cash" if p.get("is_cash") else "Bank"} for p in sorted(payments, key=lambda x: x.get("amount", 0), reverse=True)[:10]],
            "monthly_trend": _monthly_bucket(payments, "payment_date", "amount"),
            "checked_status": {"checked": len([p for p in payments if p.get("checked_status") == "checked"]), "unchecked": len([p for p in payments if p.get("checked_status") != "checked"])},
            "insights": [f"₹{total:,.0f} paid across {len(payments)} transactions", f"Cash: ₹{sum(p.get('amount',0) for p in cash):,.0f} | Bank: ₹{sum(p.get('amount',0) for p in bank):,.0f}"]
        }
    }


@router.get("/financial/receipts-analysis")
async def receipts_analysis(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 4: Government Receipts Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("receipt_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    receipts = await db.govt_receipts.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    t_gross = sum(r.get("gross_amount", 0) for r in receipts)
    t_tds = sum(r.get("tds_deduction", 0) for r in receipts)
    t_gst = sum(r.get("gst_deduction", 0) for r in receipts)
    t_ret = sum(r.get("retention_deduction", 0) for r in receipts)
    t_other = sum(r.get("other_deduction", 0) for r in receipts)
    t_net = sum(r.get("net_amount", 0) for r in receipts)

    by_site = defaultdict(lambda: {"name": "", "count": 0, "gross": 0, "net": 0})
    for r in receipts:
        sid = r.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["gross"] += r.get("gross_amount", 0)
        by_site[sid]["net"] += r.get("net_amount", 0)

    return {
        "report_name": "Government Receipts Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_receipts": len(receipts), "gross_amount": t_gross, "net_amount": t_net, "total_deductions": t_gross - t_net},
            "deductions": {"tds": t_tds, "gst_tds": t_gst, "retention": t_ret, "other": t_other},
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "deduction_rates": {"tds_pct": _safe_div(t_tds * 100, t_gross), "retention_pct": _safe_div(t_ret * 100, t_gross)},
            "top_receipts": [{"receipt_no": r.get("receipt_no"), "ra_bill": r.get("ra_bill_no"), "gross": r.get("gross_amount", 0), "net": r.get("net_amount", 0), "date": r.get("receipt_date"), "site": sm.get(r.get("site_id"), {}).get("name", "")} for r in sorted(receipts, key=lambda x: x.get("gross_amount", 0), reverse=True)[:10]],
            "monthly_trend": _monthly_bucket(receipts, "receipt_date", "net_amount"),
            "insights": [f"Gross ₹{t_gross:,.0f} → Net ₹{t_net:,.0f} (deductions: ₹{t_gross - t_net:,.0f})", f"TDS: ₹{t_tds:,.0f} ({_safe_div(t_tds*100, t_gross):.1f}%)", f"Retention: ₹{t_ret:,.0f}"]
        }
    }


@router.get("/financial/expenses-analysis")
async def expenses_analysis(period: str = "fy", from_date: str = None, to_date: str = None,
                             site_id: str = None, user: dict = Depends(get_current_user)):
    """Expenses Analysis — canonical sources: DK(non-salary)+salary_payments+roznamcha+p2+bg"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    sm = await _site_map(cid)
    sd_str = sd.isoformat()[:10]; ed_str = ed.isoformat()[:10]

    dkq = {"company_id": cid, **_date_filter("expense_date", sd, ed), "expense_type": {"$ne": "salary"}}
    if site_id: dkq["site_id"] = site_id
    dk_exp = await db.expenses.find(dkq, {"_id": 0}).to_list(10000)
    dk_total = sum(e.get("amount", 0) for e in dk_exp)

    sal_docs = await db.salary_payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0, "amount": 1}).to_list(10000)
    sal_total = sum(p.get("amount", 0) for p in sal_docs)

    rzq = {"company_id": cid}
    if site_id: rzq["site_id"] = site_id
    roz_all = await db.roznamcha_expenses.find(rzq, {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}).to_list(10000)
    roz_all = [r for r in roz_all if sd_str <= (r.get("entry_date") or r.get("expense_date","")) <= ed_str]
    roz_total = sum(r.get("amount", 0) for r in roz_all)

    p2q = {"company_id": cid, **_date_filter("deal_date", sd, ed)}
    if site_id: p2q["site_id"] = site_id
    p2_docs = await db.p2_deals.find(p2q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    p2_total = sum(d.get("commission_amount", 0) for d in p2_docs)

    bgq = {"company_id": cid, **_date_filter("expense_date", sd, ed)}
    if site_id: bgq["site_id"] = site_id
    bg_docs = await db.bg_expenses.find(bgq, {"_id": 0, "amount": 1}).to_list(10000)
    bg_total = sum(b.get("amount", 0) for b in bg_docs)

    # Loan Interest (accrued, from Loans Module — company-level)
    from profit_engine import _loan_interest
    interest_total = await _loan_interest(cid, sd_str, ed_str) if not site_id else 0.0

    total = dk_total + sal_total + roz_total + p2_total + bg_total + interest_total
    by_cat = _group_by(dk_exp, "category", "amount")
    if sal_total > 0:       by_cat["Salary (Module)"]          = {"count": len(sal_docs), "amount": sal_total}
    if roz_total > 0:       by_cat["Roznamcha / Wallet"]        = {"count": len(roz_all),  "amount": roz_total}
    if p2_total > 0:        by_cat["P2 Commission"]             = {"count": len(p2_docs),  "amount": p2_total}
    if bg_total > 0:        by_cat["BG Charges"]                = {"count": len(bg_docs),  "amount": bg_total}
    if interest_total > 0:  by_cat["Loan Interest (Accrued)"]   = {"count": 1,             "amount": interest_total}

    by_site = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for e in dk_exp:
        sid = e.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += e.get("amount", 0)

    return {
        "report_name": "Operational Expenses Analysis",
        "period": {"from": sd_str, "to": ed_str},
        "sections": {
            "summary": {"total_amount": round(total, 2), "dk_total": round(dk_total, 2),
                        "salary_total": round(sal_total, 2), "roznamcha_total": round(roz_total, 2),
                        "p2_commission": round(p2_total, 2), "bg_charges": round(bg_total, 2),
                        "interest_accrued": round(interest_total, 2)},
            "by_category": sorted([{"category": k, **v} for k, v in by_cat.items()], key=lambda x: x["amount"], reverse=True),
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "top_expenses": sorted([{"expense_no": e.get("expense_no"), "category": e.get("category"),
                                      "amount": e.get("amount", 0), "date": e.get("expense_date")}
                                     for e in dk_exp], key=lambda x: x.get("amount", 0), reverse=True)[:10],
            "monthly_trend": _monthly_bucket(dk_exp, "expense_date", "amount"),
            "insights": [f"Total Other Expense: Rs{total:,.0f}", f"Salary (Module): Rs{sal_total:,.0f}",
                         f"DK: Rs{dk_total:,.0f}", f"Interest Accrued: Rs{interest_total:,.0f}"]
        }
    }


@router.get("/financial/cash-flow")
async def cash_flow(period: str = "fy", from_date: str = None, to_date: str = None,
                    user: dict = Depends(get_current_user)):
    """Cash Flow — canonical: IN=net receipts+other_income, OUT=payments+salary_payments+DK+roznamcha+bg"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid}
    sd_str = sd.isoformat()[:10]; ed_str = ed.isoformat()[:10]

    receipts = await db.govt_receipts.find({**q, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)
    oi_docs  = await db.other_income.find({**q, **_date_filter("income_date", sd, ed)}, {"_id": 0, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find({**q, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    sal_docs = await db.salary_payments.find({**q, **_date_filter("payment_date", sd, ed)}, {"_id": 0, "amount": 1}).to_list(10000)
    dk_exp   = await db.expenses.find({**q, **_date_filter("expense_date", sd, ed), "expense_type": {"$ne": "salary"}}, {"_id": 0}).to_list(10000)
    roz_all  = await db.roznamcha_expenses.find(q, {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}).to_list(10000)
    roz_all  = [r for r in roz_all if sd_str <= (r.get("entry_date") or r.get("expense_date","")) <= ed_str]
    bg_docs  = await db.bg_expenses.find({**q, **_date_filter("expense_date", sd, ed)}, {"_id": 0, "amount": 1}).to_list(10000)

    inflow_govt = sum(r.get("net_amount", 0) for r in receipts)
    inflow_other = sum(d.get("total_amount", 0) for d in oi_docs)
    inflow = inflow_govt + inflow_other
    pay_out = sum(p.get("amount", 0) for p in payments)
    sal_out = sum(p.get("amount", 0) for p in sal_docs)
    dk_out  = sum(e.get("amount", 0) for e in dk_exp)
    roz_out = sum(r.get("amount", 0) for r in roz_all)
    bg_out  = sum(b.get("amount", 0) for b in bg_docs)
    outflow = pay_out + sal_out + dk_out + roz_out + bg_out
    net = inflow - outflow

    monthly = defaultdict(lambda: {"inflow": 0.0, "outflow": 0.0})
    for r in receipts:
        m = (r.get("receipt_date") or "")[:7]
        if m: monthly[m]["inflow"] += r.get("net_amount", 0)
    for p in list(payments) + list(sal_docs):
        m = (p.get("payment_date") or "")[:7]
        if m: monthly[m]["outflow"] += p.get("amount", 0)
    for e in dk_exp:
        m = (e.get("expense_date") or "")[:7]
        if m: monthly[m]["outflow"] += e.get("amount", 0)

    by_type = defaultdict(float)
    for p in payments: by_type[p.get("party_type", "other")] += p.get("amount", 0)

    return {
        "report_name": "Cash Flow Statement",
        "period": {"from": sd_str, "to": ed_str},
        "sections": {
            "summary": {"total_inflow": round(inflow,2), "total_outflow": round(outflow,2), "net_flow": round(net,2)},
            "inflows":  {"govt_receipts": round(inflow_govt,2), "other_income": round(inflow_other,2)},
            "outflows": {"payments_to_parties": round(pay_out,2), "by_party_type": {k: round(v,2) for k,v in by_type.items()},
                         "salary_payments": round(sal_out,2), "daily_kharch": round(dk_out,2),
                         "roznamcha": round(roz_out,2), "bg_charges": round(bg_out,2)},
            "monthly_trend": [{"month": k, **v, "net": v["inflow"]-v["outflow"]} for k,v in sorted(monthly.items())],
            "insights": [f"Net flow: Rs{net:,.0f}", f"In: Rs{inflow:,.0f}  Out: Rs{outflow:,.0f}"]
        }
    }



@router.get("/financial/profitability")
async def profitability(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Profitability Analysis — uses canonical profit engine"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)

    profit   = await calculate_profit(cid, date_from=sd.isoformat()[:10], date_to=ed.isoformat()[:10])
    site_data = await calculate_profit_by_site(cid, date_from=sd.isoformat()[:10], date_to=ed.isoformat()[:10])
    site_profit = [{
        "site_name":             s["site_name"],
        "revenue":               s["revenue"],
        "supplier_bills":        s["supplier_bills"],
        "non_supplier_payments": s["non_supplier_payments"],
        "daily_kharch":          s["daily_kharch"],
        "salary":                s["salary"],
        "interest":              s["interest"],
        "other_expense":         s["other_expense"],
        "total_expense":         s["total_expense"],
        "gross_profit":          s["gross_profit"],
        "net_profit":            s["net_profit"],
        "margin":                s["net_margin_pct"],
    } for s in site_data]

    return {
        "report_name": "Profitability Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {
                "total_income":           profit["revenue"]["total"],
                "net_govt_receipt":       profit["revenue"]["net_receipts"],
                "other_income":           profit["revenue"]["other_income"],
                "supplier_bills":         profit["expenses"]["supplier_bills"],
                "non_supplier_payments":  profit["expenses"]["non_supplier_payments"],
                "daily_kharch":           profit["expenses"]["daily_kharch"],
                "salary":                 profit["expenses"]["salary"],
                "interest":               profit["expenses"]["interest_accrued"],
                "bg_charges":             profit["expenses"]["bg_charges"],
                "other_expense":          profit["expenses"]["other_expense"],
                "total_expense":          profit["expenses"]["total"],
                "gross_profit":           profit["profit"]["gross_profit"],
                "net_profit":             profit["profit"]["net_profit"],
                "gross_margin_pct":       profit["profit"]["gross_margin_pct"],
                "net_margin_pct":         profit["profit"]["net_margin_pct"],
            },
            "cost_breakdown": profit["cost_breakdown"],
            "by_site": sorted(site_profit, key=lambda x: x["net_profit"], reverse=True),
            "insights": [
                f"Revenue: ₹{profit['revenue']['total']:,.0f} (Net Govt Receipt + Other Income)",
                f"Net Profit: ₹{profit['profit']['net_profit']:,.0f} ({profit['profit']['net_margin_pct']}% margin)",
                f"Interest accrued: ₹{profit['expenses']['interest_accrued']:,.0f} (Loan Module)",
            ]
        }
    }


@router.get("/financial/budget-variance")
async def budget_variance(user: dict = Depends(get_current_user)):
    """Removed — budget vs actual is tracked in the Budget Planner module."""
    return {"removed": True, "message": "Use the Budget module in the sidebar for budget vs actual tracking."}


@router.get("/financial/tax-summary")
async def tax_summary(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 9: Tax Summary Report"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    receipts = await db.govt_receipts.find({"company_id": cid, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    gst_input = sum(b.get("tax_amount", 0) for b in bills)
    tds_deducted = sum(r.get("tds_deduction", 0) for r in receipts)
    gst_tds = sum(r.get("gst_deduction", 0) for r in receipts)

    by_party = defaultdict(lambda: {"name": "", "taxable": 0, "tax": 0})
    for b in bills:
        pid = b.get("party_id", "unknown")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["taxable"] += b.get("subtotal", 0)
        by_party[pid]["tax"] += b.get("tax_amount", 0)

    return {
        "report_name": "Tax Summary Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"gst_input_tax": gst_input, "tds_deducted_on_receipts": tds_deducted, "gst_tds_on_receipts": gst_tds},
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["tax"], reverse=True)[:20],
            "quarterly": [],
            "insights": [f"GST input: ₹{gst_input:,.0f}", f"TDS deducted: ₹{tds_deducted:,.0f}", f"GST TDS: ₹{gst_tds:,.0f}"]
        }
    }


@router.get("/financial/bank-reconciliation")
async def bank_reconciliation(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 10: Bank Reconciliation"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    banks = await db.bank_accounts.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(100)
    payments = await db.payments.find({"company_id": cid, "is_cash": False, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    receipts = await db.govt_receipts.find({"company_id": cid, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)

    by_bank = []
    for bank in banks:
        bid = bank["id"]
        bank_pay = sum(p.get("amount", 0) for p in payments if p.get("bank_account_id") == bid)
        bank_rec = sum(r.get("net_amount", 0) for r in receipts if r.get("bank_account_id") == bid)
        by_bank.append({"bank_name": bank["bank_name"], "account_no": bank.get("account_no", ""), "opening": bank.get("opening_balance", 0), "credits": bank_rec, "debits": bank_pay, "balance": bank.get("opening_balance", 0) + bank_rec - bank_pay})

    return {
        "report_name": "Bank Reconciliation",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_banks": len(banks), "total_credits": sum(b["credits"] for b in by_bank), "total_debits": sum(b["debits"] for b in by_bank), "total_balance": sum(b["balance"] for b in by_bank)},
            "by_bank": by_bank,
            "insights": [f"{len(banks)} bank accounts tracked", f"Total balance: ₹{sum(b['balance'] for b in by_bank):,.0f}"]
        }
    }


@router.get("/financial/outstanding-payables")
async def outstanding_payables(
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Outstanding Payables — Bills owed to external parties (excl. site_transfer_bill).
    Canonical: Due = SUM(bills.grand_total) - SUM(payments.amount) per party.
    """
    cid = user["company_id"]
    # Exclude site_transfer_bill (internal transfers — no external payable)
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}
    pq = {"company_id": cid}
    if from_date: bq["bill_date"] = {"$gte": from_date}; pq["payment_date"] = {"$gte": from_date}
    if to_date:
        bq.setdefault("bill_date", {})["$lte"] = to_date
        pq.setdefault("payment_date", {})["$lte"] = to_date

    bills    = await db.bills.find(bq, {"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1, "bill_type": 1}).to_list(10000)
    payments = await db.payments.find(pq, {"_id": 0, "party_id": 1, "amount": 1, "party_type": 1}).to_list(10000)
    pm       = await _party_map(cid)
    # Fetch party records to get opening_balance
    parties_list = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "opening_balance": 1, "opening_balance_type": 1}).to_list(5000)
    opening_map  = {p["id"]: p for p in parties_list}

    paid_per_party   = defaultdict(float)
    billed_per_party = defaultdict(lambda: {"total": 0.0, "bill_type": ""})
    for p in payments:
        paid_per_party[p.get("party_id", "")] += p.get("amount", 0)
    for b in bills:
        pid = b.get("party_id", "")
        amt = b.get("grand_total", b.get("total_amount", 0))
        billed_per_party[pid]["total"]     += amt
        billed_per_party[pid]["bill_type"]  = b.get("bill_type", "")

    outstanding = []
    for pid in set(list(billed_per_party.keys()) + list(paid_per_party.keys())):
        billed = billed_per_party[pid]["total"] if pid in billed_per_party else 0
        paid   = paid_per_party.get(pid, 0)
        prec   = opening_map.get(pid, {})
        ob_type = prec.get("opening_balance_type", "")
        ob     = prec.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        bal    = billed - paid + ob
        if bal > 0:
            pinfo = pm.get(pid, {})
            outstanding.append({
                "party_id":       pid,
                "party_name":     pinfo.get("name", "Unknown"),
                "party_type":     pinfo.get("party_type", billed_per_party[pid].get("bill_type", "")),
                "billed":         round(billed, 2),
                "paid":           round(paid, 2),
                "opening_balance": round(ob, 2),
                "outstanding":    round(bal, 2),
            })

    total_outstanding = sum(o["outstanding"] for o in outstanding)

    return {
        "report_name": "Outstanding Payables",
        "period": {"from": from_date or "All Time", "to": to_date or "Today"},
        "sections": {
            "summary": {"total_parties": len(outstanding), "total_outstanding": round(total_outstanding, 2)},
            "by_party": sorted(outstanding, key=lambda x: x["outstanding"], reverse=True),
            "insights": [f"₹{total_outstanding:,.0f} payable to {len(outstanding)} parties",
                         "Excludes site-to-site transfers (internal)"]
        }
    }


@router.get("/financial/outstanding-receivables")
async def outstanding_receivables(
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Outstanding Receivables — based on Govt Receipts module.
    Canonical:
    - Gross Received = SUM(govt_receipts.gross_amount) — what client paid gross
    - Net Received   = SUM(govt_receipts.net_amount)   — after TDS/GST/retention
    - Retention Held = SUM(govt_receipts.retention_deduction) — held by client
    - Gross Pending  = Gross Govt (KPI #1) - Gross Received (what's still due from client)
    NOTE: Work order values from projects module are optional context.
    """
    cid = user["company_id"]

    rq: dict = {"company_id": cid}
    if from_date: rq["receipt_date"] = {"$gte": from_date}
    if to_date:   rq.setdefault("receipt_date", {})["$lte"] = to_date

    receipts = await db.govt_receipts.find(rq, {"_id": 0}).to_list(10000)
    sites    = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(100)

    t_gross     = sum(r.get("gross_amount", 0) for r in receipts)
    t_net       = sum(r.get("net_amount",   0) for r in receipts)
    t_tds       = sum(r.get("tds_deduction", 0) for r in receipts)
    t_gst       = sum(r.get("gst_deduction", 0) for r in receipts)
    t_retention = sum(r.get("retention_deduction", 0) for r in receipts)
    t_other_ded = sum(r.get("other_deduction", 0) for r in receipts)

    # Per-site breakdown
    by_site = []
    for site in sites:
        sr = [r for r in receipts if r.get("site_id") == site["id"]]
        gross    = sum(r.get("gross_amount", 0) for r in sr)
        net      = sum(r.get("net_amount",   0) for r in sr)
        ret      = sum(r.get("retention_deduction", 0) for r in sr)
        by_site.append({
            "site":      site["name"],
            "is_office": site.get("is_office", False),
            "receipts":  len(sr),
            "gross":     gross,
            "net":       net,
            "retention": ret,
        })
    by_site.sort(key=lambda x: x["gross"], reverse=True)

    return {
        "report_name": "Receivables Summary",
        "period": {"from": from_date or "All Time", "to": to_date or "Today"},
        "sections": {
            "summary": {
                "total_gross_received":     t_gross,
                "total_tds":                t_tds,
                "total_gst":                t_gst,
                "total_retention_held":     t_retention,
                "total_other_deductions":   t_other_ded,
                "total_net_received":       t_net,
                "total_receipts":           len(receipts),
            },
            "by_site":  by_site,
            "insights": [
                f"Total gross received from client: ₹{t_gross:,.0f}",
                f"Net credited after deductions: ₹{t_net:,.0f}",
                f"Retention money still held by client: ₹{t_retention:,.0f}",
                f"TDS deducted: ₹{t_tds:,.0f}",
            ]
        }
    }


# ══════════════════════════════════════════════════════════════
# SECTION 2: INVENTORY REPORTS (13-24)
# ══════════════════════════════════════════════════════════════

@router.get("/inventory/stock-summary")
async def stock_summary(site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 13: Stock Summary"""
    cid = user["company_id"]
    q = {"company_id": cid}
    if site_id: q["site_id"] = site_id
    stock = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    total_val = sum(s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0)) for s in stock)
    low = [s for s in stock if s.get("quantity", 0) <= s.get("min_stock", 10) and s.get("quantity", 0) > 0]
    zero = [s for s in stock if s.get("quantity", 0) == 0]

    by_site = defaultdict(lambda: {"name": "", "items": 0, "value": 0})
    for s in stock:
        sid = s.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["items"] += 1
        by_site[sid]["value"] += s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0))

    return {
        "report_name": "Stock Summary Report",
        "sections": {
            "overview": {"total_items": len(stock), "total_value": total_val, "low_stock": len(low), "zero_stock": len(zero)},
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "low_stock_items": [{"item": s.get("item_name"), "site": sm.get(s.get("site_id"), {}).get("name", ""), "qty": s.get("quantity", 0), "min": s.get("min_stock", 0)} for s in low],
            "high_value": [{"item": s.get("item_name"), "value": s.get("value", 0), "qty": s.get("quantity", 0)} for s in sorted(stock, key=lambda x: x.get("value", 0), reverse=True)[:10]],
            "insights": [f"Inventory value: ₹{total_val:,.0f}", f"{len(low)} items below min stock", f"{len(zero)} items out of stock"]
        }
    }


@router.get("/inventory/movement-summary")
async def movement_summary(period: str = "month", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 14: Stock Movement Summary"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("txn_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    txns = await db.stock_transactions.find(q, {"_id": 0}).to_list(10000)

    inward_types = {"grn", "receive", "transfer_in", "adjustment_in"}
    outward_types = {"consumption", "issue", "transfer_out", "adjustment_out"}
    inward = [t for t in txns if t.get("txn_type") in inward_types]
    outward = [t for t in txns if t.get("txn_type") in outward_types]

    by_type = _group_by(txns, "txn_type")

    return {
        "report_name": "Stock Movement Summary",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_transactions": len(txns), "inward": len(inward), "outward": len(outward), "inward_value": sum(t.get("total_amount", 0) for t in inward), "outward_value": sum(t.get("total_amount", 0) for t in outward)},
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "monthly_trend": _monthly_bucket(txns, "txn_date"),
            "insights": [f"{len(txns)} transactions in period", f"Inward: {len(inward)} | Outward: {len(outward)}"]
        }
    }


@router.get("/inventory/grn-register")
async def grn_register(period: str = "month", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 15: GRN Register"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, "txn_type": "grn", **_date_filter("txn_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    grns = await db.stock_transactions.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    total = sum(g.get("total_amount", 0) for g in grns)
    by_supplier = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for g in grns:
        pid = g.get("party_id", "unknown")
        by_supplier[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_supplier[pid]["count"] += 1
        by_supplier[pid]["amount"] += g.get("total_amount", 0)

    return {
        "report_name": "GRN Register",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_grns": len(grns), "total_amount": total},
            "by_supplier": sorted([{"party_id": k, **v} for k, v in by_supplier.items()], key=lambda x: x["amount"], reverse=True),
            "register": [{"txn_no": g.get("txn_no"), "date": g.get("txn_date"), "supplier": pm.get(g.get("party_id"), {}).get("name", ""), "site": sm.get(g.get("site_id"), {}).get("name", ""), "amount": g.get("total_amount", 0), "items": len(g.get("items", []))} for g in grns],
            "insights": [f"{len(grns)} GRNs worth ₹{total:,.0f}"]
        }
    }


@router.get("/inventory/consumption-analysis")
async def consumption_analysis(period: str = "month", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 16: Consumption Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, "txn_type": "consumption", **_date_filter("txn_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    txns = await db.stock_transactions.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    total = sum(t.get("total_amount", 0) for t in txns)
    by_site = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for t in txns:
        sid = t.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += t.get("total_amount", 0)

    return {
        "report_name": "Consumption Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_consumption": len(txns), "total_amount": total},
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "monthly_trend": _monthly_bucket(txns, "txn_date"),
            "insights": [f"{len(txns)} consumption entries worth ₹{total:,.0f}"]
        }
    }


@router.get("/inventory/transfer-register")
async def transfer_register(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 17: Stock Transfer Register"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    transfers = await db.stock_transfers.find({"company_id": cid, **_date_filter("transfer_date", sd, ed)}, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    total = sum(t.get("total_amount", 0) for t in transfers)
    return {
        "report_name": "Stock Transfer Register",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_transfers": len(transfers), "total_amount": total},
            "register": [{"date": t.get("transfer_date"), "from_site": sm.get(t.get("from_site_id"), {}).get("name", ""), "to_site": sm.get(t.get("to_site_id"), {}).get("name", ""), "amount": t.get("total_amount", 0), "items": len(t.get("items", []))} for t in transfers],
            "insights": [f"{len(transfers)} transfers worth ₹{total:,.0f}"]
        }
    }


@router.get("/inventory/reorder-analysis")
async def reorder_analysis(user: dict = Depends(get_current_user)):
    """Report 18: Reorder Analysis"""
    cid = user["company_id"]
    stock = await db.inventory_stock.find({"company_id": cid}, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    reorder = [s for s in stock if s.get("quantity", 0) <= s.get("reorder_level", 5)]
    return {
        "report_name": "Reorder Analysis",
        "sections": {
            "summary": {"total_items": len(stock), "items_to_reorder": len(reorder), "reorder_value": sum(s.get("avg_rate", 0) * max(0, s.get("min_stock", 10) - s.get("quantity", 0)) for s in reorder)},
            "items_to_reorder": [{"item": s.get("item_name"), "site": sm.get(s.get("site_id"), {}).get("name", ""), "current_qty": s.get("quantity", 0), "reorder_level": s.get("reorder_level", 5), "min_stock": s.get("min_stock", 10), "suggested_order": max(0, s.get("min_stock", 10) - s.get("quantity", 0)), "est_cost": s.get("avg_rate", 0) * max(0, s.get("min_stock", 10) - s.get("quantity", 0))} for s in reorder],
            "insights": [f"{len(reorder)} items need reordering"]
        }
    }


@router.get("/inventory/abc-analysis")
async def abc_analysis(user: dict = Depends(get_current_user)):
    """Report 19: ABC Analysis"""
    cid = user["company_id"]
    stock = await db.inventory_stock.find({"company_id": cid}, {"_id": 0}).to_list(10000)

    for s in stock:
        s["_val"] = s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0))
    stock.sort(key=lambda x: x["_val"], reverse=True)

    total_val = sum(s["_val"] for s in stock)
    cum = 0
    a_items, b_items, c_items = [], [], []
    for s in stock:
        cum += s["_val"]
        entry = {"item": s.get("item_name"), "value": s["_val"], "qty": s.get("quantity", 0)}
        if cum <= total_val * 0.7:
            a_items.append(entry)
        elif cum <= total_val * 0.9:
            b_items.append(entry)
        else:
            c_items.append(entry)

    return {
        "report_name": "ABC Analysis",
        "sections": {
            "summary": {"total_value": total_val, "a_count": len(a_items), "a_value": sum(i["value"] for i in a_items), "b_count": len(b_items), "b_value": sum(i["value"] for i in b_items), "c_count": len(c_items), "c_value": sum(i["value"] for i in c_items)},
            "category_a": a_items[:20],
            "category_b": b_items[:20],
            "category_c": c_items[:20],
            "insights": [f"A items: {len(a_items)} ({_safe_div(len(a_items)*100, len(stock)):.0f}%) = 70% value", f"B items: {len(b_items)} = 20% value", f"C items: {len(c_items)} = 10% value"]
        }
    }


@router.get("/inventory/dead-stock")
async def dead_stock(user: dict = Depends(get_current_user)):
    """Report 20: Dead Stock Analysis"""
    cid = user["company_id"]
    stock = await db.inventory_stock.find({"company_id": cid, "quantity": {"$gt": 0}}, {"_id": 0}).to_list(10000)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()[:10]
    recent_txns = await db.stock_transactions.find({"company_id": cid, "txn_date": {"$gte": cutoff}}, {"_id": 0, "items": 1}).to_list(10000)

    moved_items = set()
    for t in recent_txns:
        for item in t.get("items", []):
            moved_items.add(item.get("item_id") or item.get("item_name"))

    dead = [s for s in stock if s.get("item_id") not in moved_items and s.get("item_name") not in moved_items]
    dead_value = sum(s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0)) for s in dead)

    return {
        "report_name": "Dead Stock Analysis",
        "sections": {
            "summary": {"total_dead_items": len(dead), "dead_stock_value": dead_value},
            "dead_items": [{"item": s.get("item_name"), "qty": s.get("quantity", 0), "value": s.get("value", 0), "last_updated": s.get("updated_at", "")} for s in dead[:30]],
            "insights": [f"{len(dead)} items with no movement in 90 days", f"Value locked: ₹{dead_value:,.0f}"]
        }
    }


@router.get("/inventory/rate-variance")
async def rate_variance(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 21: Purchase Rate Variance"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    challans = await db.challans.find({"company_id": cid, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)

    item_rates = defaultdict(list)
    for c in challans:
        for li in c.get("line_items", []):
            name = li.get("item_name", "Unknown")
            item_rates[name].append({"rate": li.get("rate", 0), "date": c.get("challan_date"), "qty": li.get("quantity", 0)})

    variance = []
    for item, rates in item_rates.items():
        r_vals = [r["rate"] for r in rates if r["rate"] > 0]
        if len(r_vals) >= 2:
            variance.append({"item": item, "min_rate": min(r_vals), "max_rate": max(r_vals), "avg_rate": _safe_div(sum(r_vals), len(r_vals)), "variance_pct": _safe_div((max(r_vals) - min(r_vals)) * 100, min(r_vals)), "purchases": len(r_vals)})

    return {
        "report_name": "Purchase Rate Variance",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"items_tracked": len(item_rates), "items_with_variance": len(variance)},
            "by_item": sorted(variance, key=lambda x: x["variance_pct"], reverse=True),
            "insights": [f"{len(variance)} items with rate variance detected"]
        }
    }


@router.get("/inventory/supplier-wise-purchase")
async def supplier_purchase(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 22: Supplier-wise Purchase"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    challans = await db.challans.find({"company_id": cid, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    by_supplier = defaultdict(lambda: {"name": "", "challans": 0, "amount": 0, "items": set()})
    for c in challans:
        pid = c.get("party_id", "unknown")
        by_supplier[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_supplier[pid]["challans"] += 1
        by_supplier[pid]["amount"] += c.get("total_amount", 0)
        for li in c.get("line_items", []):
            by_supplier[pid]["items"].add(li.get("item_name", ""))

    result = [{"party_id": k, "name": v["name"], "challans": v["challans"], "amount": v["amount"], "unique_items": len(v["items"])} for k, v in by_supplier.items()]

    return {
        "report_name": "Supplier-wise Purchase Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_suppliers": len(result), "total_amount": sum(r["amount"] for r in result)},
            "by_supplier": sorted(result, key=lambda x: x["amount"], reverse=True),
            "insights": [f"Purchased from {len(result)} suppliers worth ₹{sum(r['amount'] for r in result):,.0f}"]
        }
    }


@router.get("/inventory/site-wise-stock")
async def site_wise_stock(user: dict = Depends(get_current_user)):
    """Report 23: Site-wise Stock"""
    cid = user["company_id"]
    stock = await db.inventory_stock.find({"company_id": cid}, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    by_site = defaultdict(lambda: {"name": "", "items": 0, "total_qty": 0, "total_value": 0})
    for s in stock:
        sid = s.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, {}).get("name", "Unknown")
        by_site[sid]["items"] += 1
        by_site[sid]["total_qty"] += s.get("quantity", 0)
        by_site[sid]["total_value"] += s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0))

    return {
        "report_name": "Site-wise Stock Report",
        "sections": {
            "summary": {"total_sites": len(by_site), "total_value": sum(v["total_value"] for v in by_site.values())},
            "by_site": sorted([{"site_id": k, **v} for k, v in by_site.items()], key=lambda x: x["total_value"], reverse=True),
            "insights": [f"Stock across {len(by_site)} sites worth ₹{sum(v['total_value'] for v in by_site.values()):,.0f}"]
        }
    }


@router.get("/inventory/expiry-tracking")
async def expiry_tracking(user: dict = Depends(get_current_user)):
    """Report 24: Material Expiry Tracking"""
    cid = user["company_id"]
    stock = await db.inventory_stock.find({"company_id": cid, "quantity": {"$gt": 0}}, {"_id": 0}).to_list(10000)
    # Items without expiry data still shown
    return {
        "report_name": "Material Expiry Tracking",
        "sections": {
            "summary": {"total_tracked": len(stock), "expiring_soon": 0, "expired": 0},
            "items": [{"item": s.get("item_name"), "qty": s.get("quantity", 0), "value": s.get("value", 0)} for s in stock[:30]],
            "insights": ["Expiry tracking available for items with expiry dates configured"]
        }
    }


# ══════════════════════════════════════════════════════════════
# SECTION 3: PROJECT & SITE REPORTS (25-36)
# ══════════════════════════════════════════════════════════════

@router.get("/projects/overview")
async def project_overview(user: dict = Depends(get_current_user)):
    """Report 25: Project Overview Dashboard"""
    cid = user["company_id"]
    projects = await db.projects.find({"company_id": cid}, {"_id": 0}).to_list(100)
    sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    bills = await db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "project_id": 1, "grand_total": 1, "total_amount": 1}).to_list(10000)
    receipts = await db.govt_receipts.find({"company_id": cid}, {"_id": 0}).to_list(10000)

    proj_data = []
    for p in projects:
        pid = p["id"]
        # CANONICAL: grand_total, exclude site_transfer_bill
        p_bills = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("project_id") == pid)
        p_receipts = sum(r.get("net_amount", 0) for r in receipts if r.get("project_id") == pid)
        p_sites = [s for s in sites if s.get("project_id") == pid]
        proj_data.append({"id": pid, "name": p["name"], "client": p.get("client_name", ""), "work_order": p.get("work_order_value", 0), "spent": p_bills, "received": p_receipts, "sites": len(p_sites), "status": p.get("status", "active")})

    return {
        "report_name": "Project Overview Dashboard",
        "sections": {
            "summary": {"total_projects": len(projects), "active_sites": len(sites), "total_work_orders": sum(p.get("work_order_value", 0) for p in projects)},
            "projects": proj_data,
            "insights": [f"{len(projects)} projects across {len(sites)} active sites", f"Total WO value: ₹{sum(p.get('work_order_value', 0) for p in projects):,.0f}"]
        }
    }


@router.get("/projects/site-performance")
async def site_performance(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 26: Site Performance — CORRECTED with profit engine"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    site_data = await calculate_profit_by_site(cid, date_from=sd.isoformat()[:10], date_to=ed.isoformat()[:10])
    perf = [{"name": s["site_name"], "revenue": s["revenue"], "supplier_bills": s["supplier_bills"], "non_supplier_payments": s["non_supplier_payments"], "daily_kharch": s["daily_kharch"], "total_expense": s["total_expense"], "gross_profit": s["gross_profit"], "net_profit": s["net_profit"], "margin": s["net_margin_pct"]} for s in site_data]

    return {
        "report_name": "Site Performance Report (Corrected)",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_sites": len(perf), "best_site": max(perf, key=lambda x: x["net_profit"])["name"] if perf else "N/A"},
            "by_site": sorted(perf, key=lambda x: x["net_profit"], reverse=True),
            "note": "Profit = Revenue - (Supplier Bills + Non-supplier Payments + Daily Kharch). Challans excluded.",
            "insights": [f"{len(perf)} sites analyzed with corrected profit calculation"]
        }
    }


@router.get("/projects/cost-analysis")
async def project_cost(project_id: str = None, period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 27: Project Cost Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, **_date_filter("bill_date", sd, ed)}
    if project_id: q["project_id"] = project_id
    bills = await db.bills.find(q, {"_id": 0}).to_list(10000)
    eq = {"company_id": cid, "expense_type": {"$ne": "salary"}, **_date_filter("expense_date", sd, ed)}
    if project_id: eq["project_id"] = project_id
    expenses = await db.expenses.find(eq, {"_id": 0}).to_list(10000)

    by_type = defaultdict(lambda: {"count": 0, "amount": 0})
    for b in bills:
        k = b.get("bill_type", "other")
        by_type[k]["count"] += 1
        by_type[k]["amount"] += b.get("grand_total", b.get("total_amount", 0))
    by_category = _group_by(expenses, "category", "amount")

    total_bills = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
    total_expenses = sum(e.get("amount", 0) for e in expenses)
    return {
        "report_name": "Project Cost Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_bills": round(total_bills, 2), "total_expenses": round(total_expenses, 2), "total_cost": round(total_bills + total_expenses, 2)},
            "by_bill_type": [{"type": k, **v} for k, v in by_type.items()],
            "by_expense_category": [{"category": k, **v} for k, v in by_category.items()],
            "insights": [f"Total cost: ₹{total_bills + total_expenses:,.0f} (site_transfer_bills excluded, salary from Salary Module)"]
        }
    }


@router.get("/projects/progress-tracking")
async def progress_tracking(user: dict = Depends(get_current_user)):
    """Report 28: Project Progress Tracking"""
    cid = user["company_id"]
    projects = await db.projects.find({"company_id": cid}, {"_id": 0}).to_list(100)
    receipts = await db.govt_receipts.find({"company_id": cid}, {"_id": 0}).to_list(10000)

    progress = []
    for p in projects:
        wo = p.get("work_order_value", 0)
        received = sum(r.get("gross_amount", 0) for r in receipts if r.get("project_id") == p["id"])
        progress.append({"project": p["name"], "work_order": wo, "billed_to_govt": received, "completion_pct": _safe_div(received * 100, wo)})

    return {
        "report_name": "Project Progress Tracking",
        "sections": {
            "summary": {"total_projects": len(projects)},
            "projects": sorted(progress, key=lambda x: x["completion_pct"], reverse=True),
            "insights": [f"{len(projects)} projects tracked"]
        }
    }


@router.get("/projects/resource-utilization")
async def resource_utilization(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 29: Resource Utilization — BOTH cash (payments) AND accrual (bills).
    Flag: RESOURCE_UTILIZATION_BOTH_BASIS_V2
    canonical: bills.grand_total (accrual) + payments.amount (cash)
    """
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)

    # CASH basis — payments by type
    pmts = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    cash_labour  = sum(p.get("amount", 0) for p in pmts if p.get("payment_type") == "labour_payment")
    cash_subcon  = sum(p.get("amount", 0) for p in pmts if p.get("payment_type") == "subcontractor_payment")
    cash_supplier= sum(p.get("amount", 0) for p in pmts if p.get("payment_type") == "supplier_payment")
    cash_total   = sum(p.get("amount", 0) for p in pmts)

    # ACCRUAL basis — bills.grand_total (canonical), excluding site_transfer_bill
    bills = await db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    acc_labour   = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "labour_bill")
    acc_subcon   = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "subcontractor_bill")
    acc_supplier = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "supplier_bill")
    acc_total    = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)

    return {
        "report_name": "Resource Utilization",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {
                "cash_total": round(cash_total, 2),
                "accrual_total": round(acc_total, 2),
            },
            "cash_basis": {
                "note": "Payments made (cash outflow)",
                "labour": round(cash_labour, 2),
                "subcontractor": round(cash_subcon, 2),
                "material_supplier": round(cash_supplier, 2),
                "total": round(cash_total, 2),
                "source": "payments.amount"
            },
            "accrual_basis": {
                "note": "Bills raised (accrual — canonical P&L)",
                "labour": round(acc_labour, 2),
                "subcontractor": round(acc_subcon, 2),
                "material_supplier": round(acc_supplier, 2),
                "total": round(acc_total, 2),
                "source": "bills.grand_total WHERE bill_type != site_transfer_bill"
            },
            "breakdown": [
                {"type": "Labour",            "cash": round(cash_labour, 2),   "accrual": round(acc_labour, 2)},
                {"type": "Subcontractor",     "cash": round(cash_subcon, 2),   "accrual": round(acc_subcon, 2)},
                {"type": "Material/Supplier", "cash": round(cash_supplier, 2), "accrual": round(acc_supplier, 2)},
            ],
            "insights": [
                f"Cash paid: ₹{cash_total:,.0f}",
                f"Bills accrued: ₹{acc_total:,.0f} (canonical P&L, excl. site transfers)"
            ]
        }
    }


@router.get("/projects/material-consumption-vs-budget")
async def material_vs_budget(project_id: str = None, user: dict = Depends(get_current_user)):
    """Report 30: Material Consumption vs Budget.
    Flag: MATERIAL_VS_BUDGET_BILLS_CANONICAL_V2
    FIXED: Uses bills.grand_total (canonical) instead of challans.total_amount.
    Challans = delivery receipts (informational, not P&L).
    Bills = canonical P&L cost (grand_total, excl site_transfer_bill).
    """
    cid = user["company_id"]
    projects = await db.projects.find({"company_id": cid}, {"_id": 0}).to_list(100)
    # CANONICAL: bills.grand_total, exclude site_transfer_bill
    bills = await db.bills.find(
        {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}},
        {"_id": 0, "project_id": 1, "site_id": 1, "bill_type": 1, "grand_total": 1, "total_amount": 1}
    ).to_list(10000)

    result = []
    for p in projects:
        if project_id and p["id"] != project_id:
            continue
        # Supplier bills = material cost (canonical)
        p_bills  = [b for b in bills if b.get("project_id") == p["id"]]
        mat_cost = sum(b.get("grand_total", b.get("total_amount", 0)) for b in p_bills if b.get("bill_type") == "supplier_bill")
        all_cost = sum(b.get("grand_total", b.get("total_amount", 0)) for b in p_bills)
        wo = p.get("work_order_value", 0)
        result.append({
            "project": p["name"],
            "work_order": wo,
            "material_cost": round(mat_cost, 2),
            "total_bills": round(all_cost, 2),
            "material_pct": round(_safe_div(mat_cost * 100, wo), 2),
            "source": "bills.grand_total (canonical, supplier_bill type)"
        })

    return {
        "report_name": "Material Consumption vs Budget",
        "sections": {
            "summary": {
                "projects_analyzed": len(result),
                "total_material_cost": round(sum(r["material_cost"] for r in result), 2),
                "source_note": "bills.grand_total WHERE bill_type=supplier_bill (canonical P&L). NOT challans."
            },
            "by_project": result,
            "insights": [
                f"Material consumption (canonical bills) for {len(result)} projects",
                "Uses grand_total from bills collection (P&L canonical source)"
            ]
        }
    }


@router.get("/projects/labour-analysis")
async def labour_analysis(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 31: Labour Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, "payment_type": "labour_payment", **_date_filter("payment_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    total = sum(p.get("amount", 0) for p in payments)
    by_contractor = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for p in payments:
        pid = p.get("party_id", "unknown")
        by_contractor[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_contractor[pid]["count"] += 1
        by_contractor[pid]["amount"] += p.get("amount", 0)

    return {
        "report_name": "Labour Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_payments": len(payments), "total_amount": total},
            "by_contractor": sorted([{"party_id": k, **v} for k, v in by_contractor.items()], key=lambda x: x["amount"], reverse=True),
            "monthly_trend": _monthly_bucket(payments, "payment_date", "amount"),
            "insights": [f"₹{total:,.0f} paid across {len(payments)} labour payments"]
        }
    }


@router.get("/projects/equipment-utilization")
async def equipment_utilization(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 32: Equipment Utilization"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    equipment = await db.equipment.find({"company_id": cid}, {"_id": 0}).to_list(500)
    expenses = await db.expenses.find({"company_id": cid, "category": {"$regex": "equipment|machinery|hire", "$options": "i"}, **_date_filter("expense_date", sd, ed)}, {"_id": 0}).to_list(10000)

    return {
        "report_name": "Equipment Utilization",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_equipment": len(equipment), "equipment_expenses": sum(e.get("amount", 0) for e in expenses)},
            "equipment_list": [{"name": eq.get("name"), "type": eq.get("type", ""), "status": eq.get("status", "active")} for eq in equipment[:20]],
            "insights": [f"{len(equipment)} equipment tracked"]
        }
    }


@router.get("/projects/subcontractor-performance")
async def subcontractor_performance(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 33: Subcontractor Performance"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    subcons = await db.parties.find({"company_id": cid, "party_type": "subcontractor"}, {"_id": 0}).to_list(1000)
    bills = await db.bills.find({"company_id": cid, "bill_type": "subcontractor_bill", **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, "payment_type": "subcontractor_payment", **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    data = []
    for s in subcons:
        sb = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("party_id") == s["id"])
        sp = sum(p.get("amount", 0) for p in payments if p.get("party_id") == s["id"])
        ob = s.get("opening_balance", 0) * (1 if s.get("opening_balance_type") not in ("credit", "cr") else -1)
        if sb or sp or abs(ob) > 0:
            data.append({"name": s["name"], "billed": sb, "paid": sp, "opening_balance": ob, "outstanding": sb - sp + ob})

    return {
        "report_name": "Subcontractor Performance",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_subcontractors": len(subcons), "active": len(data), "total_billed": sum(d["billed"] for d in data), "total_paid": sum(d["paid"] for d in data)},
            "by_subcontractor": sorted(data, key=lambda x: x["billed"], reverse=True),
            "insights": [f"{len(data)} active subcontractors"]
        }
    }


@router.get("/projects/daily-progress")
async def daily_progress(site_id: str = None, date: str = None, user: dict = Depends(get_current_user)):
    """Report 34: Daily Progress Report"""
    cid = user["company_id"]
    d = date or datetime.now(timezone.utc).isoformat()[:10]
    q = {"company_id": cid}
    if site_id: q["site_id"] = site_id

    challans = await db.challans.find({**q, "challan_date": d}, {"_id": 0}).to_list(1000)
    expenses = await db.expenses.find({**q, "expense_date": d}, {"_id": 0}).to_list(1000)
    payments = await db.payments.find({**q, "payment_date": d}, {"_id": 0}).to_list(1000)

    return {
        "report_name": "Daily Progress Report",
        "sections": {
            "date": d,
            "summary": {"challans": len(challans), "challan_value": sum(c.get("total_amount", 0) for c in challans), "expenses": len(expenses), "expense_value": sum(e.get("amount", 0) for e in expenses), "payments": len(payments), "payment_value": sum(p.get("amount", 0) for p in payments)},
            "insights": [f"Day activity: {len(challans)} challans, {len(expenses)} expenses, {len(payments)} payments"]
        }
    }


@router.get("/projects/weekly-summary")
async def weekly_summary(site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 35: Weekly Summary"""
    cid = user["company_id"]
    sd = datetime.now(timezone.utc) - timedelta(days=7)
    ed = datetime.now(timezone.utc)
    q = {"company_id": cid}
    if site_id: q["site_id"] = site_id

    challans = await db.challans.find({**q, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({**q, "bill_type": {"$ne": "site_transfer_bill"}, **_date_filter("bill_date", sd, ed)}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find({**q, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({**q, "expense_type": {"$ne": "salary"}, **_date_filter("expense_date", sd, ed)}, {"_id": 0}).to_list(10000)

    return {
        "report_name": "Weekly Summary",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"challans": len(challans), "challan_value": sum(c.get("total_amount", 0) for c in challans), "bills": len(bills), "bill_value": round(sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills), 2), "payments": len(payments), "payment_value": sum(p.get("amount", 0) for p in payments), "expenses": len(expenses), "expense_value": sum(e.get("amount", 0) for e in expenses)},
            "insights": [f"Weekly: {len(challans)} challans (informational), {len(bills)} bills (P&L), {len(payments)} payments, {len(expenses)} expenses"]
        }
    }


@router.get("/projects/monthly-review")
async def monthly_review(site_id: str = None, month: str = None, user: dict = Depends(get_current_user)):
    """Report 36: Monthly Review"""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    if month:
        y, m = int(month[:4]), int(month[5:7])
    else:
        y, m = now.year, now.month
    sd = datetime(y, m, 1, tzinfo=timezone.utc)
    if m == 12:
        ed = datetime(y + 1, 1, 1, tzinfo=timezone.utc) - timedelta(seconds=1)
    else:
        ed = datetime(y, m + 1, 1, tzinfo=timezone.utc) - timedelta(seconds=1)

    q = {"company_id": cid}
    if site_id: q["site_id"] = site_id

    challans = await db.challans.find({**q, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({**q, "bill_type": {"$ne": "site_transfer_bill"}, **_date_filter("bill_date", sd, ed)}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find({**q, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({**q, "expense_type": {"$ne": "salary"}, **_date_filter("expense_date", sd, ed)}, {"_id": 0}).to_list(10000)
    receipts = await db.govt_receipts.find({**q, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)

    bill_total = round(sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills), 2)
    return {
        "report_name": f"Monthly Review - {sd.strftime('%B %Y')}",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "financial": {"income": sum(r.get("net_amount", 0) for r in receipts), "bills": bill_total, "expenses": round(sum(e.get("amount", 0) for e in expenses), 2), "payments": round(sum(p.get("amount", 0) for p in payments), 2)},
            "activity": {"challans": len(challans), "bills": len(bills), "payments": len(payments), "expenses": len(expenses), "receipts": len(receipts)},
            "insights": [f"Monthly income: ₹{sum(r.get('net_amount',0) for r in receipts):,.0f}", f"Monthly bills (excl. transfers): ₹{bill_total:,.0f}", f"DK expenses: ₹{sum(e.get('amount',0) for e in expenses):,.0f}"]
        }
    }


# ══════════════════════════════════════════════════════════════
# SECTION 4: PARTY/VENDOR REPORTS (37-48)
# ══════════════════════════════════════════════════════════════

@router.get("/parties/supplier-analysis")
async def supplier_analysis(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 37: Supplier Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    suppliers = await db.parties.find({"company_id": cid, "party_type": "supplier"}, {"_id": 0}).to_list(1000)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    data = []
    for s in suppliers:
        # Canonical: grand_total (includes tax/charges), fallback to total_amount
        sb = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("party_id") == s["id"])
        sp = sum(p.get("amount", 0) for p in payments if p.get("party_id") == s["id"])
        ob = s.get("opening_balance", 0) * (1 if s.get("opening_balance_type") != "cr" else -1)
        due = sb - sp + ob
        data.append({"id": s["id"], "name": s["name"], "billed": sb, "paid": sp, "opening_balance": ob, "outstanding": due, "gstin": s.get("gstin", "")})

    active = [d for d in data if d["billed"] > 0]
    return {
        "report_name": "Supplier Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_suppliers": len(suppliers), "active": len(active), "total_purchases": sum(d["billed"] for d in data), "total_outstanding": sum(d["outstanding"] for d in data if d["outstanding"] > 0)},
            "top_suppliers": sorted(active, key=lambda x: x["billed"], reverse=True)[:15],
            "outstanding": sorted([d for d in data if d["outstanding"] > 0], key=lambda x: x["outstanding"], reverse=True),
            "insights": [f"₹{sum(d['billed'] for d in data):,.0f} purchased from {len(active)} active suppliers", f"Outstanding: ₹{sum(d['outstanding'] for d in data if d['outstanding']>0):,.0f}"]
        }
    }


@router.get("/parties/ledger/{party_id}")
async def party_ledger(party_id: str, period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 38: Party Ledger — date-filtered, canonical grand_total"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    party = await db.parties.find_one({"id": party_id, "company_id": cid}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    # Apply date range to both queries (bug fix: previously missing)
    bills = await db.bills.find({"company_id": cid, "party_id": party_id, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, "party_id": party_id, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    entries = []
    opening = party.get("opening_balance", 0)
    if party.get("opening_balance_type") == "credit":
        opening = -opening

    for b in bills:
        # Use canonical grand_total (includes tax/charges); fallback to total_amount
        amt = b.get("grand_total", b.get("total_amount", 0))
        entries.append({"date": b.get("bill_date", ""), "type": "Bill", "ref": b.get("bill_no", ""), "debit": amt, "credit": 0})
    for p in payments:
        entries.append({"date": p.get("payment_date", ""), "type": "Payment", "ref": p.get("payment_no", ""), "debit": 0, "credit": p.get("amount", 0)})

    entries.sort(key=lambda x: x["date"])
    balance = opening
    for e in entries:
        balance += e["debit"] - e["credit"]
        e["balance"] = balance

    return {
        "report_name": f"Party Ledger - {party['name']}",
        "party": {"name": party["name"], "type": party.get("party_type", ""), "gstin": party.get("gstin", "")},
        "sections": {
            "summary": {"opening_balance": opening, "total_debit": sum(e["debit"] for e in entries), "total_credit": sum(e["credit"] for e in entries), "closing_balance": balance},
            "entries": entries,
            "insights": [f"Closing balance: ₹{balance:,.0f}", f"Period: {sd.isoformat()[:10]} → {ed.isoformat()[:10]}"]
        }
    }


@router.get("/parties/subcontractor-analysis")
async def subcontractor_analysis(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 39: Subcontractor Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    subcons = await db.parties.find({"company_id": cid, "party_type": "subcontractor"}, {"_id": 0}).to_list(1000)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    data = []
    for s in subcons:
        sb = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("party_id") == s["id"])
        sp = sum(p.get("amount", 0) for p in payments if p.get("party_id") == s["id"])
        ob = s.get("opening_balance", 0) * (1 if s.get("opening_balance_type") != "cr" else -1)
        if sb or sp or abs(ob) > 0:
            data.append({"name": s["name"], "billed": sb, "paid": sp, "opening_balance": ob, "outstanding": sb - sp + ob})

    return {
        "report_name": "Subcontractor Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total": len(subcons), "active": len(data), "total_billed": sum(d["billed"] for d in data), "total_paid": sum(d["paid"] for d in data)},
            "by_subcontractor": sorted(data, key=lambda x: x["billed"], reverse=True),
            "insights": [f"{len(data)} active subcontractors, ₹{sum(d['billed'] for d in data):,.0f} billed"]
        }
    }


@router.get("/parties/labour-contractor-analysis")
async def labour_contractor_analysis(period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 40: Labour Contractor Analysis"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    contractors = await db.parties.find({"company_id": cid, "party_type": "labour_contractor"}, {"_id": 0}).to_list(1000)
    payments = await db.payments.find({"company_id": cid, "payment_type": "labour_payment", **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    data = []
    for c in contractors:
        cp = sum(p.get("amount", 0) for p in payments if p.get("party_id") == c["id"])
        if cp:
            data.append({"name": c["name"], "paid": cp, "payment_count": len([p for p in payments if p.get("party_id") == c["id"]])})

    return {
        "report_name": "Labour Contractor Analysis",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_contractors": len(contractors), "active": len(data), "total_paid": sum(d["paid"] for d in data)},
            "by_contractor": sorted(data, key=lambda x: x["paid"], reverse=True),
            "insights": [f"₹{sum(d['paid'] for d in data):,.0f} paid to {len(data)} contractors"]
        }
    }


@router.get("/parties/outstanding-summary")
async def outstanding_summary(user: dict = Depends(get_current_user)):
    """Report 41: Outstanding Summary — canonical grand_total, excludes site_transfer_bill, includes opening_balance"""
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(5000)
    # Exclude internal site-to-site transfer bills (not external payables)
    bills = await db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find({"company_id": cid}, {"_id": 0, "party_id": 1, "amount": 1}).to_list(10000)

    paid_map = defaultdict(float)
    for p in payments:
        paid_map[p.get("party_id", "")] += p.get("amount", 0)
    billed_map = defaultdict(float)
    for b in bills:
        # Canonical: grand_total (full amount incl. tax); fallback to total_amount
        billed_map[b.get("party_id", "")] += b.get("grand_total", b.get("total_amount", 0))

    outstanding = []
    for party in parties:
        pid = party["id"]
        ob_type = party.get("opening_balance_type", "")
        ob = party.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        bal = billed_map.get(pid, 0) - paid_map.get(pid, 0) + ob
        if abs(bal) > 0:
            outstanding.append({"name": party["name"], "type": party.get("party_type", ""), "billed": round(billed_map.get(pid, 0), 2), "paid": round(paid_map.get(pid, 0), 2), "opening_balance": round(ob, 2), "balance": round(bal, 2), "status": "Payable" if bal > 0 else "Receivable"})

    return {
        "report_name": "Outstanding Summary",
        "sections": {
            "summary": {"total_payable": round(sum(o["balance"] for o in outstanding if o["balance"] > 0), 2), "total_receivable": round(abs(sum(o["balance"] for o in outstanding if o["balance"] < 0)), 2), "parties_with_balance": len(outstanding)},
            "by_party": sorted(outstanding, key=lambda x: abs(x["balance"]), reverse=True),
            "insights": [f"{len(outstanding)} parties with outstanding balances", "Excludes internal site-transfer bills"]
        }
    }


@router.get("/parties/payment-history")
async def payment_history(party_id: str = None, period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 42: Payment History"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("payment_date", sd, ed)}
    if party_id: q["party_id"] = party_id
    payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    by_mode = {"cash": sum(p.get("amount", 0) for p in payments if p.get("is_cash")), "bank": sum(p.get("amount", 0) for p in payments if not p.get("is_cash"))}

    return {
        "report_name": "Payment History",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_payments": len(payments), "total_amount": sum(p.get("amount", 0) for p in payments)},
            "by_mode": by_mode,
            "monthly_trend": _monthly_bucket(payments, "payment_date", "amount"),
            "recent": [{"payment_no": p.get("payment_no"), "date": p.get("payment_date"), "party": pm.get(p.get("party_id"), {}).get("name", ""), "amount": p.get("amount", 0), "mode": "Cash" if p.get("is_cash") else "Bank"} for p in sorted(payments, key=lambda x: x.get("payment_date", ""), reverse=True)[:20]],
            "insights": [f"₹{sum(p.get('amount',0) for p in payments):,.0f} across {len(payments)} payments"]
        }
    }


@router.get("/parties/credit-analysis")
async def credit_analysis(user: dict = Depends(get_current_user)):
    """Report 43: Credit Analysis — canonical grand_total, opening_balance, excludes site_transfer_bill"""
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(5000)
    bills = await db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1}).to_list(10000)
    payments = await db.payments.find({"company_id": cid}, {"_id": 0, "party_id": 1, "amount": 1}).to_list(10000)

    paid_map = defaultdict(float)
    for p in payments:
        paid_map[p.get("party_id", "")] += p.get("amount", 0)
    billed_map = defaultdict(float)
    billed_count = defaultdict(int)
    for b in bills:
        pid = b.get("party_id", "")
        billed_map[pid] += b.get("grand_total", b.get("total_amount", 0))
        billed_count[pid] += 1

    credit_data = []
    for party in parties:
        pid = party["id"]
        ob_type = party.get("opening_balance_type", "")
        ob = party.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        outstanding = billed_map.get(pid, 0) - paid_map.get(pid, 0) + ob
        if outstanding > 0:
            credit_data.append({"name": party["name"], "type": party.get("party_type", ""), "billed": round(billed_map.get(pid, 0), 2), "paid": round(paid_map.get(pid, 0), 2), "opening_balance": round(ob, 2), "outstanding": round(outstanding, 2), "bill_count": billed_count.get(pid, 0)})

    return {
        "report_name": "Credit Analysis",
        "sections": {
            "summary": {"parties_with_credit": len(credit_data), "total_credit_exposure": sum(c["outstanding"] for c in credit_data)},
            "by_party": sorted(credit_data, key=lambda x: x["outstanding"], reverse=True),
            "insights": [f"₹{sum(c['outstanding'] for c in credit_data):,.0f} credit exposure across {len(credit_data)} parties"]
        }
    }


@router.get("/parties/new-parties")
async def new_parties(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 44: New Parties"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    parties = await db.parties.find({"company_id": cid, "created_at": {"$gte": sd.isoformat(), "$lte": ed.isoformat()}}, {"_id": 0}).to_list(1000)

    by_type = _group_by(parties, "party_type", "opening_balance")
    return {
        "report_name": "New Parties Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_new": len(parties)},
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "parties": [{"name": p["name"], "type": p.get("party_type", ""), "phone": p.get("phone", ""), "gstin": p.get("gstin", ""), "created": p.get("created_at", "")[:10]} for p in parties],
            "insights": [f"{len(parties)} new parties added in period"]
        }
    }


@router.get("/parties/inactive-parties")
async def inactive_parties(user: dict = Depends(get_current_user)):
    """Report 45: Inactive Parties"""
    cid = user["company_id"]
    cutoff = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()[:10]
    parties = await db.parties.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(5000)
    bills = await db.bills.find({"company_id": cid, "bill_date": {"$gte": cutoff}}, {"_id": 0, "party_id": 1}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, "payment_date": {"$gte": cutoff}}, {"_id": 0, "party_id": 1}).to_list(10000)

    active_ids = set(b.get("party_id") for b in bills) | set(p.get("party_id") for p in payments)
    inactive = [p for p in parties if p["id"] not in active_ids]

    return {
        "report_name": "Inactive Parties",
        "sections": {
            "summary": {"total_parties": len(parties), "inactive": len(inactive), "inactive_pct": _safe_div(len(inactive) * 100, len(parties))},
            "parties": [{"name": p["name"], "type": p.get("party_type", ""), "last_updated": p.get("updated_at", "")[:10]} for p in inactive[:50]],
            "insights": [f"{len(inactive)} parties with no transactions in 90 days"]
        }
    }


@router.get("/parties/rate-comparison")
async def rate_comparison(item_name: str = None, user: dict = Depends(get_current_user)):
    """Report 46: Supplier Rate Comparison"""
    cid = user["company_id"]
    challans = await db.challans.find({"company_id": cid}, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    item_supplier_rates = defaultdict(lambda: defaultdict(list))
    for c in challans:
        pid = c.get("party_id", "unknown")
        for li in c.get("line_items", []):
            iname = li.get("item_name", "Unknown")
            if item_name and item_name.lower() not in iname.lower():
                continue
            item_supplier_rates[iname][pid].append(li.get("rate", 0))

    comparisons = []
    for item, suppliers in item_supplier_rates.items():
        rates = []
        for pid, r_list in suppliers.items():
            avg = _safe_div(sum(r_list), len(r_list))
            rates.append({"supplier": pm.get(pid, {}).get("name", "Unknown"), "avg_rate": avg, "min_rate": min(r_list), "max_rate": max(r_list), "purchases": len(r_list)})
        comparisons.append({"item": item, "suppliers": sorted(rates, key=lambda x: x["avg_rate"]), "best_rate": min(r["avg_rate"] for r in rates) if rates else 0})

    return {
        "report_name": "Supplier Rate Comparison",
        "sections": {
            "summary": {"items_compared": len(comparisons)},
            "comparisons": comparisons[:30],
            "insights": [f"Rate comparison for {len(comparisons)} items across suppliers"]
        }
    }


@router.get("/parties/compliance-status")
async def compliance_status(user: dict = Depends(get_current_user)):
    """Report 47: Party Compliance Status"""
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(5000)

    gst_registered = [p for p in parties if p.get("gstin")]
    no_gst = [p for p in parties if not p.get("gstin")]

    return {
        "report_name": "Party Compliance Status",
        "sections": {
            "summary": {"total_parties": len(parties), "gst_registered": len(gst_registered), "no_gst": len(no_gst), "compliance_pct": _safe_div(len(gst_registered) * 100, len(parties))},
            "gst_registered": [{"name": p["name"], "gstin": p.get("gstin"), "type": p.get("party_type", "")} for p in gst_registered[:30]],
            "non_compliant": [{"name": p["name"], "type": p.get("party_type", ""), "phone": p.get("phone", "")} for p in no_gst[:30]],
            "insights": [f"{len(gst_registered)}/{len(parties)} parties have GSTIN registered"]
        }
    }


@router.get("/parties/transaction-summary")
async def transaction_summary(party_id: str, period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 48: Party Transaction Summary"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    party = await db.parties.find_one({"id": party_id, "company_id": cid}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    challans = await db.challans.find({"company_id": cid, "party_id": party_id, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({"company_id": cid, "party_id": party_id, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, "party_id": party_id, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    return {
        "report_name": f"Transaction Summary - {party['name']}",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            # CANONICAL FIX: bill amounts use grand_total (includes tax/charges)
            # Flag: R78_TRANSACTION_SUMMARY_GRAND_TOTAL_V2
            "summary": {"challans": len(challans), "challan_value": sum(c.get("total_amount", 0) for c in challans),
                        "bills": len(bills), "bill_value": sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills),
                        "payments": len(payments), "payment_value": sum(p.get("amount", 0) for p in payments),
                        "outstanding": sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills) - sum(p.get("amount", 0) for p in payments)},
            "insights": [f"₹{sum(b.get('grand_total', b.get('total_amount', 0)) for b in bills):,.0f} billed, ₹{sum(p.get('amount',0) for p in payments):,.0f} paid"]
        }
    }


# ══════════════════════════════════════════════════════════════
# SECTION 5: OPERATIONS & COMPLIANCE REPORTS (49-60)
# ══════════════════════════════════════════════════════════════

@router.get("/operations/challan-register")
async def challan_register(period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 49: Challan Register"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    q = {"company_id": cid, **_date_filter("challan_date", sd, ed)}
    if site_id: q["site_id"] = site_id
    challans = await db.challans.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    sm = await _site_map(cid)

    total = sum(c.get("total_amount", 0) for c in challans)
    by_party = defaultdict(lambda: {"name": "", "count": 0, "amount": 0})
    for c in challans:
        pid = c.get("party_id", "unknown")
        by_party[pid]["name"] = pm.get(pid, {}).get("name", "Unknown")
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += c.get("total_amount", 0)

    checked = len([c for c in challans if c.get("checked_status") == "checked"])

    return {
        "report_name": "Challan Register",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_challans": len(challans), "total_amount": total, "checked": checked, "unchecked": len(challans) - checked},
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True),
            "by_status": {"approved": len([c for c in challans if c.get("status") == "approved"]), "pending": len([c for c in challans if c.get("status") == "pending"]), "rejected": len([c for c in challans if c.get("status") == "rejected"])},
            "register": [{"challan_no": c.get("challan_no"), "date": c.get("challan_date"), "party": pm.get(c.get("party_id"), {}).get("name", ""), "site": sm.get(c.get("site_id"), {}).get("name", ""), "amount": c.get("total_amount", 0), "status": c.get("status", ""), "checked": c.get("checked_status", "")} for c in sorted(challans, key=lambda x: x.get("challan_date", ""), reverse=True)[:50]],
            "monthly_trend": _monthly_bucket(challans, "challan_date"),
            "insights": [f"{len(challans)} challans worth ₹{total:,.0f}", f"Checked: {checked}/{len(challans)}"]
        }
    }


@router.get("/operations/checking-status")
async def checking_status(user: dict = Depends(get_current_user)):
    """Report 50: Checking Status"""
    cid = user["company_id"]
    challans = await db.challans.find({"company_id": cid}, {"_id": 0, "checked_status": 1}).to_list(10000)
    bills = await db.bills.find({"company_id": cid}, {"_id": 0, "checked_status": 1}).to_list(10000)
    payments = await db.payments.find({"company_id": cid}, {"_id": 0, "checked_status": 1}).to_list(10000)
    expenses = await db.expenses.find({"company_id": cid}, {"_id": 0, "checked_status": 1}).to_list(10000)

    def stats(docs):
        c = len([d for d in docs if d.get("checked_status") == "checked"])
        return {"total": len(docs), "checked": c, "unchecked": len(docs) - c}

    total = len(challans) + len(bills) + len(payments) + len(expenses)
    total_checked = sum(1 for d in challans + bills + payments + expenses if d.get("checked_status") == "checked")

    return {
        "report_name": "Checking Status Report",
        "sections": {
            "summary": {"total_documents": total, "checked": total_checked, "unchecked": total - total_checked, "completion_pct": _safe_div(total_checked * 100, total)},
            "by_type": {"challans": stats(challans), "bills": stats(bills), "payments": stats(payments), "expenses": stats(expenses)},
            "insights": [f"{total - total_checked} documents pending verification ({_safe_div((total-total_checked)*100, total):.0f}%)"]
        }
    }


@router.get("/operations/approval-workflow")
async def approval_workflow(user: dict = Depends(get_current_user)):
    """Report 51: Approval Workflow Status"""
    cid = user["company_id"]
    challans = await db.challans.find({"company_id": cid}, {"_id": 0, "status": 1, "challan_no": 1, "challan_date": 1, "total_amount": 1}).to_list(10000)

    pending = [c for c in challans if c.get("status") == "pending"]
    approved = len([c for c in challans if c.get("status") == "approved"])
    rejected = len([c for c in challans if c.get("status") == "rejected"])

    return {
        "report_name": "Approval Workflow Status",
        "sections": {
            "summary": {"pending": len(pending), "approved": approved, "rejected": rejected, "total": len(challans)},
            "pending_items": [{"challan_no": c.get("challan_no"), "date": c.get("challan_date"), "amount": c.get("total_amount", 0)} for c in pending[:20]],
            "insights": [f"{len(pending)} items awaiting approval"]
        }
    }


@router.get("/operations/audit-trail")
async def audit_trail(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 52: Audit Trail"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    logs = await db.audit_logs.find({"company_id": cid, "created_at": {"$gte": sd.isoformat(), "$lte": ed.isoformat()}}, {"_id": 0}).to_list(10000)

    by_action = _group_by(logs, "action", "id")
    by_module = _group_by(logs, "module", "id")

    # Sanitize logs for JSON serialization (remove any embedded ObjectIds)
    def sanitize(doc):
        clean = {}
        for k, v in doc.items():
            if k in ("before_data", "after_data"):
                continue  # Skip nested data that may contain ObjectIds
            clean[k] = str(v) if hasattr(v, '__str__') and not isinstance(v, (str, int, float, bool, list, dict, type(None))) else v
        return clean

    safe_recent = [sanitize(l) for l in logs[:30]]

    return {
        "report_name": "Audit Trail Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_actions": len(logs)},
            "by_action": [{"action": k, "count": v["count"]} for k, v in by_action.items()],
            "by_module": [{"module": k, "count": v["count"]} for k, v in by_module.items()],
            "recent": safe_recent,
            "insights": [f"{len(logs)} audit entries in period"]
        }
    }


@router.get("/operations/user-activity")
async def user_activity(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 53: User Activity"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    users = await db.users.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "phone": 1}).to_list(100)
    logs = await db.audit_logs.find({"company_id": cid, "created_at": {"$gte": sd.isoformat(), "$lte": ed.isoformat()}}, {"_id": 0}).to_list(10000)

    user_map = {u["id"]: u["name"] for u in users}
    by_user = defaultdict(int)
    for l in logs:
        uid = l.get("user_id", "unknown")
        by_user[uid] += 1

    return {
        "report_name": "User Activity Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"total_users": len(users), "active_users": len(by_user)},
            "by_user": sorted([{"user": user_map.get(k, "Unknown"), "actions": v} for k, v in by_user.items()], key=lambda x: x["actions"], reverse=True),
            "insights": [f"{len(by_user)} users active in period"]
        }
    }


@router.get("/operations/data-quality")
async def data_quality(user: dict = Depends(get_current_user)):
    """Report 54: Data Quality"""
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid}, {"_id": 0}).to_list(5000)
    bills = await db.bills.find({"company_id": cid}, {"_id": 0, "party_id": 1, "bill_date": 1, "total_amount": 1}).to_list(10000)

    no_gstin = len([p for p in parties if not p.get("gstin")])
    no_phone = len([p for p in parties if not p.get("phone")])
    zero_bills = len([b for b in bills if b.get("total_amount", 0) == 0])

    return {
        "report_name": "Data Quality Report",
        "sections": {
            "summary": {"parties_without_gstin": no_gstin, "parties_without_phone": no_phone, "zero_amount_bills": zero_bills},
            "issues": [{"type": "Missing GSTIN", "count": no_gstin, "severity": "medium"}, {"type": "Missing Phone", "count": no_phone, "severity": "low"}, {"type": "Zero Amount Bills", "count": zero_bills, "severity": "high"}],
            "insights": [f"{no_gstin} parties missing GSTIN", f"{zero_bills} bills with zero amount"]
        }
    }


@router.get("/operations/document-aging")
async def document_aging(user: dict = Depends(get_current_user)):
    """Report 55: Document Aging"""
    cid = user["company_id"]
    now = datetime.now(timezone.utc).isoformat()[:10]
    d30 = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()[:10]
    d60 = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()[:10]
    d90 = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()[:10]

    unchecked_challans = await db.challans.find({"company_id": cid, "checked_status": {"$ne": "checked"}}, {"_id": 0, "challan_date": 1, "challan_no": 1}).to_list(10000)
    unchecked_bills = await db.bills.find({"company_id": cid, "checked_status": {"$ne": "checked"}}, {"_id": 0, "bill_date": 1, "bill_no": 1}).to_list(10000)

    def age_bucket(docs, date_key):
        return {"0_30": len([d for d in docs if d.get(date_key, "") >= d30]), "31_60": len([d for d in docs if d60 <= d.get(date_key, "") < d30]), "61_90": len([d for d in docs if d90 <= d.get(date_key, "") < d60]), "over_90": len([d for d in docs if d.get(date_key, "") < d90])}

    return {
        "report_name": "Document Aging Report",
        "sections": {
            "summary": {"unchecked_challans": len(unchecked_challans), "unchecked_bills": len(unchecked_bills)},
            "challan_aging": age_bucket(unchecked_challans, "challan_date"),
            "bill_aging": age_bucket(unchecked_bills, "bill_date"),
            "insights": [f"{len(unchecked_challans)} challans and {len(unchecked_bills)} bills pending verification"]
        }
    }


@router.get("/operations/exception-report")
async def exception_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 56: Exception Report"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)

    # High value transactions (top 5%)
    all_amounts = sorted([b.get("total_amount", 0) for b in bills] + [p.get("amount", 0) for p in payments], reverse=True)
    threshold = all_amounts[max(0, len(all_amounts) // 20)] if all_amounts else 0

    high_value_bills = [b for b in bills if b.get("total_amount", 0) >= threshold and threshold > 0]
    high_value_payments = [p for p in payments if p.get("amount", 0) >= threshold and threshold > 0]

    return {
        "report_name": "Exception Report",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "summary": {"threshold": threshold, "high_value_bills": len(high_value_bills), "high_value_payments": len(high_value_payments)},
            "high_value_transactions": [{"type": "Bill", "ref": b.get("bill_no"), "amount": b.get("total_amount", 0), "date": b.get("bill_date")} for b in high_value_bills[:10]] + [{"type": "Payment", "ref": p.get("payment_no"), "amount": p.get("amount", 0), "date": p.get("payment_date")} for p in high_value_payments[:10]],
            "insights": [f"Threshold for exceptions: ₹{threshold:,.0f} (top 5%)"]
        }
    }


@router.get("/operations/compliance-checklist")
async def compliance_checklist(user: dict = Depends(get_current_user)):
    """Report 57: Compliance Checklist"""
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(5000)
    bills = await db.bills.find({"company_id": cid}, {"_id": 0, "tax_amount": 1}).to_list(10000)

    gst_parties = len([p for p in parties if p.get("gstin")])
    bills_with_tax = len([b for b in bills if b.get("tax_amount", 0) > 0])

    return {
        "report_name": "Compliance Checklist",
        "sections": {
            "gst_compliance": {"parties_with_gstin": gst_parties, "total_parties": len(parties), "bills_with_gst": bills_with_tax, "total_bills": len(bills)},
            "checklist": [{"item": "GSTIN verification for all parties", "status": "partial" if gst_parties < len(parties) else "complete", "detail": f"{gst_parties}/{len(parties)} verified"}, {"item": "GST charged on bills", "status": "partial", "detail": f"{bills_with_tax}/{len(bills)} bills have GST"}],
            "insights": [f"GST compliance: {_safe_div(gst_parties*100, len(parties)):.0f}% parties verified"]
        }
    }


@router.get("/operations/kpi-dashboard")
async def kpi_dashboard(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 58: KPI Dashboard"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)

    challans = await db.challans.find({"company_id": cid, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({"company_id": cid, **_date_filter("expense_date", sd, ed)}, {"_id": 0}).to_list(10000)
    receipts = await db.govt_receipts.find({"company_id": cid, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)

    income = sum(r.get("net_amount", 0) for r in receipts)
    # CANONICAL FIX: bills cost uses grand_total (includes tax/charges), excl salary from DK
    # Flag: R88_KPI_DASHBOARD_GRAND_TOTAL_V2
    bill_cost  = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
    dk_cost    = sum(e.get("amount", 0) for e in expenses if e.get("expense_type") != "salary")
    cost = bill_cost + dk_cost
    checked = sum(1 for d in challans + bills + payments + expenses if d.get("checked_status") == "checked")
    total_docs = len(challans) + len(bills) + len(payments) + len(expenses)

    return {
        "report_name": "KPI Dashboard",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "financial_kpis": {"revenue": income, "cost": cost, "profit": income - cost, "margin_pct": _safe_div((income - cost) * 100, income)},
            "operational_kpis": {"challans_created": len(challans), "bills_processed": len(bills), "payments_made": len(payments), "checking_rate": _safe_div(checked * 100, total_docs)},
            "insights": [f"Profit margin: {_safe_div((income-cost)*100, income):.1f}%", f"Document checking: {_safe_div(checked*100, total_docs):.0f}%"]
        }
    }


@router.get("/operations/mismatch-report")
async def mismatch_report(user: dict = Depends(get_current_user)):
    """Report 59: Challan-Bill Mismatch"""
    cid = user["company_id"]
    challans = await db.challans.find({"company_id": cid}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({"company_id": cid}, {"_id": 0}).to_list(10000)

    # Compare challan amounts vs bill amounts by party+site
    challan_totals = defaultdict(float)
    bill_totals = defaultdict(float)
    for c in challans:
        key = f"{c.get('party_id', '')}_{c.get('site_id', '')}"
        challan_totals[key] += c.get("total_amount", 0)
    for b in bills:
        key = f"{b.get('party_id', '')}_{b.get('site_id', '')}"
        bill_totals[key] += b.get("total_amount", 0)

    pm = await _party_map(cid)
    sm = await _site_map(cid)
    mismatches = []
    for key in set(list(challan_totals.keys()) + list(bill_totals.keys())):
        cv = challan_totals.get(key, 0)
        bv = bill_totals.get(key, 0)
        diff = abs(cv - bv)
        if diff > 0 and (cv > 0 or bv > 0):
            parts = key.split("_")
            pid = parts[0] if len(parts) > 0 else ""
            sid = parts[1] if len(parts) > 1 else ""
            mismatches.append({"party": pm.get(pid, {}).get("name", "Unknown"), "site": sm.get(sid, {}).get("name", "Unknown"), "challan_total": cv, "bill_total": bv, "difference": diff})

    return {
        "report_name": "Challan-Bill Mismatch Report",
        "sections": {
            "summary": {"total_mismatches": len(mismatches), "total_difference": sum(m["difference"] for m in mismatches)},
            "mismatches": sorted(mismatches, key=lambda x: x["difference"], reverse=True)[:30],
            "insights": [f"{len(mismatches)} party-site combinations with challan-bill differences"]
        }
    }


@router.get("/operations/summary-dashboard")
async def operations_summary(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 60: Operations Summary Dashboard"""
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)

    challans = await db.challans.find({"company_id": cid, **_date_filter("challan_date", sd, ed)}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({"company_id": cid, **_date_filter("bill_date", sd, ed)}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": cid, **_date_filter("payment_date", sd, ed)}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({"company_id": cid, **_date_filter("expense_date", sd, ed)}, {"_id": 0}).to_list(10000)
    receipts = await db.govt_receipts.find({"company_id": cid, **_date_filter("receipt_date", sd, ed)}, {"_id": 0}).to_list(10000)

    unchecked = sum(1 for d in challans + bills + payments + expenses if d.get("checked_status") != "checked")
    pending_approval = len([c for c in challans if c.get("status") == "pending"])

    return {
        "report_name": "Operations Summary Dashboard",
        "period": {"from": sd.isoformat()[:10], "to": ed.isoformat()[:10]},
        "sections": {
            "overview": {"challans": len(challans), "bills": len(bills), "payments": len(payments), "expenses": len(expenses), "receipts": len(receipts)},
            "alerts": {"unchecked_documents": unchecked, "pending_approvals": pending_approval},
            # CANONICAL FIX: total_billed uses grand_total; excl site_transfer_bill
            # Flag: R90_OPS_SUMMARY_GRAND_TOTAL_V2
            "financial": {"total_billed": sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") != "site_transfer_bill"), "total_paid": sum(p.get("amount", 0) for p in payments), "total_received": sum(r.get("net_amount", 0) for r in receipts), "total_expenses": sum(e.get("amount", 0) for e in expenses)},
            "insights": [f"{unchecked} documents pending verification", f"{pending_approval} challans pending approval"]
        }
    }


# ══════════════════════════════════════════════════════════════
# REPORT CATALOG + EXPORT
# ══════════════════════════════════════════════════════════════

@router.get("/catalog")
async def get_report_catalog(user: dict = Depends(get_current_user)):
    """Get complete catalog of all 60 reports organized by section"""
    return {
        "total_reports": 60,
        "sections": [
            {
                "id": "financial", "name": "Financial Reports", "icon": "indian-rupee",
                "description": "Revenue, expenses, cash flow, profitability and financial analysis",
                "reports": [
                    {"id": 1, "name": "Financial Summary Dashboard", "endpoint": "/financial/summary", "description": "Complete financial overview with P&L, cash flow, and key ratios"},
                    {"id": 2, "name": "Bills Analysis", "endpoint": "/financial/bills-analysis", "description": "Detailed analysis of all bills by type, party, and payment status"},
                    {"id": 3, "name": "Payments Analysis", "endpoint": "/financial/payments-analysis", "description": "Payment trends, modes, and party-wise breakdown"},
                    {"id": 4, "name": "Govt Receipts Analysis", "endpoint": "/financial/receipts-analysis", "description": "Receipt tracking with TDS, GST TDS, and retention analysis"},
                    {"id": 5, "name": "Expenses Analysis", "endpoint": "/financial/expenses-analysis", "description": "Category-wise expense breakdown and trends"},
                    {"id": 6, "name": "Cash Flow Statement", "endpoint": "/financial/cash-flow", "description": "Inflows, outflows, and net cash position"},
                    {"id": 7, "name": "Profitability Analysis", "endpoint": "/financial/profitability", "description": "Profit margins by site, project, and period"},
                    {"id": 9, "name": "Tax Summary", "endpoint": "/financial/tax-summary", "description": "GST and TDS summary"},
                    {"id": 10, "name": "Bank Reconciliation", "endpoint": "/financial/bank-reconciliation", "description": "Bank-wise transaction reconciliation"},
                    {"id": 11, "name": "Outstanding Payables", "endpoint": "/financial/outstanding-payables", "description": "Pending payments with aging analysis"},
                    {"id": 12, "name": "Outstanding Receivables", "endpoint": "/financial/outstanding-receivables", "description": "Pending receipts and retention money"}
                ]
            },
            {
                "id": "inventory", "name": "Inventory Reports", "icon": "package",
                "description": "Stock management, movement tracking, and inventory optimization",
                "reports": [
                    {"id": 13, "name": "Stock Summary", "endpoint": "/inventory/stock-summary", "description": "Current stock levels and values"},
                    {"id": 14, "name": "Stock Movement", "endpoint": "/inventory/movement-summary", "description": "Inward and outward movement analysis"},
                    {"id": 15, "name": "GRN Register", "endpoint": "/inventory/grn-register", "description": "Goods received notes register"},
                    {"id": 16, "name": "Consumption Analysis", "endpoint": "/inventory/consumption-analysis", "description": "Material consumption patterns"},
                    {"id": 17, "name": "Transfer Register", "endpoint": "/inventory/transfer-register", "description": "Inter-site transfer tracking"},
                    {"id": 18, "name": "Reorder Analysis", "endpoint": "/inventory/reorder-analysis", "description": "Items requiring reorder"},
                    {"id": 19, "name": "ABC Analysis", "endpoint": "/inventory/abc-analysis", "description": "Inventory categorization by value"},
                    {"id": 20, "name": "Dead Stock", "endpoint": "/inventory/dead-stock", "description": "Non-moving inventory identification"},
                    {"id": 21, "name": "Rate Variance", "endpoint": "/inventory/rate-variance", "description": "Purchase rate fluctuations"},
                    {"id": 22, "name": "Supplier-wise Purchase", "endpoint": "/inventory/supplier-wise-purchase", "description": "Purchase breakdown by supplier"},
                    {"id": 23, "name": "Site-wise Stock", "endpoint": "/inventory/site-wise-stock", "description": "Stock distribution across sites"},
                    {"id": 24, "name": "Expiry Tracking", "endpoint": "/inventory/expiry-tracking", "description": "Expiring material alerts"}
                ]
            },
            {
                "id": "projects", "name": "Project & Site Reports", "icon": "building-2",
                "description": "Project progress, site performance, and resource tracking",
                "reports": [
                    {"id": 25, "name": "Project Overview", "endpoint": "/projects/overview", "description": "All projects with budgets and status"},
                    {"id": 26, "name": "Site Performance", "endpoint": "/projects/site-performance", "description": "Site-wise KPIs and metrics"},
                    {"id": 27, "name": "Cost Analysis", "endpoint": "/projects/cost-analysis", "description": "Cost breakdown by project"},
                    {"id": 28, "name": "Progress Tracking", "endpoint": "/projects/progress-tracking", "description": "Milestone and completion tracking"},
                    {"id": 29, "name": "Resource Utilization", "endpoint": "/projects/resource-utilization", "description": "Manpower and equipment utilization"},
                    {"id": 30, "name": "Material vs Budget", "endpoint": "/projects/material-consumption-vs-budget", "description": "Material consumption against budget"},
                    {"id": 31, "name": "Labour Analysis", "endpoint": "/projects/labour-analysis", "description": "Labour costs and productivity"},
                    {"id": 32, "name": "Equipment Utilization", "endpoint": "/projects/equipment-utilization", "description": "Equipment usage tracking"},
                    {"id": 33, "name": "Subcontractor Performance", "endpoint": "/projects/subcontractor-performance", "description": "Subcontractor ratings and payments"},
                    {"id": 34, "name": "Daily Progress", "endpoint": "/projects/daily-progress", "description": "Day-wise work progress"},
                    {"id": 35, "name": "Weekly Summary", "endpoint": "/projects/weekly-summary", "description": "Weekly achievements"},
                    {"id": 36, "name": "Monthly Review", "endpoint": "/projects/monthly-review", "description": "Monthly performance review"}
                ]
            },
            {
                "id": "parties", "name": "Party & Vendor Reports", "icon": "users",
                "description": "Supplier analysis, ledgers, and vendor management",
                "reports": [
                    {"id": 37, "name": "Supplier Analysis", "endpoint": "/parties/supplier-analysis", "description": "Supplier performance and purchase analysis"},
                    {"id": 38, "name": "Party Ledger", "endpoint": "/parties/ledger/{party_id}", "description": "Party-wise transaction history", "requires_party": True},
                    {"id": 39, "name": "Subcontractor Analysis", "endpoint": "/parties/subcontractor-analysis", "description": "Subcontractor work and payments"},
                    {"id": 40, "name": "Labour Contractor Analysis", "endpoint": "/parties/labour-contractor-analysis", "description": "Labour contractor performance"},
                    {"id": 41, "name": "Outstanding Summary", "endpoint": "/parties/outstanding-summary", "description": "All outstanding balances"},
                    {"id": 42, "name": "Payment History", "endpoint": "/parties/payment-history", "description": "Historical payment patterns"},
                    {"id": 43, "name": "Credit Analysis", "endpoint": "/parties/credit-analysis", "description": "Credit exposure and risk"},
                    {"id": 44, "name": "New Parties", "endpoint": "/parties/new-parties", "description": "Recently added parties"},
                    {"id": 45, "name": "Inactive Parties", "endpoint": "/parties/inactive-parties", "description": "Parties with no recent transactions"},
                    {"id": 46, "name": "Rate Comparison", "endpoint": "/parties/rate-comparison", "description": "Compare rates across suppliers"},
                    {"id": 47, "name": "Compliance Status", "endpoint": "/parties/compliance-status", "description": "Party compliance verification"},
                    {"id": 48, "name": "Transaction Summary", "endpoint": "/parties/transaction-summary", "description": "Party transaction overview", "requires_party": True}
                ]
            },
            {
                "id": "operations", "name": "Operations & Compliance", "icon": "clipboard-check",
                "description": "Workflow tracking, audit trails, and compliance monitoring",
                "reports": [
                    {"id": 49, "name": "Challan Register", "endpoint": "/operations/challan-register", "description": "Complete challan register"},
                    {"id": 50, "name": "Checking Status", "endpoint": "/operations/checking-status", "description": "Document verification status"},
                    {"id": 51, "name": "Approval Workflow", "endpoint": "/operations/approval-workflow", "description": "Pending approvals"},
                    {"id": 52, "name": "Audit Trail", "endpoint": "/operations/audit-trail", "description": "System activity log"},
                    {"id": 53, "name": "User Activity", "endpoint": "/operations/user-activity", "description": "User-wise activity"},
                    {"id": 54, "name": "Data Quality", "endpoint": "/operations/data-quality", "description": "Data completeness check"},
                    {"id": 55, "name": "Document Aging", "endpoint": "/operations/document-aging", "description": "Age analysis of documents"},
                    {"id": 56, "name": "Exception Report", "endpoint": "/operations/exception-report", "description": "Unusual transactions"},
                    {"id": 57, "name": "Compliance Checklist", "endpoint": "/operations/compliance-checklist", "description": "Regulatory compliance"},
                    {"id": 58, "name": "KPI Dashboard", "endpoint": "/operations/kpi-dashboard", "description": "Key performance indicators"},
                    {"id": 59, "name": "Challan-Bill Mismatch", "endpoint": "/operations/mismatch-report", "description": "Discrepancy identification"},
                    {"id": 60, "name": "Operations Summary", "endpoint": "/operations/summary-dashboard", "description": "Overall operations overview"}
                ]
            }
        ]
    }


@router.get("/export/{section}/{report_slug}")
async def export_report(section: str, report_slug: str, format: str = "excel", period: str = "fy", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Universal export endpoint for any report"""
    import xlsxwriter
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    # Build the internal endpoint path
    endpoint = f"/api/reports/{section}/{report_slug}"

    # Call the report endpoint internally
    from starlette.testclient import TestClient
    # Instead of calling internally, we fetch the data directly
    # This is a simplified approach - we'll fetch data using the same DB
    cid = user["company_id"]
    sd, ed = get_date_range(period, from_date, to_date)

    # Generic data fetch based on section
    report_data = {"report_name": f"{section}/{report_slug}", "data": []}

    if format == "excel":
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Report")
        header_fmt = workbook.add_format({'bold': True, 'bg_color': '#1a365d', 'font_color': 'white', 'border': 1})
        cell_fmt = workbook.add_format({'border': 1})
        money_fmt = workbook.add_format({'border': 1, 'num_format': '#,##0.00'})

        worksheet.write(0, 0, f"Report: {section} / {report_slug}", workbook.add_format({'bold': True, 'font_size': 14}))
        worksheet.write(1, 0, f"Period: {sd.isoformat()[:10]} to {ed.isoformat()[:10]}")
        worksheet.write(2, 0, f"Generated: {datetime.now(timezone.utc).isoformat()[:19]}")

        # Fetch appropriate data based on section
        row = 4
        if section == "financial" and report_slug == "bills-analysis":
            q = {"company_id": cid, **_date_filter("bill_date", sd, ed)}
            if site_id: q["site_id"] = site_id
            bills = await db.bills.find(q, {"_id": 0}).to_list(10000)
            pm = await _party_map(cid)
            headers = ["Bill No", "Date", "Party", "Type", "Subtotal", "Tax", "Total", "Status"]
            for col, h in enumerate(headers):
                worksheet.write(row, col, h, header_fmt)
            for i, b in enumerate(bills):
                worksheet.write(row + 1 + i, 0, b.get("bill_no", ""), cell_fmt)
                worksheet.write(row + 1 + i, 1, b.get("bill_date", ""), cell_fmt)
                worksheet.write(row + 1 + i, 2, pm.get(b.get("party_id"), {}).get("name", ""), cell_fmt)
                worksheet.write(row + 1 + i, 3, b.get("bill_type", ""), cell_fmt)
                worksheet.write(row + 1 + i, 4, b.get("subtotal", 0), money_fmt)
                worksheet.write(row + 1 + i, 5, b.get("tax_amount", 0), money_fmt)
                worksheet.write(row + 1 + i, 6, b.get("total_amount", 0), money_fmt)
                worksheet.write(row + 1 + i, 7, b.get("checked_status", ""), cell_fmt)
        elif section == "financial" and report_slug == "payments-analysis":
            q = {"company_id": cid, **_date_filter("payment_date", sd, ed)}
            if site_id: q["site_id"] = site_id
            payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
            pm = await _party_map(cid)
            headers = ["Payment No", "Date", "Party", "Type", "Amount", "Mode", "Status"]
            for col, h in enumerate(headers):
                worksheet.write(row, col, h, header_fmt)
            for i, p in enumerate(payments):
                worksheet.write(row + 1 + i, 0, p.get("payment_no", ""), cell_fmt)
                worksheet.write(row + 1 + i, 1, p.get("payment_date", ""), cell_fmt)
                worksheet.write(row + 1 + i, 2, pm.get(p.get("party_id"), {}).get("name", ""), cell_fmt)
                worksheet.write(row + 1 + i, 3, p.get("payment_type", ""), cell_fmt)
                worksheet.write(row + 1 + i, 4, p.get("amount", 0), money_fmt)
                worksheet.write(row + 1 + i, 5, "Cash" if p.get("is_cash") else "Bank", cell_fmt)
                worksheet.write(row + 1 + i, 6, p.get("checked_status", ""), cell_fmt)
        elif section == "operations" and report_slug == "challan-register":
            q = {"company_id": cid, **_date_filter("challan_date", sd, ed)}
            if site_id: q["site_id"] = site_id
            challans = await db.challans.find(q, {"_id": 0}).to_list(10000)
            pm = await _party_map(cid)
            headers = ["Challan No", "Date", "Party", "Vehicle", "Amount", "Status", "Checked"]
            for col, h in enumerate(headers):
                worksheet.write(row, col, h, header_fmt)
            for i, c in enumerate(challans):
                worksheet.write(row + 1 + i, 0, c.get("challan_no", ""), cell_fmt)
                worksheet.write(row + 1 + i, 1, c.get("challan_date", ""), cell_fmt)
                worksheet.write(row + 1 + i, 2, pm.get(c.get("party_id"), {}).get("name", ""), cell_fmt)
                worksheet.write(row + 1 + i, 3, c.get("vehicle_no", ""), cell_fmt)
                worksheet.write(row + 1 + i, 4, c.get("total_amount", 0), money_fmt)
                worksheet.write(row + 1 + i, 5, c.get("status", ""), cell_fmt)
                worksheet.write(row + 1 + i, 6, c.get("checked_status", ""), cell_fmt)
        else:
            worksheet.write(row, 0, "Export available for this report type", cell_fmt)

        workbook.close()
        output.seek(0)
        filename = f"{section}_{report_slug}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx"
        return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={filename}"})

    else:  # PDF
        output = io.BytesIO()
        doc = SimpleDocTemplate(output, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"Report: {section} / {report_slug}", styles['Title']),
            Paragraph(f"Period: {sd.isoformat()[:10]} to {ed.isoformat()[:10]}", styles['Normal']),
            Spacer(1, 20)
        ]
        data = [["Report exported successfully. Use Excel format for detailed data."]]
        t = Table(data)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.grey), ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke), ('GRID', (0, 0), (-1, -1), 1, colors.black)]))
        elements.append(t)
        doc.build(elements)
        output.seek(0)
        filename = f"{section}_{report_slug}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf"
        return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
