"""Kiraya Register API (Phase 2.4a, owner 2026-12-07 M4a): kiraya parties, their rate list, istemal entries, Register se bill."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import usage_register as ur
from deps import get_current_user
from kiraya_register import KIRAYA
from routers.labour_register import CancelBody, RateBody, WorkLine, ids
from routers.trip_register import CutLine

router = APIRouter(prefix="/api/kiraya-register", tags=["Kiraya Register"])


class KirayaBody(BaseModel):
    entry_date: str
    site_id: str
    party_id: str
    thing_no: str | None = Field(default="", max_length=60)
    meter_start: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    meter_end: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    lines: list[WorkLine] = Field(default=[], max_length=50)
    cuts: list[CutLine] = Field(default=[], max_length=20)
    remarks: str | None = Field(default="", max_length=1000)
    reason: str | None = Field(default="", max_length=600)


class KirayaBillBody(BaseModel):
    party_id: str
    entry_ids: list[str] = Field(min_length=1, max_length=200)
    bill_date: str
    due_date: str | None = None
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    party_bill_no: str | None = ""
    remarks: str | None = ""


class AgreementBody(BaseModel):
    party_id: str
    site_id: str
    item: str = Field(default="", max_length=300)
    amount: float = Field(gt=0, allow_inf_nan=False)
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    start_date: str
    end_date: str | None = None
    remarks: str | None = Field(default="", max_length=1000)


class MonthEditBody(BaseModel):
    amount: float = Field(gt=0, allow_inf_nan=False)
    reason: str = Field(default="", max_length=600)


class RateBody2(BaseModel):
    from_month: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    reason: str = Field(default="", max_length=600)


class CloseBody(BaseModel):
    end_date: str
    reason: str = Field(default="", max_length=600)


AGREEMENT = {"prefix": "KA", "name": "Kiraya agreement", "item": "Kya cheez (machine, gaadi, office, godam...)"}


@router.get("/parties")
async def list_parties(user: dict = Depends(get_current_user)):
    return {"parties": await ur.parties(KIRAYA, user), "rights": ur.rights(KIRAYA, user)}


@router.put("/rates")
async def save_rate(body: RateBody, user: dict = Depends(get_current_user)):
    return {"message": "Rate save ho gaya", "rate": await ur.save_rate(KIRAYA, user, body)}


@router.get("/entries")
async def list_entries(date_from: str | None = None, date_to: str | None = None, site_ids: str | None = None,
                       party_id: str | None = None, status: str | None = None, billed: bool | None = None,
                       user: dict = Depends(get_current_user)):
    filters = {"date_from": date_from, "date_to": date_to, "site_ids": ids(site_ids) or None, "party_id": party_id, "status": status}
    rows = await ur.find_entries(KIRAYA, user, billed=billed, **filters)
    whole = rows if billed is None else await ur.find_entries(KIRAYA, user, **filters)
    return {"entries": rows, "totals": ur.totals_of(whole), "rights": ur.rights(KIRAYA, user)}


@router.post("/entries")
async def create_entry(body: KirayaBody, user: dict = Depends(get_current_user)):
    doc = await ur.create_entry(KIRAYA, user, body)
    return {"message": f"{doc['entry_no']} save ho gayi; Kiraya Register aur Checking me aa gayi", "entry": doc}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    return {"entry": await ur.load_entry(KIRAYA, user, entry_id)}


@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, body: KirayaBody, user: dict = Depends(get_current_user)):
    doc = await ur.edit_entry(KIRAYA, user, entry_id, body)
    return {"message": f"{doc['entry_no']} badal gayi; dobara Checking me", "entry": doc}


@router.post("/entries/{entry_id}/cancel")
async def cancel_entry(entry_id: str, body: CancelBody, user: dict = Depends(get_current_user)):
    doc = await ur.cancel_entry(KIRAYA, user, entry_id, body.reason)
    return {"message": f"{doc['entry_no']} cancel ho gayi", "entry": doc}


@router.post("/bill")
async def make_bill(body: KirayaBillBody, user: dict = Depends(get_current_user)):
    from usage_billing import make_bill as build
    bills = await build(KIRAYA, user, body, body.party_bill_no)
    return {"message": f"{', '.join(b['bill_no'] for b in bills)} ban gaya ({sum(len(b['kiraya_entry_ids']) for b in bills)} entries)", "bills": bills}


@router.get("/agreements")
async def list_agreements(status: str | None = None, party_id: str | None = None, user: dict = Depends(get_current_user)):
    import agreements as ag
    return {"agreements": await ag.listing(KIRAYA, user, status, party_id), "rights": ur.rights(KIRAYA, user)}


@router.post("/agreements")
async def create_agreement(body: AgreementBody, user: dict = Depends(get_current_user)):
    import agreements as ag
    doc = await ag.create(KIRAYA, AGREEMENT, user, body)
    return {"message": f"{doc['agreement_no']} ban gaya; {len(doc['months'])} mahine ka 'dena hai' bana", "agreement": doc}


@router.get("/agreements/{agreement_id}")
async def get_agreement(agreement_id: str, user: dict = Depends(get_current_user)):
    import agreements as ag
    return {"agreement": await ag.load(KIRAYA, user, agreement_id)}


@router.put("/agreements/{agreement_id}/months/{month}")
async def edit_agreement_month(agreement_id: str, month: str, body: MonthEditBody, user: dict = Depends(get_current_user)):
    import agreements as ag
    bill = await ag.edit_month(KIRAYA, user, agreement_id, month, body)
    return {"message": f"{bill['bill_no']} ki rakam badli; dobara Checking me", "bill": bill}


@router.post("/agreements/{agreement_id}/rate")
async def change_agreement_rate(agreement_id: str, body: RateBody2, user: dict = Depends(get_current_user)):
    import agreements as ag
    doc = await ag.change_rate(KIRAYA, user, agreement_id, body)
    return {"message": f"{doc['agreement_no']}: {body.from_month} se nayi rakam", "agreement": doc}


@router.post("/agreements/{agreement_id}/close")
async def close_agreement(agreement_id: str, body: CloseBody, user: dict = Depends(get_current_user)):
    import agreements as ag
    doc = await ag.close(KIRAYA, user, agreement_id, body)
    return {"message": f"{doc['agreement_no']} band ho gaya", "agreement": doc}
