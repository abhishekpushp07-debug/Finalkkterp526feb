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
    deal_part_id: Optional[str] = None
    work_id: Optional[str] = None
    subcontract_id: Optional[str] = None     # C2: the deal stage (a work alone works while the contractor has one stage on it)
    outside_theka: bool = False
    workers: List[str] = Field(default=[], max_length=100)
    remarks: Optional[str] = ""
    reason: Optional[str] = ""


class RetireBody(BaseModel):
    reason: str = ""


class PartRate(BaseModel):
    item_id: str
    rate: float = Field(ge=0, allow_inf_nan=False)
    unit: Optional[str] = ""


class PartBody(BaseModel):
    name: str
    method: str
    fixed_amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    rates: List[PartRate] = Field(default=[], max_length=200)
    reason: Optional[str] = ""


class DealBody(BaseModel):
    site_id: str
    party_id: str
    parts: List[PartBody] = Field(min_length=1, max_length=40)


class PartStatusBody(BaseModel):
    status: str
    reason: str


class KistBody(BaseModel):
    deal_id: str
    part_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    bill_date: str
    due_date: Optional[str] = None
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    contractor_bill_no: Optional[str] = ""
    remarks: Optional[str] = ""


class CancelBody(BaseModel):
    reason: str


class RateBody(BaseModel):
    party_id: str
    item_id: str
    rate: float = Field(ge=0, allow_inf_nan=False)
    unit: Optional[str] = ""


class BillBody(BaseModel):
    site_id: str
    party_id: str
    entry_ids: List[str] = Field(min_length=1, max_length=200)
    bill_date: str
    due_date: Optional[str] = None
    gst_percent: float = Field(default=0, ge=0, le=28, allow_inf_nan=False)
    contractor_bill_no: Optional[str] = ""
    remarks: Optional[str] = ""


class SwitchBody(BaseModel):
    on: bool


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
                       checked_status: Optional[str] = None, deal_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    filters = {"date_from": date_from, "date_to": date_to, "site_ids": ids(site_ids) or None, "party_id": party_id, "status": status,
               "checked_status": checked_status, "deal_id": deal_id}
    rows = await lr.find_entries(user, billed=billed, **filters)
    whole = rows if billed is None else await lr.find_entries(user, **filters)     # C6: the tiles keep the period's totals; only the list follows the tile
    return {"entries": rows, "totals": lr.totals_of(whole), "rights": lr.rights(user)}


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


@router.post("/bill")
async def make_bill(body: BillBody, user: dict = Depends(get_current_user)):
    from register_billing import make_bill as build
    bill = await build(user, body)
    return {"message": f"{bill['bill_no']} ban gaya ({len(bill['register_entry_ids'])} entries)", "bill": bill}


@router.get("/deals/retire")
async def old_deals_left(user: dict = Depends(get_current_user)):
    import old_deals_retire
    return await old_deals_retire.preview(user)


@router.post("/deals/retire")
async def retire_old_deals(body: RetireBody, user: dict = Depends(get_current_user)):
    import old_deals_retire
    return await old_deals_retire.retire(user, body.reason)


@router.get("/deals")
async def list_deals(site_id: Optional[str] = None, party_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    import labour_deals
    return await labour_deals.list_deals(user, site_id, party_id)


@router.post("/deals")
async def create_deal(body: DealBody, user: dict = Depends(get_current_user)):
    import labour_deals
    return {"message": "Deal ban gaya", "deal": await labour_deals.create_deal(user, body)}


@router.post("/deals/{deal_id}/parts")
async def add_deal_part(deal_id: str, body: PartBody, user: dict = Depends(get_current_user)):
    import labour_deals
    return {"message": "Hissa jud gaya", "deal": await labour_deals.add_part(user, deal_id, body)}


@router.put("/deals/{deal_id}/parts/{part_id}")
async def edit_deal_part(deal_id: str, part_id: str, body: PartBody, user: dict = Depends(get_current_user)):
    import labour_deals
    return {"message": "Hissa badal gaya; history me likha hai", "deal": await labour_deals.edit_part(user, deal_id, part_id, body)}


@router.post("/deals/{deal_id}/parts/{part_id}/status")
async def set_deal_part_status(deal_id: str, part_id: str, body: PartStatusBody, user: dict = Depends(get_current_user)):
    import labour_deals
    deal = await labour_deals.set_status(user, deal_id, part_id, body.status, body.reason)
    return {"message": "Hissa chalu ho gaya" if body.status == "open" else "Hissa band ho gaya", "deal": deal}


@router.post("/kist-bill")
async def make_kist_bill(body: KistBody, user: dict = Depends(get_current_user)):
    from labour_kist import make_kist_bill as build
    bill = await build(user, body)
    return {"message": f"{bill['bill_no']} ban gaya (Fixed deal ki kist); Checking me hai", "bill": bill}


@router.get("/direct-bill")
async def direct_bill_state(user: dict = Depends(get_current_user)):
    import bill_switch
    return await bill_switch.state(user)


@router.put("/direct-bill")
async def direct_bill_set(body: SwitchBody, user: dict = Depends(get_current_user)):
    import bill_switch
    return await bill_switch.set_state(user, body.on)


@router.get("/month")
async def month(site_id: str, month: str, party_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await lr.month_table(user, site_id, month, party_id)


# ── Contractor Haazri Report and the evening summary (owner 2026-11-26) ──────

class HaazriContactBody(BaseModel):
    site_id: str
    employee_user_id: Optional[str] = None
    contact_name: Optional[str] = ""
    contact_phone: Optional[str] = ""
    contact_email: Optional[str] = ""
    enabled: bool = True


class SendNowBody(BaseModel):
    site_id: Optional[str] = None


@router.get("/contractor-report")
async def contractor_report(month: str, site_ids: Optional[str] = None, party_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    from labour_reports import contractor_month
    return await contractor_month(user, month, ids(site_ids) or None, party_id)


@router.get("/haazri/contacts")
async def haazri_contacts(user: dict = Depends(get_current_user)):
    import haazri_summary
    return await haazri_summary.contacts(user)


@router.put("/haazri/contacts")
async def save_haazri_contact(body: HaazriContactBody, user: dict = Depends(get_current_user)):
    import haazri_summary
    return {"message": "Haazri summary ke log save ho gaye", "contact": await haazri_summary.save_contact(user, body)}


@router.get("/haazri/today")
async def haazri_today(user: dict = Depends(get_current_user)):
    import haazri_summary
    return await haazri_summary.today_all(user)


@router.post("/haazri/send-now")
async def haazri_send_now(body: SendNowBody, user: dict = Depends(get_current_user)):
    import haazri_summary
    return await haazri_summary.send_now(user, body.site_id)


@router.get("/haazri-alert")
async def haazri_alert(user: dict = Depends(get_current_user)):
    import haazri_summary
    return await haazri_summary.my_alert(user)
