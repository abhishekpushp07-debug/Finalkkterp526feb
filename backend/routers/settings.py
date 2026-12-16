"""
Settings Router — CRUD endpoints for Projects, Sites, Parties, Items, BankAccounts.
Extracted from server.py for clean modularity (Stage 1 Audit).
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
import uuid, re, asyncio

from deps import (
    db, get_current_user, require_permission, serialize_doc,
    create_audit_log,
)
from feature_flags import flag_enabled
import party_banks
from party_banks import PartyBank
from site_status import money_counted
from transaction_queries import assert_site_access, site_scope

router = APIRouter(prefix="/api")


# ── Request Models ──────────────────────────────────────────────────────────

class ProjectRequest(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    client_name: Optional[str] = None
    work_order_no: Optional[str] = None
    work_order_value: Optional[float] = None
    start_date: Optional[str] = None
    expected_end_date: Optional[str] = None


class SiteRequest(BaseModel):
    project_id: str
    name: str
    code: str
    address: Optional[str] = None
    is_office: bool = False
    retention_due_date: Optional[str] = Field(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")  # default Govt retention return date


class PartyRequest(BaseModel):
    party_type: str
    name: str
    code: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_no: Optional[str] = None
    bank_ifsc: Optional[str] = None
    opening_balance: float = 0.0
    opening_balance_type: str = "cr"
    assigned_site_id: Optional[str] = None
    security_deposit_amount: float = 0.0
    item_category_ids: Optional[list[str]] = None
    bank_accounts: Optional[list[PartyBank]] = Field(default=None, max_length=20)


class ItemRequest(BaseModel):
    name: str
    code: Optional[str] = None
    unit: Optional[str] = None
    hsn_code: Optional[str] = None
    category: Optional[str] = None
    category_id: Optional[str] = None
    description: Optional[str] = None


class BankAccountRequest(BaseModel):
    bank_name: str
    account_name: str
    account_no: str
    ifsc_code: str
    branch: Optional[str] = None
    opening_balance: float = 0.0
    opening_balance_date: Optional[str] = None


# ── PII Masking ──────────────────────────────────────────────────────────────

# ═══════════════════════════════════════════════════════════════════════════════
# PROJECT ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/projects")
async def get_projects(
    page: int = 1, limit: int = 100, search: str = None,
    user: dict = Depends(get_current_user),
):
    query = {"company_id": user["company_id"]}
    if search:
        query["name"] = {"$regex": re.escape(search), "$options": "i"}
    total = await db.projects.count_documents(query)
    skip = (page - 1) * limit
    projects = await db.projects.find(query, {"_id": 0}).sort("name", 1).skip(skip).limit(limit).to_list(limit)
    return {"projects": projects, "total": total, "page": page, "limit": limit}


@router.post("/projects")
async def create_project(
    request: ProjectRequest,
    user: dict = Depends(require_permission("master_project")),
):
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("projects", user["company_id"], request.code)
    if request.work_order_value is not None and request.work_order_value < 0:
        raise HTTPException(400, "work_order_value must be >= 0")
    project = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "description": request.description,
        "client_name": request.client_name,
        "work_order_no": request.work_order_no,
        "work_order_value": request.work_order_value,
        "start_date": request.start_date,
        "expected_end_date": request.expected_end_date,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.projects.insert_one(project)
    await create_audit_log(
        user["company_id"], "project", project["id"], "create",
        user["id"], user["name"], after_data=project,
    )
    return {"message": "Project created", "project": serialize_doc(project)}


@router.put("/projects/{project_id}")
async def update_project(
    project_id: str,
    request: ProjectRequest,
    user: dict = Depends(require_permission("master_project")),
):
    before = await db.projects.find_one(
        {"id": project_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not before:
        raise HTTPException(status_code=404, detail="Project not found")
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("projects", user["company_id"], request.code, exclude_id=project_id)
    if request.work_order_value is not None and request.work_order_value < 0:
        raise HTTPException(400, "work_order_value must be >= 0")
    update_data = {
        "name": request.name,
        "code": request.code,
        "description": request.description,
        "client_name": request.client_name,
        "work_order_no": request.work_order_no,
        "work_order_value": request.work_order_value,
        "start_date": request.start_date,
        "expected_end_date": request.expected_end_date,
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.projects.update_one({"id": project_id}, {"$set": update_data})
    await create_audit_log(
        user["company_id"], "project", project_id, "update",
        user["id"], user["name"], before, {**before, **update_data},
    )
    return {"message": "Project updated"}


@router.patch("/projects/{project_id}/status")
async def update_project_status(
    project_id: str,
    status: str,
    user: dict = Depends(require_permission("master_project")),
):
    """Update project lifecycle status. Valid: active, completed, on_hold, archived."""
    if not flag_enabled("FF_PROJECT_LIFECYCLE_V1"):
        raise HTTPException(400, "Project lifecycle management is not enabled")
    valid_statuses = ["active", "completed", "on_hold", "archived"]
    if status not in valid_statuses:
        raise HTTPException(400, f"Invalid status: '{status}'. Must be one of: {valid_statuses}")
    project = await db.projects.find_one(
        {"id": project_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    old_status = project.get("status", "active")
    await db.projects.update_one(
        {"id": project_id},
        {"$set": {"status": status, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    await create_audit_log(
        user["company_id"], "project", project_id, "status_change",
        user["id"], user["name"], {"status": old_status}, {"status": status},
    )
    return {"message": f"Project status changed to {status}", "status": status}


# ═══════════════════════════════════════════════════════════════════════════════
# SITE ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/sites")
async def get_sites(
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    include_inactive: bool = False,
    include_archived: bool = False,
    page: int = 1,
    limit: int = 500,
    search: Optional[str] = None,
    transfer_targets: bool = False,
    user: dict = Depends(get_current_user),
):
    query = {"company_id": user["company_id"]}
    # A site-limited employee lists only his sites; a transfer may still name any site as destination (names only).
    limited = site_scope(user)
    projection = {"_id": 0}
    if limited and transfer_targets:
        projection = {"_id": 0, "id": 1, "name": 1, "status": 1, "is_office": 1}
    elif limited:
        query["id"] = limited["site_id"]
    if project_id:
        query["project_id"] = project_id
    if status:
        query["status"] = status
    elif flag_enabled("FF_SITE_LIFECYCLE_V1"):
        allowed_statuses = ["active"]
        # Inactive sites stay in every list (their accounts keep counting); they are returned last.
        if include_inactive or money_counted():
            allowed_statuses.append("inactive")
        if include_archived:
            allowed_statuses.append("archived")
        query["status"] = {"$in": allowed_statuses}
    if search:
        query["name"] = {"$regex": re.escape(search), "$options": "i"}
    skip = (page - 1) * limit
    total, sites = await asyncio.gather(
        db.sites.count_documents(query),
        db.sites.find(query, projection).sort([("status", 1), ("name", 1)]).skip(skip).limit(limit).to_list(limit))
    proj_ids = {s.get("project_id") for s in sites if s.get("project_id")}
    proj_map = {}
    if proj_ids:
        proj_map = {
            p["id"]: p["name"]
            for p in await db.projects.find(
                {"id": {"$in": list(proj_ids)}}, {"_id": 0, "id": 1, "name": 1},
            ).to_list(500)
        }
    for site in sites:
        site["project_name"] = proj_map.get(site.get("project_id"))
    return {"sites": sites, "total": total, "page": page, "limit": limit}


@router.post("/sites")
async def create_site(
    request: SiteRequest,
    user: dict = Depends(require_permission("master_site")),
):
    project = await db.projects.find_one(
        {"id": request.project_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        existing = await db.sites.find_one(
            {"company_id": user["company_id"], "project_id": request.project_id, "code": request.code},
            {"_id": 0, "id": 1},
        )
        if existing:
            raise HTTPException(400, f"Duplicate site code '{request.code}' in this project.")
    site = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "project_id": request.project_id,
        "name": request.name,
        "code": request.code,
        "address": request.address,
        "is_office": request.is_office, "retention_due_date": request.retention_due_date or None,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.sites.insert_one(site)
    from routers.work_programme import ensure_unstaged
    await ensure_unstaged(user["company_id"], site["id"], user["id"])
    await create_audit_log(
        user["company_id"], "site", site["id"], "create",
        user["id"], user["name"], after_data=site,
    )
    return {"message": "Site created", "site": serialize_doc(site)}


@router.put("/sites/{site_id}")
async def update_site(
    site_id: str,
    request: SiteRequest,
    user: dict = Depends(require_permission("master_site")),
):
    assert_site_access(user, site_id)   # a site-limited person edits only his own sites (the list shows him only those)
    before = await db.sites.find_one(
        {"id": site_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not before:
        raise HTTPException(status_code=404, detail="Site not found")
    update_data = {
        "project_id": request.project_id,
        "name": request.name,
        "code": request.code,
        "address": request.address,
        "is_office": request.is_office, **({"retention_due_date": request.retention_due_date or None} if "retention_due_date" in request.model_fields_set else {}),
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.sites.update_one({"id": site_id}, {"$set": update_data})
    await create_audit_log(
        user["company_id"], "site", site_id, "update",
        user["id"], user["name"], before, {**before, **update_data},
    )
    return {"message": "Site updated"}


@router.patch("/sites/{site_id}/status")
async def toggle_site_status(
    site_id: str,
    user: dict = Depends(require_permission("master_site")),
):
    # One door only: routers/site_inactive.py checks every number before and after the change.
    raise HTTPException(410, "A site is made inactive or active again only by the owner, from the Inactive Sites screen.")


# ═══════════════════════════════════════════════════════════════════════════════
# BANK ACCOUNT STATUS
# ═══════════════════════════════════════════════════════════════════════════════

@router.patch("/bank-accounts/{account_id}/status")
async def toggle_bank_account_status(
    account_id: str,
    user: dict = Depends(require_permission("master_bank")),
):
    account = await db.bank_accounts.find_one(
        {"id": account_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not account:
        raise HTTPException(404, "Bank account not found")
    new_status = "inactive" if account.get("status") == "active" else "active"
    await db.bank_accounts.update_one(
        {"id": account_id},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    await create_audit_log(
        user["company_id"], "bank_account", account_id, "status_change",
        user["id"], user["name"], {"status": account.get("status")}, {"status": new_status},
    )
    return {"message": f"Bank account status changed to {new_status}", "status": new_status}


# ═══════════════════════════════════════════════════════════════════════════════
# PARTY ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/parties")
async def get_parties(
    request: Request,
    party_type: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 50,
    cursor: Optional[str] = None,
    sort_by: str = "name_lower",
    sort_dir: str = "asc",
    client_company_id: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    import asyncio as _aio, json as _json, time as _t
    from pagination import (
        clamp_limit, decode_cursor, build_cursor_query,
        build_sort_spec, build_page_response, build_meta, make_filters_hash,
    )

    _start = _t.perf_counter()
    _db_start = _db_total = 0.0
    _qcount = 0

    limit = clamp_limit(limit)
    if sort_dir not in ("asc", "desc"):
        sort_dir = "asc"
    if sort_by not in ("name_lower", "created_at", "opening_balance"):
        sort_by = "name_lower"

    filters = {"company_id": user["company_id"]}
    if party_type:
        filters["party_type"] = party_type
    if status:
        filters["status"] = status
    if search:
        filters["name_lower"] = {"$regex": re.escape(search.lower().strip()), "$options": "i"}
    if client_company_id:   # Client Portal tag filter: "none" = Individuals with no client company
        filters["client_company_id"] = {"$in": [None, ""]} if client_company_id == "none" else client_company_id

    fh = make_filters_hash(filters)
    query = {**filters}

    if cursor:
        cd = decode_cursor(cursor)
        if cd and cd["filters_hash"] == fh:
            cursor_q = build_cursor_query(cd, sort_by, sort_dir)
            if cursor_q:
                query = {"$and": [filters, cursor_q]}

    _db_start = _t.perf_counter()
    count_coro = db.parties.count_documents(filters)
    find_coro = db.parties.find(query, {"_id": 0}).sort(build_sort_spec(sort_by, sort_dir)).limit(limit).to_list(limit)
    total, rows = await _aio.gather(count_coro, find_coro)
    _qcount += 2
    _db_total += (_t.perf_counter() - _db_start)

    page_obj = build_page_response(rows, total, limit, sort_by, sort_dir, fh)
    from tax_defaults import shown_offices   # R-BUG-495/512: an older company's two Tax Offices, shown (not saved) on the last page, after its paging is set
    rows += await shown_offices(user["company_id"], filters, page_obj["has_more"])
    resp_bytes = len(_json.dumps(rows, default=str).encode())
    meta = build_meta(
        request.headers.get("x-request-id", str(uuid.uuid4())[:8]),
        _start, _db_total * 1000, _qcount, resp_bytes,
    )

    return {"data": rows, "page": page_obj, "meta": meta}


@router.get("/parties/{party_id}")
async def get_party(
    party_id: str,
    user: dict = Depends(get_current_user),
):
    party = await db.parties.find_one(
        {"id": party_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    return {"party": party}


@router.post("/parties")
async def create_party(
    request: PartyRequest,
    user: dict = Depends(require_permission("master_party")),
):
    if request.opening_balance_type not in ("cr", "dr"):
        raise HTTPException(400, "opening_balance_type must be 'cr' or 'dr'")
    if len(request.name) > 200:
        raise HTTPException(400, "Party name too long (max 200 characters)")
    if request.code and len(request.code) > 50:
        raise HTTPException(400, "Party code too long (max 50 characters)")
    if request.party_type == "tax_office":
        raise HTTPException(409, "Tax Office ke do naam (Income Tax (TDS) aur GST) apne aap bante hain; naya nahi banta.")
    if flag_enabled("FF_VALIDATE_PARTY_TYPE_V1"):
        valid_type = await db.party_types.find_one(
            {"company_id": user["company_id"], "code": request.party_type, "is_active": True},
            {"_id": 0, "id": 1},
        )
        if not valid_type:
            raise HTTPException(400, f"Invalid party_type: '{request.party_type}'. Must be an active party type.")
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.assigned_site_id:
        from validators import validate_site_exists_and_active
        await validate_site_exists_and_active(user["company_id"], request.assigned_site_id)
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_gstin, validate_pan
        if request.gstin:
            validate_gstin(request.gstin)
        if request.pan:
            validate_pan(request.pan)
    if request.phone and len(request.phone) >= 10:
        from validators import validate_party_phone_unique
        await validate_party_phone_unique(user["company_id"], request.phone)
    party = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "party_type": request.party_type,
        "name": request.name,
        "name_lower": request.name.lower().strip(),
        "code": request.code,
        "phone": request.phone,
        "email": request.email,
        "address": request.address,
        "gstin": request.gstin,
        "pan": request.pan,
        "bank_name": request.bank_name,
        "bank_account_no": request.bank_account_no,
        "bank_ifsc": request.bank_ifsc,
        "opening_balance": request.opening_balance,
        "opening_balance_type": request.opening_balance_type,
        "assigned_site_id": request.assigned_site_id,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if flag_enabled("FF_PARTY_SECURITY_DEPOSIT_V1"):
        party["security_deposit_amount"] = max(0.0, request.security_deposit_amount)
    from item_identity import category_links
    party["item_category_ids"] = await category_links(user["company_id"], request.item_category_ids, party_type=request.party_type)
    if request.bank_accounts is not None:
        party["bank_accounts"] = party_banks.cleaned(request.bank_accounts)
        party.update(party_banks.mirror(party["bank_accounts"]))
    await db.parties.insert_one(party)
    await create_audit_log(
        user["company_id"], "party", party["id"], "create",
        user["id"], user["name"], after_data=party,
    )
    return {"message": "Party created", "party": serialize_doc(party)}


class PartyCategoriesRequest(BaseModel):
    item_category_ids: list[str]


@router.patch("/parties/{party_id}/item-categories")
async def set_party_item_categories(
    party_id: str,
    request: PartyCategoriesRequest,
    user: dict = Depends(require_permission("master_party")),
):
    """Attach item categories to a party: this alone decides which items its challans and bills may carry."""
    from item_identity import category_links
    before = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Party not found")
    ids = await category_links(user["company_id"], request.item_category_ids, before.get("item_category_ids") or [],
                               party_type=before.get("party_type"))
    changes = {"item_category_ids": ids, "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.parties.update_one({"id": party_id, "company_id": user["company_id"]}, {"$set": changes})
    await create_audit_log(user["company_id"], "party", party_id, "update", user["id"], user["name"],
                           {"item_category_ids": before.get("item_category_ids") or []}, {"item_category_ids": ids})
    return {"message": "Item categories updated", "item_category_ids": ids}


@router.put("/parties/{party_id}")
async def update_party(
    party_id: str,
    request: PartyRequest,
    user: dict = Depends(require_permission("master_party")),
):
    before = await db.parties.find_one(
        {"id": party_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not before:
        raise HTTPException(status_code=404, detail="Party not found")
    from tax_office import refuse_office_change
    refuse_office_change(before, request.name, request.party_type)
    if before.get("source_opening_balance_id") and any(getattr(request, key) != before.get(key) for key in
            ("opening_balance", "opening_balance_type", "assigned_site_id", "party_type")):
        raise HTTPException(409, "Posted opening amount, direction, party type and original site are immutable")
    if request.opening_balance_type not in ("cr", "dr"):
        raise HTTPException(400, "opening_balance_type must be 'cr' or 'dr'")
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.assigned_site_id:
        from validators import validate_site_exists_and_active
        await validate_site_exists_and_active(user["company_id"], request.assigned_site_id)
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_gstin, validate_pan
        if request.gstin:
            validate_gstin(request.gstin)
        if request.pan:
            validate_pan(request.pan)
    update_data = {
        "party_type": request.party_type,
        "name": request.name,
        "name_lower": request.name.lower().strip(),
        "code": request.code,
        "phone": request.phone,
        "email": request.email,
        "address": request.address,
        "gstin": request.gstin,
        "pan": request.pan,
        "bank_name": request.bank_name,
        "bank_account_no": request.bank_account_no,
        "bank_ifsc": request.bank_ifsc,
        "opening_balance": request.opening_balance,
        "opening_balance_type": request.opening_balance_type,
        "assigned_site_id": request.assigned_site_id,
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if flag_enabled("FF_PARTY_SECURITY_DEPOSIT_V1"):
        update_data["security_deposit_amount"] = max(0.0, request.security_deposit_amount)
    if request.item_category_ids is not None:
        from item_identity import category_links
        update_data["item_category_ids"] = await category_links(
            user["company_id"], request.item_category_ids, before.get("item_category_ids") or [],
            party_type=request.party_type or before.get("party_type"))
    if request.bank_accounts is not None:
        update_data["bank_accounts"] = party_banks.cleaned(request.bank_accounts)
        update_data.update(party_banks.mirror(update_data["bank_accounts"]))
    elif before.get("bank_accounts") is not None or not {"bank_name", "bank_account_no", "bank_ifsc"} & request.model_fields_set:
        # a form that does not send bank details leaves the accounts alone
        update_data.update({key: before.get(key) for key in ("bank_name", "bank_account_no", "bank_ifsc")})
    await db.parties.update_one({"id": party_id}, {"$set": update_data})
    await create_audit_log(
        user["company_id"], "party", party_id, "update",
        user["id"], user["name"], before, {**before, **update_data},
    )
    updated = await db.parties.find_one({"id": party_id}, {"_id": 0})
    return {"message": "Party updated", "party": serialize_doc(updated) if updated else None}


@router.patch("/parties/{party_id}/status")
async def toggle_party_status(
    party_id: str,
    user: dict = Depends(require_permission("master_party")),
):
    """Toggle party status between active/inactive."""
    party = await db.parties.find_one(
        {"id": party_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    new_status = "inactive" if party.get("status") == "active" else "active"
    from tax_office import refuse_office_change
    refuse_office_change(party, deactivate=new_status == "inactive")
    await db.parties.update_one(
        {"id": party_id},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    await create_audit_log(
        user["company_id"], "party", party_id, "status_change",
        user["id"], user["name"], {"status": party.get("status")}, {"status": new_status},
    )
    return {"message": f"Party status changed to {new_status}", "status": new_status}


@router.get("/staff/salary-site/{party_id}")
async def get_staff_salary_site(
    party_id: str,
    user: dict = Depends(get_current_user),
):
    """Get the site where a staff member's salary should post."""
    cid = user["company_id"]
    party = await db.parties.find_one({"id": party_id, "company_id": cid}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    assigned = party.get("assigned_site_id")
    if assigned:
        site = await db.sites.find_one({"id": assigned, "company_id": cid}, {"_id": 0})
        return {"site_id": assigned, "site_name": site["name"] if site else "Unknown", "source": "assigned"}
    office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
    if office:
        return {"site_id": office["id"], "site_name": office["name"], "source": "office_default"}
    return {"site_id": None, "site_name": "No Office Site", "source": "none"}


# ═══════════════════════════════════════════════════════════════════════════════
# ITEM ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/items")
async def get_items(
    request: Request,
    category: Optional[str] = None,
    category_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 50,
    cursor: Optional[str] = None,
    sort_by: str = "name_lower",
    sort_dir: str = "asc",
    user: dict = Depends(get_current_user),
):
    import time as _t
    import json as _json
    from pagination import (
        clamp_limit, decode_cursor, build_cursor_query,
        build_sort_spec, build_page_response, build_meta, make_filters_hash,
    )

    _start = _t.perf_counter()
    _db_total = 0.0
    _qcount = 0

    limit = clamp_limit(limit)
    if sort_dir not in ("asc", "desc"):
        sort_dir = "asc"
    if sort_by not in ("name_lower", "created_at", "category"):
        sort_by = "name_lower"

    filters = {"company_id": user["company_id"]}
    if category:
        filters["category"] = category
    if category_id:  # one id, several comma-separated ids, or "none" for items still without a category
        wanted = [c.strip() for c in category_id.split(",") if c.strip()]
        filters["category_id"] = None if wanted == ["none"] else {"$in": wanted}
    if search:
        filters["name_lower"] = {"$regex": re.escape(search.lower().strip()), "$options": "i"}

    fh = make_filters_hash(filters)
    query = {**filters}

    if cursor:
        cd = decode_cursor(cursor)
        if cd and cd["filters_hash"] == fh:
            cursor_q = build_cursor_query(cd, sort_by, sort_dir)
            if cursor_q:
                query = {"$and": [filters, cursor_q]}

    _db_s = _t.perf_counter()
    total = await db.items.count_documents(filters)
    _qcount += 1
    _db_total += (_t.perf_counter() - _db_s)

    _db_s = _t.perf_counter()
    rows = await db.items.find(query, {"_id": 0}).sort(build_sort_spec(sort_by, sort_dir)).limit(limit).to_list(limit)
    _qcount += 1
    _db_total += (_t.perf_counter() - _db_s)

    resp_bytes = len(_json.dumps(rows, default=str).encode())
    page_obj = build_page_response(rows, total, limit, sort_by, sort_dir, fh)
    meta = build_meta(
        request.headers.get("x-request-id", str(uuid.uuid4())[:8]),
        _start, _db_total * 1000, _qcount, resp_bytes,
    )

    return {"data": rows, "page": page_obj, "meta": meta}


@router.post("/items")
async def create_item(
    request: ItemRequest,
    user: dict = Depends(require_permission("master_item")),
):
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("items", user["company_id"], request.code)
    from item_identity import item_fields
    item = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        **await item_fields(user["company_id"], request),
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.items.insert_one(item)
    await create_audit_log(
        user["company_id"], "item", item["id"], "create",
        user["id"], user["name"], after_data=item,
    )
    return {"message": "Item created", "item": serialize_doc(item)}


@router.put("/items/{item_id}")
async def update_item(
    item_id: str,
    request: ItemRequest,
    user: dict = Depends(require_permission("master_item")),
):
    before = await db.items.find_one(
        {"id": item_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not before:
        raise HTTPException(status_code=404, detail="Item not found")
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code and request.code != before.get("code"):
        from validators import check_unique_code
        await check_unique_code("items", user["company_id"], request.code, exclude_id=item_id)
    from item_identity import item_fields
    update_data = {
        **await item_fields(user["company_id"], request, before),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.items.update_one({"id": item_id}, {"$set": update_data})
    await create_audit_log(
        user["company_id"], "item", item_id, "update",
        user["id"], user["name"], before, {**before, **update_data},
    )
    return {"message": "Item updated"}


@router.patch("/items/{item_id}/status")
async def toggle_item_status(
    item_id: str,
    user: dict = Depends(require_permission("master_item")),
):
    item = await db.items.find_one(
        {"id": item_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.get("status") == "active":
        from validators import validate_no_active_transactions
        await validate_no_active_transactions(user["company_id"], "item", item["id"])
    new_status = "inactive" if item.get("status") == "active" else "active"
    await db.items.update_one(
        {"id": item_id},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    await create_audit_log(
        user["company_id"], "item", item_id, "status_change",
        user["id"], user["name"], {"status": item.get("status")}, {"status": new_status},
    )
    return {"message": f"Item status changed to {new_status}", "status": new_status}


# ═══════════════════════════════════════════════════════════════════════════════
# BANK ACCOUNT ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/bank-accounts")
async def get_bank_accounts(
    page: int = 1, limit: int = 100,
    user: dict = Depends(get_current_user),
):
    query = {"company_id": user["company_id"]}
    total = await db.bank_accounts.count_documents(query)
    skip = (page - 1) * limit
    accounts = await db.bank_accounts.find(query, {"_id": 0}).sort("bank_name", 1).skip(skip).limit(limit).to_list(limit)
    return {"accounts": accounts, "total": total, "page": page, "limit": limit}


@router.post("/bank-accounts")
async def create_bank_account(
    request: BankAccountRequest,
    user: dict = Depends(require_permission("master_bank")),
):
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_account_no, validate_ifsc
        validate_account_no(request.account_no)
        validate_ifsc(request.ifsc_code)
    account = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "bank_name": request.bank_name,
        "account_name": request.account_name,
        "account_no": request.account_no,
        "ifsc_code": request.ifsc_code,
        "branch": request.branch,
        "opening_balance": request.opening_balance,
        "opening_balance_date": request.opening_balance_date,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.bank_accounts.insert_one(account)
    await create_audit_log(
        user["company_id"], "bank_account", account["id"], "create",
        user["id"], user["name"], after_data=account,
    )
    return {"message": "Bank account created", "account": serialize_doc(account)}


@router.put("/bank-accounts/{account_id}")
async def update_bank_account(
    account_id: str,
    request: BankAccountRequest,
    user: dict = Depends(require_permission("master_bank")),
):
    before = await db.bank_accounts.find_one(
        {"id": account_id, "company_id": user["company_id"]}, {"_id": 0},
    )
    if not before:
        raise HTTPException(status_code=404, detail="Bank account not found")
    if before.get("source_opening_balance_id") and any(getattr(request, key) != before.get(key) for key in ("opening_balance", "opening_balance_date")):
        raise HTTPException(409, "Posted bank opening amount/date cannot be overwritten")
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_account_no, validate_ifsc
        validate_account_no(request.account_no)
        validate_ifsc(request.ifsc_code)
    update_data = {
        "bank_name": request.bank_name,
        "account_name": request.account_name,
        "account_no": request.account_no,
        "ifsc_code": request.ifsc_code,
        "branch": request.branch,
        "opening_balance": request.opening_balance,
        "opening_balance_date": request.opening_balance_date,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.bank_accounts.update_one({"id": account_id}, {"$set": update_data})
    await create_audit_log(
        user["company_id"], "bank_account", account_id, "update",
        user["id"], user["name"], before, {**before, **update_data},
    )
    return {"message": "Bank account updated"}
