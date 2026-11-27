"""Dues & Advance Book API. Read-only. Its own rights (reports.dues_advance_book.view / .export): Owner and Super Admin have them,
everyone else only when ticked in Role Access; no old role inherits them."""
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import Response

import dues_book as book
import dues_book_files as files
from deps import get_current_user

router = APIRouter(prefix="/api/dues-advance-book", tags=["Dues & Advance Book"])


def chosen(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None, party_types: Optional[str] = None,
           party_ids: Optional[str] = None, show: str = "all", hide_settled: bool = False, sort: str = "amount"):
    return {"date_from": date_from or None, "date_to": date_to or None, "site_ids": site_ids, "party_types": party_types, "party_ids": party_ids,
            "show": show, "hide_settled": hide_settled, "sort": sort}


@router.get("/options")
async def dues_book_options(user: dict = Depends(get_current_user)):
    return await book.options(user)


@router.get("")
async def dues_book(filters: dict = Depends(chosen), user: dict = Depends(get_current_user)):
    return await book.book(user, **filters)


@router.post("/files/{fmt}")
async def start_dues_book_file(fmt: str, filters: dict = Depends(chosen), user: dict = Depends(get_current_user)):
    """Starts the PDF book (fmt=pdf) or the Excel file (fmt=xlsx) for these filters; the answer carries the id to ask about."""
    return await files.start(user, fmt, filters)


@router.get("/files/{job_id}")
async def dues_book_file_status(job_id: str, user: dict = Depends(get_current_user)):
    return files.public(await files.find(user, job_id))


@router.get("/files/{job_id}/download")
async def dues_book_file(job_id: str, user: dict = Depends(get_current_user)):
    content, media, name = await files.file_of(user, job_id)
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})
