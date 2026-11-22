"""Daily Kharch: form options (wallets + Kharch Categories), category-wise report, and Reverse."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import db, get_current_user
from transaction_queries import assert_site_access

router = APIRouter(prefix="/api/daily-kharch", tags=["Daily Kharch"])


class KharchReverse(BaseModel):
    date: str
    reason: str = Field(min_length=3, max_length=500)


@router.get("/options")
async def kharch_form_options(user: dict = Depends(get_current_user)):
    from daily_kharch import form_options
    return await form_options(user)


@router.get("/report")
async def kharch_category_report(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                                 wallet_ids: Optional[str] = None, category_ids: Optional[str] = None,
                                 user: dict = Depends(get_current_user)):
    from daily_kharch import kharch_report
    ids = lambda value: [s.strip() for s in (value or "").split(",") if s.strip()]  # noqa: E731
    return await kharch_report(user, date_from, date_to, ids(site_ids), ids(wallet_ids), ids(category_ids))


@router.post("/{expense_id}/reverse")
async def reverse_kharch(expense_id: str, req: KharchReverse, user: dict = Depends(get_current_user)):
    """Galti = Reverse + nayi entry. Only the owner or an Edit right; every reverse stays in history."""
    from daily_kharch import can, reverse_daily_kharch
    from source_corrections import SourceCorrection
    if not can(user, "finance.expense.edit"):
        raise HTTPException(403, "Reverse sirf owner ya Edit haq wale kar sakte hain")
    source = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not source:
        raise HTTPException(404, "Daily Kharch nahi mila")
    assert_site_access(user, source.get("site_id"))
    return await reverse_daily_kharch(source, SourceCorrection(action="reverse_kharch", date=req.date, reason=req.reason), user)
