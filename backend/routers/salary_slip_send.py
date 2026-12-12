"""Salary Phase 2 (plan 12 Dec, B3): "Slips bhejiye" (one tap per staff member on WhatsApp) and the private slip link it sends."""
from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response

import salary_slip_send as send
from deps import get_current_user
from financial_access import salary_access

router = APIRouter(prefix="/api/salary-v2/slip-send", tags=["Salary slips to staff"], dependencies=[Depends(salary_access)])
public = APIRouter(tags=["Salary slip link"])


@router.get("")
async def slip_send_list(month: str = Query(..., pattern=r"^\d{4}-\d{2}$"), user: dict = Depends(get_current_user)):
    return await send.send_list(user, month)


@router.post("/{slip_id}/link")
async def slip_send_link(slip_id: str = Path(..., max_length=64), user: dict = Depends(get_current_user)):
    return await send.make_link(user, slip_id)


@public.get("/api/salary-slip-link/{token}")
async def salary_slip_link(token: str = Path(..., max_length=100)):
    """No sign-in: the long random link is the key (30 days, one slip, stops when replaced or the slip is cancelled)."""
    from company_logo import logo_bytes
    from deps import db
    from salary_slip_pdf import file_name, slip_pdf
    link, slip = await send.open_link(token)
    company = await db.companies.find_one({"id": link["company_id"]}, {"_id": 0, "name": 1}) or {}
    data = slip_pdf(company, await logo_bytes(link["company_id"]), slip, None)
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{file_name(slip, False)}"',
                                                                 "Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})


@router.on_event("startup")
async def slip_link_indexes():
    from deps import raw_db
    await raw_db.salary_slip_links.create_index("token_hash", unique=True, name="slip_link_token")
    await raw_db.salary_slip_links.create_index([("company_id", 1), ("slip_id", 1), ("revoked_at", 1)], name="slip_link_slip")
