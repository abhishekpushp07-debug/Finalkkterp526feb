"""Dashboard router: Stats, Recent Activity, Analytics"""
from fastapi import APIRouter, Depends
from datetime import datetime, timezone, timedelta

from deps import db, get_current_user

router = APIRouter(prefix="/api", tags=["Dashboard"])

@router.get("/dashboard/stats")
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    total_challans = await db.challans.count_documents({"company_id": company_id})
    pending_challans = await db.challans.count_documents({"company_id": company_id, "status": {"$nin": ["converted", "rejected"]}})
    total_bills = await db.bills.count_documents({"company_id": company_id})
    total_payments = await db.payments.count_documents({"company_id": company_id})
    total_expenses = await db.expenses.count_documents({"company_id": company_id})
    unchecked_challans = await db.challans.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_bills = await db.bills.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_payments = await db.payments.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_expenses = await db.expenses.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    pending_users = await db.users.count_documents({"company_id": company_id, "status": "pending"})
    bills_total = await db.bills.aggregate([{"$match": {"company_id": company_id}}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1)
    payments_total = await db.payments.aggregate([{"$match": {"company_id": company_id}}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)
    receipts_total = await db.govt_receipts.aggregate([{"$match": {"company_id": company_id}}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1)
    return {
        "challans": {"total": total_challans, "pending": pending_challans, "unchecked": unchecked_challans},
        "bills": {"total": total_bills, "unchecked": unchecked_bills, "total_amount": bills_total[0]["total"] if bills_total else 0},
        "payments": {"total": total_payments, "unchecked": unchecked_payments, "total_amount": payments_total[0]["total"] if payments_total else 0},
        "expenses": {"total": total_expenses, "unchecked": unchecked_expenses},
        "receipts": {"total_amount": receipts_total[0]["total"] if receipts_total else 0},
        "pending_users": pending_users,
        "total_unchecked": unchecked_challans + unchecked_bills + unchecked_payments + unchecked_expenses
    }

@router.get("/dashboard/recent-activity")
async def get_recent_activity(limit: int = 10, user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    activities = []
    challans = await db.challans.find({"company_id": company_id}, {"_id": 0, "id": 1, "challan_no": 1, "created_at": 1, "status": 1}).sort("created_at", -1).limit(5).to_list(5)
    for c in challans:
        activities.append({"type": "challan", "id": c["id"], "title": f"Challan {c['challan_no']}", "status": c["status"], "created_at": c["created_at"]})
    bills = await db.bills.find({"company_id": company_id}, {"_id": 0, "id": 1, "bill_no": 1, "created_at": 1, "total_amount": 1}).sort("created_at", -1).limit(5).to_list(5)
    for b in bills:
        activities.append({"type": "bill", "id": b["id"], "title": f"Bill {b['bill_no']}", "amount": b["total_amount"], "created_at": b["created_at"]})
    payments = await db.payments.find({"company_id": company_id}, {"_id": 0, "id": 1, "payment_no": 1, "created_at": 1, "amount": 1}).sort("created_at", -1).limit(5).to_list(5)
    for p in payments:
        activities.append({"type": "payment", "id": p["id"], "title": f"Payment {p['payment_no']}", "amount": p["amount"], "created_at": p["created_at"]})
    activities.sort(key=lambda x: x["created_at"], reverse=True)
    return {"activities": activities[:limit]}

@router.get("/dashboard/analytics")
async def get_dashboard_analytics(user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    sites_list = await db.sites.find({"company_id": company_id}, {"_id": 0}).to_list(100)
    site_spending = []
    for site in sites_list:
        bills_total = await db.bills.aggregate([{"$match": {"company_id": company_id, "site_id": site["id"]}}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1)
        expenses_total = await db.expenses.aggregate([{"$match": {"company_id": company_id, "site_id": site["id"]}}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)
        payments_total = await db.payments.aggregate([{"$match": {"company_id": company_id, "site_id": site["id"]}}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)
        b = bills_total[0]["total"] if bills_total else 0
        e = expenses_total[0]["total"] if expenses_total else 0
        p = payments_total[0]["total"] if payments_total else 0
        if b > 0 or e > 0 or p > 0:
            site_spending.append({"name": site["name"][:15], "bills": b, "expenses": e, "payments": p})
    site_spending.sort(key=lambda x: x["bills"] + x["expenses"], reverse=True)
    monthly_data = []
    now = datetime.now(timezone.utc)
    for i in range(5, -1, -1):
        month_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        if month_start.month == 12: month_end = month_start.replace(year=month_start.year + 1, month=1, day=1)
        else: month_end = month_start.replace(month=month_start.month + 1, day=1)
        ms, me = month_start.strftime("%Y-%m-%d"), month_end.strftime("%Y-%m-%d")
        label = month_start.strftime("%b %y")
        bills_agg = await db.bills.aggregate([{"$match": {"company_id": company_id, "bill_date": {"$gte": ms, "$lt": me}}}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1)
        payments_agg = await db.payments.aggregate([{"$match": {"company_id": company_id, "payment_date": {"$gte": ms, "$lt": me}}}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1)
        receipts_agg = await db.govt_receipts.aggregate([{"$match": {"company_id": company_id, "receipt_date": {"$gte": ms, "$lt": me}}}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1)
        monthly_data.append({"month": label, "bills": bills_agg[0]["total"] if bills_agg else 0, "payments": payments_agg[0]["total"] if payments_agg else 0, "receipts": receipts_agg[0]["total"] if receipts_agg else 0})
    expense_cats = await db.expenses.aggregate([{"$match": {"company_id": company_id}}, {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}]).to_list(50)
    category_data = sorted([{"name": c["_id"] or "Other", "value": c["total"], "count": c["count"]} for c in expense_cats if c["total"] > 0], key=lambda x: x["value"], reverse=True)
    party_dist = await db.bills.aggregate([{"$match": {"company_id": company_id}}, {"$group": {"_id": "$party_type", "total": {"$sum": "$total_amount"}, "count": {"$sum": 1}}}]).to_list(10)
    party_data = [{"name": (p["_id"] or "other").replace("_", " ").title(), "value": p["total"], "count": p["count"]} for p in party_dist]
    return {"site_spending": site_spending, "monthly_trend": monthly_data, "expense_categories": category_data, "party_distribution": party_data}
