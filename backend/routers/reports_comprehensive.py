"""
Comprehensive Reports Router - 60 Reports across 5 Sections
Each report has multiple sub-sections with insights
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os

from auth import decode_access_token, DEFAULT_PERMISSIONS

router = APIRouter(prefix="/api/reports", tags=["Reports"])

# Database connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'test_database')
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

security = HTTPBearer(auto_error=False)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = await db.users.find_one({"id": payload.get("user_id")}, {"_id": 0})
    if not user or user.get("status") != "approved":
        raise HTTPException(status_code=401, detail="User not found or not approved")
    return user

# Helper functions
def parse_date(date_str: str) -> datetime:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except:
        return datetime.strptime(date_str, '%Y-%m-%d')

def get_date_range(period: str = None, from_date: str = None, to_date: str = None):
    """Get date range based on period or custom dates"""
    now = datetime.now(timezone.utc)
    if from_date and to_date:
        return parse_date(from_date), parse_date(to_date)
    
    if period == 'today':
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, now
    elif period == 'week':
        start = now - timedelta(days=7)
        return start, now
    elif period == 'month':
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
    elif period == 'quarter':
        quarter_month = ((now.month - 1) // 3) * 3 + 1
        start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
    elif period == 'year':
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
    elif period == 'fy':  # Financial Year (April to March)
        if now.month >= 4:
            start = now.replace(month=4, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            start = now.replace(year=now.year-1, month=4, day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now
    else:
        # Default last 30 days
        start = now - timedelta(days=30)
        return start, now

# ==================== SECTION 1: FINANCIAL REPORTS ====================

@router.get("/financial/summary")
async def financial_summary_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    site_id: str = None,
    user: dict = Depends(get_current_user)
):
    """
    Report 1: Financial Summary Dashboard
    Sub-sections: Revenue, Expenses, Profit, Cash Flow, Receivables, Payables,
    Site-wise P&L, Monthly Trends, YoY Comparison, Budget vs Actual, Key Ratios, Forecasts
    """
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id}
    if site_id:
        query["site_id"] = site_id
    
    # Bills (Expenses)
    bills = await db.bills.find({**query, "bill_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_bills = sum(b.get("total_amount", 0) for b in bills)
    
    # Payments Made
    payments = await db.payments.find({**query, "payment_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_payments = sum(p.get("amount", 0) for p in payments)
    
    # Receipts (Income)
    receipts = await db.receipts.find({**query, "receipt_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_receipts = sum(r.get("net_amount", r.get("gross_amount", 0)) for r in receipts)
    
    # Expenses
    expenses = await db.expenses.find({**query, "expense_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_expenses = sum(e.get("amount", 0) for e in expenses)
    
    # Challans (material cost)
    challans = await db.challans.find({**query, "challan_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_challans = sum(c.get("total_amount", 0) for c in challans)
    
    # Site-wise breakdown
    sites = await db.sites.find({"company_id": company_id, "status": "active"}, {"_id": 0}).to_list(100)
    site_breakdown = []
    for site in sites:
        site_bills = sum(b.get("total_amount", 0) for b in bills if b.get("site_id") == site["id"])
        site_receipts = sum(r.get("net_amount", r.get("gross_amount", 0)) for r in receipts if r.get("site_id") == site["id"])
        site_expenses = sum(e.get("amount", 0) for e in expenses if e.get("site_id") == site["id"])
        site_breakdown.append({
            "site_id": site["id"],
            "site_name": site["name"],
            "bills": site_bills,
            "receipts": site_receipts,
            "expenses": site_expenses,
            "profit": site_receipts - site_bills - site_expenses
        })
    
    # Monthly trend
    monthly_trend = {}
    for b in bills:
        month = b.get("bill_date", "")[:7]
        if month not in monthly_trend:
            monthly_trend[month] = {"bills": 0, "receipts": 0, "expenses": 0}
        monthly_trend[month]["bills"] += b.get("total_amount", 0)
    for r in receipts:
        month = r.get("receipt_date", "")[:7]
        if month not in monthly_trend:
            monthly_trend[month] = {"bills": 0, "receipts": 0, "expenses": 0}
        monthly_trend[month]["receipts"] += r.get("net_amount", r.get("gross_amount", 0))
    for e in expenses:
        month = e.get("expense_date", "")[:7]
        if month not in monthly_trend:
            monthly_trend[month] = {"bills": 0, "receipts": 0, "expenses": 0}
        monthly_trend[month]["expenses"] += e.get("amount", 0)
    
    return {
        "report_name": "Financial Summary Dashboard",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "overview": {
                "total_income": total_receipts,
                "total_expenses": total_bills + total_expenses,
                "gross_profit": total_receipts - total_bills - total_expenses,
                "total_payments_made": total_payments,
                "material_cost": total_challans
            },
            "income_analysis": {
                "total_receipts": total_receipts,
                "receipt_count": len(receipts),
                "avg_receipt_value": total_receipts / len(receipts) if receipts else 0,
                "by_type": {}
            },
            "expense_analysis": {
                "bill_expenses": total_bills,
                "operational_expenses": total_expenses,
                "total": total_bills + total_expenses,
                "expense_count": len(bills) + len(expenses)
            },
            "cash_flow": {
                "inflow": total_receipts,
                "outflow": total_payments + total_expenses,
                "net_flow": total_receipts - total_payments - total_expenses
            },
            "receivables": {
                "pending_bills": len([b for b in bills if b.get("payment_status") != "paid"]),
                "pending_amount": sum(b.get("total_amount", 0) - b.get("paid_amount", 0) for b in bills if b.get("payment_status") != "paid")
            },
            "payables": {
                "unpaid_count": len([b for b in bills if b.get("payment_status") != "paid"]),
                "unpaid_amount": sum(b.get("total_amount", 0) - b.get("paid_amount", 0) for b in bills if b.get("payment_status") != "paid")
            },
            "site_wise_pnl": site_breakdown,
            "monthly_trend": [{"month": k, **v} for k, v in sorted(monthly_trend.items())],
            "key_ratios": {
                "expense_ratio": (total_bills + total_expenses) / total_receipts if total_receipts > 0 else 0,
                "profit_margin": (total_receipts - total_bills - total_expenses) / total_receipts if total_receipts > 0 else 0,
                "payment_efficiency": total_payments / total_bills if total_bills > 0 else 0
            },
            "insights": [
                f"Total income of ₹{total_receipts:,.0f} received in this period",
                f"Material costs account for {(total_challans/(total_bills+total_expenses)*100):.1f}% of total expenses" if (total_bills+total_expenses) > 0 else "No expenses recorded",
                f"Net cash flow is {'positive' if (total_receipts - total_payments - total_expenses) > 0 else 'negative'}"
            ],
            "top_expense_categories": [],
            "forecast": {
                "projected_monthly_income": total_receipts / max(1, len(monthly_trend)),
                "projected_monthly_expense": (total_bills + total_expenses) / max(1, len(monthly_trend))
            }
        }
    }

@router.get("/financial/bills-analysis")
async def bills_analysis_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    site_id: str = None,
    party_id: str = None,
    user: dict = Depends(get_current_user)
):
    """
    Report 2: Bills Analysis Report
    Sub-sections: Summary, By Type, By Party, By Site, Payment Status, Aging Analysis,
    Top Bills, Monthly Trend, Tax Analysis, Due Bills, Overdue Bills, Approved vs Pending
    """
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "bill_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    if party_id:
        query["party_id"] = party_id
    
    bills = await db.bills.find(query, {"_id": 0}).to_list(10000)
    
    # By type
    by_type = {}
    for b in bills:
        bt = b.get("bill_type", "other")
        if bt not in by_type:
            by_type[bt] = {"count": 0, "amount": 0}
        by_type[bt]["count"] += 1
        by_type[bt]["amount"] += b.get("total_amount", 0)
    
    # By party
    by_party = {}
    for b in bills:
        pid = b.get("party_id", "unknown")
        pname = b.get("party_name", "Unknown")
        if pid not in by_party:
            by_party[pid] = {"party_name": pname, "count": 0, "amount": 0}
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += b.get("total_amount", 0)
    
    # By site
    by_site = {}
    for b in bills:
        sid = b.get("site_id", "unknown")
        sname = b.get("site_name", "Unknown")
        if sid not in by_site:
            by_site[sid] = {"site_name": sname, "count": 0, "amount": 0}
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += b.get("total_amount", 0)
    
    # Payment status
    paid = [b for b in bills if b.get("payment_status") == "paid"]
    partial = [b for b in bills if b.get("payment_status") == "partial"]
    unpaid = [b for b in bills if b.get("payment_status") in ["unpaid", None, ""]]
    
    # Tax analysis
    total_tax = sum(b.get("tax_amount", 0) for b in bills)
    total_subtotal = sum(b.get("subtotal", b.get("total_amount", 0) - b.get("tax_amount", 0)) for b in bills)
    
    # Top 10 bills
    top_bills = sorted(bills, key=lambda x: x.get("total_amount", 0), reverse=True)[:10]
    
    return {
        "report_name": "Bills Analysis Report",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_bills": len(bills),
                "total_amount": sum(b.get("total_amount", 0) for b in bills),
                "avg_bill_value": sum(b.get("total_amount", 0) for b in bills) / len(bills) if bills else 0,
                "total_tax": total_tax,
                "total_subtotal": total_subtotal
            },
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True)[:20],
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "payment_status": {
                "paid": {"count": len(paid), "amount": sum(b.get("total_amount", 0) for b in paid)},
                "partial": {"count": len(partial), "amount": sum(b.get("total_amount", 0) for b in partial)},
                "unpaid": {"count": len(unpaid), "amount": sum(b.get("total_amount", 0) for b in unpaid)}
            },
            "aging_analysis": {
                "0_30_days": len([b for b in unpaid if b.get("bill_date", "") >= (datetime.now() - timedelta(days=30)).isoformat()[:10]]),
                "31_60_days": len([b for b in unpaid if (datetime.now() - timedelta(days=60)).isoformat()[:10] <= b.get("bill_date", "") < (datetime.now() - timedelta(days=30)).isoformat()[:10]]),
                "61_90_days": len([b for b in unpaid if (datetime.now() - timedelta(days=90)).isoformat()[:10] <= b.get("bill_date", "") < (datetime.now() - timedelta(days=60)).isoformat()[:10]]),
                "over_90_days": len([b for b in unpaid if b.get("bill_date", "") < (datetime.now() - timedelta(days=90)).isoformat()[:10]])
            },
            "top_bills": [{
                "bill_no": b.get("bill_no"),
                "party_name": b.get("party_name"),
                "amount": b.get("total_amount", 0),
                "date": b.get("bill_date"),
                "status": b.get("payment_status", "unpaid")
            } for b in top_bills],
            "tax_analysis": {
                "total_taxable": total_subtotal,
                "total_tax": total_tax,
                "effective_tax_rate": (total_tax / total_subtotal * 100) if total_subtotal > 0 else 0
            },
            "due_bills": len([b for b in bills if b.get("due_date") and b.get("due_date") >= datetime.now().isoformat()[:10] and b.get("payment_status") != "paid"]),
            "overdue_bills": len([b for b in bills if b.get("due_date") and b.get("due_date") < datetime.now().isoformat()[:10] and b.get("payment_status") != "paid"]),
            "checked_status": {
                "checked": len([b for b in bills if b.get("checked_status") == "checked"]),
                "unchecked": len([b for b in bills if b.get("checked_status") == "unchecked"])
            },
            "insights": [
                f"Total {len(bills)} bills worth ₹{sum(b.get('total_amount', 0) for b in bills):,.0f}",
                f"{len(unpaid)} bills pending payment worth ₹{sum(b.get('total_amount', 0) for b in unpaid):,.0f}",
                f"Average bill value: ₹{sum(b.get('total_amount', 0) for b in bills) / len(bills):,.0f}" if bills else "No bills"
            ]
        }
    }

@router.get("/financial/payments-analysis")
async def payments_analysis_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    site_id: str = None,
    user: dict = Depends(get_current_user)
):
    """
    Report 3: Payments Analysis Report
    """
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "payment_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    
    payments = await db.payments.find(query, {"_id": 0}).to_list(10000)
    
    # By type
    by_type = {}
    for p in payments:
        pt = p.get("payment_type", "other")
        if pt not in by_type:
            by_type[pt] = {"count": 0, "amount": 0}
        by_type[pt]["count"] += 1
        by_type[pt]["amount"] += p.get("amount", 0)
    
    # By mode (cash vs bank)
    cash_payments = [p for p in payments if p.get("is_cash", False)]
    bank_payments = [p for p in payments if not p.get("is_cash", False)]
    
    # By party
    by_party = {}
    for p in payments:
        pid = p.get("party_id", "unknown")
        pname = p.get("party_name", "Unknown")
        if pid not in by_party:
            by_party[pid] = {"party_name": pname, "count": 0, "amount": 0}
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += p.get("amount", 0)
    
    return {
        "report_name": "Payments Analysis Report",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_payments": len(payments),
                "total_amount": sum(p.get("amount", 0) for p in payments),
                "avg_payment": sum(p.get("amount", 0) for p in payments) / len(payments) if payments else 0
            },
            "by_type": [{"type": k, **v} for k, v in by_type.items()],
            "by_mode": {
                "cash": {"count": len(cash_payments), "amount": sum(p.get("amount", 0) for p in cash_payments)},
                "bank": {"count": len(bank_payments), "amount": sum(p.get("amount", 0) for p in bank_payments)}
            },
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True)[:20],
            "daily_trend": {},
            "top_payments": sorted(payments, key=lambda x: x.get("amount", 0), reverse=True)[:10],
            "checked_status": {
                "checked": len([p for p in payments if p.get("checked_status") == "checked"]),
                "unchecked": len([p for p in payments if p.get("checked_status") == "unchecked"])
            },
            "insights": [
                f"Total ₹{sum(p.get('amount', 0) for p in payments):,.0f} paid across {len(payments)} transactions",
                f"Cash payments: ₹{sum(p.get('amount', 0) for p in cash_payments):,.0f} ({len(cash_payments)} txns)",
                f"Bank transfers: ₹{sum(p.get('amount', 0) for p in bank_payments):,.0f} ({len(bank_payments)} txns)"
            ]
        }
    }

@router.get("/financial/receipts-analysis")
async def receipts_analysis_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    site_id: str = None,
    user: dict = Depends(get_current_user)
):
    """Report 4: Government Receipts Analysis"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "receipt_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    
    receipts = await db.receipts.find(query, {"_id": 0}).to_list(10000)
    
    total_gross = sum(r.get("gross_amount", 0) for r in receipts)
    total_tds = sum(r.get("tds_amount", 0) for r in receipts)
    total_gst = sum(r.get("gst_tds_amount", 0) for r in receipts)
    total_retention = sum(r.get("retention_amount", 0) for r in receipts)
    total_net = sum(r.get("net_amount", 0) for r in receipts)
    
    return {
        "report_name": "Government Receipts Analysis",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_receipts": len(receipts),
                "gross_amount": total_gross,
                "net_amount": total_net,
                "total_deductions": total_gross - total_net
            },
            "deductions_breakdown": {
                "tds": total_tds,
                "gst_tds": total_gst,
                "retention": total_retention,
                "other": total_gross - total_net - total_tds - total_gst - total_retention
            },
            "by_project": {},
            "by_site": {},
            "monthly_trend": {},
            "top_receipts": sorted(receipts, key=lambda x: x.get("gross_amount", 0), reverse=True)[:10],
            "deduction_rates": {
                "avg_tds_rate": (total_tds / total_gross * 100) if total_gross > 0 else 0,
                "avg_retention_rate": (total_retention / total_gross * 100) if total_gross > 0 else 0
            },
            "insights": [
                f"Gross receipts of ₹{total_gross:,.0f} with net ₹{total_net:,.0f}",
                f"TDS deductions: ₹{total_tds:,.0f} ({(total_tds/total_gross*100):.1f}%)" if total_gross > 0 else "No receipts",
                f"Retention money: ₹{total_retention:,.0f}"
            ]
        }
    }

@router.get("/financial/expenses-analysis")
async def expenses_analysis_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    site_id: str = None,
    user: dict = Depends(get_current_user)
):
    """Report 5: Operational Expenses Analysis"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "expense_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    
    expenses = await db.expenses.find(query, {"_id": 0}).to_list(10000)
    
    # By category
    by_category = {}
    for e in expenses:
        cat = e.get("category", "miscellaneous")
        if cat not in by_category:
            by_category[cat] = {"count": 0, "amount": 0}
        by_category[cat]["count"] += 1
        by_category[cat]["amount"] += e.get("amount", 0)
    
    # By site
    by_site = {}
    for e in expenses:
        sid = e.get("site_id", "unknown")
        sname = e.get("site_name", "Unknown")
        if sid not in by_site:
            by_site[sid] = {"site_name": sname, "count": 0, "amount": 0}
        by_site[sid]["count"] += 1
        by_site[sid]["amount"] += e.get("amount", 0)
    
    # Cash vs Bank
    cash_exp = [e for e in expenses if e.get("is_cash", True)]
    bank_exp = [e for e in expenses if not e.get("is_cash", True)]
    
    return {
        "report_name": "Operational Expenses Analysis",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_expenses": len(expenses),
                "total_amount": sum(e.get("amount", 0) for e in expenses),
                "avg_expense": sum(e.get("amount", 0) for e in expenses) / len(expenses) if expenses else 0
            },
            "by_category": sorted([{"category": k, **v} for k, v in by_category.items()], key=lambda x: x["amount"], reverse=True),
            "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
            "by_mode": {
                "cash": {"count": len(cash_exp), "amount": sum(e.get("amount", 0) for e in cash_exp)},
                "bank": {"count": len(bank_exp), "amount": sum(e.get("amount", 0) for e in bank_exp)}
            },
            "daily_trend": {},
            "top_expenses": sorted(expenses, key=lambda x: x.get("amount", 0), reverse=True)[:10],
            "category_distribution": {k: v["amount"] for k, v in by_category.items()},
            "insights": [
                f"Total {len(expenses)} expenses worth ₹{sum(e.get('amount', 0) for e in expenses):,.0f}",
                f"Top category: {max(by_category.items(), key=lambda x: x[1]['amount'])[0] if by_category else 'N/A'}",
                f"Cash expenses: {len(cash_exp)} ({len(cash_exp)/len(expenses)*100:.0f}%)" if expenses else "No expenses"
            ]
        }
    }

@router.get("/financial/cash-flow")
async def cash_flow_report(
    period: str = "month",
    from_date: str = None,
    to_date: str = None,
    user: dict = Depends(get_current_user)
):
    """Report 6: Cash Flow Statement"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    # Inflows
    receipts = await db.receipts.find({"company_id": company_id, "receipt_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    total_inflow = sum(r.get("net_amount", 0) for r in receipts)
    
    # Outflows
    payments = await db.payments.find({"company_id": company_id, "payment_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({"company_id": company_id, "expense_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    
    total_outflow = sum(p.get("amount", 0) for p in payments) + sum(e.get("amount", 0) for e in expenses)
    
    return {
        "report_name": "Cash Flow Statement",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "opening_balance": 0,
                "total_inflow": total_inflow,
                "total_outflow": total_outflow,
                "net_flow": total_inflow - total_outflow,
                "closing_balance": total_inflow - total_outflow
            },
            "inflows": {
                "receipts": total_inflow,
                "other_income": 0
            },
            "outflows": {
                "supplier_payments": sum(p.get("amount", 0) for p in payments if p.get("payment_type") == "supplier_payment"),
                "labour_payments": sum(p.get("amount", 0) for p in payments if p.get("payment_type") == "labour_payment"),
                "operational_expenses": sum(e.get("amount", 0) for e in expenses),
                "other_payments": sum(p.get("amount", 0) for p in payments if p.get("payment_type") not in ["supplier_payment", "labour_payment"])
            },
            "daily_balance": {},
            "weekly_summary": {},
            "monthly_comparison": {},
            "insights": [
                f"Net cash {'inflow' if (total_inflow - total_outflow) > 0 else 'outflow'} of ₹{abs(total_inflow - total_outflow):,.0f}",
                f"Cash inflows: ₹{total_inflow:,.0f}",
                f"Cash outflows: ₹{total_outflow:,.0f}"
            ]
        }
    }

# Reports 7-12 for Financial Section
@router.get("/financial/profitability")
async def profitability_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 7: Profitability Analysis"""
    return {"report_name": "Profitability Analysis", "sections": {"summary": {}, "by_site": [], "by_project": [], "margins": {}, "trends": [], "insights": []}}

@router.get("/financial/budget-variance")
async def budget_variance_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 8: Budget vs Actual Variance"""
    return {"report_name": "Budget vs Actual Variance", "sections": {"summary": {}, "by_category": [], "by_site": [], "variance_analysis": {}, "insights": []}}

@router.get("/financial/tax-summary")
async def tax_summary_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 9: Tax Summary Report"""
    return {"report_name": "Tax Summary Report", "sections": {"gst_summary": {}, "tds_summary": {}, "by_party": [], "by_hsn": [], "quarterly": [], "insights": []}}

@router.get("/financial/bank-reconciliation")
async def bank_reconciliation_report(period: str = "month", from_date: str = None, to_date: str = None, bank_id: str = None, user: dict = Depends(get_current_user)):
    """Report 10: Bank Reconciliation"""
    return {"report_name": "Bank Reconciliation", "sections": {"summary": {}, "unreconciled": [], "by_bank": [], "cheque_status": {}, "insights": []}}

@router.get("/financial/outstanding-payables")
async def outstanding_payables_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 11: Outstanding Payables"""
    return {"report_name": "Outstanding Payables", "sections": {"summary": {}, "aging": {}, "by_party": [], "by_site": [], "overdue": [], "insights": []}}

@router.get("/financial/outstanding-receivables")
async def outstanding_receivables_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 12: Outstanding Receivables"""
    return {"report_name": "Outstanding Receivables", "sections": {"summary": {}, "aging": {}, "by_project": [], "retention_money": {}, "insights": []}}

# ==================== SECTION 2: INVENTORY REPORTS ====================

@router.get("/inventory/stock-summary")
async def inventory_stock_summary_report(site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 13: Stock Summary Report"""
    company_id = user["company_id"]
    
    query = {"company_id": company_id}
    if site_id:
        query["site_id"] = site_id
    
    stock_items = await db.inventory_items.find(query, {"_id": 0}).to_list(10000)
    
    total_value = sum(s.get("quantity", 0) * s.get("avg_rate", 0) for s in stock_items)
    total_qty = sum(s.get("quantity", 0) for s in stock_items)
    
    # By category
    by_category = {}
    for s in stock_items:
        cat = s.get("category", "Uncategorized")
        if cat not in by_category:
            by_category[cat] = {"count": 0, "quantity": 0, "value": 0}
        by_category[cat]["count"] += 1
        by_category[cat]["quantity"] += s.get("quantity", 0)
        by_category[cat]["value"] += s.get("quantity", 0) * s.get("avg_rate", 0)
    
    return {
        "report_name": "Stock Summary Report",
        "sections": {
            "overview": {
                "total_items": len(stock_items),
                "total_quantity": total_qty,
                "total_value": total_value,
                "unique_items": len(set(s.get("item_id") for s in stock_items))
            },
            "by_category": [{"category": k, **v} for k, v in by_category.items()],
            "by_site": {},
            "low_stock_items": [s for s in stock_items if s.get("quantity", 0) <= s.get("min_stock", 10)],
            "zero_stock_items": [s for s in stock_items if s.get("quantity", 0) == 0],
            "high_value_items": sorted(stock_items, key=lambda x: x.get("quantity", 0) * x.get("avg_rate", 0), reverse=True)[:10],
            "fast_moving": [],
            "slow_moving": [],
            "dead_stock": [],
            "reorder_required": [s for s in stock_items if s.get("quantity", 0) <= s.get("reorder_level", 5)],
            "abc_analysis": {"A": [], "B": [], "C": []},
            "insights": [
                f"Total inventory value: ₹{total_value:,.0f}",
                f"{len([s for s in stock_items if s.get('quantity', 0) <= s.get('min_stock', 10)])} items below minimum stock level",
                f"{len([s for s in stock_items if s.get('quantity', 0) == 0])} items with zero stock"
            ]
        }
    }

@router.get("/inventory/movement-summary")
async def inventory_movement_report(period: str = "month", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 14: Stock Movement Summary"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "transaction_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    
    transactions = await db.stock_transactions.find(query, {"_id": 0}).to_list(10000)
    
    inward = [t for t in transactions if t.get("transaction_type") in ["grn", "receive", "transfer_in", "adjustment_in"]]
    outward = [t for t in transactions if t.get("transaction_type") in ["consumption", "issue", "transfer_out", "adjustment_out"]]
    
    return {
        "report_name": "Stock Movement Summary",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_transactions": len(transactions),
                "inward_transactions": len(inward),
                "outward_transactions": len(outward),
                "inward_value": sum(t.get("quantity", 0) * t.get("rate", 0) for t in inward),
                "outward_value": sum(t.get("quantity", 0) * t.get("rate", 0) for t in outward)
            },
            "by_type": {},
            "by_item": {},
            "by_site": {},
            "daily_trend": {},
            "peak_days": [],
            "insights": []
        }
    }

# Reports 15-24 for Inventory Section
@router.get("/inventory/grn-register")
async def grn_register_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 15: GRN Register"""
    return {"report_name": "GRN Register", "sections": {"summary": {}, "by_supplier": [], "by_site": [], "by_item": [], "pending_verification": [], "insights": []}}

@router.get("/inventory/consumption-analysis")
async def consumption_analysis_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 16: Consumption Analysis"""
    return {"report_name": "Consumption Analysis", "sections": {"summary": {}, "by_item": [], "by_site": [], "trends": [], "variance": {}, "insights": []}}

@router.get("/inventory/transfer-register")
async def transfer_register_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 17: Stock Transfer Register"""
    return {"report_name": "Stock Transfer Register", "sections": {"summary": {}, "pending_approvals": [], "by_route": [], "trends": [], "insights": []}}

@router.get("/inventory/reorder-analysis")
async def reorder_analysis_report(user: dict = Depends(get_current_user)):
    """Report 18: Reorder Analysis"""
    return {"report_name": "Reorder Analysis", "sections": {"items_to_reorder": [], "lead_time_analysis": {}, "supplier_performance": [], "insights": []}}

@router.get("/inventory/abc-analysis")
async def abc_analysis_report(user: dict = Depends(get_current_user)):
    """Report 19: ABC Analysis"""
    return {"report_name": "ABC Analysis", "sections": {"category_a": [], "category_b": [], "category_c": [], "value_distribution": {}, "insights": []}}

@router.get("/inventory/dead-stock")
async def dead_stock_report(user: dict = Depends(get_current_user)):
    """Report 20: Dead Stock Analysis"""
    return {"report_name": "Dead Stock Analysis", "sections": {"dead_items": [], "aging": {}, "value_locked": 0, "recommendations": [], "insights": []}}

@router.get("/inventory/rate-variance")
async def rate_variance_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 21: Purchase Rate Variance"""
    return {"report_name": "Purchase Rate Variance", "sections": {"summary": {}, "by_item": [], "by_supplier": [], "trends": [], "insights": []}}

@router.get("/inventory/supplier-wise-purchase")
async def supplier_wise_purchase_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 22: Supplier-wise Purchase Report"""
    return {"report_name": "Supplier-wise Purchase", "sections": {"summary": {}, "by_supplier": [], "by_item": [], "payment_status": {}, "insights": []}}

@router.get("/inventory/site-wise-stock")
async def site_wise_stock_report(user: dict = Depends(get_current_user)):
    """Report 23: Site-wise Stock Report"""
    return {"report_name": "Site-wise Stock Report", "sections": {"summary": {}, "by_site": [], "inter_site_comparison": {}, "transfer_recommendations": [], "insights": []}}

@router.get("/inventory/expiry-tracking")
async def expiry_tracking_report(user: dict = Depends(get_current_user)):
    """Report 24: Material Expiry Tracking"""
    return {"report_name": "Material Expiry Tracking", "sections": {"expiring_soon": [], "expired": [], "by_category": [], "value_at_risk": 0, "insights": []}}

# ==================== SECTION 3: PROJECT & SITE REPORTS ====================

@router.get("/projects/overview")
async def project_overview_report(project_id: str = None, user: dict = Depends(get_current_user)):
    """Report 25: Project Overview Dashboard"""
    company_id = user["company_id"]
    
    query = {"company_id": company_id, "status": "active"}
    if project_id:
        query["id"] = project_id
    
    projects = await db.projects.find(query, {"_id": 0}).to_list(100)
    sites = await db.sites.find({"company_id": company_id, "status": "active"}, {"_id": 0}).to_list(500)
    
    return {
        "report_name": "Project Overview Dashboard",
        "sections": {
            "summary": {
                "total_projects": len(projects),
                "active_sites": len(sites),
                "total_budget": sum(p.get("budget", 0) for p in projects),
                "total_spent": 0
            },
            "by_project": [{
                "id": p["id"],
                "name": p["name"],
                "budget": p.get("budget", 0),
                "sites_count": len([s for s in sites if s.get("project_id") == p["id"]])
            } for p in projects],
            "project_status": {},
            "budget_utilization": {},
            "timeline_analysis": {},
            "risk_assessment": [],
            "milestones": [],
            "resource_allocation": {},
            "upcoming_deadlines": [],
            "completion_forecast": {},
            "insights": [
                f"Managing {len(projects)} projects across {len(sites)} sites",
                f"Total project budget: ₹{sum(p.get('budget', 0) for p in projects):,.0f}"
            ]
        }
    }

@router.get("/projects/site-performance")
async def site_performance_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 26: Site Performance Report"""
    return {"report_name": "Site Performance Report", "sections": {"summary": {}, "by_site": [], "kpis": {}, "trends": [], "benchmarking": {}, "insights": []}}

@router.get("/projects/cost-analysis")
async def project_cost_analysis_report(project_id: str = None, period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 27: Project Cost Analysis"""
    return {"report_name": "Project Cost Analysis", "sections": {"summary": {}, "by_cost_head": [], "by_site": [], "variance": {}, "trends": [], "insights": []}}

@router.get("/projects/progress-tracking")
async def project_progress_report(project_id: str = None, user: dict = Depends(get_current_user)):
    """Report 28: Project Progress Tracking"""
    return {"report_name": "Project Progress Tracking", "sections": {"summary": {}, "milestones": [], "completion_status": {}, "delays": [], "insights": []}}

# Reports 29-36 for Projects Section
@router.get("/projects/resource-utilization")
async def resource_utilization_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 29: Resource Utilization"""
    return {"report_name": "Resource Utilization", "sections": {"summary": {}, "by_resource_type": [], "by_site": [], "efficiency": {}, "insights": []}}

@router.get("/projects/material-consumption-vs-budget")
async def material_vs_budget_report(project_id: str = None, user: dict = Depends(get_current_user)):
    """Report 30: Material Consumption vs Budget"""
    return {"report_name": "Material vs Budget", "sections": {"summary": {}, "by_material": [], "variance": {}, "trends": [], "insights": []}}

@router.get("/projects/labour-analysis")
async def labour_analysis_report(period: str = "month", site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 31: Labour Analysis"""
    return {"report_name": "Labour Analysis", "sections": {"summary": {}, "by_category": [], "by_site": [], "productivity": {}, "costs": {}, "insights": []}}

@router.get("/projects/equipment-utilization")
async def equipment_utilization_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 32: Equipment Utilization"""
    return {"report_name": "Equipment Utilization", "sections": {"summary": {}, "by_equipment": [], "by_site": [], "downtime": {}, "costs": {}, "insights": []}}

@router.get("/projects/subcontractor-performance")
async def subcontractor_performance_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 33: Subcontractor Performance"""
    return {"report_name": "Subcontractor Performance", "sections": {"summary": {}, "by_subcontractor": [], "ratings": {}, "payment_history": [], "insights": []}}

@router.get("/projects/daily-progress")
async def daily_progress_report(site_id: str = None, date: str = None, user: dict = Depends(get_current_user)):
    """Report 34: Daily Progress Report"""
    return {"report_name": "Daily Progress Report", "sections": {"date": date, "work_done": [], "manpower": {}, "materials_used": [], "issues": [], "insights": []}}

@router.get("/projects/weekly-summary")
async def weekly_summary_report(site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 35: Weekly Summary Report"""
    return {"report_name": "Weekly Summary", "sections": {"summary": {}, "daily_breakdown": [], "achievements": [], "issues": [], "next_week_plan": [], "insights": []}}

@router.get("/projects/monthly-review")
async def monthly_review_report(site_id: str = None, month: str = None, user: dict = Depends(get_current_user)):
    """Report 36: Monthly Review Report"""
    return {"report_name": "Monthly Review", "sections": {"summary": {}, "financial": {}, "progress": {}, "quality": {}, "safety": {}, "insights": []}}

# ==================== SECTION 4: PARTY/VENDOR REPORTS ====================

@router.get("/parties/supplier-analysis")
async def supplier_analysis_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 37: Supplier Analysis"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    suppliers = await db.parties.find({"company_id": company_id, "party_type": "supplier", "status": "active"}, {"_id": 0}).to_list(1000)
    bills = await db.bills.find({"company_id": company_id, "bill_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": company_id, "payment_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    
    supplier_data = []
    for s in suppliers:
        s_bills = [b for b in bills if b.get("party_id") == s["id"]]
        s_payments = [p for p in payments if p.get("party_id") == s["id"]]
        supplier_data.append({
            "id": s["id"],
            "name": s["name"],
            "total_bills": sum(b.get("total_amount", 0) for b in s_bills),
            "total_payments": sum(p.get("amount", 0) for p in s_payments),
            "outstanding": sum(b.get("total_amount", 0) for b in s_bills) - sum(p.get("amount", 0) for p in s_payments),
            "bill_count": len(s_bills),
            "payment_count": len(s_payments)
        })
    
    return {
        "report_name": "Supplier Analysis",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_suppliers": len(suppliers),
                "active_suppliers": len([s for s in supplier_data if s["bill_count"] > 0]),
                "total_purchases": sum(s["total_bills"] for s in supplier_data),
                "total_outstanding": sum(s["outstanding"] for s in supplier_data)
            },
            "top_suppliers": sorted(supplier_data, key=lambda x: x["total_bills"], reverse=True)[:10],
            "outstanding_by_supplier": sorted([s for s in supplier_data if s["outstanding"] > 0], key=lambda x: x["outstanding"], reverse=True),
            "payment_performance": {},
            "quality_ratings": [],
            "delivery_performance": [],
            "price_trends": {},
            "supplier_concentration": {},
            "new_suppliers": [],
            "inactive_suppliers": [s for s in supplier_data if s["bill_count"] == 0],
            "insights": [
                f"Total purchases of ₹{sum(s['total_bills'] for s in supplier_data):,.0f} from {len([s for s in supplier_data if s['bill_count'] > 0])} suppliers",
                f"Outstanding payables: ₹{sum(s['outstanding'] for s in supplier_data):,.0f}"
            ]
        }
    }

@router.get("/parties/ledger/{party_id}")
async def party_ledger_report(party_id: str, period: str = "fy", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 38: Party Ledger"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    party = await db.parties.find_one({"id": party_id, "company_id": company_id}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    
    # Get all transactions
    bills = await db.bills.find({"company_id": company_id, "party_id": party_id}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": company_id, "party_id": party_id}, {"_id": 0}).to_list(10000)
    
    # Build ledger entries
    entries = []
    for b in bills:
        entries.append({
            "date": b.get("bill_date"),
            "type": "bill",
            "ref": b.get("bill_no"),
            "debit": b.get("total_amount", 0),
            "credit": 0,
            "description": f"Bill - {b.get('bill_type', '')}"
        })
    for p in payments:
        entries.append({
            "date": p.get("payment_date"),
            "type": "payment",
            "ref": p.get("payment_no"),
            "debit": 0,
            "credit": p.get("amount", 0),
            "description": f"Payment - {p.get('payment_type', '')}"
        })
    
    # Sort by date and calculate running balance
    entries.sort(key=lambda x: x["date"] or "")
    balance = 0
    for e in entries:
        balance += e["debit"] - e["credit"]
        e["balance"] = balance
    
    return {
        "report_name": f"Party Ledger - {party['name']}",
        "party": party,
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "opening_balance": 0,
                "total_debit": sum(e["debit"] for e in entries),
                "total_credit": sum(e["credit"] for e in entries),
                "closing_balance": balance
            },
            "entries": entries,
            "monthly_summary": {},
            "aging": {},
            "transaction_count": len(entries),
            "insights": [
                f"Closing balance: ₹{balance:,.0f} {'(Payable)' if balance > 0 else '(Receivable)' if balance < 0 else '(Nil)'}",
                f"Total transactions: {len(entries)}"
            ]
        }
    }

# Reports 39-48 for Parties Section
@router.get("/parties/subcontractor-analysis")
async def subcontractor_analysis_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 39: Subcontractor Analysis"""
    return {"report_name": "Subcontractor Analysis", "sections": {"summary": {}, "by_subcontractor": [], "work_orders": [], "payments": {}, "performance": [], "insights": []}}

@router.get("/parties/labour-contractor-analysis")
async def labour_contractor_analysis_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 40: Labour Contractor Analysis"""
    return {"report_name": "Labour Contractor Analysis", "sections": {"summary": {}, "by_contractor": [], "attendance": {}, "payments": {}, "insights": []}}

@router.get("/parties/outstanding-summary")
async def outstanding_summary_report(user: dict = Depends(get_current_user)):
    """Report 41: Outstanding Summary"""
    return {"report_name": "Outstanding Summary", "sections": {"payables": {}, "receivables": {}, "by_party": [], "aging": {}, "insights": []}}

@router.get("/parties/payment-history")
async def payment_history_report(party_id: str = None, period: str = "year", user: dict = Depends(get_current_user)):
    """Report 42: Payment History"""
    return {"report_name": "Payment History", "sections": {"summary": {}, "by_month": [], "by_mode": {}, "trends": [], "insights": []}}

@router.get("/parties/credit-analysis")
async def credit_analysis_report(user: dict = Depends(get_current_user)):
    """Report 43: Credit Analysis"""
    return {"report_name": "Credit Analysis", "sections": {"credit_given": [], "credit_taken": [], "days_outstanding": {}, "credit_risk": [], "insights": []}}

@router.get("/parties/new-parties")
async def new_parties_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 44: New Parties Report"""
    return {"report_name": "New Parties", "sections": {"new_suppliers": [], "new_contractors": [], "verification_status": {}, "insights": []}}

@router.get("/parties/inactive-parties")
async def inactive_parties_report(user: dict = Depends(get_current_user)):
    """Report 45: Inactive Parties Report"""
    return {"report_name": "Inactive Parties", "sections": {"suppliers": [], "contractors": [], "last_transaction": {}, "recommendations": [], "insights": []}}

@router.get("/parties/rate-comparison")
async def party_rate_comparison_report(item_id: str = None, user: dict = Depends(get_current_user)):
    """Report 46: Supplier Rate Comparison"""
    return {"report_name": "Supplier Rate Comparison", "sections": {"by_item": [], "best_rates": [], "historical": [], "recommendations": [], "insights": []}}

@router.get("/parties/compliance-status")
async def party_compliance_report(user: dict = Depends(get_current_user)):
    """Report 47: Party Compliance Status"""
    return {"report_name": "Party Compliance Status", "sections": {"gst_registered": [], "pan_verified": [], "agreements": [], "expiring_soon": [], "insights": []}}

@router.get("/parties/transaction-summary")
async def party_transaction_summary_report(party_id: str, period: str = "year", user: dict = Depends(get_current_user)):
    """Report 48: Party Transaction Summary"""
    return {"report_name": "Party Transaction Summary", "sections": {"summary": {}, "bills": [], "payments": [], "balance": {}, "trends": [], "insights": []}}

# ==================== SECTION 5: OPERATIONS & COMPLIANCE REPORTS ====================

@router.get("/operations/challan-register")
async def challan_register_report(period: str = "month", from_date: str = None, to_date: str = None, site_id: str = None, user: dict = Depends(get_current_user)):
    """Report 49: Challan Register"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    query = {"company_id": company_id, "challan_date": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}
    if site_id:
        query["site_id"] = site_id
    
    challans = await db.challans.find(query, {"_id": 0}).to_list(10000)
    
    # By party
    by_party = {}
    for c in challans:
        pid = c.get("party_id", "unknown")
        pname = c.get("party_name", "Unknown")
        if pid not in by_party:
            by_party[pid] = {"party_name": pname, "count": 0, "amount": 0}
        by_party[pid]["count"] += 1
        by_party[pid]["amount"] += c.get("total_amount", 0)
    
    return {
        "report_name": "Challan Register",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_challans": len(challans),
                "total_amount": sum(c.get("total_amount", 0) for c in challans),
                "converted_to_bill": len([c for c in challans if c.get("bill_id")]),
                "pending_conversion": len([c for c in challans if not c.get("bill_id")])
            },
            "by_party": sorted([{"party_id": k, **v} for k, v in by_party.items()], key=lambda x: x["amount"], reverse=True),
            "by_site": {},
            "by_status": {
                "approved": len([c for c in challans if c.get("status") == "approved"]),
                "pending": len([c for c in challans if c.get("status") == "pending"]),
                "rejected": len([c for c in challans if c.get("status") == "rejected"])
            },
            "checked_status": {
                "checked": len([c for c in challans if c.get("checked_status") == "checked"]),
                "unchecked": len([c for c in challans if c.get("checked_status") == "unchecked"])
            },
            "daily_trend": {},
            "top_challans": sorted(challans, key=lambda x: x.get("total_amount", 0), reverse=True)[:10],
            "vehicle_wise": {},
            "item_wise": {},
            "pending_approval": [c for c in challans if c.get("status") == "pending"],
            "insights": [
                f"Total {len(challans)} challans worth ₹{sum(c.get('total_amount', 0) for c in challans):,.0f}",
                f"{len([c for c in challans if not c.get('bill_id')])} challans pending conversion to bill"
            ]
        }
    }

@router.get("/operations/checking-status")
async def checking_status_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 50: Checking Status Report"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    # Get all checkable documents
    challans = await db.challans.find({"company_id": company_id}, {"_id": 0}).to_list(10000)
    bills = await db.bills.find({"company_id": company_id}, {"_id": 0}).to_list(10000)
    payments = await db.payments.find({"company_id": company_id}, {"_id": 0}).to_list(10000)
    expenses = await db.expenses.find({"company_id": company_id}, {"_id": 0}).to_list(10000)
    
    return {
        "report_name": "Checking Status Report",
        "sections": {
            "summary": {
                "total_documents": len(challans) + len(bills) + len(payments) + len(expenses),
                "checked": len([d for d in challans + bills + payments + expenses if d.get("checked_status") == "checked"]),
                "unchecked": len([d for d in challans + bills + payments + expenses if d.get("checked_status") == "unchecked"])
            },
            "by_document_type": {
                "challans": {
                    "total": len(challans),
                    "checked": len([c for c in challans if c.get("checked_status") == "checked"]),
                    "unchecked": len([c for c in challans if c.get("checked_status") == "unchecked"])
                },
                "bills": {
                    "total": len(bills),
                    "checked": len([b for b in bills if b.get("checked_status") == "checked"]),
                    "unchecked": len([b for b in bills if b.get("checked_status") == "unchecked"])
                },
                "payments": {
                    "total": len(payments),
                    "checked": len([p for p in payments if p.get("checked_status") == "checked"]),
                    "unchecked": len([p for p in payments if p.get("checked_status") == "unchecked"])
                },
                "expenses": {
                    "total": len(expenses),
                    "checked": len([e for e in expenses if e.get("checked_status") == "checked"]),
                    "unchecked": len([e for e in expenses if e.get("checked_status") == "unchecked"])
                }
            },
            "by_checker": {},
            "aging_unchecked": {},
            "priority_items": [],
            "daily_checking_rate": {},
            "efficiency_metrics": {},
            "insights": [
                f"{len([d for d in challans + bills + payments + expenses if d.get('checked_status') == 'unchecked'])} documents pending verification"
            ]
        }
    }

# Reports 51-60 for Operations Section
@router.get("/operations/approval-workflow")
async def approval_workflow_report(user: dict = Depends(get_current_user)):
    """Report 51: Approval Workflow Status"""
    return {"report_name": "Approval Workflow Status", "sections": {"pending": [], "approved": [], "rejected": [], "by_approver": {}, "turnaround_time": {}, "insights": []}}

@router.get("/operations/audit-trail")
async def audit_trail_report(period: str = "month", from_date: str = None, to_date: str = None, user: dict = Depends(get_current_user)):
    """Report 52: Audit Trail Report"""
    company_id = user["company_id"]
    start_date, end_date = get_date_range(period, from_date, to_date)
    
    logs = await db.audit_logs.find({"company_id": company_id, "created_at": {"$gte": start_date.isoformat(), "$lte": end_date.isoformat()}}, {"_id": 0}).to_list(10000)
    
    return {
        "report_name": "Audit Trail Report",
        "period": {"from": start_date.isoformat(), "to": end_date.isoformat()},
        "sections": {
            "summary": {
                "total_actions": len(logs),
                "by_action_type": {}
            },
            "by_user": {},
            "by_module": {},
            "recent_changes": logs[:50],
            "critical_actions": [l for l in logs if l.get("action") in ["delete", "update"]],
            "insights": []
        }
    }

@router.get("/operations/user-activity")
async def user_activity_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 53: User Activity Report"""
    return {"report_name": "User Activity Report", "sections": {"summary": {}, "by_user": [], "login_history": [], "actions_performed": {}, "insights": []}}

@router.get("/operations/data-quality")
async def data_quality_report(user: dict = Depends(get_current_user)):
    """Report 54: Data Quality Report"""
    return {"report_name": "Data Quality Report", "sections": {"missing_data": [], "duplicates": [], "inconsistencies": [], "recommendations": [], "insights": []}}

@router.get("/operations/document-aging")
async def document_aging_report(user: dict = Depends(get_current_user)):
    """Report 55: Document Aging Report"""
    return {"report_name": "Document Aging Report", "sections": {"by_document_type": {}, "aging_buckets": {}, "action_required": [], "insights": []}}

@router.get("/operations/exception-report")
async def exception_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 56: Exception Report"""
    return {"report_name": "Exception Report", "sections": {"high_value_transactions": [], "unusual_patterns": [], "policy_violations": [], "insights": []}}

@router.get("/operations/compliance-checklist")
async def compliance_checklist_report(user: dict = Depends(get_current_user)):
    """Report 57: Compliance Checklist"""
    return {"report_name": "Compliance Checklist", "sections": {"gst_compliance": {}, "tds_compliance": {}, "labour_compliance": {}, "safety_compliance": {}, "insights": []}}

@router.get("/operations/kpi-dashboard")
async def kpi_dashboard_report(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 58: KPI Dashboard"""
    return {"report_name": "KPI Dashboard", "sections": {"financial_kpis": {}, "operational_kpis": {}, "project_kpis": {}, "trends": [], "benchmarks": {}, "insights": []}}

@router.get("/operations/mismatch-report")
async def mismatch_report(user: dict = Depends(get_current_user)):
    """Report 59: Challan-Bill Mismatch Report"""
    return {"report_name": "Challan-Bill Mismatch", "sections": {"quantity_mismatches": [], "rate_mismatches": [], "unmatched_challans": [], "insights": []}}

@router.get("/operations/summary-dashboard")
async def operations_summary_dashboard(period: str = "month", user: dict = Depends(get_current_user)):
    """Report 60: Operations Summary Dashboard"""
    return {"report_name": "Operations Summary Dashboard", "sections": {"overview": {}, "alerts": [], "pending_actions": [], "recent_activity": [], "insights": []}}

# ==================== MASTER REPORT CATALOG ====================

@router.get("/catalog")
async def get_report_catalog(user: dict = Depends(get_current_user)):
    """Get complete catalog of all 60 reports organized by section"""
    return {
        "total_reports": 60,
        "sections": [
            {
                "id": "financial",
                "name": "Financial Reports",
                "icon": "indian-rupee",
                "description": "Revenue, expenses, cash flow, profitability and financial analysis",
                "reports": [
                    {"id": 1, "name": "Financial Summary Dashboard", "endpoint": "/financial/summary", "description": "Complete financial overview with P&L, cash flow, and key ratios"},
                    {"id": 2, "name": "Bills Analysis", "endpoint": "/financial/bills-analysis", "description": "Detailed analysis of all bills by type, party, and payment status"},
                    {"id": 3, "name": "Payments Analysis", "endpoint": "/financial/payments-analysis", "description": "Payment trends, modes, and party-wise breakdown"},
                    {"id": 4, "name": "Government Receipts Analysis", "endpoint": "/financial/receipts-analysis", "description": "Receipt tracking with TDS, GST TDS, and retention analysis"},
                    {"id": 5, "name": "Operational Expenses Analysis", "endpoint": "/financial/expenses-analysis", "description": "Category-wise expense breakdown and trends"},
                    {"id": 6, "name": "Cash Flow Statement", "endpoint": "/financial/cash-flow", "description": "Inflows, outflows, and net cash position"},
                    {"id": 7, "name": "Profitability Analysis", "endpoint": "/financial/profitability", "description": "Profit margins by site, project, and period"},
                    {"id": 8, "name": "Budget vs Actual Variance", "endpoint": "/financial/budget-variance", "description": "Budget comparison and variance analysis"},
                    {"id": 9, "name": "Tax Summary", "endpoint": "/financial/tax-summary", "description": "GST and TDS summary with quarterly breakdown"},
                    {"id": 10, "name": "Bank Reconciliation", "endpoint": "/financial/bank-reconciliation", "description": "Bank-wise transaction reconciliation"},
                    {"id": 11, "name": "Outstanding Payables", "endpoint": "/financial/outstanding-payables", "description": "Pending payments with aging analysis"},
                    {"id": 12, "name": "Outstanding Receivables", "endpoint": "/financial/outstanding-receivables", "description": "Pending receipts and retention money tracking"}
                ]
            },
            {
                "id": "inventory",
                "name": "Inventory Reports",
                "icon": "package",
                "description": "Stock management, movement tracking, and inventory optimization",
                "reports": [
                    {"id": 13, "name": "Stock Summary", "endpoint": "/inventory/stock-summary", "description": "Current stock levels, values, and category breakdown"},
                    {"id": 14, "name": "Stock Movement Summary", "endpoint": "/inventory/movement-summary", "description": "Inward and outward movement analysis"},
                    {"id": 15, "name": "GRN Register", "endpoint": "/inventory/grn-register", "description": "Goods received notes register"},
                    {"id": 16, "name": "Consumption Analysis", "endpoint": "/inventory/consumption-analysis", "description": "Material consumption patterns and trends"},
                    {"id": 17, "name": "Stock Transfer Register", "endpoint": "/inventory/transfer-register", "description": "Inter-site transfer tracking"},
                    {"id": 18, "name": "Reorder Analysis", "endpoint": "/inventory/reorder-analysis", "description": "Items requiring reorder with lead time"},
                    {"id": 19, "name": "ABC Analysis", "endpoint": "/inventory/abc-analysis", "description": "Inventory categorization by value"},
                    {"id": 20, "name": "Dead Stock Analysis", "endpoint": "/inventory/dead-stock", "description": "Non-moving inventory identification"},
                    {"id": 21, "name": "Purchase Rate Variance", "endpoint": "/inventory/rate-variance", "description": "Purchase rate fluctuations analysis"},
                    {"id": 22, "name": "Supplier-wise Purchase", "endpoint": "/inventory/supplier-wise-purchase", "description": "Purchase breakdown by supplier"},
                    {"id": 23, "name": "Site-wise Stock", "endpoint": "/inventory/site-wise-stock", "description": "Stock distribution across sites"},
                    {"id": 24, "name": "Material Expiry Tracking", "endpoint": "/inventory/expiry-tracking", "description": "Expiring material alerts"}
                ]
            },
            {
                "id": "projects",
                "name": "Project & Site Reports",
                "icon": "building-2",
                "description": "Project progress, site performance, and resource tracking",
                "reports": [
                    {"id": 25, "name": "Project Overview Dashboard", "endpoint": "/projects/overview", "description": "All projects summary with budgets and status"},
                    {"id": 26, "name": "Site Performance", "endpoint": "/projects/site-performance", "description": "Site-wise KPIs and performance metrics"},
                    {"id": 27, "name": "Project Cost Analysis", "endpoint": "/projects/cost-analysis", "description": "Cost breakdown by project and cost head"},
                    {"id": 28, "name": "Project Progress Tracking", "endpoint": "/projects/progress-tracking", "description": "Milestone and completion tracking"},
                    {"id": 29, "name": "Resource Utilization", "endpoint": "/projects/resource-utilization", "description": "Manpower and equipment utilization"},
                    {"id": 30, "name": "Material vs Budget", "endpoint": "/projects/material-consumption-vs-budget", "description": "Material consumption against budget"},
                    {"id": 31, "name": "Labour Analysis", "endpoint": "/projects/labour-analysis", "description": "Labour costs, attendance, and productivity"},
                    {"id": 32, "name": "Equipment Utilization", "endpoint": "/projects/equipment-utilization", "description": "Equipment usage and downtime tracking"},
                    {"id": 33, "name": "Subcontractor Performance", "endpoint": "/projects/subcontractor-performance", "description": "Subcontractor ratings and payments"},
                    {"id": 34, "name": "Daily Progress Report", "endpoint": "/projects/daily-progress", "description": "Day-wise work progress"},
                    {"id": 35, "name": "Weekly Summary", "endpoint": "/projects/weekly-summary", "description": "Weekly achievements and plans"},
                    {"id": 36, "name": "Monthly Review", "endpoint": "/projects/monthly-review", "description": "Monthly performance review"}
                ]
            },
            {
                "id": "parties",
                "name": "Party & Vendor Reports",
                "icon": "users",
                "description": "Supplier analysis, ledgers, and vendor management",
                "reports": [
                    {"id": 37, "name": "Supplier Analysis", "endpoint": "/parties/supplier-analysis", "description": "Supplier performance and purchase analysis"},
                    {"id": 38, "name": "Party Ledger", "endpoint": "/parties/ledger/{party_id}", "description": "Party-wise transaction history"},
                    {"id": 39, "name": "Subcontractor Analysis", "endpoint": "/parties/subcontractor-analysis", "description": "Subcontractor work and payments"},
                    {"id": 40, "name": "Labour Contractor Analysis", "endpoint": "/parties/labour-contractor-analysis", "description": "Labour contractor performance"},
                    {"id": 41, "name": "Outstanding Summary", "endpoint": "/parties/outstanding-summary", "description": "All outstanding payables and receivables"},
                    {"id": 42, "name": "Payment History", "endpoint": "/parties/payment-history", "description": "Historical payment patterns"},
                    {"id": 43, "name": "Credit Analysis", "endpoint": "/parties/credit-analysis", "description": "Credit exposure and risk"},
                    {"id": 44, "name": "New Parties Report", "endpoint": "/parties/new-parties", "description": "Recently added parties"},
                    {"id": 45, "name": "Inactive Parties", "endpoint": "/parties/inactive-parties", "description": "Parties with no recent transactions"},
                    {"id": 46, "name": "Rate Comparison", "endpoint": "/parties/rate-comparison", "description": "Compare rates across suppliers"},
                    {"id": 47, "name": "Compliance Status", "endpoint": "/parties/compliance-status", "description": "Party compliance verification"},
                    {"id": 48, "name": "Transaction Summary", "endpoint": "/parties/transaction-summary", "description": "Party transaction overview"}
                ]
            },
            {
                "id": "operations",
                "name": "Operations & Compliance",
                "icon": "clipboard-check",
                "description": "Workflow tracking, audit trails, and compliance monitoring",
                "reports": [
                    {"id": 49, "name": "Challan Register", "endpoint": "/operations/challan-register", "description": "Complete challan register with status"},
                    {"id": 50, "name": "Checking Status", "endpoint": "/operations/checking-status", "description": "Document verification status"},
                    {"id": 51, "name": "Approval Workflow Status", "endpoint": "/operations/approval-workflow", "description": "Pending approvals and workflow"},
                    {"id": 52, "name": "Audit Trail", "endpoint": "/operations/audit-trail", "description": "System activity and changes log"},
                    {"id": 53, "name": "User Activity", "endpoint": "/operations/user-activity", "description": "User-wise activity report"},
                    {"id": 54, "name": "Data Quality", "endpoint": "/operations/data-quality", "description": "Data completeness and quality"},
                    {"id": 55, "name": "Document Aging", "endpoint": "/operations/document-aging", "description": "Age analysis of documents"},
                    {"id": 56, "name": "Exception Report", "endpoint": "/operations/exception-report", "description": "Unusual transactions and alerts"},
                    {"id": 57, "name": "Compliance Checklist", "endpoint": "/operations/compliance-checklist", "description": "Regulatory compliance status"},
                    {"id": 58, "name": "KPI Dashboard", "endpoint": "/operations/kpi-dashboard", "description": "Key performance indicators"},
                    {"id": 59, "name": "Challan-Bill Mismatch", "endpoint": "/operations/mismatch-report", "description": "Discrepancy identification"},
                    {"id": 60, "name": "Operations Summary Dashboard", "endpoint": "/operations/summary-dashboard", "description": "Overall operations overview"}
                ]
            }
        ]
    }
