"""Cash Day Book report (owner 2026-11-27); visibility follows the wallet grants."""
from fastapi import APIRouter, Depends, Query

from cash_day_book import cash_day_book
from deps import get_current_user

router = APIRouter(prefix="/api/reports/cash-day-book", tags=["Cash Day Book"])


@router.get("")
async def cash_day_book_report(date_from: str | None = Query(None), date_to: str | None = Query(None),
                               site_ids: str | None = Query(None), user=Depends(get_current_user)):
    return await cash_day_book(user, date_from, date_to, site_ids)
