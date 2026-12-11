"""SitePe Client Portal (owner plan 2026-12-03). Three doors, kept apart:
/api/client-portal/clients, /tag      Client Companies master and the client tag (Owner / Super Admin change; everyone reads names)
/api/client-portal/admin/*            Settings → Client Portal (Owner / Super Admin)
/api/client-portal/v1/*, /app         the client's own read-only door (key → one-time link → session) and its light page"""
from pathlib import Path

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.responses import HTMLResponse, Response

from client_portal import admin, checker, files, masters, summary, views
from client_portal import book as client_book
from client_portal import logo as client_logo
from client_portal import pack as client_pack
from client_portal.door import code_client, open_link, report_list, start
from client_portal.store import clients, need_boss
from company_logo import MAX_BYTES as LOGO_BYTES
from deps import get_current_user

router = APIRouter(prefix="/api/client-portal", tags=["Client Portal"])
PAGE = (Path(__file__).resolve().parent.parent / "client_portal" / "page.html").read_text()


def staff(user: dict = Depends(get_current_user)):
    if user.get("is_ceo") or user.get("client_portal"):
        raise HTTPException(403, "Yeh SitePe ke andar ka kaam hai")
    return user


def client(user: dict = Depends(get_current_user)):
    if not user.get("client_portal"):
        raise HTTPException(403, "Yeh darwaza sirf client ke liye hai")
    return user


# ── Client Companies master + tag ──

@router.get("/clients")
async def client_list(user: dict = Depends(staff)):
    return await masters.listing(user)


@router.post("/clients")
async def client_create(body: masters.ClientBody, user: dict = Depends(staff)):
    return await masters.create(user, body)


@router.put("/clients/{client_id}")
async def client_update(client_id: str, body: masters.ClientBody, user: dict = Depends(staff)):
    return await masters.update(user, client_id, body)


@router.delete("/clients/{client_id}")
async def client_delete(client_id: str, user: dict = Depends(staff)):
    return await masters.remove(user, client_id)


@router.put("/tag/{kind}/{record_id}")
async def client_tag(kind: str, record_id: str, body: masters.TagBody, user: dict = Depends(staff)):
    return await masters.tag(user, kind, record_id, body)


# ── Settings → Client Portal ──

@router.get("/admin/overview")
async def portal_overview(user: dict = Depends(staff)):
    return await admin.overview(user)


@router.put("/admin/switch")
async def portal_switch(body: admin.SwitchBody, user: dict = Depends(staff)):
    return await admin.set_switch(user, body)


@router.put("/admin/clients/{client_id}/portal")
async def portal_settings(client_id: str, body: admin.PortalBody, user: dict = Depends(staff)):
    return await admin.set_portal(user, client_id, body)


@router.post("/admin/clients/{client_id}/keys/{action}")
async def portal_key(client_id: str, action: str, user: dict = Depends(staff)):
    return await admin.key_action(user, client_id, action)


@router.post("/admin/clients/{client_id}/resume/{report_id}")
async def portal_resume(client_id: str, report_id: str, user: dict = Depends(staff)):
    return await admin.resume(user, client_id, report_id)


@router.get("/admin/clients/{client_id}/log")
async def portal_log(client_id: str, limit: int = Query(100, ge=1, le=500), user: dict = Depends(staff)):
    return await admin.access_log(user, client_id, limit)


@router.post("/admin/clients/{client_id}/preview")
async def portal_preview(client_id: str, request: Request, user: dict = Depends(staff)):
    return await admin.preview(user, request, client_id)


@router.post("/admin/clients/{client_id}/check")
async def portal_check(client_id: str, request: Request, user: dict = Depends(staff)):
    need_boss(user)
    result = await checker.check_client(request.app, user["company_id"], client_id, f"Owner · {user.get('name') or ''}")
    untested = sum(1 for r in result.get("reports") or [] if not (r.get("numbers") or {}).get("tested"))
    words = ("Check: sab theek" if result["ok"] else "Check: kuch report me dikkat") + (f" ({untested} report me numbers milaye nahi gaye)" if untested else "")
    return {"message": result.get("message") or words, "check": result}


@router.get("/admin/clients/{client_id}/logo")
async def portal_logo_image(client_id: str, user: dict = Depends(staff)):
    need_boss(user)
    data = await client_logo.image(user["company_id"], client_id)
    if not data:
        raise HTTPException(404, "Is client ka koi logo nahi hai")
    return Response(content=data, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.put("/admin/clients/{client_id}/logo")
async def portal_logo_save(client_id: str, file: UploadFile = File(...), user: dict = Depends(staff)):
    need_boss(user)
    return await client_logo.save(user, client_id, await file.read(LOGO_BYTES + 1))


@router.delete("/admin/clients/{client_id}/logo")
async def portal_logo_remove(client_id: str, user: dict = Depends(staff)):
    return await client_logo.remove(user, client_id)


@router.put("/admin/clients/{client_id}/pack")
async def portal_pack_settings(client_id: str, body: client_pack.PackBody, request: Request, user: dict = Depends(staff)):
    return await client_pack.set_pack(user, request, client_id, body)


@router.get("/admin/clients/{client_id}/packs")
async def portal_pack_list(client_id: str, user: dict = Depends(staff)):
    return await client_pack.owner_list(user, client_id)


@router.post("/admin/clients/{client_id}/packs/make")
async def portal_pack_make(client_id: str, request: Request, user: dict = Depends(staff)):
    return await client_pack.make_now(user, request.app, client_id)


@router.get("/admin/clients/{client_id}/packs/{pack_id}/pdf")
async def portal_pack_owner_pdf(client_id: str, pack_id: str, user: dict = Depends(staff)):
    content, name = await client_pack.owner_file(user, client_id, pack_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


@router.put("/admin/clients/{client_id}/book")
async def portal_book_settings(client_id: str, body: client_book.BookBody, user: dict = Depends(staff)):
    return await client_book.set_book(user, client_id, body)


@router.get("/admin/clients/{client_id}/books")
async def portal_book_list(client_id: str, user: dict = Depends(staff)):
    return await client_book.owner_list(user, client_id)


@router.post("/admin/clients/{client_id}/books/make")
async def portal_book_make(client_id: str, request: Request, user: dict = Depends(staff)):
    return await client_book.make_now(user, request.app, client_id)


@router.get("/admin/clients/{client_id}/books/{book_id}/pdf")
async def portal_book_owner_pdf(client_id: str, book_id: str, user: dict = Depends(staff)):
    content, name = await client_book.owner_file(user, client_id, book_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


@router.get("/admin/guide.zip")
async def portal_guide(request: Request, user: dict = Depends(staff)):
    need_boss(user)
    from client_portal.guide import make_zip
    return Response(make_zip(request), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="sitepe-client-portal-guide.zip"'})


# ── the client's door ──

@router.get("/app", response_class=HTMLResponse)
async def portal_page(c: str = "", k: str = ""):
    """The light page. It may sit in a frame only on the client's own website (the address the Owner wrote)."""
    row = await code_client(c) if c else (await clients.find_one({"id": k, "deleted": {"$ne": True}}, {"_id": 0, "portal": 1}) if k else None)
    site = ((row or {}).get("portal") or {}).get("website") or ""
    host = site.removeprefix("https://")
    twin = f"https://{host[4:]}" if host.startswith("www.") else f"https://www.{host}" if host.count(".") == 1 else ""   # billpe.com = www.billpe.com
    frame = f"frame-ancestors 'self' {site} {twin}".strip() if site else "frame-ancestors 'self'"
    policy = f"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; {frame}"
    return HTMLResponse(PAGE, headers={"Content-Security-Policy": policy, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                                       "X-Content-Type-Options": "nosniff"})


@router.post("/v1/open-link")
async def portal_open_link(request: Request, body: dict = Body(default_factory=dict), x_sitepe_key: str = Header("")):
    return await open_link(request, x_sitepe_key, body)


@router.get("/v1/reports-catalog")
async def portal_report_catalog(x_sitepe_key: str = Header("")):
    """For the client's website admin (its server, with the key): every report id to set role-wise access with. No figures."""
    return await report_list(x_sitepe_key)


@router.post("/v1/session")
async def portal_session(body: dict = Body(default_factory=dict)):
    return await start(str(body.get("code") or ""))


@router.get("/v1/me")
async def portal_me(user: dict = Depends(client)):
    return await views.me(user)


@router.get("/v1/logo")
async def portal_logo(user: dict = Depends(client)):
    data = await client_logo.image(user["company_id"], views.who(user)["client_id"])
    if not data:
        raise HTTPException(404, "Logo nahi hai")
    return Response(content=data, media_type="image/png", headers={"Cache-Control": "private, no-store"})


@router.get("/v1/lists/{key}")
async def portal_list(key: str, request: Request, user: dict = Depends(client)):
    return await views.lists(user, key, dict(request.query_params))


@router.get("/v1/reports/{report_id}")
async def portal_report(report_id: str, request: Request, user: dict = Depends(client)):
    return await views.read(request, user, report_id, dict(request.query_params))


@router.get("/v1/reports/{report_id}/download/{fmt}")
async def portal_download(report_id: str, fmt: str, request: Request, user: dict = Depends(client)):
    if not user["client_portal"]["downloads"]:
        raise HTTPException(403, "Downloads band hain")
    if fmt not in ("xlsx", "pdf"):
        raise HTTPException(404, "Sirf Excel ya PDF")
    await views.pace(user)
    page = await views.read(request, user, report_id, dict(request.query_params), count=False)
    heading = f"{page.get('title') or ''} · {user['name'].replace('Client Portal · ', '')} · Read only"
    body = files.xlsx(page) if fmt == "xlsx" else files.pdf(page, heading)
    await views.note(user, "download", report=report_id, file=fmt.upper(), filters=dict(request.query_params))
    media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if fmt == "xlsx" else "application/pdf"
    return Response(body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{files.name_of(page, fmt)}"', "Cache-Control": "private, no-store"})


@router.get("/v1/summary")
async def portal_summary(request: Request, month: str = "", user: dict = Depends(client)) -> dict:
    """Mahine ka saar: one month of the client's own sites from its Current Status (month = YYYY-MM, empty = last month)."""
    return await summary.summary(request, user, month or None)


@router.get("/v1/summary/image")
async def portal_summary_image(request: Request, month: str = "", user: dict = Depends(client)) -> Response:
    """The same month as one phone-size PNG, ready for WhatsApp."""
    page = await summary.summary(request, user, month or None)
    name = f"{summary.slug(page['portal_name'])}-saar-{page['month']}.png"
    return Response(summary.image(page), media_type="image/png", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


@router.get("/v1/packs")
async def portal_packs(user: dict = Depends(client)):
    return await client_pack.client_list(user)


@router.get("/v1/packs/{pack_id}/pdf")
async def portal_pack_pdf(pack_id: str, user: dict = Depends(client)):
    content, name = await client_pack.client_file(user, pack_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


@router.get("/v1/books")
async def portal_books(user: dict = Depends(client)):
    return await client_book.client_list(user)


@router.get("/v1/books/{book_id}/pdf")
async def portal_book_pdf(book_id: str, user: dict = Depends(client)):
    content, name = await client_book.client_file(user, book_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


@router.get("/book/{token}")
async def portal_book_link(token: str):
    """The Universal Book mail's download link (no sign-in: the long random link is the key; 30 days, 30 opens, stops when the book or portal is Off)."""
    content, name = await client_book.link_file(token)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store",
                                                                    "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})


@router.get("/pack/{token}")
async def portal_pack_link(token: str):
    """The monthly mail's download link (no sign-in: the long random link is the key; 30 days, 30 opens, stops when the pack or portal is Off)."""
    content, name = await client_pack.link_file(token)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store",
                                                                    "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})


@router.get("/v1/files/subcontract-statement/{party_id}")
async def portal_statement(party_id: str, request: Request, user: dict = Depends(client)):
    content, media, name = await views.statement(request, user, party_id, dict(request.query_params))
    return Response(content, media_type=media, headers={"Content-Disposition": name, "Cache-Control": "private, no-store"})
