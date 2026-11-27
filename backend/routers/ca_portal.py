"""The CA's secret link: no account. POST /open exchanges the link + access code for a short session; every other call
carries that session in X-CA-Session and is checked against the link again (switched off, expired, locked, period, sites)."""
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

import audit_book
from ca_book import desk, lens, share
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


@router.get("/tally/file")
async def portal_tally_file(date_from: str, date_to: str, site_ids: Optional[str] = None, x_ca_session: Optional[str] = Header(None)):
    doc, guest, picked = await reading(x_ca_session, date_from, date_to, site_ids)
    content, name = await desk.tally_file(guest, *picked)
    await share.downloaded(doc, "tally", {"date_from": picked[0], "date_to": picked[1]})
    return attachment(content, "application/zip", name)
