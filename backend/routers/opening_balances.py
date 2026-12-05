"""Central initial-position register; every entry owns an independent effective date."""
import uuid
from datetime import date
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from deps import db, get_current_user
from opening_contracts import KINDS, OpeningDraft, OpeningPost
from opening_sources import allowed, resolve, visible_query
from opening_posting import validate_post, post_native, stamp
from transaction_queries import site_scope
from opening_settlements import OpeningSettlementRequest
from opening_edit import OpeningEdit, edit_opening
from opening_rejects import refuse_rejected

router = APIRouter(prefix="/api/opening-balances", tags=["Opening Balances"])


class OpeningResult(BaseModel):
    entry: dict[str, Any]


class OpeningPage(BaseModel):
    entries: list[dict[str, Any]]
    total: int
    page: int


async def get_entry(user, entry_id):
    entry = await db.opening_balances.find_one({**visible_query(user), "id": entry_id}, {"_id": 0})
    if not entry:
        raise HTTPException(404, "Opening not found")
    await resolve(user, entry)
    return entry


@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {"kinds": [{"key": kind, **{k: v for k, v in config.items() if k != "collection"}} for kind, config in KINDS.items() if allowed(user, kind)]}


@router.get("/sources")
async def source_options(kind: str, search: str = "", entity_id: str | None = None, page: int = Query(1, ge=1, le=200), user: dict = Depends(get_current_user)):
    auxiliary = kind in ("site", "bank_reference")
    if auxiliary:
        if kind == "bank_reference" and not (allowed(user, "bank") or allowed(user, "government", "create") or allowed(user, "staff_advance", "edit")
                or allowed(user, "salary_arrears", "create") or allowed(user, "loan", "create")
                or "finance.payment.create" in user.get("permission_keys", []) or "operations.supplier_settlements.create" in user.get("permission_keys", [])):
            raise HTTPException(403, "Bank source permission required")
        if not any(allowed(user, key) for key in KINDS):
            raise HTTPException(403, "Source unavailable")
        config = {"collection": "sites" if kind == "site" else "bank_accounts", "scope": "metadata"}
    elif kind not in KINDS or not allowed(user, kind):
        raise HTTPException(403, "Source unavailable")
    else:
        config = KINDS[kind]
    query = {"company_id": user["company_id"]}
    if entity_id:
        query["id"] = entity_id
    scope = site_scope(user)
    if scope:
        if config["scope"] == "company":
            return {"sources": [], "has_more": False}
        field = "id" if kind in ("government", "site") else "site_allocations.site_id" if kind == "salary_arrears" else "assigned_site_id" if kind in ("party", "staff_advance", "supplier_retention", "supplier_tax") else "site_id"
        if kind not in ("stock", "bank_reference"):
            query["$and"] = [{field: scope["site_id"]}]
    if kind == "staff_advance":
        query["party_type"] = "staff"
    if kind in ("party", "supplier_retention", "supplier_tax"):
        from deps import get_payable_party_types
        query["party_type"] = {"$in": await get_payable_party_types(user["company_id"])}
    if search:
        import re
        query["$or"] = [{f: {"$regex": re.escape(search[:100]), "$options": "i"}} for f in ("name", "loan_name", "fd_number", "bank_name")]
    rows = await db[config["collection"]].find(query, {"_id": 0, "id": 1, "name": 1, "loan_name": 1, "fd_number": 1,
        "bank_name": 1, "site_id": 1, "assigned_site_id": 1, "unit": 1, "base_unit": 1}).sort("id", 1).skip((page - 1) * 50).limit(51).to_list(51)
    return {"sources": [{"id": r["id"], "label": r.get("name") or r.get("loan_name") or r.get("fd_number") or r.get("bank_name") or r["id"],
        "site_id": r.get("site_id") or r.get("assigned_site_id") or (r["id"] if kind in ("government", "site") else None),
        "unit": r.get("base_unit") or r.get("unit")} for r in rows[:50]], "has_more": len(rows) > 50}


@router.get("", response_model=OpeningPage)
async def list_openings(as_of: date | None = None, page: int = Query(1, ge=1, le=200), user: dict = Depends(get_current_user)):
    query = visible_query(user)
    if as_of:
        query["effective_date"] = {"$lte": as_of.isoformat()}
    total = await db.opening_balances.count_documents(query)
    rows = await db.opening_balances.find(query, {"_id": 0}).sort([("effective_date", -1), ("id", 1)]).skip((page - 1) * 50).limit(50).to_list(50)
    return OpeningPage(entries=rows, total=total, page=page)


@router.post("", response_model=OpeningResult)
async def create_opening(req: OpeningDraft, user: dict = Depends(get_current_user)):
    entry = req.model_dump(mode="json")
    source, sid = await resolve(user, entry, writing=True)
    entry.update(id=str(uuid.uuid4()), company_id=user["company_id"], site_id=sid,
        party_type=source.get("party_type"),
        staff_party_id=source.get("masters_party_id") if entry["kind"] == "salary_arrears" else None,
        entity_name=source.get("name") or source.get("loan_name") or source.get("fd_number") or source.get("bank_name") or source["id"],
        status="draft", checked_status="unchecked", created_by=user["id"], created_at=stamp())
    if entry["component"] != "retention":
        entry["retention_basis"] = "earned"
    await validate_post(user, entry)
    await db.opening_balances.insert_one(dict(entry))
    return OpeningResult(entry=entry)


@router.get("/existing")
async def legacy_openings(user: dict = Depends(get_current_user)):
    from opening_legacy import existing_openings
    return {"entries": await existing_openings(user)}


@router.get("/export")
async def export_openings(as_of: date | None = None, user: dict = Depends(get_current_user)):
    query = visible_query(user)
    if as_of:
        query["effective_date"] = {"$lte": as_of.isoformat()}
    rows = await db.opening_balances.find(query, {"_id": 0}).sort([("effective_date", 1), ("id", 1)]).limit(10001).to_list(10001)
    if len(rows) > 10000:
        raise HTTPException(409, "Narrow the date range before exporting more than 10,000 openings")
    return {"report_name": "Opening balance register", "sections": {"entries": rows},
        "basis": "Initial positions only; drafts and cancelled entries are not financial postings"}


@router.get("/{entry_id}", response_model=OpeningResult)
async def opening_detail(entry_id: str, user: dict = Depends(get_current_user)):
    return OpeningResult(entry=await get_entry(user, entry_id))


@router.post("/{entry_id}/post", response_model=OpeningResult)
async def post_opening(entry_id: str, req: OpeningPost, user: dict = Depends(get_current_user)):
    entry = await get_entry(user, entry_id)
    if entry["status"] == "posted":
        return OpeningResult(entry=entry)
    await resolve(user, entry, writing=True)
    if entry["status"] != "draft":
        raise HTTPException(409, "Only a draft can be posted")
    refuse_rejected(entry)
    source, _ = await validate_post(user, entry)
    native_id = await post_native(user, entry, source)
    update = {"status": "posted", "posted_at": stamp(), "posted_by": user["id"], "native_source_id": native_id}
    await db.opening_balances.update_one({"company_id": user["company_id"], "id": entry_id, "status": "draft"}, {"$set": update})
    return OpeningResult(entry={**entry, **update})


@router.post("/{entry_id}/verify", response_model=OpeningResult)
async def verify_opening(entry_id: str, user: dict = Depends(get_current_user)):
    entry = await get_entry(user, entry_id)
    if entry["status"] != "posted":
        raise HTTPException(409, "Post the source before verifying it")
    refuse_rejected(entry, second_opinion=True)
    from maker_checker import assert_not_maker
    assert_not_maker(user, entry)
    update = {"checked_status": "checked", "checked_by": user["id"], "checked_at": stamp()}
    await db.opening_balances.update_one({"company_id": user["company_id"], "id": entry_id}, {"$set": update})
    return OpeningResult(entry={**entry, **update})


@router.put("/{entry_id}", response_model=OpeningResult)
async def edit_opening_entry(entry_id: str, req: OpeningEdit, user: dict = Depends(get_current_user)):
    entry = await get_entry(user, entry_id)
    await resolve(user, entry, writing=True)
    return OpeningResult(entry=await edit_opening(user, entry, req))


@router.delete("/{entry_id}", response_model=OpeningResult)
async def cancel_draft(entry_id: str, user: dict = Depends(get_current_user)):
    entry = await get_entry(user, entry_id)
    if entry["status"] != "draft":
        raise HTTPException(409, "Posted opening history cannot be deleted or silently edited")
    update = {"status": "cancelled", "cancelled_at": stamp(), "cancelled_by": user["id"]}
    await db.opening_balances.update_one({"company_id": user["company_id"], "id": entry_id}, {"$set": update})
    return OpeningResult(entry={**entry, **update})


@router.get("/{entry_id}/position")
async def opening_position(entry_id: str, as_of: date | None = None, user: dict = Depends(get_current_user)):
    from opening_settlements import position
    entry = await get_entry(user, entry_id)
    return await position(entry, user, as_of.isoformat() if as_of else None)


@router.post("/{entry_id}/settlements")
async def settle_opening(entry_id: str, req: OpeningSettlementRequest, user: dict = Depends(get_current_user)):
    from opening_settlements import settle
    return await settle(await get_entry(user, entry_id), req, user)