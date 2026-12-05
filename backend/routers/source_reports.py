"""Individually reconciled source reports. No detached balance materialization."""
from datetime import date, timedelta
from typing import Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict

from deps import db, get_current_user
from transaction_queries import site_scope, assert_site_access
from loan_positions import sources_for_loans, calculate_position
from loan_calculations import rounded
from report_logic_canonical.oracle import canonical_bills
from rejected_rule import counted

router = APIRouter(prefix="/api/source-reports", tags=["Canonical source reports"])


class ReportResult(BaseModel):
    model_config = ConfigDict(extra="allow")


def period(start, end):
    if start == date.min: raise HTTPException(400, "From date is outside the supported accounting range")
    if start > end: raise HTTPException(400, "From date must not follow the to date")
    return start.isoformat(), end.isoformat()


@router.get("/loan-interest/options", response_model=ReportResult)
async def loan_options(search: str = Query("", max_length=100), user=Depends(get_current_user)):
    import re
    query = {"company_id": user["company_id"], "interest_contract_version": 2, **site_scope(user)}
    if search: query["loan_name"] = {"$regex": "^" + re.escape(search), "$options": "i"}
    rows = await db.loans_v2.find(query, {"_id": 0, "id": 1, "loan_name": 1}).sort("loan_name", 1).limit(25).max_time_ms(5000).to_list(25)
    return {"loans": rows}


@router.get("/bank-book/options", response_model=ReportResult)
async def bank_options(search: str = Query("", max_length=100), user=Depends(get_current_user)):
    import re
    query = {"company_id": user["company_id"]}
    if search: query["bank_name"] = {"$regex": "^" + re.escape(search), "$options": "i"}
    rows = await db.bank_accounts.find(query, {"_id": 0, "id": 1, "bank_name": 1, "status": 1}).sort("bank_name", 1).limit(26).max_time_ms(5000).to_list(26)
    return {"banks": rows[:25], "has_more": len(rows) > 25}


@router.get("/site-cost/options", response_model=ReportResult)
async def site_options(search: str = Query("", max_length=100), user=Depends(get_current_user)):
    import re
    scope = site_scope(user)
    query = {"company_id": user["company_id"]}
    if "site_id" in scope: query["id"] = scope["site_id"]
    if search: query["name"] = {"$regex": "^" + re.escape(search), "$options": "i"}
    rows = await db.sites.find(query, {"_id": 0, "id": 1, "name": 1}).sort("name", 1).limit(26).max_time_ms(5000).to_list(26)
    return {"sites": rows[:25], "has_more": len(rows) > 25}


@router.get("/loan-interest", response_model=ReportResult)
async def interest(from_date: date, to_date: date, loan_id: Optional[str] = None, after: Optional[str] = None,
                   limit: int = Query(25, ge=1, le=50), user=Depends(get_current_user)):
    start, end = period(from_date, to_date)
    scope = {"company_id": user["company_id"], **site_scope(user)}
    query = {**scope, "interest_contract_version": 2, "start_date": {"$lte": end}}
    if loan_id:
        selected = await db.loans_v2.find_one({**scope, "id": loan_id}, {"_id": 0, "id": 1, "interest_contract_version": 1})
        if not selected: raise HTTPException(404, "Loan not found in permitted scope")
        if selected.get("interest_contract_version") != 2: raise HTTPException(409, "Legacy loan requires reviewed source reconciliation")
        query["id"] = loan_id
    elif after: query["id"] = {"$gt": after}
    rows = await db.loans_v2.find(query, {"_id": 0}).sort("id", 1).limit(limit + 1).to_list(limit + 1)
    more, loans = len(rows) > limit, rows[:limit]
    sources = await sources_for_loans(loans)
    results = []
    for loan in loans:
        before = calculate_position(loan, sources[loan["id"]], from_date - timedelta(days=1))["stats"]
        closing = calculate_position(loan, sources[loan["id"]], to_date)["stats"]
        status_at_end = "closed" if loan.get("closed_date") and loan["closed_date"] <= end else "active"
        results.append({"id": loan["id"], "loan_name": loan["loan_name"], "site_id": loan.get("site_id"), "status": status_at_end, "current_status": loan["status"],
            "opening_principal": before["principal_outstanding"], "closing_principal": closing["principal_outstanding"],
            "period_interest_cost": float(rounded(closing["interest_accrued_total"]) - rounded(before["interest_accrued_total"])),
            "period_interest_cash": float(rounded(closing["interest_paid_total"]) - rounded(before["interest_paid_total"])),
            "closing_prepaid": closing["prepaid_interest"], "closing_accrued_unpaid": closing["interest_accrued_unpaid"],
            "closing_due": closing["interest_due_unpaid"]})
    excluded = await db.loans_v2.count_documents({**scope, "interest_contract_version": {"$ne": 2}}, maxTimeMS=5000)
    return {"rows": results, "from_date": start, "to_date": end, "has_more": more, "next_cursor": loans[-1]["id"] if more else None,
        "page_totals": {key: float(sum((rounded(row[key]) for row in results), rounded(0))) for key in ("period_interest_cost", "period_interest_cash", "closing_principal", "closing_prepaid", "closing_accrued_unpaid")},
        "excluded_legacy_count": excluded, "basis": "Dated source contracts; totals on this page only"}


@router.get("/bank-book", response_model=ReportResult)
async def bank_report(bank_account_id: str, from_date: date, to_date: date, user=Depends(get_current_user)):
    start, end = period(from_date, to_date)
    if not await db.bank_accounts.find_one({"id": bank_account_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1}): raise HTTPException(404, "Bank not found")
    from bank_book_report import bank_book_report
    sites = site_scope(user).get("site_id", {}).get("$in")   # a site-limited person: only entries of his sites, as on /api/reports/bank-book
    result = await bank_book_report(user["company_id"], bank_account_id, start, end, site_ids=sites)
    return {**result, "from_date": start, "to_date": end, "scope": "Your sites' bank entries, no company opening" if sites else "Company bank cash, not site allocated"}


@router.get("/site-cost", response_model=ReportResult)
async def site_report(site_id: str, from_date: date, to_date: date, user=Depends(get_current_user)):
    start, end = period(from_date, to_date)
    assert_site_access(user, site_id)
    site = await db.sites.find_one({"company_id": user["company_id"], "id": site_id}, {"_id": 0, "id": 1, "name": 1})
    if not site: raise HTTPException(404, "Site not found")
    purchases, trace = await canonical_bills(user["company_id"], start, end, [site_id])
    from stock_periods import IN_TYPES, OUT_TYPES
    rows = await db.stock_transactions.aggregate(counted([
        {"$match": {"company_id": user["company_id"], "site_id": site_id, "txn_date": {"$lte": end}}},
        {"$unwind": "$items"}, {"$set": {"sign": {"$cond": [{"$in": ["$txn_type", IN_TYPES]}, 1, {"$cond": [{"$in": ["$txn_type", OUT_TYPES]}, -1, 0]}]}}},
        {"$group": {"_id": None, "closing_stock_value": {"$sum": {"$multiply": ["$sign", {"$ifNull": ["$items.amount", 0]}]}},
            "fuel_allocation": {"$sum": {"$cond": [{"$and": [{"$eq": ["$usage_type", "vehicle_fuel"]}, {"$gte": ["$txn_date", start]}]}, {"$multiply": [-1, "$sign", "$items.amount"]}, 0]}},
            "fuel_net_litres": {"$sum": {"$cond": [{"$and": [{"$eq": ["$usage_type", "vehicle_fuel"]}, {"$gte": ["$txn_date", start]}]}, {"$multiply": [-1, "$sign", "$items.quantity"]}, 0]}}}},
        {"$project": {"_id": 0}},
    ]), maxTimeMS=10000).to_list(1)
    totals = rows[0] if rows else {"closing_stock_value": 0, "fuel_allocation": 0, "fuel_net_litres": 0}
    return {"site": site, "from_date": start, "to_date": end, "purchase_cost": purchases,
        **{key: round(value, 4 if key.endswith("litres") else 2) for key, value in totals.items()},
        "basis": "Purchase recognition; fuel allocation is included, not added a second time", "trace": trace}


@router.get("/loan-interest/export")
async def interest_csv(from_date: date, to_date: date, loan_id: Optional[str] = None, after: Optional[str] = None, user=Depends(get_current_user)):
    from report_csv import csv_response
    result = await interest(from_date, to_date, loan_id, after, 25, user)
    return csv_response("loan-interest-current-page.csv", result["rows"], ["id", "loan_name", "opening_principal", "closing_principal", "period_interest_cost", "period_interest_cash", "closing_prepaid", "closing_accrued_unpaid"])


@router.get("/bank-book/export")
async def bank_csv(bank_account_id: str, from_date: date, to_date: date, user=Depends(get_current_user)):
    from report_csv import csv_response
    result = await bank_report(bank_account_id, from_date, to_date, user)
    return csv_response("bank-book.csv", result["banks"], ["bank_id", "bank_name", "opening_balance", "total_credit", "total_debit", "closing_balance"])


@router.get("/site-cost/export")
async def site_csv(site_id: str, from_date: date, to_date: date, user=Depends(get_current_user)):
    from report_csv import csv_response
    result = await site_report(site_id, from_date, to_date, user)
    return csv_response("site-purchase-usage.csv", [{**result, "site_name": result["site"]["name"]}], ["site_name", "from_date", "to_date", "purchase_cost", "closing_stock_value", "fuel_allocation", "fuel_net_litres"])