"""Labour Register API (guideline 2026-11-26, Pockets 3–4): contractor rate list, register entries, month table."""
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from deps import get_current_user
import labour_register as lr

router = APIRouter(prefix="/api/labour-register", tags=["Labour Register"])


class AttendanceLine(BaseModel):
    item_id: str
    day_type: str = "full"
    count: float = Field(ge=0, allow_inf_nan=False)
    rate: float = Field(ge=0, allow_inf_nan=False)


class WorkLine(BaseModel):
    item_id: str
    unit: Optional[str] = ""
    quantity: float = Field(ge=0, allow_inf_nan=False)
    rate: float = Field(ge=0, allow_inf_nan=False)


class EntryBody(BaseModel):
    entry_date: str
    site_id: str
    party_id: str
    attendance: List[AttendanceLine] = Field(default=[], max_length=50)
    work: List[WorkLine] = Field(default=[], max_length=50)
    charge_on: Optional[str] = None
    workers: List[str] = Field(default=[], max_length=100)
    remarks: Optional[str] = ""
    reason: Optional[str] = ""


class CancelBody(BaseModel):
    reason: str


class RateBody(BaseModel):
    party_id: str
    item_id: str
    rate: float = Field(ge=0, allow_inf_nan=False)
    unit: Optional[str] = ""


def ids(value):
    return [s.strip() for s in (value or "").split(",") if s.strip()]


@router.get("/contractors")
async def list_contractors(user: dict = Depends(get_current_user)):
    return {"contractors": await lr.contractors(user), "rights": lr.rights(user), "day_types": {k: v[0] for k, v in lr.DAY_TYPES.items()}}


@router.put("/rates")
async def save_rate(body: RateBody, user: dict = Depends(get_current_user)):
    return {"message": "Rate save ho gaya", "rate": await lr.save_rate(user, body)}


@router.get("/entries")
async def list_entries(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                       party_id: Optional[str] = None, status: Optional[str] = None, billed: Optional[bool] = None,
                       checked_status: Optional[str] = None, user: dict = Depends(get_current_user)):
    rows = await lr.find_entries(user, date_from=date_from, date_to=date_to, site_ids=ids(site_ids) or None, party_id=party_id,
                                 status=status, billed=billed, checked_status=checked_status)
    return {"entries": rows, "totals": lr.totals_of(rows), "rights": lr.rights(user)}


@router.post("/entries")
async def create_entry(body: EntryBody, user: dict = Depends(get_current_user)):
    doc = await lr.create_entry(user, body)
    return {"message": f"{doc['entry_no']} save ho gayi; register aur Checking me aa gayi", "entry": doc}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    return {"entry": await lr.load_entry(user, entry_id)}


@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, body: EntryBody, user: dict = Depends(get_current_user)):
    doc = await lr.edit_entry(user, entry_id, body)
    return {"message": f"{doc['entry_no']} badal gayi; dobara Checking me", "entry": doc}


@router.post("/entries/{entry_id}/cancel")
async def cancel_entry(entry_id: str, body: CancelBody, user: dict = Depends(get_current_user)):
    doc = await lr.cancel_entry(user, entry_id, body.reason)
    return {"message": f"{doc['entry_no']} cancel ho gayi", "entry": doc}


@router.get("/month")
async def month(site_id: str, month: str, party_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await lr.month_table(user, site_id, month, party_id)
