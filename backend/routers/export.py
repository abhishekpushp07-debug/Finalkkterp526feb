"""Complete, scoped report payload exports; never a truncated preview."""
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Any

from deps import get_current_user
from access_control.report_export import export_payload

router = APIRouter(prefix="/api/export", tags=["Export"])


class ExportRequest(BaseModel):
    report_name: str
    data: Any
    format: str = "excel"
    readable: bool = False


@router.post("/report")
async def export_report(request: ExportRequest, user: dict = Depends(get_current_user)):
    """Export every row and the union of columns from the displayed payload.

    Existing route guards enforce export permission. This endpoint renders the
    supplied payload only; it does not perform additional unscoped source reads.
    """
    if not isinstance(request.data, dict):
        raise HTTPException(400, "Data must be a JSON object")
    filename = re.sub(r"[^A-Za-z0-9_-]+", "_", request.report_name).strip("_")[:100] or "Report"
    return export_payload(request.data, filename, request.format, request.readable)