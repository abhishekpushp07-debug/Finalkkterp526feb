"""Source-based employer CTC reports, retaining the existing route identities."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from salary_report_ctc import ctc_report

router = APIRouter(prefix="/api/salary-v2/ctc-reports", tags=["Salary CTC"])


def ctc_filters(site_id: str | None = None, staff_id: str | None = None, month: str | None = None,
                date_from: str | None = None, date_to: str | None = None, designation: str | None = None,
                payment_status: str | None = None):
    return locals()


@router.get("/site-wise")
async def ctc_site_wise(filters=Depends(ctc_filters), user=Depends(get_current_user)):
    return await ctc_report("site-wise", user, **filters)


@router.get("/month-wise")
async def ctc_month_wise(filters=Depends(ctc_filters), user=Depends(get_current_user)):
    return await ctc_report("month-wise", user, **filters)


@router.get("/period-wise")
async def ctc_period_wise(filters=Depends(ctc_filters), user=Depends(get_current_user)):
    return await ctc_report("period-wise", user, **filters)


@router.get("/catalog")
async def catalog(user=Depends(get_current_user)):
    return {"reports": [{"id": i + 1, "name": name, "endpoint": "/" + path,
        "description": "Payroll-time employer cost and historical coverage"} for i, (path, name) in enumerate([
            ("site-wise", "Site-wise CTC"), ("month-wise", "Month-wise CTC"), ("period-wise", "Period-wise CTC")])]}