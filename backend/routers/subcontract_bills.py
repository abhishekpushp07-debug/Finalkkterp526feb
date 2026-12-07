"""Subcontract bill API (owner plan S5 + S6, 2026-12-03). Logic in subcontract_billing.py."""
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from deps import get_current_user
import subcontract_billing as sb

router = APIRouter(prefix="/api/labour-register/subcontract-bills", tags=["Subcontract bill"])


class PartBody(BaseModel):
    theka_id: str
    milestone_id: Optional[str] = None
    amount: float = Field(gt=0, allow_inf_nan=False)


class KatautiBody(BaseModel):
    id: Optional[str] = None
    kind: str
    name: Optional[str] = ""
    quantity: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    unit: Optional[str] = ""
    rate: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    when: str = "before_gst"
    note: Optional[str] = ""


class RetentionBody(BaseModel):
    percent: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)
    amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    on: str = "before_gst"
    release_on: Optional[str] = None


class BillBody(BaseModel):
    site_id: str
    party_id: str
    deal_id: Optional[str] = None     # C2: one bill = one deal (its own ledger)
    bill_date: str
    due_date: Optional[str] = None
    contractor_bill_no: Optional[str] = ""
    remarks: Optional[str] = None
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    entry_ids: List[str] = Field(default=[], max_length=sb.MAX_ENTRIES)
    parts: List[PartBody] = Field(default=[], max_length=100)
    katauti: List[KatautiBody] = Field(default=[], max_length=30)
    retention: Optional[RetentionBody] = None
    reason: Optional[str] = ""


@router.get("/billable")
async def subcontract_billable(site_id: str, party_id: str, bill_id: Optional[str] = None, deal_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await sb.billable(user, site_id, party_id, bill_id, deal_id)


@router.post("/preview")
async def subcontract_bill_preview(body: BillBody, bill_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await sb.preview(user, body, bill_id)


@router.post("")
async def create_subcontract_bill(body: BillBody, user: dict = Depends(get_current_user)):
    bill = await sb.create(user, body)
    return {"message": f"{bill['bill_no']} ban gaya · Checking me gaya", "bill": bill}


@router.put("/{bill_id}")
async def edit_subcontract_bill(bill_id: str, body: BillBody, user: dict = Depends(get_current_user)):
    bill = await sb.edit(user, bill_id, body)
    return {"message": f"{bill['bill_no']} badal gaya · dobara Checking me gaya", "bill": bill}
