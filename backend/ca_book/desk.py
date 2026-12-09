"""The calls a reader of the CA Master Book may make: the same for a signed-in person and for a secret-link guest."""
import asyncio

from fastapi import HTTPException

import audit_book
from universal_book import pdf, xlsx

from . import reports, tally

FILES = {"pdf": ("application/pdf", "pdf"), "excel": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")}


async def master_book(user, start, end, site_ids):
    return await reports.build(user, start, end, site_ids)


async def master_file(user, fmt, start, end, site_ids):
    """(bytes, media type, file name): the eleven reports as a PDF, or the reports plus every In Audit entry as an Excel."""
    audit_book.need(user, "export")
    if fmt not in FILES:
        raise HTTPException(404, "Choose pdf or excel")
    data = await reports.build(user, start, end, site_ids, with_entries=fmt == "excel")
    content = (await asyncio.to_thread(pdf.render, data))[0] if fmt == "pdf" else await asyncio.to_thread(xlsx.render, data)
    name = "".join(c if c.isalnum() else "-" for c in data["meta"]["company"]).strip("-") or "company"
    return content, FILES[fmt][0], f"CA-Master-Book-{name}-{start}-to-{end}.{FILES[fmt][1]}"


async def entries_copy(user, start, end, site_ids):
    audit_book.need(user, "export")
    return await audit_book.overview(user, start, end, site_ids, with_rows=True)


async def tally_preview(user, start, end, site_ids):
    return await tally.preview(user, start, end, site_ids)


async def tally_milaan(user, start, end, site_ids):
    from .tally_match import build
    return await build(user, start, end, site_ids)


async def tally_file(user, start, end, site_ids):
    return await tally.package(user, start, end, site_ids)


async def tally_correction(user, start, end, site_ids, voucher_id, action):
    return await tally.correction(user, start, end, site_ids, voucher_id, action)


async def tally_daybook_match(user, start, end, site_ids, entry_key, action):
    return await tally.daybook_match(user, start, end, site_ids, entry_key, action)


async def tally_batch(user, start, end, site_ids, backup_ok=False):
    return await tally.new_batch(user, start, end, site_ids, backup_ok)
