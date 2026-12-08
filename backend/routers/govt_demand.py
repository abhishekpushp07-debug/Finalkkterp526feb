"""Govt Demand API (Phase 2.6, owner 2026-12-07 M6): govt parties, demands (each one is the bill) and the receipt katauti reminder."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import govt_demand as gd
import usage_register as ur
from deps import get_current_user

router = APIRouter(prefix="/api/govt-demand", tags=["Govt Demand"])
GOVT = gd.GOVT


class DemandBody(BaseModel):
    entry_date: str
    site_id: str
    party_id: str
    kind: str
    detail: str | None = Field(default="", max_length=120)
    demand_no: str | None = Field(default="", max_length=40)
    amount: float = Field(gt=0, allow_inf_nan=False)
    due_date: str | None = None
    remarks: str | None = Field(default="", max_length=1000)
    reason: str | None = Field(default="", max_length=600)


@router.get("/parties")
async def govt_parties(user: dict = Depends(get_current_user)):
    ur.allowed(GOVT, user, "view")
    return {"parties": await ur.parties(GOVT, user), "rights": ur.rights(GOVT, user), "kinds": gd.KINDS}


@router.get("/receipt-check")
async def govt_receipt_check(site_id: str, kind: str, amount: float | None = None, entry_date: str | None = None, user: dict = Depends(get_current_user)):
    ur.allowed(GOVT, user, "view")
    from transaction_queries import assert_site_access
    assert_site_access(user, site_id)
    return {"warnings": await gd.receipt_check(user["company_id"], site_id, kind, amount, entry_date)}


@router.get("/entries")
async def list_govt_demands(date_from: str | None = None, date_to: str | None = None, site_ids: str | None = None, party_id: str | None = None,
                            kind: str | None = None, user: dict = Depends(get_current_user)):
    ur.allowed(GOVT, user, "view")
    return await gd.listing(user, date_from, date_to, site_ids, party_id, kind)


@router.get("/entries/{bill_id}")
async def get_govt_demand(bill_id: str, user: dict = Depends(get_current_user)):
    ur.allowed(GOVT, user, "view")
    return {"entry": await gd.load(user, bill_id)}


@router.post("/entries")
async def create_govt_demand(body: DemandBody, user: dict = Depends(get_current_user)):
    entry = await gd.create(user, body)
    return {"message": f"Govt demand {entry['bill_no']} ban gayi (bill, Checking me)", "entry": entry}


@router.put("/entries/{bill_id}")
async def edit_govt_demand(bill_id: str, body: DemandBody, user: dict = Depends(get_current_user)):
    entry = await gd.edit(user, bill_id, body)
    return {"message": f"{entry['bill_no']} badli; dobara Checking me", "entry": entry}
