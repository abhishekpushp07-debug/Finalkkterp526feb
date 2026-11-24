"""Audit (CA) API. Read-only. Every route needs its own finance.audit_book.* right; no legacy role inherits it."""
from typing import Optional

from fastapi import APIRouter, Depends

from deps import get_current_user
import audit_book as book
from ca_book import lens

router = APIRouter(prefix="/api/audit-book", tags=["Audit (CA)"])


def ids(value):
    return [s.strip() for s in (value or "").split(",") if s.strip()]


def scope(user, date_from, date_to, site_ids):
    """A CA-only sign-in stays inside the period and sites the Owner shared; everyone else is untouched."""
    return lens.apply(lens.of_user(user), date_from, date_to, ids(site_ids))


@router.get("")
async def audit_overview(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await book.overview(user, *scope(user, date_from, date_to, site_ids))


@router.get("/sections/{key}")
async def audit_section(key: str, date_from: str, date_to: str, part: str = "in", site_ids: Optional[str] = None,
                        user: dict = Depends(get_current_user)):
    return await book.section_rows(user, key, part, *scope(user, date_from, date_to, site_ids))


@router.get("/export")
async def audit_export(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    """The In Audit rows of every section for the CA's Excel / PDF; its own right, and each download is written in history."""
    from deps import create_audit_log
    book.need(user, "export")
    data = await book.overview(user, *scope(user, date_from, date_to, site_ids), with_rows=True)
    await create_audit_log(user["company_id"], "audit_book", "export", "export", user["id"], user.get("name", ""), after_data=data["filters"])
    return data
