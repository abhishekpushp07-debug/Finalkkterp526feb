"""The CA's secret link: no account. POST /open exchanges the link + access code for a short session; every other call
carries that session in X-CA-Session and is checked against the link again (switched off, expired, locked, period, sites)."""
from typing import Literal, Optional

from fastapi import APIRouter, File, Header, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

import audit_book
from ca_book import desk, lens, share, tally
from routers.ca_book import attachment

router = APIRouter(prefix="/api/ca-portal", tags=["CA portal"])


class Open(BaseModel):
    token: str = Field(min_length=20, max_length=120)
    code: str = Field(min_length=1, max_length=12)


async def reading(session, date_from, date_to, site_ids=None):
    doc, guest, shared = await share.reader(session)
    return doc, guest, lens.apply(shared, date_from, date_to, [s.strip() for s in (site_ids or "").split(",") if s.strip()])


@router.post("/open")
async def open_link(body: Open, request: Request):
    return await share.open_link(body.token, body.code.strip(), request)


@router.get("/desk")
async def portal_desk(x_ca_session: Optional[str] = Header(None)):
    doc, guest, _ = await share.reader(x_ca_session)
    return {**await share.desk(doc), "rights": audit_book.rights(guest)}


@router.get("/overview")
async def portal_overview(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    return await audit_book.overview(guest, *picked)


@router.get("/sections/{key}")
async def portal_section(key: str, date_from: str, date_to: str, site_ids: Optional[str] = None, part: Optional[str] = None,
                         x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    if part not in (None, "in"):
        raise HTTPException(400, "A CA sees only the entries that are In Audit")
    return await audit_book.section_rows(guest, key, "in", *picked)


@router.get("/export")
async def portal_export(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    doc, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    data = await desk.entries_copy(guest, *picked)
    await share.downloaded(doc, "entries", data["filters"])
    return data


@router.get("/reports")
async def portal_reports(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    return await desk.master_book(guest, *picked)


@router.get("/files/{fmt}")
async def portal_file(fmt: str, date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    doc, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    content, media, name = await desk.master_file(guest, fmt, *picked)
    await share.downloaded(doc, f"master_book_{fmt}", {"date_from": picked[0], "date_to": picked[1]})
    return attachment(content, media, name)


@router.get("/tally")
async def portal_tally(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    return await desk.tally_preview(guest, *picked)


@router.get("/overdue-jama")
async def portal_overdue_jama(x_ca_session: Optional[str] = Header(None)):
    """R-BUG-198: the overdue jama of only the sites shared with this link (sirf jaankari)."""
    from deposit_return import overdue
    _, guest, _ = await share.reader(x_ca_session)
    return await overdue(guest)


@router.get("/milaan")
async def portal_milaan(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    return await desk.tally_milaan(guest, *picked)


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
async def portal_tally_correction(body: Correction, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, body.date_from, body.date_to, body.site_ids)
    return await desk.tally_correction(guest, *picked, body.voucher_id, body.action)


class DayBookMatch(BatchPick):
    entry_key: str = Field(min_length=8, max_length=200)
    action: Literal["send", "in_tally", "undo"]


@router.post("/tally/daybook")
async def portal_tally_daybook(file: UploadFile = File(...), x_ca_session: Optional[str] = Header(None)):
    _, guest, _ = await share.reader(x_ca_session)
    audit_book.need(guest, "export")
    from ca_book import tally_daybook
    return await tally_daybook.save(guest, file.filename, await file.read(tally_daybook.LIMIT + 1))


@router.post("/tally/daybook/match")
async def portal_tally_daybook_match(body: DayBookMatch, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, body.date_from, body.date_to, body.site_ids)
    return await desk.tally_daybook_match(guest, *picked, body.entry_key, body.action)


@router.post("/tally/batches")
async def portal_tally_batch(body: BatchPick, x_ca_session: Optional[str] = Header(None)):
    _, guest, picked = await reading(x_ca_session, body.date_from, body.date_to, body.site_ids)
    return await desk.tally_batch(guest, *picked, body.backup_ok)


@router.get("/tally/batches")
async def portal_tally_batch_history(page: int = 1, q: str = "", x_ca_session: Optional[str] = Header(None)):
    _, guest, _ = await share.reader(x_ca_session)
    return await tally.batch_history(guest, page, q)


@router.get("/tally/batches/{batch_id}/file")
async def portal_tally_batch_file(batch_id: str, backup_ok: bool = False, x_ca_session: Optional[str] = Header(None)):
    doc, guest, _ = await share.reader(x_ca_session)
    content, name = await tally.batch_file(guest, batch_id, backup_ok)
    await share.downloaded(doc, "tally_batch", {"batch_id": batch_id})
    return attachment(content, "application/zip", name)


@router.get("/tally/batches/{batch_id}/entries")
async def portal_tally_batch_entries(batch_id: str, x_ca_session: Optional[str] = Header(None)):
    _, guest, _ = await share.reader(x_ca_session)
    return await tally.batch_entries(guest, batch_id)


@router.get("/tally/batches/{batch_id}/entries/file")
async def portal_tally_batch_entries_file(batch_id: str, x_ca_session: Optional[str] = Header(None)):
    doc, guest, _ = await share.reader(x_ca_session)
    content, name = await tally.batch_entries_file(guest, batch_id)
    await share.downloaded(doc, "tally_batch_entries", {"batch_id": batch_id})
    return attachment(content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", name)


@router.post("/tally/batches/{batch_id}/imported")
async def portal_tally_batch_imported(batch_id: str, body: BatchCounts, x_ca_session: Optional[str] = Header(None)):
    _, guest, _ = await share.reader(x_ca_session)
    return await tally.batch_imported(guest, batch_id, body.created, body.errors, body.altered)


@router.post("/tally/batches/{batch_id}/cancel")
async def portal_tally_batch_cancel(batch_id: str, x_ca_session: Optional[str] = Header(None)):
    _, guest, _ = await share.reader(x_ca_session)
    return await tally.batch_cancel(guest, batch_id)


@router.get("/tally/file")
async def portal_tally_file(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    doc, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    content, name = await desk.tally_file(guest, *picked)
    await share.downloaded(doc, "tally", {"date_from": picked[0], "date_to": picked[1]})
    return attachment(content, "application/zip", name)
