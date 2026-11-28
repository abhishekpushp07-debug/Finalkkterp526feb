"""TDS Register API (read only). Whoever can open the Tax report (reports.financial.view) can open it; the Excel also needs the
existing report export right (reports.export.export). Nobody gets a new right."""
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

import tds_register as register
import tds_register_file as files
from deps import get_current_user, raw_db

router = APIRouter(prefix="/api/reports/tds-register", tags=["TDS Register"])


def sites(site_ids):
    return [s for s in (site_ids or "").split(",") if s] or None


@router.get("")
async def tds_register(fy: str, quarter: str = "FY", site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await register.register(user, fy, quarter, sites(site_ids))


@router.get("/excel")
async def tds_register_excel(fy: str, quarter: str = "FY", site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    if not user.get("is_super_admin") and "reports.financial.view" not in user.get("permission_keys", []):
        raise HTTPException(403, "The TDS Register opens only for those who can see the Tax report")
    data = await register.register(user, fy, quarter, sites(site_ids))
    company = await raw_db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1}) or {}
    made_at = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d-%m-%Y %H:%M")
    body = files.xlsx(data, company.get("name") or "", user.get("name") or "", made_at)
    name = f"TDS_Register_FY{fy}_{quarter}.xlsx"
    return Response(body, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
