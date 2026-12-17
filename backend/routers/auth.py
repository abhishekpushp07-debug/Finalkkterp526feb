"""Auth, Users, Designations, Permissions router"""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError
from typing import List, Optional
from datetime import datetime, timezone
import uuid, random, time, logging, re, os
logger = logging.getLogger("erp")

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, auth_cache_invalidate
from auth import hash_password, verify_password, create_access_token, DEFAULT_PERMISSIONS, DEFAULT_DESIGNATIONS
from account_close import ceo_version   # Owner 2026-12-17: CEO sign out
from account_staff import NOT_CLOSED, keep_closed, stays_closed   # a closed account stays closed (R-BUG-560)

router = APIRouter(prefix="/api", tags=["Auth"])


# ── Company Code Helpers (6-char: 2 letters + 4 digits) ──

def _normalize_prefix(company_name):
    """Extract first 2 letters from company name, uppercase. Pad with X if needed."""
    letters = re.findall(r"[A-Za-z]", company_name or "")
    if len(letters) >= 2:
        return (letters[0] + letters[1]).upper()
    if len(letters) == 1:
        return (letters[0] + "X").upper()
    return "XX"


def _build_company_code(company_name, digits_4):
    """Build 6-char code: 2-letter prefix + 4 digits. Returns '' if invalid."""
    prefix = _normalize_prefix(company_name)
    d = re.sub(r"\D", "", digits_4 or "")
    if len(d) > 4:
        d = d[-4:]
    d = d.zfill(4)
    if len(d) != 4:
        return ""
    return f"{prefix}{d}"


def _validate_company_code(code):
    """Validate 6-char company code (AA0000). Returns normalized code or ''."""
    raw = (code or "").strip().upper().replace(" ", "")
    if re.fullmatch(r"[A-Z]{2}\d{4}", raw):
        return raw
    return ""

# ── Rate Limiter (shared by every server copy; real client IP, not the spoofable left end of X-Forwarded-For) ──
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 10  # max attempts per window
LOCKOUT_DURATION = 300  # 5 min lockout after exceeding limit


async def _check_rate_limit(req: Request):
    from shared_state import client_ip, hit_limit
    await hit_limit(f"auth-ip:{client_ip(req)}", RATE_LIMIT_MAX, RATE_LIMIT_WINDOW, LOCKOUT_DURATION)

# ── Request Models ──

class CompanySignupRequest(BaseModel):
    company_name: str
    phone: str
    owner_name: str
    owner_digits_4: str  # Owner chooses 4 digits, system prefixes 2 letters from company name
    pin: str  # 4-digit sign-in PIN, typed twice
    confirm_pin: str

class EmployeeSignupRequest(BaseModel):
    company_code: str  # 6-char like KK5524
    phone: str
    name: str
    pin: str
    confirm_pin: str

class LoginRequest(BaseModel):
    company_code: str = ""  # 6-char like KK5524 (or CEO special code); may be left empty with an Emergency Lock / Open code
    phone: str = ""
    pin: Optional[str] = None

class ApproveUserRequest(BaseModel):
    user_id: str
    designation_id: str
    assigned_site_ids: List[str] = []
    role_ids: List[str] = []

class DesignationRequest(BaseModel):
    name: str
    description: Optional[str] = None
    is_admin: bool = False
    permissions: List[str] = []

# ── Auth Routes ──

@router.post("/auth/signup/company")
async def signup_company(request: CompanySignupRequest, req: Request):
    # Rate limit signup to prevent abuse
    await _check_rate_limit(req)
    import user_pin
    user_pin.new_pin(request.pin, request.confirm_pin)
    # Build 6-char company code: 2 letters from name + 4 digits from owner
    code = _build_company_code(request.company_name, request.owner_digits_4)
    if not code or not _validate_company_code(code):
        raise HTTPException(status_code=400, detail="Invalid company name or 4-digit code. Code format: 2 letters + 4 digits (e.g. KK5524)")
    # Check uniqueness
    if await db.companies.find_one({"code": code}):
        raise HTTPException(status_code=400, detail=f"Company code {code} is already taken. Please choose different digits.")
    existing = await db.users.find_one({"phone": request.phone})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    company = {
        "id": str(uuid.uuid4()), "name": request.company_name, "code": code,
        "phone": request.phone, "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    try:
        await db.companies.insert_one(company)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail=f"Company code {code} is already taken. Please choose different digits.") from None
    for perm in DEFAULT_PERMISSIONS:
        await db.permissions.insert_one({"id": str(uuid.uuid4()), "company_id": company["id"], **perm})
    for desig in DEFAULT_DESIGNATIONS:
        await db.designations.insert_one({
            "id": str(uuid.uuid4()), "company_id": company["id"],
            "name": desig["name"], "description": desig["description"],
            "is_admin": desig["is_admin"], "permissions": desig["permissions"],
            "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
        })
    super_admin = await db.designations.find_one({"company_id": company["id"], "name": "Super Admin"}, {"_id": 0})
    user = {
        "id": str(uuid.uuid4()), "company_id": company["id"], "phone": request.phone,
        "password_hash": "", "name": request.owner_name,
        "designation_id": super_admin["id"] if super_admin else None,
        "assigned_site_ids": [], "status": "approved", "is_owner": True,
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user)
    office_project = {
        "id": str(uuid.uuid4()), "company_id": company["id"], "name": "Head Office",
        "code": "HO", "description": "Central Office", "status": "active",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(office_project)
    office_site = {
        "id": str(uuid.uuid4()), "company_id": company["id"], "project_id": office_project["id"],
        "name": "OFFICE", "code": "OFFICE", "is_office": True, "status": "active",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sites.insert_one(office_site)
    from company_masters import ready   # R-BUG-475: the full default payment types (supplier, subcontractor, labour, salary, advance, loan, interest, govt fee)
    await ready(company["id"])   # party / bill / payment types, Tax Office, BG purposes, Kharch heads: a view never makes them
    token = create_access_token({"user_id": user["id"], "company_id": company["id"], "pv": await user_pin.create(user, request.pin, request.confirm_pin)})
    return {"message": "Company created successfully", "company_code": code, "token": token, "user": {"id": user["id"], "name": user["name"], "phone": user["phone"], "is_owner": True}}


@router.post("/auth/signup/employee")
async def signup_employee(request: EmployeeSignupRequest, req: Request):
    # Rate limit signup to prevent abuse
    await _check_rate_limit(req)
    import user_pin
    user_pin.new_pin(request.pin, request.confirm_pin)
    normalized = _validate_company_code(request.company_code)
    if not normalized:
        raise HTTPException(status_code=400, detail="Invalid company code. Must be 6 characters like KK5524")
    company = await db.companies.find_one({"code": normalized}, {"_id": 0})
    if not company:
        raise HTTPException(status_code=404, detail="Invalid company code")
    import emergency_lock
    await emergency_lock.refuse_if_locked(company["id"])
    existing = await db.users.find_one({"company_id": company["id"], "phone": request.phone})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered in this company")
    user = {
        "id": str(uuid.uuid4()), "company_id": company["id"], "phone": request.phone,
        "password_hash": "", "name": request.name,
        "designation_id": None, "assigned_site_ids": [], "status": "pending", "is_owner": False, "rbac_version": 2, "access_revision": 0,
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    try:
        await db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Phone number already registered in this company") from None
    await user_pin.create(user, request.pin, request.confirm_pin)
    return {"message": "Registration successful. Please wait for admin approval.", "user_id": user["id"], "status": "pending"}


async def login_person(company_code: str, phone: str):
    """Company + person for a sign-in attempt; the same refusals apply to sign-in and to making the first PIN."""
    # Normalize company code (6-char: AA0000). CEO fast-lane uses raw code before this is called.
    login_code = _validate_company_code(company_code) or company_code.strip()

    try:
        company = await db.companies.find_one({"code": login_code}, {"_id": 0})
    except Exception as e:
        logger.error(f"DB error on login (companies): {type(e).__name__}: {e}")
        raise HTTPException(status_code=503, detail=f"Database connection error. Please try again. ({type(e).__name__})")

    if not company:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    import emergency_lock
    await emergency_lock.refuse_if_locked(company["id"])   # Emergency Lock: blank, right PIN or wrong; a company past its closing day: refused

    try:
        user = await db.users.find_one({"company_id": company["id"], "phone": phone}, {"_id": 0})
    except Exception as e:
        logger.error(f"DB error on login (users): {type(e).__name__}: {e}")
        raise HTTPException(status_code=503, detail=f"Database connection error. Please try again. ({type(e).__name__})")

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    refused = {"pending": "Your account is pending approval by admin", "rejected": "Your account has been rejected", "suspended": "Your account has been suspended",
               "closed": "Aapka account band ho chuka hai (Owner ne manzoori di). Aapka purana hisaab company ke paas surakshit hai."}   # closed: account_close.py
    if user["status"] in refused:
        raise HTTPException(status_code=403, detail=refused[user["status"]])
    return company, user


async def session_reply(company: dict, user: dict):
    """Token + profile for a person whose PIN has just been accepted (or just made)."""
    designation = None
    permissions = []
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
        if designation:
            permissions = designation.get("permissions", [])
    if user.get("is_owner"):
        permissions = [p["code"] for p in DEFAULT_PERMISSIONS]
    from access_control.service import load_access
    from deps import raw_db
    access = await load_access(raw_db, user)
    import emergency_lock
    seal = await emergency_lock.epoch(company["id"])
    token = create_access_token({"user_id": user["id"], "company_id": company["id"], "pv": user.get("pin_version", 0), **({"ce": seal} if seal else {})})

    # Audit: login event
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()), "company_id": company["id"],
        "module": "auth", "entity_id": user["id"], "action": "login",
        "user_id": user["id"], "user_name": user["name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    return {
        "token": token,
        "user": {
            "id": user["id"], "name": user["name"], "phone": user["phone"],
            "is_owner": user.get("is_owner", False),
            "is_admin": designation.get("is_admin", False) if designation else user.get("is_owner", False),
            "designation": designation["name"] if designation else ("Owner" if user.get("is_owner") else None),
            "permissions": permissions, "assigned_site_ids": user.get("assigned_site_ids", []), "ca_only": bool(user.get("ca_only")), **access
        },
        "company": {"id": company["id"], "name": company["name"], "code": company["code"]}
    }


@router.post("/auth/login")
async def login(request: LoginRequest, req: Request):
    # ══ CEO FAST-LANE (additive — before existing logic) ══════════════════
    # CEO credentials from environment (not hardcoded in source)
    _CEO_PHONE = os.environ.get("CEO_PHONE", "")
    _CEO_CODE  = os.environ.get("CEO_CODE", "")
    if _CEO_PHONE and _CEO_CODE and request.phone == _CEO_PHONE and (request.company_code or "").strip().upper() == _CEO_CODE.upper():  # login box sends capitals
        ceo_token = create_access_token({
            "user_id":    "ceo-sitepe-system",
            "company_id": "sitepe-platform",
            "name":       "SitePe CEO",
            "role":       "ceo",
            "is_ceo":     True,
            "cv":         await ceo_version(),   # R-BUG-554: stops when the CEO signs out everywhere
        })
        return {
            "token": ceo_token,
            "user": {
                "id": "ceo-sitepe-system", "name": "SitePe CEO",
                "phone": _CEO_PHONE, "role": "ceo", "is_ceo": True,
                "company_id": "sitepe-platform", "is_owner": False,
                "permissions": ["ceo_access"], "status": "active",
                "designation": "SitePe CEO",
            }
        }
    # ══════════════════════════════════════════════════════════════════════

    # Rate limit check (proxy-aware IP detection)
    await _check_rate_limit(req)
    # Emergency Lock: the 6-digit Lock code or the 10-digit Open code typed in the PIN box (company code and phone may be empty).
    import emergency_lock
    taken = await emergency_lock.by_sign_in((request.pin or "").strip(), req)
    if taken == "lock":
        raise emergency_lock.blank()
    if taken == "open":
        return {"pin_step": "again"}
    company, user = await login_person(request.company_code, request.phone)
    import user_pin
    if not await user_pin.has_pin(user):
        # Old account or PIN reset: no session yet, the person makes a PIN first (POST /api/auth/pin/create).
        return {"pin_step": "create", "name": user["name"], "is_owner": bool(user.get("is_owner"))}
    if not (request.pin or "").strip():
        return {"pin_step": "enter"}
    await user_pin.check(user, request.pin.strip())
    return await session_reply(company, user)


@router.get("/auth/entry-window")
async def entry_window_days(user: dict = Depends(get_current_user)) -> dict:
    """Owner 2026-12-16: the days this person's entry forms may take (today + 3 before; Owner / Super Admin any)."""
    from entry_window import window
    return window(user)


@router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    # CEO fast path — no DB company lookup
    if user.get("is_ceo"):
        return {
            "user": {
                "id": user["id"], "name": user["name"], "phone": os.environ["CEO_PHONE"],
                "is_owner": False, "is_admin": True, "is_ceo": True, "role": "ceo",
                "designation": "SitePe CEO",
                "permissions": ["ceo_access"], "assigned_site_ids": [],
            },
            "company": {"company_name": "SitePe Platform", "code": os.environ["CEO_CODE"]}
        }
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0})
    designation = None
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
    return {
        "user": {
            "id": user["id"], "name": user["name"], "phone": user.get("phone",""),
            "is_owner": user.get("is_owner", False), "is_admin": user.get("is_admin", False),
            "designation": designation["name"] if designation else ("Owner" if user.get("is_owner") else None),
            "permissions": user.get("permissions", []), "assigned_site_ids": user.get("assigned_site_ids", []), "ca_only": bool(user.get("ca_only")),
            **{k: user.get(k) for k in ("is_super_admin", "permission_keys", "roles", "role_ids", "direct_permission_keys", "legacy_access", "access_revision", "rbac_version")}
        },
        "company": serialize_doc(company) if company else None
    }


@router.post("/auth/refresh")
async def refresh_token(user: dict = Depends(get_current_user)):
    """Issue a new token with extended expiry. Old token remains valid until expiry."""
    if not user.get("is_ceo"):
        import user_pin
        # A session made before PINs existed is not extended: at the next sign-in the person makes a PIN.
        if not await user_pin.has_pin(user):
            raise HTTPException(status_code=409, detail="Sign in again to create your 4-digit PIN")
    import emergency_lock
    seal = await emergency_lock.epoch(user["company_id"])
    new_token = create_access_token({"user_id": user["id"], "company_id": user["company_id"], "pv": user.get("pin_version", 0), **({"ce": seal} if seal else {})})
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "module": "auth", "entity_id": user["id"], "action": "token_refresh",
        "user_id": user["id"], "user_name": user["name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"token": new_token}


# ── Saved Filters ──

class SavedFilterRequest(BaseModel):
    name: str
    page: str  # e.g. "bills", "payments", "outstanding-payables"
    filters: dict


@router.get("/saved-filters")
async def list_saved_filters(page: Optional[str] = None, user: dict = Depends(get_current_user)):
    q = {"user_id": user["id"], "company_id": user["company_id"]}
    if page:
        q["page"] = page
    filters = await db.saved_filters.find(q, {"_id": 0}).sort("created_at", -1).to_list(50)
    return {"filters": filters}


@router.post("/saved-filters")
async def create_saved_filter(request: SavedFilterRequest, user: dict = Depends(get_current_user)):
    # Max 10 saved filters per user per page
    count = await db.saved_filters.count_documents({
        "user_id": user["id"], "company_id": user["company_id"], "page": request.page
    })
    if count >= 10:
        raise HTTPException(status_code=400, detail="Maximum 10 saved filters per page")
    sf = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"], "company_id": user["company_id"],
        "name": request.name, "page": request.page,
        "filters": request.filters,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.saved_filters.insert_one(sf)
    return {"message": "Filter saved", "filter": serialize_doc(sf)}


@router.delete("/saved-filters/{filter_id}")
async def delete_saved_filter(filter_id: str, user: dict = Depends(get_current_user)):
    r = await db.saved_filters.delete_one({
        "id": filter_id, "user_id": user["id"], "company_id": user["company_id"]
    })
    if r.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Filter not found")
    return {"message": "Filter deleted"}


# ── Dashboard Widget Settings ──

class WidgetSettingsRequest(BaseModel):
    visible_widgets: List[str] = []

@router.get("/user/widget-settings")
async def get_widget_settings(user: dict = Depends(get_current_user)):
    settings = await db.user_settings.find_one({"user_id": user["id"], "company_id": user["company_id"]}, {"_id": 0})
    default_widgets = ["kpi_cards", "monthly_trend", "site_spending", "party_distribution", "expense_categories", "top_parties", "quick_actions", "recent_activity"]
    return {"widgets": settings.get("visible_widgets", default_widgets) if settings else default_widgets}

@router.put("/user/widget-settings")
async def update_widget_settings(request: WidgetSettingsRequest, user: dict = Depends(get_current_user)):
    await db.user_settings.update_one(
        {"user_id": user["id"], "company_id": user["company_id"]},
        {"$set": {"visible_widgets": request.visible_widgets, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"message": "Widget settings updated"}

# ── User Management ──

@router.get("/users/pending")
async def get_pending_users(user: dict = Depends(require_permission("user_approve"))):
    users = await db.users.find({"company_id": user["company_id"], "status": "pending"}, {"_id": 0, "password_hash": 0}).to_list(100)
    return {"users": users}

@router.get("/users")
async def get_users(status: Optional[str] = None, user: dict = Depends(require_permission("user_manage"))):
    query = {"company_id": user["company_id"], "ca_only": {"$ne": True}}   # a CA's sign-in is managed only from Audit (CA) > Share with CA
    if status:
        query["status"] = status
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).to_list(500)
    # Bulk prefetch designations (eliminates N+1)
    desig_ids = {u.get("designation_id") for u in users if u.get("designation_id")}
    desig_map = {d["id"]: d["name"] for d in await db.designations.find({"id": {"$in": list(desig_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if desig_ids else {}
    for u in users:
        if u.get("designation_id"):
            u["designation_name"] = desig_map.get(u["designation_id"])
    return {"users": users}

@router.post("/users/approve")
async def approve_user(request: ApproveUserRequest, user: dict = Depends(require_permission("user_approve"))):
    target = await db.users.find_one({"id": request.user_id, "company_id": user["company_id"]}, {"_id": 0})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    keep_closed(target)
    designation = await db.designations.find_one({"id": request.designation_id, "company_id": user["company_id"]}, {"_id": 0})
    if not designation:
        raise HTTPException(status_code=404, detail="Designation not found")
    from access_control.service import protect_user, require_super
    require_super(user)
    await protect_user(db, target, user)
    if designation.get("name", "").lower() == "super admin" or designation.get("is_admin"):
        raise HTTPException(409, "Approve without privileged designation; assign access explicitly in Access Control")
    cid, now = user["company_id"], datetime.now(timezone.utc).isoformat()
    site_ids, role_ids = list(dict.fromkeys(request.assigned_site_ids)), sorted(set(request.role_ids))
    if site_ids and await db.sites.count_documents({"company_id": cid, "id": {"$in": site_ids}}) != len(site_ids):
        raise HTTPException(400, "A site is outside this company")
    # Approval screen gives the access role too: a role is a named set of section ticks; Super Admin is never given here.
    if role_ids and await db.roles.count_documents({"company_id": cid, "id": {"$in": role_ids}, "active": True, "protected": {"$ne": True}}) != len(role_ids):
        raise HTTPException(400, "A role is missing, inactive or cannot be given at approval")
    if role_ids:
        await db.user_has_roles.update_one({"company_id": cid, "user_id": request.user_id}, {"$set": {
            "id": f"{cid}:{request.user_id}:roles", "role_ids": role_ids, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    stays_closed(await db.users.update_one({"id": request.user_id, "company_id": cid, **NOT_CLOSED}, {"$set": {
        "status": "approved", "designation_id": request.designation_id, "assigned_site_ids": site_ids, "approved_by": user["id"],
        "approved_at": now, "updated_at": now
    }, "$inc": {"access_revision": 1 if role_ids else 0}}))
    auth_cache_invalidate(request.user_id)
    return {"message": "User approved successfully"}

@router.post("/users/{user_id}/reject")
async def reject_user(user_id: str, user: dict = Depends(require_permission("user_approve"))):
    from access_control.service import protect_user, require_super
    require_super(user)
    target = await db.users.find_one({"id": user_id, "company_id": user["company_id"]}, {"_id": 0})
    if not target: raise HTTPException(404, "User not found")
    keep_closed(target)
    await protect_user(db, target, user)
    result = stays_closed(await db.users.update_one({"id": user_id, "company_id": user["company_id"], **NOT_CLOSED}, {"$set": {"status": "rejected", "updated_at": datetime.now(timezone.utc).isoformat()}}))
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    auth_cache_invalidate(user_id)
    return {"message": "User rejected"}

@router.put("/users/{user_id}")
async def update_user(user_id: str, designation_id: Optional[str] = None, assigned_site_ids: Optional[List[str]] = None, status: Optional[str] = None, user: dict = Depends(require_permission("user_manage"))):
    from access_control.service import protect_user, require_super
    require_super(user)
    target = await db.users.find_one({"id": user_id, "company_id": user["company_id"]}, {"_id": 0})
    if not target: raise HTTPException(404, "User not found")
    keep_closed(target)
    await protect_user(db, target, user)
    if designation_id:
        selected = await db.designations.find_one({"id": designation_id, "company_id": user["company_id"]}, {"_id": 0})
        if not selected: raise HTTPException(400, "Designation is outside this company")
        if selected.get("is_admin") or selected.get("name", "").lower() == "super admin":
            raise HTTPException(409, "Assign privileged roles through Access Control")
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat(), **({"designation_id": designation_id} if designation_id else {}), **({"status": status} if status else {})}
    if assigned_site_ids is not None:
        assigned_site_ids = list(dict.fromkeys(assigned_site_ids))
        if assigned_site_ids and await db.sites.count_documents({"company_id": user["company_id"], "id": {"$in": assigned_site_ids}}) != len(assigned_site_ids):
            raise HTTPException(400, "A site is outside this company")
        update_data["assigned_site_ids"] = assigned_site_ids
    result = stays_closed(await db.users.update_one({"id": user_id, "company_id": user["company_id"], **NOT_CLOSED}, {"$set": update_data}))
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    auth_cache_invalidate(user_id)
    return {"message": "User updated"}

# ── Designations & Permissions ──

@router.get("/designations")
async def get_designations(user: dict = Depends(get_current_user)):
    designations = await db.designations.find({"company_id": user["company_id"]}, {"_id": 0}).to_list(100)
    return {"designations": designations}

@router.post("/designations")
async def create_designation(request: DesignationRequest, user: dict = Depends(require_permission("designation_manage"))):
    from access_control.service import require_super
    require_super(user)
    if request.is_admin or request.name.strip().lower() == "super admin":
        raise HTTPException(409, "Protected roles are managed through Access Control")
    designation = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "name": request.name, "description": request.description,
        "is_admin": request.is_admin, "permissions": request.permissions,
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.designations.insert_one(designation)
    return {"message": "Designation created", "designation": serialize_doc(designation)}

@router.put("/designations/{designation_id}")
async def update_designation(designation_id: str, request: DesignationRequest, user: dict = Depends(require_permission("designation_manage"))):
    from access_control.service import require_super
    require_super(user)
    existing = await db.designations.find_one({"id": designation_id, "company_id": user["company_id"]}, {"_id": 0})
    if not existing: raise HTTPException(404, "Designation not found")
    if existing.get("name", "").lower() == "super admin" or request.is_admin or request.name.strip().lower() == "super admin":
        raise HTTPException(409, "Super Admin designation cannot be changed; use explicit roles for access")
    result = await db.designations.update_one(
        {"id": designation_id, "company_id": user["company_id"]},
        {"$set": {"name": request.name, "description": request.description, "is_admin": request.is_admin, "permissions": request.permissions, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Designation not found")
    async for member in db.users.find({"company_id": user["company_id"], "designation_id": designation_id}, {"_id": 0, "id": 1}):
        auth_cache_invalidate(member["id"])
    return {"message": "Designation updated"}

@router.get("/permissions")
async def get_permissions(user: dict = Depends(get_current_user)):
    permissions = await db.permissions.find({"company_id": user["company_id"]}, {"_id": 0}).to_list(100)
    return {"permissions": permissions}
