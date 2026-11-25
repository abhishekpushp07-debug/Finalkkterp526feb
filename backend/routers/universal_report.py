"""Universal Report: the builder's lists, saved views, and book jobs. Owner and Super Admin only."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from deps import get_current_user, raw_db
from universal_book import book, store, usual
from universal_book.filters import COMPARE_LABEL, BookState, period
from universal_book.sources import Ctx

router = APIRouter(prefix="/api/universal-report", tags=["Universal Report"])


class ViewBody(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    state: BookState


class OrderBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: List[str] = Field(default_factory=list, max_length=40)


def boss(user: dict = Depends(get_current_user)):
    if not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Universal Report is only for the Owner and Super Admin")
    return user


@router.get("/options")
async def book_options(user: dict = Depends(boss)):
    masters = await Ctx(user, BookState()).masters()
    used = {}
    for party in masters["parties"]:
        used[party.get("party_type") or "other"] = used.get(party.get("party_type") or "other", 0) + 1
    start, end = period(BookState())
    mail = await raw_db.owner_alert_settings.find_one({"company_id": user["company_id"]}, {"_id": 0, "email": 1, "monthly_book": 1}) or {}
    return {"monthly": {"books": await store.monthly_books(user["company_id"]), "mail_on": bool(mail.get("email")) and mail.get("monthly_book", True) is not False},
            "company": masters["company"].get("name") or "",
            "sites": [{"id": s["id"], "name": s["name"], "inactive": s.get("status") == "inactive", "office": bool(s.get("is_office"))} for s in masters["sites"]],
            "party_types": [{"id": code, "name": masters["type_label"](code), "count": used.get(code, 0)} for code in dict.fromkeys([*masters["type_labels"], *used])],
            "parties": [{"id": p["id"], "name": p["name"], "type": p.get("party_type") or "other"} for p in masters["parties"]],
            "categories": [{"id": c["id"], "name": c["name"]} for c in masters["categories"]],
            "items": [{"id": i["id"], "name": i["name"], "unit": i.get("unit") or "", "category_id": i.get("category_id")} for i in masters["items"]],
            "chapters": [{"key": key, "title": title, "about": about, "pages_of": pages_of} for key, title, about, _, pages_of in book.CHAPTERS],
            "books": [{"key": key, "title": title, "sections": sections} for key, title, sections in book.BOOKS],
            "compare": [{"key": key, "label": label} for key, label in COMPARE_LABEL.items()],
            "period": {"from": start, "to": end}, "views": await store.views(user), "usual_order": await usual.read(user["company_id"], book.KEYS)}


@router.put("/usual-order")
async def save_usual_order(body: OrderBody, user: dict = Depends(boss)):
    """The company's usual chapter order for new books and the automatic monthly book; an empty list goes back to the built-in order."""
    return await usual.save(user, body.order, book.KEYS)


@router.post("/estimate")
async def book_estimate(state: BookState, user: dict = Depends(boss)):
    book.context(user, state)
    return await book.estimate(user, state)


@router.get("/views")
async def book_views(user: dict = Depends(boss)):
    return await store.views(user)


@router.post("/views")
async def save_book_view(body: ViewBody, user: dict = Depends(boss)):
    return await store.save_view(user, body.name, body.state)


@router.delete("/views/{view_id}")
async def remove_book_view(view_id: str, user: dict = Depends(boss)):
    return await store.remove_view(user, view_id)


@router.post("/jobs")
async def start_book(state: BookState, user: dict = Depends(boss)):
    await book.verify(user, state)
    return await store.start(user, state)


@router.get("/jobs/{job_id}")
async def book_job(job_id: str, user: dict = Depends(boss)):
    return store.public(await store.find(user, job_id))


@router.get("/jobs/{job_id}/outline")
async def book_outline(job_id: str, user: dict = Depends(boss)):
    return (await store.outline(user, job_id))[1]


@router.get("/jobs/{job_id}/sections/{key}")
async def book_section(job_id: str, key: str, user: dict = Depends(boss)):
    return await store.section(user, job_id, key)


@router.get("/jobs/{job_id}/sections/{key}/page")
async def book_page(job_id: str, key: str, index: int = Query(0, ge=0), user: dict = Depends(boss)):
    return await store.page(user, job_id, key, index)


@router.post("/jobs/{job_id}/files/{fmt}")
async def make_book_file(job_id: str, fmt: str, user: dict = Depends(boss)):
    return await store.make_file(user, job_id, fmt)


@router.get("/jobs/{job_id}/files/{fmt}")
async def book_file(job_id: str, fmt: str, user: dict = Depends(boss)):
    content, media, filename = await store.file_of(user, job_id, fmt)
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "private, no-store"})
