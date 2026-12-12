"""Salary Phase 2 (plan 12 Dec, B1): the Haazri grid of Daily staff. Viewing = the Salary view right; marking = the right that makes slips."""
from typing import Optional

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

import salary_haazri as haazri
from deps import get_current_user
from financial_access import salary_access

router = APIRouter(prefix="/api/salary-v2/haazri", tags=["Salary Haazri"], dependencies=[Depends(salary_access)])
MONTH = r"^\d{4}-\d{2}$"


class Mark(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mark: str = Field("", max_length=1)   # P / A / H; "" clears the box


@router.get("")
async def haazri_grid(month: str = Query(..., pattern=MONTH), site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await haazri.grid(user, month, site_id)


@router.put("/{staff_id}/{month}/{day}")
async def haazri_mark(body: Mark, staff_id: str = Path(..., max_length=64), month: str = Path(..., pattern=MONTH), day: int = Path(..., ge=1, le=31),
                      user: dict = Depends(get_current_user)):
    return await haazri.mark(user, staff_id, month, day, body.mark)


@router.get("/{staff_id}/{month}/history")
async def haazri_history(staff_id: str = Path(..., max_length=64), month: str = Path(..., pattern=MONTH), user: dict = Depends(get_current_user)):
    return await haazri.history(user, staff_id, month)


@router.on_event("startup")
async def haazri_indexes():
    from deps import raw_db
    await raw_db.salary_haazri.create_index([("company_id", 1), ("staff_id", 1), ("month", 1)], unique=True, name="haazri_staff_month")
    await raw_db.salary_haazri.create_index([("company_id", 1), ("month", 1)], name="haazri_month")
