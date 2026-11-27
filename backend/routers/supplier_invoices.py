"""Ek supplier invoice, kai challan -> one invoice group of bills (one bill per challan, any site)."""
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from deps import get_current_user
import supplier_invoice as si

router = APIRouter(prefix="/api/bills/invoice-group", tags=["Supplier invoice"])


class GroupBody(BaseModel):
    party_id: str
    challan_ids: List[str] = Field(min_length=1, max_length=si.MAX_CHALLANS)
    bill_date: str
    due_date: Optional[str] = None
    supplier_invoice_no: str = Field(max_length=60)
    remarks: Optional[str] = Field(default="", max_length=500)


@router.get("/open-challans")
async def open_challans(party_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await si.open_challans(user, party_id)


@router.post("/create")
async def create_invoice_group(body: GroupBody, user: dict = Depends(get_current_user)):
    made = await si.create_group(user, body)
    g = made["group"]
    return {"message": f"Invoice {g['supplier_invoice_no']}: {g['bills']} bill ban gaye ({g['sites']} site)", **made}


@router.get("/{group_id}")
async def invoice_group(group_id: str, user: dict = Depends(get_current_user)):
    return await si.group_view(user, group_id)
