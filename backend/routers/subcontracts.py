"""Subcontract API (owner plan 2026-12-02, S3): theka design on a site's works. Logic in subcontracts.py."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import get_current_user, require_permission
import subcontracts as sc

router = APIRouter(prefix="/api/labour-register/subcontracts", tags=["Subcontract"])


class LineBody(BaseModel):
    kind: str
    item_id: str
    unit: Optional[str] = ""
    rate: float = Field(ge=0, allow_inf_nan=False)
    from_date: Optional[str] = None


class MilestoneBody(BaseModel):
    id: Optional[str] = None
    name: str
    percent: float = Field(gt=0, le=100, allow_inf_nan=False)


class FixedBody(BaseModel):
    amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    milestones: List[MilestoneBody] = Field(default=[], max_length=sc.MAX_MILESTONES)


class ThekaBody(BaseModel):
    site_id: str
    work_id: Optional[str] = None
    new_work_name: Optional[str] = None     # C3: a stage typed by hand becomes a new Site Work
    wp_stage_id: Optional[str] = None       # C3: a stage taken from the Work Programme (copied into Site Works once, linked)
    party_id: str
    deal_id: Optional[str] = None     # C2: the deal this stage joins (none = the contractor's first deal at the site)
    start_date: Optional[str] = None
    note: Optional[str] = ""
    over_plan: Optional[str] = None
    fixed: Optional[FixedBody] = None
    lines: List[LineBody] = Field(default=[], max_length=sc.MAX_LINES)


class ThekaEdit(BaseModel):
    start_date: Optional[str] = None
    note: Optional[str] = None
    over_plan: Optional[str] = None
    fixed: Optional[FixedBody] = None
    status: Optional[str] = None
    reason: str = ""


class LineChange(BaseModel):
    action: str
    rate: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    from_date: Optional[str] = None
    reason: str = ""


class ReasonBody(BaseModel):
    reason: str = ""


class RepriceBody(BaseModel):
    entry_ids: List[str] = Field(default=[], max_length=2000)
    reason: str = ""
    from_date: Optional[str] = None


class DealBody(BaseModel):
    site_id: str
    party_id: str
    name: str
    note: Optional[str] = ""


class MoveBody(BaseModel):
    entry_ids: List[str] = Field(default=[], max_length=2000)
    to_deal_id: str
    reason: str = ""


class DealEdit(BaseModel):
    name: Optional[str] = None
    note: Optional[str] = None
    status: Optional[str] = None
    reason: str = ""


@router.post("/deals")
async def create_deal(body: DealBody, user: dict = Depends(get_current_user)):
    import sc_deals
    return {"message": "Deal ban gaya · ab isme stage jodiye", "deal": await sc_deals.create(user, body)}


@router.put("/deals/{deal_id}")
async def edit_deal(deal_id: str, body: DealEdit, user: dict = Depends(get_current_user)):
    import sc_deals
    return {"message": "Deal badal gaya · history me likha hai", "deal": await sc_deals.edit(user, deal_id, body)}


@router.post("/deals/{deal_id}/move-entries")
async def move_deal_entries(deal_id: str, body: MoveBody, user: dict = Depends(get_current_user)):
    import sc_deals
    return await sc_deals.move_entries(user, deal_id, body)


@router.post("/deals/{deal_id}/delete")
async def delete_deal(deal_id: str, body: ReasonBody, user: dict = Depends(get_current_user)):
    import sc_deals
    return await sc_deals.delete(user, deal_id, body.reason)


@router.get("/deals")
async def deal_names(site_id: str, party_id: str, user: dict = Depends(get_current_user)):
    import sc_deals
    return {"deals": await sc_deals.names_for(user, site_id, party_id)}


@router.get("/deal-ledgers")
async def deal_ledgers(party_id: str, site_id: Optional[str] = None, user: dict = Depends(require_permission("ledger_view"))):
    from labour_deals import sees_money
    import sc_deal_ledger
    if not sees_money(user):
        raise HTTPException(403, "Deal ledger sirf Owner, Super Admin aur bill banane wale dekhte hain")
    return await sc_deal_ledger.deal_ledgers(user, party_id, site_id)


@router.get("/site/{site_id}")
async def site_thekas(site_id: str, user: dict = Depends(get_current_user)):
    return await sc.site_view(user, site_id)


@router.get("")
async def party_thekas(party_id: str, user: dict = Depends(get_current_user)):
    return await sc.party_view(user, party_id)


@router.get("/report")
async def subcontract_report(site_ids: Optional[str] = None, party_ids: Optional[str] = None, work_ids: Optional[str] = None, status: Optional[str] = None,
                             date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    from subcontract_report import report
    return await report(user, site_ids, party_ids, work_ids, status, date_from, date_to)


@router.get("/statement/{party_id}")
async def subcontractor_statement(party_id: str, site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
                                  user: dict = Depends(get_current_user)):
    from subcontract_statement import statement_response
    return await statement_response(user, party_id, site_ids, date_from, date_to)


@router.get("/{theka_id}/pdf")
async def theka_sheet_pdf(theka_id: str, user: dict = Depends(get_current_user)):
    from subcontract_pdf import theka_response
    return await theka_response(user, theka_id)


@router.get("/{theka_id}/reprice")
async def reprice_preview(theka_id: str, from_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await sc.reprice_preview(user, theka_id, from_date)


@router.post("/{theka_id}/reprice")
async def reprice_apply(theka_id: str, body: RepriceBody, user: dict = Depends(get_current_user)):
    return await sc.reprice_apply(user, theka_id, body.entry_ids, body.reason, body.from_date)


@router.post("")
async def create_theka(body: ThekaBody, user: dict = Depends(get_current_user)):
    return {"message": "Subcontract ban gaya", "theka": await sc.create(user, body)}


@router.put("/{theka_id}")
async def edit_theka(theka_id: str, body: ThekaEdit, user: dict = Depends(get_current_user)):
    return {"message": "Subcontract badal gaya · history me likha hai", "theka": await sc.edit(user, theka_id, body)}


@router.post("/{theka_id}/delete")
async def delete_theka(theka_id: str, body: ReasonBody, user: dict = Depends(get_current_user)):
    return await sc.delete(user, theka_id, body.reason)


@router.post("/{theka_id}/lines")
async def add_theka_line(theka_id: str, body: LineBody, user: dict = Depends(get_current_user)):
    return {"message": "Rate jud gaya", "theka": await sc.add_line(user, theka_id, body)}


@router.put("/{theka_id}/lines/{line_id}")
async def change_theka_line(theka_id: str, line_id: str, body: LineChange, user: dict = Depends(get_current_user)):
    if body.action == "rate" and (body.rate is None or not body.from_date):
        raise HTTPException(400, "Naya rate aur tareekh dono bhariye")
    words = {"rate": "Rate badal gaya · history me likha hai", "close": "Rate band ho gaya", "open": "Rate chalu ho gaya"}
    return {"message": words.get(body.action, "Ho gaya"), "theka": await sc.change_line(user, theka_id, line_id, body)}


@router.post("/{theka_id}/lines/{line_id}/remove")
async def remove_theka_line(theka_id: str, line_id: str, body: ReasonBody, user: dict = Depends(get_current_user)):
    return {"message": "Rate hat gaya", "theka": await sc.remove_line(user, theka_id, line_id, body.reason)}
