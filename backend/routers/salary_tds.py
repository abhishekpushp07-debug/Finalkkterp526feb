"""Salary TDS deposit API. Nobody gets a new right: the list needs the Salary view right; a deposit needs the right that deposits
Individual TDS on a bill plus the Salary view right; a cancel is for the Owner / Super Admin only."""
from typing import Optional

from fastapi import APIRouter, Depends

import salary_tds_deposits as deposits
from deps import get_current_user

router = APIRouter(prefix="/api/salary-tds", tags=["Salary TDS"])


@router.get("/pending")
async def pending_salary_tds(month: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await deposits.pending(user, month)


@router.get("/rejected")
async def rejected_salary_tds(user: dict = Depends(get_current_user)):
    from salary_tds_rejects import rejected_list
    return await rejected_list(user)


@router.post("/deposits")
async def deposit_salary_tds(request: deposits.DepositRequest, user: dict = Depends(get_current_user)):
    return await deposits.record_deposit(user, request)


@router.put("/deposits/{deposit_id}")
async def edit_salary_tds_deposit(deposit_id: str, request: deposits.EditRequest, user: dict = Depends(get_current_user)):
    return await deposits.edit_deposit(user, deposit_id, request)


@router.post("/deposits/{deposit_id}/cancel")
async def cancel_salary_tds_deposit(deposit_id: str, request: deposits.CancelRequest, user: dict = Depends(get_current_user)):
    return await deposits.cancel_deposit(user, deposit_id, request)
