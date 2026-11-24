"""CA Master Book API for signed-in people. Reading needs finance.audit_book.view, a file needs finance.audit_book.export;
sharing and the company GSTIN are for the Owner / Super Admin only. A CA-only sign-in is kept inside its shared period."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

import audit_book
from ca_book import desk, lens, share, tally, tax
from deps import create_audit_log, db, get_current_user

router = APIRouter(prefix="/api/ca-book", tags=["CA Master Book"])
NO_STORE = {"Cache-Control": "private, no-store"}


class Settings(BaseModel):
    gstin: str = Field("", max_length=20)
    pan: str = Field("", max_length=12)
    legal_name: str = Field("", max_length=120)


class Scope(BaseModel):
    date_from: str
    date_to: str
    site_ids: List[str] = Field(default=[], max_length=500)
    download: bool = True


class LinkBody(Scope):
    label: str = Field(max_length=80)
    expires_on: str


class LoginBody(Scope):
    name: str = Field(max_length=80)
    phone: str = Field(max_length=20)


class LoginChange(Scope):
    active: bool = True


class Switch(BaseModel):
    active: bool


class LedgerName(BaseModel):
    key: str = Field(max_length=160)
    name: str = Field("", max_length=120)
    group: Optional[str] = Field(None, max_length=60)


class LedgerNames(BaseModel):
    ledgers: List[LedgerName] = Field(max_length=2000)


def scope(user, date_from, date_to, site_ids):
    return lens.apply(lens.of_user(user), date_from, date_to, [s.strip() for s in (site_ids or "").split(",") if s.strip()])


def attachment(content, media, name):
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"', **NO_STORE})


@router.get("/lens")
async def my_lens(user: dict = Depends(get_current_user)):
    """What the signed-in person may see of the Audit (CA) book."""
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1, "code": 1}) or {}
    shared = lens.of_user(user)
    return {"lens": shared, "rights": audit_book.rights(user), "company": company.get("name") or "", "company_code": company.get("code") or "", "name": user.get("name") or "",
            "sites": await share.site_choices(user["company_id"], shared["site_ids"]) if shared else []}


@router.get("/reports")
async def ca_reports(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await desk.master_book(user, *scope(user, date_from, date_to, site_ids))


@router.get("/files/{fmt}")
async def ca_file(fmt: str, date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    start, end, sites = scope(user, date_from, date_to, site_ids)
    content, media, name = await desk.master_file(user, fmt, start, end, sites)
    await create_audit_log(user["company_id"], "audit_book", "master_book", "export", user["id"], user.get("name", ""),
                           after_data={"format": fmt, "date_from": start, "date_to": end, "site_ids": sites})
    return attachment(content, media, name)


@router.get("/settings")
async def ca_settings(user: dict = Depends(get_current_user)):
    audit_book.need(user, "view")
    return await tax.settings(user["company_id"])


@router.put("/settings")
async def save_ca_settings(body: Settings, user: dict = Depends(get_current_user)):
    return await tax.save_settings(share.owner(user), body)


@router.get("/tally")
async def tally_preview(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await desk.tally_preview(user, *scope(user, date_from, date_to, site_ids))


@router.get("/tally/file")
async def tally_file(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    content, name = await desk.tally_file(user, *scope(user, date_from, date_to, site_ids))
    return attachment(content, "application/zip", name)


@router.put("/tally/ledgers")
async def save_tally_names(body: LedgerNames, user: dict = Depends(get_current_user)):
    audit_book.need(user, "export")
    if user.get("ca_only"):
        raise HTTPException(403, "A CA sign-in only reads. Ask the Owner to change a Tally ledger name.")
    return await tally.save_names(user, body.ledgers)


@router.get("/shares")
async def shares(user: dict = Depends(get_current_user)):
    return await share.everything(user)


@router.post("/shares")
async def create_share(body: LinkBody, user: dict = Depends(get_current_user)):
    return await share.create_link(user, body)


@router.post("/shares/{share_id}/switch")
async def switch_share(share_id: str, body: Switch, user: dict = Depends(get_current_user)):
    return await share.switch_link(user, share_id, body.active)


@router.post("/shares/{share_id}/renew")
async def renew_share(share_id: str, user: dict = Depends(get_current_user)):
    return await share.renew_link(user, share_id)


@router.post("/logins")
async def create_ca_login(body: LoginBody, user: dict = Depends(get_current_user)):
    return await share.create_login(user, body)


@router.put("/logins/{user_id}")
async def change_ca_login(user_id: str, body: LoginChange, user: dict = Depends(get_current_user)):
    return await share.update_login(user, user_id, body)
