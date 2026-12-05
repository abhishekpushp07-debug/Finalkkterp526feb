"""Owner app "धर्म": one read-only door (/api/owner-app/v1) to the website's own reports, lists and checks.
Every figure comes from the website's own address, read as the signed-in person; nothing is calculated or written here."""
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from deps import get_current_user
from owner_app import GUIDE_VERSION, PIPELINE, check, lists, registry, universal
from owner_app.inner import Reader

router = APIRouter(prefix="/api/owner-app/v1", tags=["Owner app"])


def person(user: dict = Depends(get_current_user)):
    if user.get("is_ceo"):
        raise HTTPException(403, "Platform identity cannot access company resources")
    return user


def stamp():
    return {"pipeline": PIPELINE, "guide_version": GUIDE_VERSION}


@router.get("/version")
async def version(user: dict = Depends(person)):
    return {**stamp(), "server_day": datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat(),
            "person": {"name": user.get("name") or "", "owner": bool(user.get("is_owner")), "super_admin": bool(user.get("is_super_admin"))}}


@router.get("/catalog")
async def report_catalog(user: dict = Depends(person)):
    """Every report this person may open, by group, with its filters and levels."""
    return {**stamp(), "groups": registry.catalog(user), "lists": lists.index()}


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
    spec = ask.spec
    out = {**stamp(), "report": {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of")},
           "applied": {"filters": ask.words, "period": ask.period, "choices": ask.choices}, "levels": spec["levels"], **section}
    if ask.raw:   # for the milaan proof only: the website addresses this answer was read from
        out["sources"] = reader.sources
    return out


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
    return {**stamp(), **await check.one(Reader(request, memo=True), user, report_id)}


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
