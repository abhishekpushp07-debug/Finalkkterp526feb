"""Fee Register API (Phase 2.5, owner 2026-12-07 M5): consultants, fee entries (each one is the bill) and monthly fee agreements."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import agreements as ag
import fee_register as fr
import usage_register as ur
from deps import get_current_user
from routers.kiraya_register import AgreementBody, CloseBody, MonthEditBody, RateBody2

router = APIRouter(prefix="/api/fee-register", tags=["Fee Register"])
FEES = fr.FEES


class FeeBody(BaseModel):
    entry_date: str
    site_id: str
    party_id: str
    work: str = Field(default="", max_length=300)
    amount: float = Field(gt=0, allow_inf_nan=False)
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    tds_percent: float = Field(default=0, ge=0, le=30, allow_inf_nan=False)
    party_bill_no: str | None = Field(default="", max_length=40)
    remarks: str | None = Field(default="", max_length=1000)
    reason: str | None = Field(default="", max_length=600)


@router.get("/parties")
async def fee_parties(user: dict = Depends(get_current_user)):
    ur.allowed(FEES, user, "view")
    return {"parties": await ur.parties(FEES, user), "rights": ur.rights(FEES, user)}


@router.get("/entries")
async def list_fee_entries(date_from: str | None = None, date_to: str | None = None, site_ids: str | None = None, party_id: str | None = None,
                           user: dict = Depends(get_current_user)):
    ur.allowed(FEES, user, "view")
    return await fr.listing(user, date_from, date_to, site_ids, party_id)


@router.get("/entries/{bill_id}")
async def get_fee_entry(bill_id: str, user: dict = Depends(get_current_user)):
    ur.allowed(FEES, user, "view")
    return {"entry": await fr.load(user, bill_id)}


@router.post("/entries")
async def create_fee_entry(body: FeeBody, user: dict = Depends(get_current_user)):
    entry = await fr.create(user, body)
    return {"message": f"Fee entry {entry['bill_no']} ban gayi (bill, Checking me)", "entry": entry}


@router.put("/entries/{bill_id}")
async def edit_fee_entry(bill_id: str, body: FeeBody, user: dict = Depends(get_current_user)):
    entry = await fr.edit(user, bill_id, body)
    return {"message": f"{entry['bill_no']} badli; dobara Checking me", "entry": entry}


@router.get("/agreements")
async def list_fee_agreements(status: str | None = None, party_id: str | None = None, user: dict = Depends(get_current_user)):
    ur.allowed(FEES, user, "view")
    return {"agreements": await ag.listing(FEES, user, status, party_id), "rights": ur.rights(FEES, user)}


@router.post("/agreements")
async def create_fee_agreement(body: AgreementBody, user: dict = Depends(get_current_user)):
    doc = await ag.create(FEES, fr.AGREEMENT, user, body)
    return {"message": f"{doc['agreement_no']} ban gaya; {len(doc['months'])} mahine ka 'dena hai' bana", "agreement": doc}


@router.get("/agreements/{agreement_id}")
async def get_fee_agreement(agreement_id: str, user: dict = Depends(get_current_user)):
    ur.allowed(FEES, user, "view")
    return {"agreement": await ag.load(FEES, user, agreement_id)}


@router.put("/agreements/{agreement_id}/months/{month}")
async def edit_fee_agreement_month(agreement_id: str, month: str, body: MonthEditBody, user: dict = Depends(get_current_user)):
    bill = await ag.edit_month(FEES, user, agreement_id, month, body)
    return {"message": f"{bill['bill_no']} ki rakam badli; dobara Checking me", "bill": bill}


@router.post("/agreements/{agreement_id}/rate")
async def change_fee_agreement_rate(agreement_id: str, body: RateBody2, user: dict = Depends(get_current_user)):
    doc = await ag.change_rate(FEES, user, agreement_id, body)
    return {"message": f"{doc['agreement_no']}: {body.from_month} se nayi rakam", "agreement": doc}


@router.post("/agreements/{agreement_id}/close")
async def close_fee_agreement(agreement_id: str, body: CloseBody, user: dict = Depends(get_current_user)):
    doc = await ag.close(FEES, user, agreement_id, body)
    return {"message": f"{doc['agreement_no']} band ho gaya", "agreement": doc}
