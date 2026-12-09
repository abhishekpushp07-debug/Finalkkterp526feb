"""Tax Office (owner plan 1E): two offices per company, receipt tax credits, tax payments, FY "Tax bana" box."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field

from deps import get_current_user
from tax_office import gst_month_items, office_view, save_tax_due

router = APIRouter(prefix="/api/tax-office", tags=["Tax Office"])


class TaxDueRequest(BaseModel):
    head: str
    fy: str = Field(pattern=r"^\d{4}-\d{2}$")
    tax_due: Optional[float] = Field(default=None, allow_inf_nan=False)


@router.get("")
async def tax_office(head: str = "income_tax", fy: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await office_view(user, head, fy)


@router.put("/tax-due")
async def tax_office_tax_due(req: TaxDueRequest, user: dict = Depends(get_current_user)):
    return await save_tax_due(user, req.head, req.fy, req.tax_due)


@router.get("/gst-month")
async def tax_office_gst_month(month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"), part: str = Query(pattern="^(deposited|govt_cut|itc|itc_no_gstin)$"),
                               user: dict = Depends(get_current_user)):
    return await gst_month_items(user, month, part)


@router.get("/gst-sheet/{fmt}")
async def tax_office_gst_sheet(fmt: str, month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"), user: dict = Depends(get_current_user)):
    from deps import create_audit_log
    from gst_return_sheet import tax_office_file
    from access_control.source_checks import require_source
    require_source(user, "finance.receipt.view")   # G4: the Export right downloads; the sheet itself still needs the receipt view
    content, media, name = await tax_office_file(user, month, fmt)
    await create_audit_log(user["company_id"], "tax_office", "gst_sheet", "export", user["id"], user.get("name", ""), after_data={"format": fmt, "month": month})
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})
