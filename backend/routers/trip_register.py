"""Trip Register API (Phase 2.3, owner 2026-12-07 M3): transporter trips, his rate list, Trip se bill."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import trip_register as tr
from deps import get_current_user
from routers.labour_register import CancelBody, RateBody, WorkLine, ids

router = APIRouter(prefix="/api/trip-register", tags=["Trip Register"])


class CutLine(BaseModel):
    label: str = Field(default="", max_length=200)
    amount: float = Field(ge=0, allow_inf_nan=False)


class TripBody(BaseModel):
    entry_date: str
    site_id: str
    party_id: str
    vehicle_no: str = Field(default="", max_length=60)
    from_place: str | None = Field(default="", max_length=200)
    to_place: str | None = Field(default="", max_length=200)
    material: str | None = Field(default="", max_length=200)
    supplier_challan_no: str | None = Field(default="", max_length=100)
    lines: list[WorkLine] = Field(default=[], max_length=50)
    cuts: list[CutLine] = Field(default=[], max_length=20)
    remarks: str | None = Field(default="", max_length=1000)
    reason: str | None = Field(default="", max_length=600)


class TripBillBody(BaseModel):
    party_id: str
    entry_ids: list[str] = Field(min_length=1, max_length=200)
    bill_date: str
    due_date: str | None = None
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    transporter_bill_no: str | None = ""
    remarks: str | None = ""


@router.get("/transporters")
async def list_transporters(user: dict = Depends(get_current_user)):
    return {"transporters": await tr.transporters(user), "rights": tr.rights(user)}


@router.put("/rates")
async def save_rate(body: RateBody, user: dict = Depends(get_current_user)):
    return {"message": "Rate save ho gaya", "rate": await tr.save_rate(user, body)}


@router.get("/entries")
async def list_entries(date_from: str | None = None, date_to: str | None = None, site_ids: str | None = None,
                       party_id: str | None = None, status: str | None = None, billed: bool | None = None,
                       vehicle_no: str | None = None, user: dict = Depends(get_current_user)):
    filters = {"date_from": date_from, "date_to": date_to, "site_ids": ids(site_ids) or None, "party_id": party_id, "status": status, "vehicle_no": vehicle_no}
    rows = await tr.find_entries(user, billed=billed, **filters)
    whole = rows if billed is None else await tr.find_entries(user, **filters)
    return {"entries": rows, "totals": tr.totals_of(whole), "rights": tr.rights(user)}


@router.get("/challan-check")
async def challan_check(challan_no: str = "", user: dict = Depends(get_current_user)):
    return {"warnings": await tr.double_fare(user["company_id"], tr.clean(challan_no, 40, "Supplier challan no"))}


@router.post("/entries")
async def create_entry(body: TripBody, user: dict = Depends(get_current_user)):
    doc = await tr.create_entry(user, body)
    return {"message": f"{doc['entry_no']} save ho gayi; Trip Register aur Checking me aa gayi", "entry": doc}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    return {"entry": await tr.load_entry(user, entry_id)}


@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, body: TripBody, user: dict = Depends(get_current_user)):
    doc = await tr.edit_entry(user, entry_id, body)
    return {"message": f"{doc['entry_no']} badal gayi; dobara Checking me", "entry": doc}


@router.post("/entries/{entry_id}/cancel")
async def cancel_entry(entry_id: str, body: CancelBody, user: dict = Depends(get_current_user)):
    doc = await tr.cancel_entry(user, entry_id, body.reason)
    return {"message": f"{doc['entry_no']} cancel ho gayi", "entry": doc}


@router.post("/bill")
async def make_bill(body: TripBillBody, user: dict = Depends(get_current_user)):
    from trip_billing import make_bill as build
    bills = await build(user, body)
    return {"message": f"{', '.join(b['bill_no'] for b in bills)} ban gaya ({sum(len(b['trip_entry_ids']) for b in bills)} trips)", "bills": bills}
