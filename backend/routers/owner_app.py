"""Owner app "धर्म": one read-only door (/api/owner-app/v1) to the website's own reports, lists and checks.
Every figure comes from the website's own address, read as the signed-in person; nothing is calculated or written here."""
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from deps import get_current_user
from owner_app import GUIDE_VERSION, PIPELINE, check, create, empty, files, forms, home, lists, marks, masters, naye, photos, pins, checking, registry, universal  # noqa: F401 (forms registers the 7 Create forms)
from owner_app.inner import Reader
from account_close import company_card

router = APIRouter(prefix="/api/owner-app/v1", tags=["Owner app"])


def person(user: dict = Depends(get_current_user)):
    if user.get("is_ceo"):
        raise HTTPException(403, "Platform identity cannot access company resources")
    return user


def stamp():
    return {"pipeline": PIPELINE, "guide_version": GUIDE_VERSION}


@router.get("/version")
async def version(user: dict = Depends(person)):
    return {**stamp(), "server_day": datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat(), "drafts": create.DRAFTS, "company": await company_card(user["company_id"]),
            "person": {"name": user.get("name") or "", "owner": bool(user.get("is_owner")), "super_admin": bool(user.get("is_super_admin"))}}


@router.get("/catalog")
async def report_catalog(user: dict = Depends(person)):
    """Every report this person may open, by group, with its filters and levels; `home` = the 35 big reports, `more` = 'Aur reports', `naye` = 5.2 box."""
    return {**stamp(), "groups": (groups := registry.catalog(user)), "lists": lists.index(), "home": home.home(user), "more": home.more(user), "naye": naye.naye(user), "empty": empty.reason(user, groups), "pinned": await pins.pinned(user)}


@router.get("/lists")
async def list_index(user: dict = Depends(person)):
    return {**stamp(), "lists": lists.index()}


@router.get("/lists/{key}")
async def one_list(key: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await lists.read(Reader(request), key, dict(request.query_params))}


@router.get("/reports/{report_id}")
async def one_report(report_id: str, request: Request, user: dict = Depends(person)):
    reader = Reader(request)
    section, ask = await registry.run(reader, user, report_id, dict(request.query_params))
    spec, section = ask.spec, marks.apply(report_id, section, ask)   # 5.7: the website's hero / open marks
    out = {**stamp(), "as_of": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"), "report": {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of"), "either": spec.get("either") or [], "files": spec.get("files") or []},
           "applied": {"filters": ask.words, "period": ask.period, "choices": ask.choices}, "levels": spec["levels"], **section}
    if ask.raw:   # for the milaan proof only: the website addresses this answer was read from
        out["sources"] = reader.sources
    return out


@router.get("/reports/{report_id}/files/{fmt}")
async def report_file(report_id: str, fmt: str, request: Request, user: dict = Depends(person)) -> Response:
    """A register's Excel / PDF with the filters on screen (report `files`), every row, like the website's Detailed Reports export."""
    content, media, name = await files.make(Reader(request), user, report_id, fmt, dict(request.query_params))
    return Response(content, media_type=media, headers={"Content-Disposition": name, "Cache-Control": "private, no-store"})


@router.get("/files/subcontract-statement/{party_id}")
async def subcontract_statement_file(party_id: str, request: Request, sites: str = "", date_from: str = "", date_to: str = "", user: dict = Depends(person)):
    """The website's own Subcontractor Statement PDF (block `file` of subcontract.contractor), passed through untouched."""
    content, media, name = await Reader(request).file(f"/api/labour-register/subcontracts/statement/{party_id}",
                                                      {"site_ids": sites, "date_from": date_from, "date_to": date_to})
    return Response(content, media_type=media, headers={"Content-Disposition": name, "Cache-Control": "private, no-store"})


@router.get("/check")
async def check_all(request: Request, user: dict = Depends(person)):
    """Report check of every report this person may open: does it open, and does it tie back to its source?"""
    return {**stamp(), **await check.every(Reader(request, memo=True), user)}


@router.get("/check/{report_id}")
async def check_one(report_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await check.one(Reader(request, memo=True), user, report_id, dict(request.query_params))}


# Universal Report: the website's own book maker, passed through. A book is prepared (POST), watched (GET), then read chapter by chapter.

@router.get("/universal/options")
async def universal_options(request: Request, user: dict = Depends(person)):
    return {**stamp(), **await universal.options(Reader(request))}


@router.post("/universal/estimate")
async def universal_estimate(request: Request, state: dict = Body(default_factory=dict), user: dict = Depends(person)):
    return {**stamp(), **await universal.estimate(Reader(request), state)}


@router.post("/universal/books")
async def universal_start(request: Request, state: dict = Body(default_factory=dict), user: dict = Depends(person)):
    return {**stamp(), **await universal.start(Reader(request), state)}


@router.get("/universal/books/{job_id}")
async def universal_book(job_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await universal.book(Reader(request), job_id)}


@router.get("/universal/books/{job_id}/outline")
async def universal_outline(job_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await universal.outline(Reader(request), job_id)}


@router.get("/universal/books/{job_id}/chapters/{key}")
async def universal_chapter(job_id: str, key: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await universal.chapter(Reader(request), job_id, key)}


@router.get("/universal/books/{job_id}/chapters/{key}/page")
async def universal_page(job_id: str, key: str, request: Request, index: int = Query(0, ge=0), user: dict = Depends(person)):
    return {**stamp(), **await universal.page(Reader(request), job_id, key, index)}


@router.post("/universal/books/{job_id}/files/{fmt}")
async def universal_make_file(job_id: str, fmt: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await universal.make_file(Reader(request), job_id, fmt)}


@router.get("/universal/books/{job_id}/files/{fmt}")
async def universal_file(job_id: str, fmt: str, request: Request, user: dict = Depends(person)):
    content, media, name = await universal.file(Reader(request), job_id, fmt)
    return Response(content, media_type=media, headers={"Content-Disposition": name, "Cache-Control": "private, no-store"})


# ── pipeline v4: Create (13 entry types), through the website's own save paths ──

@router.get("/create")
async def create_menu(user: dict = Depends(person)):
    return {**stamp(), "types": create.menu(user)}


@router.get("/create/{key}")
async def create_form(key: str, user: dict = Depends(person)):
    return {**stamp(), **create.public(create.find(user, key), user)}


@router.get("/create/{key}/options/{name}")
async def create_options(key: str, name: str, request: Request, user: dict = Depends(person)):
    form = create.find(user, key)
    if name not in create.option_names(form):
        raise HTTPException(404, "No such list for this form")
    return {**stamp(), "options": await form["options"](Reader(request), user, dict(request.query_params), name)}


@router.post("/create/{key}/jaanch")
async def create_check(key: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    raw = request.query_params.get("raw") == "1" and bool(user.get("is_owner") or user.get("is_super_admin"))   # R-BUG-313: the trial's documents only for the Owner's proof
    return {**stamp(), **await create.jaanch(Reader(request), user, key, body.get("values"), raw)}


@router.post("/create/{key}")
async def create_save(key: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return {**stamp(), **await create.save(Reader(request), user, key, body.get("values"), request.headers.get("idempotency-key"))}


# ── pipeline v4: photos of an entry (the website's own photo store; 10 per entry from the app) ──

@router.get("/photos/{kind}/{entry_id}")
async def photo_list(kind: str, entry_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await photos.listing(Reader(request), user, photos.module_of(kind), entry_id, f"/photos/{kind}/{entry_id}")}


@router.post("/photos/{kind}/{entry_id}")
async def photo_start(kind: str, entry_id: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return {**stamp(), **await photos.start(Reader(request), kind, entry_id, body)}


@router.put("/photos/uploads/{upload_id}/{index}")
async def photo_part(upload_id: str, index: int, request: Request, user: dict = Depends(person)):
    data = await request.body()
    if len(data) > photos.PART_MOST:
        raise HTTPException(413, "File part is larger than expected")
    return {**stamp(), **await photos.part(Reader(request), upload_id, index, data)}


@router.post("/photos/uploads/{upload_id}/complete")
async def photo_finish(upload_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await photos.finish(Reader(request), upload_id)}


@router.get("/photos/{kind}/{entry_id}/{file_id}/{variant}")
async def photo_file(kind: str, entry_id: str, file_id: str, variant: str, request: Request, user: dict = Depends(person)):
    data, media, _ = await photos.content(Reader(request), user, photos.module_of(kind), entry_id, file_id, variant, f"/photos/{kind}/{entry_id}")
    return Response(data, media_type=media, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})


# ── pipeline v4: Checking (the website's own waiting list, 30-second review, Check / Flag / Reject) ──

@router.get("/checking")
async def checking_list(request: Request, user: dict = Depends(person)) -> dict:
    """Waiting list; query: type, search, sites, status, date_from, date_to, page, limit (see checking.waiting)."""
    return {**stamp(), **await checking.waiting(Reader(request), user, dict(request.query_params))}


@router.get("/checking/{module}/{entry_id}")
async def checking_entry(module: str, entry_id: str, request: Request, user: dict = Depends(person)):
    """Reads the entry again (no clock); the app OPENS an entry with POST .../open, which starts the clock and gives this same detail."""
    return {**stamp(), **await checking.detail(Reader(request), user, module, entry_id)}


@router.post("/checking/{module}/{entry_id}/open")
async def checking_open(module: str, entry_id: str, request: Request, body: dict = Body(default={}), user: dict = Depends(person)):
    reader = Reader(request)
    clock = await checking.start(reader, module, entry_id, (body or {}).get("session_id"))
    return {**stamp(), **clock, **await checking.detail(reader, user, module, entry_id, clock)}


@router.post("/checking/{module}/{entry_id}")
async def checking_decide(module: str, entry_id: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return {**stamp(), **await checking.decide(Reader(request), module, entry_id, body, request.headers.get("idempotency-key"))}


@router.get("/entries/{module}/{entry_id}")
async def entry_page(module: str, entry_id: str, request: Request, user: dict = Depends(person)) -> dict:
    """A register row's own entry (its `_open.path`): the whole saved entry, like the website's entry page / checker window."""
    return {**stamp(), **await checking.entry(Reader(request), user, module, entry_id)}


@router.get("/checking/{module}/{entry_id}/photos")
async def checking_photos(module: str, entry_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await photos.listing(Reader(request), user, module, entry_id, f"/checking/{module}/{entry_id}/photos")}


@router.get("/checking/{module}/{entry_id}/photos/{file_id}/{variant}")
async def checking_photo_file(module: str, entry_id: str, file_id: str, variant: str, request: Request, user: dict = Depends(person)):
    data, media, _ = await photos.content(Reader(request), user, module, entry_id, file_id, variant, f"/checking/{module}/{entry_id}/photos")
    return Response(data, media_type=media, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})


# ═══ Guide 5.0 App Phase 1: Masters (the website's own addresses, rights and words; history "App se") ═══

_FIELDS = {}


def master_fields(app):
    """Each master's add form = the website's own request model (OpenAPI): field, type, required, choices, about."""
    if not _FIELDS:
        api = app.openapi()
        schemas = api["components"]["schemas"]
        for kind in masters.KINDS.values():
            method, path = masters.paths(kind)["add"]
            ref = ((api["paths"].get(path, {}).get(method.lower(), {}).get("requestBody") or {}).get("content", {})
                   .get("application/json", {}).get("schema", {}).get("$ref", ""))
            model = schemas.get(ref.split("/")[-1], {})
            need = set(model.get("required") or [])
            _FIELDS[f"{method} {path}"] = [{"key": k, "type": v.get("type") or next((x.get("type") for x in v.get("anyOf", []) if x.get("type") != "null"), "text"),
                                             "required": k in need, "choices": v.get("enum"), "about": v.get("description") or v.get("title") or ""}
                                            for k, v in (model.get("properties") or {}).items() if k not in kind["fixed"]]
    return _FIELDS


@router.get("/masters")
async def master_catalog(request: Request, user: dict = Depends(person)):
    """Every Phase 1 master: its place on the website, order step, rights (can), add-form fields and filters."""
    return masters.catalog(user, master_fields(request.app))


@router.get("/masters/party/{party_id}/bank-accounts")
async def master_party_banks(party_id: str, request: Request, user: dict = Depends(person)):
    return await masters.party_banks(Reader(request), user, party_id)


@router.post("/masters/party/{party_id}/bank-accounts")
async def master_party_bank_add(party_id: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return await masters.add_party_bank(Reader(request), user, party_id, body.get("values"), request.headers.get("idempotency-key"))


@router.get("/masters/{key}")
async def master_rows(key: str, request: Request, user: dict = Depends(person)):
    return await masters.rows(Reader(request), user, key, dict(request.query_params))


@router.post("/masters/{key}")
async def master_add(key: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return await masters.add(Reader(request), user, key, body.get("values"), request.headers.get("idempotency-key"))


@router.put("/masters/{key}/{row_id}")
async def master_change(key: str, row_id: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return await masters.change(Reader(request), user, key, row_id, body.get("values"), body.get("stamp"), request.headers.get("idempotency-key"))


@router.delete("/masters/{key}/{row_id}")
async def master_delete(key: str, row_id: str, request: Request, stamp: str = "", user: dict = Depends(person)):
    return await masters.delete(Reader(request), user, key, row_id, stamp, request.headers.get("idempotency-key"))


@router.post("/masters/{key}/{row_id}/status")
async def master_status(key: str, row_id: str, request: Request, body: dict = Body(...), user: dict = Depends(person)):
    return await masters.toggle(Reader(request), user, key, row_id, body.get("stamp"), request.headers.get("idempotency-key"))
