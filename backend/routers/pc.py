"""PC (govt officers) API. Every route needs its own finance.pc.* right; no legacy role inherits it."""
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from deps import get_current_user
import pc_entries as pc

router = APIRouter(prefix="/api/pc", tags=["PC"])


class OfficerBody(BaseModel):
    name: str
    department: Optional[str] = ""
    designation: Optional[str] = ""
    status: Optional[str] = None


class EntryBody(BaseModel):
    site_id: str
    officer_id: str
    pc_date: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    given_by: Optional[str] = ""
    is_cash: bool = True
    remarks: Optional[str] = ""
    reason: Optional[str] = ""


class ReverseBody(BaseModel):
    reason: str
    date: Optional[str] = None


class CheckBody(BaseModel):
    status: str
    comment: Optional[str] = ""


def ids(value):
    return [s.strip() for s in (value or "").split(",") if s.strip()]


@router.get("/officers")
async def list_officers(q: Optional[str] = None, include_inactive: bool = False, user: dict = Depends(get_current_user)):
    return {"officers": await pc.list_officers(user, q, include_inactive), "rights": pc.rights(user)}


@router.post("/officers")
async def add_officer(body: OfficerBody, user: dict = Depends(get_current_user)):
    return {"message": "Officer list me jud gaya", "officer": await pc.save_officer(user, body)}


@router.put("/officers/{officer_id}")
async def update_officer(officer_id: str, body: OfficerBody, user: dict = Depends(get_current_user)):
    return {"message": "Officer badal gaya", "officer": await pc.save_officer(user, body, officer_id)}


@router.get("/entries")
async def list_entries(date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                       officer_id: Optional[str] = None, is_cash: Optional[bool] = None, checked_status: Optional[str] = None,
                       q: Optional[str] = None, user: dict = Depends(get_current_user)):
    rows = await pc.find_entries(user, date_from, date_to, ids(site_ids), officer_id, is_cash, checked_status, q)
    return {"entries": [pc.shaped(r, user) for r in rows], "totals": pc.totals_of(rows), "rights": pc.rights(user)}


@router.post("/entries")
async def create_entry(body: EntryBody, user: dict = Depends(get_current_user)):
    doc = await pc.create_entry(user, body)
    return {"message": f"{doc['pc_no']} save ho gayi; site ke PC tab aur Checking me aa gayi", "entry": pc.shaped(doc, user)}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    return {"entry": pc.shaped(await pc.load_entry(user, entry_id), user)}


@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, body: EntryBody, user: dict = Depends(get_current_user)):
    doc = await pc.edit_entry(user, entry_id, body)
    return {"message": "PC entry badal gayi; ab dobara check hogi", "entry": pc.shaped(doc, user)}


@router.post("/entries/{entry_id}/reverse")
async def reverse_entry(entry_id: str, body: ReverseBody, user: dict = Depends(get_current_user)):
    doc = await pc.reverse_entry(user, entry_id, body)
    return {"message": f"PC entry reverse ho gayi ({doc['pc_no']}); purani entry jyon-ki-tyon hai", "reversal": pc.shaped(doc, user)}


@router.post("/entries/{entry_id}/check")
async def check_entry(entry_id: str, body: CheckBody, user: dict = Depends(get_current_user)):
    doc = await pc.check_entry(user, entry_id, body)
    words = "Reject 2nd Opinion me gaya. Doosra checker faisla karega." if body.status == "rejected" and doc["checked_status"] == "flagged" else \
        f"PC entry {doc['checked_status']} ho gayi"
    return {"message": words, "entry": pc.shaped(doc, user)}


@router.get("/reports/{kind}")
async def pc_report(kind: str, date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                    officer_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await pc.report(user, kind, date_from, date_to, ids(site_ids), officer_id)


@router.get("/reports/{kind}/export")
async def pc_report_export(kind: str, date_from: Optional[str] = None, date_to: Optional[str] = None, site_ids: Optional[str] = None,
                           officer_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Same numbers as the screen; a separate right (finance.pc.export) so download can be given or withheld on its own."""
    from deps import create_audit_log
    data = await pc.report(user, kind, date_from, date_to, ids(site_ids), officer_id)
    await create_audit_log(user["company_id"], "pc_report", kind, "export", user["id"], user.get("name", ""), after_data=data["filters"])
    return data
