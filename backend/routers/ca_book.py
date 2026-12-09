"""CA Master Book API for signed-in people. Reading needs finance.audit_book.view, a file needs finance.audit_book.export;
sharing and the company GSTIN are for the Owner / Super Admin only. A CA-only sign-in is kept inside its shared period."""
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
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
    decision: Optional[Literal["tally", "new"]] = None   # T2: it is in Tally under this name / make it new


class LedgerNames(BaseModel):
    ledgers: List[LedgerName] = Field(max_length=2000)


class TallySettings(BaseModel):
    start_date: Optional[str] = Field(None, max_length=10)
    books_from: Optional[str] = Field(None, max_length=10)
    sections: dict[str, bool] = Field(default={}, max_length=20)
    voucher_types: dict[str, str] = Field(default={}, max_length=10)
    voucher_types_ok: bool = False
    voucher_types_ok_for: List[str] = Field(default=[], max_length=10)
    deposit_per_party: Optional[bool] = None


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


@router.get("/milaan")
async def tally_milaan(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    return await desk.tally_milaan(user, *scope(user, date_from, date_to, site_ids))


@router.get("/tally/file")
async def tally_file(date_from: str, date_to: str, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    content, name = await desk.tally_file(user, *scope(user, date_from, date_to, site_ids))
    return attachment(content, "application/zip", name)


class BatchPick(BaseModel):
    date_from: str
    date_to: str
    site_ids: Optional[str] = None
    backup_ok: bool = False   # T6: 'Maine Tally ka backup le liya hai' ticked


class BatchCounts(BaseModel):
    created: int = Field(ge=0, le=1_000_000)
    errors: int = Field(ge=0, le=1_000_000)
    altered: int = Field(default=0, ge=0, le=1_000_000)   # a re-import with 'overwrite same GUID' shows the earlier ones as Altered


class Correction(BatchPick):
    voucher_id: str = Field(min_length=8, max_length=200)
    action: Literal["reverse", "manual", "undo"]


@router.post("/tally/corrections")
async def tally_correction(body: Correction, user: dict = Depends(get_current_user)):
    """T4: Sudhaar list choice: ulta + naya voucher in the next batch, fixed in Tally by hand, or take back."""
    return await desk.tally_correction(user, *scope(user, body.date_from, body.date_to, body.site_ids), body.voucher_id, body.action)


class DayBookMatch(BatchPick):
    entry_key: str = Field(min_length=8, max_length=200)
    action: Literal["send", "in_tally", "undo"]


@router.post("/tally/daybook")
async def upload_tally_daybook(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """T5: the CA's Tally Day Book (XML): only date, amount, party and ledger names of each voucher are kept."""
    audit_book.need(user, "export")
    from ca_book import tally_daybook
    return await tally_daybook.save(user, file.filename, await file.read(tally_daybook.LIMIT + 1))


@router.post("/tally/daybook/match")
async def tally_daybook_match(body: DayBookMatch, user: dict = Depends(get_current_user)):
    return await desk.tally_daybook_match(user, *scope(user, body.date_from, body.date_to, body.site_ids), body.entry_key, body.action)


@router.post("/tally/batches")
async def new_tally_batch(body: BatchPick, user: dict = Depends(get_current_user)):
    """T3: a numbered batch of the Audit entries never sent to Tally (one open batch at a time)."""
    return await desk.tally_batch(user, *scope(user, body.date_from, body.date_to, body.site_ids), body.backup_ok)


@router.get("/tally/batches")
async def tally_batch_history(page: int = 1, q: str = "", user: dict = Depends(get_current_user)):
    """Pocket 10: every old batch, a page at a time, with search."""
    return await tally.batch_history(user, page, q)


@router.get("/tally/batches/{batch_id}/file")
async def tally_batch_file(batch_id: str, backup_ok: bool = False, user: dict = Depends(get_current_user)):
    content, name = await tally.batch_file(user, batch_id, backup_ok)
    return attachment(content, "application/zip", name)


@router.get("/tally/batches/{batch_id}/entries")
async def tally_batch_entries(batch_id: str, user: dict = Depends(get_current_user)):
    """H2: every voucher of an old batch and where it stands today."""
    return await tally.batch_entries(user, batch_id)


@router.get("/tally/batches/{batch_id}/entries/file")
async def tally_batch_entries_file(batch_id: str, user: dict = Depends(get_current_user)):
    content, name = await tally.batch_entries_file(user, batch_id)
    return attachment(content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", name)


@router.post("/tally/batches/{batch_id}/imported")
async def tally_batch_imported(batch_id: str, body: BatchCounts, user: dict = Depends(get_current_user)):
    return await tally.batch_imported(user, batch_id, body.created, body.errors, body.altered)


@router.post("/tally/batches/{batch_id}/cancel")
async def tally_batch_cancel(batch_id: str, user: dict = Depends(get_current_user)):
    return await tally.batch_cancel(user, batch_id)


@router.put("/tally/ledgers")
async def save_tally_names(body: LedgerNames, user: dict = Depends(get_current_user)):
    audit_book.need(user, "export")
    if user.get("ca_only"):
        raise HTTPException(403, "A CA sign-in only reads. Ask the Owner to change a Tally ledger name.")
    return await tally.save_names(user, body.ledgers)


@router.put("/tally/settings")
async def save_tally_settings(body: TallySettings, user: dict = Depends(get_current_user)):
    """T1: Tally start date, Books beginning date and the section switches (all start OFF)."""
    audit_book.need(user, "export")
    if user.get("ca_only"):
        raise HTTPException(403, "A CA sign-in only reads. Ask the Owner to change the Tally settings.")
    from ca_book import tally_settings
    return await tally_settings.save(user, body)


@router.post("/tally/list")
async def upload_tally_list(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """T2: the CA's Tally masters export (XML); only the ledger, group and voucher type names are kept."""
    audit_book.need(user, "export")
    if user.get("ca_only"):
        raise HTTPException(403, "A CA sign-in only reads. Ask the Owner to upload the Tally list.")
    from ca_book import tally_list
    raw = await file.read(tally_list.LIMIT + 1)
    return await tally_list.save(user, file.filename, raw)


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
