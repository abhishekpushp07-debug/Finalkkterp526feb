"""Owner app "धर्म": one read-only door (/api/owner-app/v1) to the website's own reports, lists and checks.
Every figure comes from the website's own address, read as the signed-in person; nothing is calculated or written here."""
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request

from deps import get_current_user
from owner_app import GUIDE_VERSION, PIPELINE, check, lists, registry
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


@router.get("/check")
async def check_all(request: Request, user: dict = Depends(person)):
    """Report check of every report this person may open: does it open, and does it tie back to its source?"""
    return {**stamp(), **await check.every(Reader(request), user)}


@router.get("/check/{report_id}")
async def check_one(report_id: str, request: Request, user: dict = Depends(person)):
    return {**stamp(), **await check.one(Reader(request), user, report_id)}
