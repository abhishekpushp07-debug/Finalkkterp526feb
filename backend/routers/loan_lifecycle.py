"""Dated loan lifecycle endpoints. Included under the existing journal-protected root."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from deps import db, require_permission
from loan_models import DatedReason, PayEditReq, RefundReq, RateReq
from loan_commands import refund_interest, reverse_loan_payment, change_rate, close_loan
from loan_positions import loan_position
from transaction_queries import assert_site_access, site_scope
from loan_responses import LoanPositionResponse, LoanHistoryResponse, LoanCommandResponse

router = APIRouter(prefix="/api/loans-v2", tags=["Loan lifecycle"])


async def record(loan_id, user):
    loan = await db.loans_v2.find_one({"company_id": user["company_id"], "id": loan_id}, {"_id": 0})
    if not loan:
        raise HTTPException(404, "Loan not found")
    if loan.get("site_id"):
        assert_site_access(user, loan["site_id"])
    elif site_scope(user):
        raise HTTPException(403, "Company-wide loan requires company-wide access")
    return loan


@router.get("/{loan_id}/position", response_model=LoanPositionResponse)
async def position(loan_id: str, as_of: Optional[date] = None, user=Depends(require_permission("loan_view"))):
    loan = await record(loan_id, user)
    if loan.get("interest_contract_version") != 2:
        raise HTTPException(409, "Legacy loan requires reviewed reconciliation")
    return await loan_position(loan, as_of)


@router.post("/{loan_id}/interest-refunds", response_model=LoanCommandResponse)
async def refund(loan_id: str, request: RefundReq, user=Depends(require_permission("loan_manage"))):
    return await refund_interest(await record(loan_id, user), request, user)


@router.post("/{loan_id}/payments/{payment_id}/reverse", response_model=LoanCommandResponse)
async def reverse(loan_id: str, payment_id: str, request: DatedReason, user=Depends(require_permission("loan_manage"))):
    return await reverse_loan_payment(await record(loan_id, user), payment_id, request, user)


@router.put("/{loan_id}/payments/{payment_id}", response_model=LoanCommandResponse)
async def edit_payment(loan_id: str, payment_id: str, request: PayEditReq, user=Depends(require_permission("loan_manage"))):
    from loan_payment_edit import edit_loan_payment
    loan = await record(loan_id, user)
    if loan.get("interest_contract_version") != 2:
        raise HTTPException(409, "Legacy loan requires reviewed reconciliation before its repayments are edited")
    return await edit_loan_payment(loan, payment_id, request, user)


@router.post("/{loan_id}/rate-changes", response_model=LoanCommandResponse)
async def rate(loan_id: str, request: RateReq, user=Depends(require_permission("loan_manage"))):
    return await change_rate(await record(loan_id, user), request, user)


@router.post("/{loan_id}/close", response_model=LoanCommandResponse)
async def close(loan_id: str, request: DatedReason, user=Depends(require_permission("loan_manage"))):
    return await close_loan(await record(loan_id, user), request, user)


@router.get("/{loan_id}/history", response_model=LoanHistoryResponse)
async def history(loan_id: str, kind: str = Query("payments", pattern="^(payments|drawdowns|rates|overrides)$"),
                  before_date: Optional[str] = None, before_id: Optional[str] = None,
                  limit: int = Query(25, ge=1, le=100), user=Depends(require_permission("loan_view"))):
    await record(loan_id, user)
    collection, field = {"payments": ("loan_payments_v2", "date"), "drawdowns": ("loan_disbursements_v2", "date"),
                         "rates": ("loan_rate_events", "effective_date"), "overrides": ("loan_interest_overrides", "effective_date")}[kind]
    query = {"company_id": user["company_id"], "loan_id": loan_id}
    if bool(before_date) != bool(before_id):
        raise HTTPException(400, "Both cursor fields are required")
    if before_date:   # same-day rows keep the order they were made in
        anchor = await db[collection].find_one({**query, "id": before_id}, {"_id": 0, "created_at": 1})
        if not anchor:
            raise HTTPException(400, "Cursor entry not found")
        at = anchor["created_at"]
        query["$or"] = [{field: {"$lt": before_date}}, {field: before_date, "created_at": {"$lt": at}},
                        {field: before_date, "created_at": at, "id": {"$lt": before_id}}]
    rows = await db[collection].find(query, {"_id": 0}).sort([(field, -1), ("created_at", -1), ("id", -1)]).limit(limit + 1).to_list(limit + 1)
    more, rows = len(rows) > limit, rows[:limit]
    if kind == "payments" and rows:
        reversals = await db.loan_payments_v2.find({"company_id": user["company_id"], "loan_id": loan_id,
            "reverses_payment_id": {"$in": [r["id"] for r in rows]}}, {"_id": 0, "id": 1, "date": 1, "reverses_payment_id": 1, "checked_status": 1}).to_list(limit)
        by_source = {r["reverses_payment_id"]: r for r in reversals}
        for row in rows:
            row["reversal"] = by_source.get(row["id"])
    return {"entries": rows, "has_more": more, "next_cursor": {"before_date": rows[-1][field], "before_id": rows[-1]["id"]} if more else None}