"""Dues & Advance Book API. Read-only. Its own right (reports.dues_advance_book.*): Owner and Super Admin have it,
everyone else only when ticked in Role Access; no old role inherits it."""
from typing import Optional

from fastapi import APIRouter, Depends

import dues_book as book
from deps import get_current_user

router = APIRouter(prefix="/api/dues-advance-book", tags=["Dues & Advance Book"])


@router.get("/options")
async def dues_book_options(user: dict = Depends(get_current_user)):
    return await book.options(user)


@router.get("")
async def dues_book(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None, party_types: Optional[str] = None,
                    party_ids: Optional[str] = None, show: str = "all", hide_settled: bool = False, sort: str = "amount",
                    user: dict = Depends(get_current_user)):
    return await book.book(user, date_from or None, date_to or None, site_ids, party_types, party_ids, show, hide_settled, sort)
