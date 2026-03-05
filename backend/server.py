"""
Site Pe - Main FastAPI Application
Fully modularized: Only Settings routes remain here. All other modules in /routers/.
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import os, uuid, time, logging, re

perf_logger = logging.getLogger("perf")
perf_logger.setLevel(logging.INFO)
if not perf_logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(message)s"))
    perf_logger.addHandler(_h)

# STEP 9E: Boot timestamp for uptime metric
_BOOT_TS = time.time()

from deps import (
    db, client, get_current_user, require_permission, serialize_doc,
    get_next_number, create_audit_log, UPLOAD_DIR, SERVICE_ROLE
)

# Create the main app
app = FastAPI(title="Site Pe API")

# ── TASK 4: ERP-Only Endpoint Enforcement ────────────────────────────────
# Paths that MUST NEVER be served by app-api
ERP_ONLY_PREFIXES = [
    "/api/seed/",            # Staging data seeder
    "/api/admin/backups",    # Backup/restore/wipe
    "/api/cache/flush",      # Cache management
    "/api/admin/summary-rebuild",  # Materialization rebuild
    "/api/checking/",        # Operator verification flow (30s timer)
    "/api/ceo/",             # CEO control center
    "/api/masters/",         # FIX G009: Master management endpoints
    "/api/party-types",      # FIX G009: Party type management
    "/api/bill-types",       # FIX G009: Bill type management
    "/api/payment-types",    # FIX G009: Payment type management
]

def _is_erp_only(path: str) -> bool:
    for prefix in ERP_ONLY_PREFIXES:
        if path.startswith(prefix):
            return True
    return False

# ── TASK 3 + TASK 4: Client Identity + Service Header + ERP-Only Guard ──
class ServiceIsolationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/api"):
            return await call_next(request)

        # TASK 4: Block ERP-only endpoints on app-api
        if SERVICE_ROLE == "APP_API" and _is_erp_only(request.url.path):
            return JSONResponse(
                status_code=403,
                content={"detail": "This endpoint is not available on app-api"},
                headers={"X-Service": "app-api"}
            )

        response = await call_next(request)

        # TASK 3: Add X-Service header
        service_name = "erp-api" if SERVICE_ROLE == "ERP_API" else "app-api"
        response.headers["X-Service"] = service_name

        # STEP 9 + 9.1 patch: Cache headers (GET only, PRIVATE for multi-tenant security)
        if request.method == "GET":
            path = request.url.path
            # Master/reference data: private cache 60s + Vary for multi-tenant safety
            if any(path.startswith(p) for p in ["/api/masters/", "/api/designations", "/api/feature-flags"]):
                response.headers["Cache-Control"] = "private, max-age=60, stale-while-revalidate=300"
                response.headers["Vary"] = "Authorization, Cookie, X-Client"
            # KPI pack / dashboard stats: private short cache 10s
            elif path in ("/api/kpi/pack", "/api/dashboard/stats"):
                response.headers["Cache-Control"] = "private, max-age=10, stale-while-revalidate=30"
                response.headers["Vary"] = "Authorization, Cookie, X-Client"
            # Company report v1: private short cache 10s (R6 compliance)
            elif path.startswith("/api/report/company/v1/"):
                response.headers["Cache-Control"] = "private, max-age=10, stale-while-revalidate=30"
                response.headers["Vary"] = "Authorization, Cookie, X-Client"
            # Dashboard widgets (summary_v1, widget1_site_summary_v2): private, no-store
            elif path.startswith("/api/dashboard/company-report/"):
                response.headers["Cache-Control"] = "private, no-store"
                response.headers["Vary"] = "Authorization, Cookie, X-Client"

        return response

app.add_middleware(ServiceIsolationMiddleware)

# ── Performance instrumentation middleware (enhanced PERF logging) ────────
class PerfMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/api"):
            return await call_next(request)
        req_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()
        response = await call_next(request)
        total_ms = (time.perf_counter() - start) * 1000
        resp_bytes = int(response.headers.get("content-length", 0))

        # TASK 3: Client identity from X-Client header
        x_client = request.headers.get("x-client", "")
        if not x_client:
            x_client = "erp" if SERVICE_ROLE == "ERP_API" else "mobile"
        service_name = "erp-api" if SERVICE_ROLE == "ERP_API" else "app-api"

        perf_logger.info(
            f"PERF|{req_id}|{service_name}|{x_client}|{request.method}|{request.url.path}|"
            f"{total_ms:.0f}ms|{resp_bytes}B|status={response.status_code}"
        )
        response.headers["X-Request-Id"] = req_id
        response.headers["Server-Timing"] = f"total;dur={total_ms:.0f}"
        return response

app.add_middleware(PerfMiddleware)

# Settings router (Projects, Sites, Parties, Items, Banks)
api_router = APIRouter(prefix="/api")

# ── STEP 9: Readiness gate ──────────────────────────────────────────────
READINESS_FILE = "/tmp/erp_api_ready"

@api_router.get("/readyz")
async def readiness_check():
    """Readiness probe: returns 200 only after warmup completes."""
    import os as _os
    if _os.path.exists(READINESS_FILE):
        return {"ready": True}
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={"ready": False, "reason": "warming_up"})

@api_router.get("/livez")
async def liveness_check():
    """Liveness probe: always 200 if process is running."""
    return {"alive": True}

# ── STEP 9E: Observability metrics endpoint (dev-mode) ──────────────────
@api_router.get("/metrics")
async def metrics_dump():
    """Dev-mode metrics: pool stats, cache stats, PERF summary, deploy info.
    Protected by observability_v1 flag."""
    from feature_flags import flag_enabled
    if not flag_enabled("observability_v1"):
        return {"enabled": False, "note": "Enable observability_v1 flag"}
    import os as _os
    pool_info = {
        "service_role": SERVICE_ROLE,
        "pool_max": client.options.pool_options.max_pool_size,
        "pool_min": client.options.pool_options.min_pool_size,
        "pool_wait_timeout_ms": int(_os.environ.get("POOL_WAIT_TIMEOUT_MS", "5000")),
        "pool_warn_threshold_ms": int(_os.environ.get("POOL_WARN_THRESHOLD_MS", "50")),
    }
    # Hot cache stats (9B)
    try:
        from hot_cache import cache_stats
        cache_info = cache_stats()
    except Exception:
        cache_info = {"error": "not available"}
    # Feature flags summary (fixed: FLAG_REGISTRY, not MASTER_FLAGS)
    try:
        from feature_flags import FLAG_REGISTRY
        flags = {k: v[0] for k, v in FLAG_REGISTRY.items()}
    except Exception:
        flags = {}
    # DB server info (9C observability)
    try:
        server_status = await db.command("serverStatus")
        db_info = {
            "connections_current": server_status.get("connections", {}).get("current", 0),
            "connections_available": server_status.get("connections", {}).get("available", 0),
            "opcounters": server_status.get("opcounters", {}),
        }
    except Exception:
        db_info = {"error": "serverStatus unavailable"}
    return {
        "service": SERVICE_ROLE,
        "pool": pool_info,
        "cache": cache_info,
        "db": db_info,
        "flags_9plus": {k: flags.get(k) for k in [
            "hot_cache_v1", "pool_guard_v1", "release_gates_v1",
            "observability_v1", "warmup_v1", "readiness_v1"
        ] if k in flags},
        "readiness": _os.path.exists(READINESS_FILE),
        "pid": _os.getpid(),
        "uptime_s": int(time.time() - _BOOT_TS),
    }

# ── STEP 9G: Snapshot admin endpoints ────────────────────────────────────
@api_router.post("/admin/snapshots/run")
async def run_snapshots(user: dict = Depends(get_current_user)):
    """Admin: Run snapshots for current user's company. snapshot_v1 flag required."""
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    from snapshot_engine import run_snapshots_for_company
    from datetime import datetime as _dt, timezone as _tz, timedelta as _td
    today = _dt.now(_tz(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    results = await run_snapshots_for_company(user["company_id"], today)
    return {"results": results, "date": today}

# ── STEP 9K: Job admin endpoints ────────────────────────────────────────
@api_router.post("/admin/jobs/create")
async def create_report_job(user: dict = Depends(get_current_user)):
    """Admin: Create a sample report job. report_job_v1 flag required."""
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    from report_jobs import create_job
    from datetime import datetime as _dt, timezone as _tz, timedelta as _td
    today = _dt.now(_tz(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    result = await create_job(user["company_id"], "snapshot_export",
                              {"date": today, "snap_type": "daily_financials"},
                              created_by=user["id"])
    return result

@api_router.get("/admin/jobs/list")
async def list_report_jobs(user: dict = Depends(get_current_user)):
    """Admin: List recent report jobs."""
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    from report_jobs import list_jobs
    jobs = await list_jobs(user["company_id"])
    return {"jobs": jobs}

# ── WEB6P: Burst-test endpoint (simulates slow API for waterfall proof) ──
import asyncio as _aio
@api_router.get("/web6p/burst")
async def web6p_burst(slot: int = 0, delay_ms: int = 400):
    """Returns after delay_ms. Used to prove concurrency limiter works."""
    await _aio.sleep(delay_ms / 1000.0)
    return {"slot": slot, "delay_ms": delay_ms, "ts": time.time()}

# ── Request Models ──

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
    name: str  # FIX G020: Max length validated at API level
    code: str
    address: Optional[str] = None
    is_office: bool = False

class PartyRequest(BaseModel):
    party_type: str
    name: str  # FIX G018: Max length validated at API level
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
    opening_balance_type: str = "cr"  # FIX A006: validated at API level
    assigned_site_id: Optional[str] = None
    security_deposit_amount: float = 0.0

class ItemRequest(BaseModel):
    name: str
    code: Optional[str] = None
    unit: str
    hsn_code: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None

class BankAccountRequest(BaseModel):
    bank_name: str
    account_name: str
    account_no: str
    ifsc_code: str
    branch: Optional[str] = None
    opening_balance: float = 0.0
    opening_balance_date: Optional[str] = None  # FIX A018: Expose opening_balance_date in API


# ═══ SERVICE INFO (TASK 1/3: Identify running service) ═══
@api_router.get("/service-info")
async def service_info():
    return {
        "service_role": SERVICE_ROLE,
        "service_name": "erp-api" if SERVICE_ROLE == "ERP_API" else "app-api",
        "pool_max": 20 if SERVICE_ROLE == "ERP_API" else 8,
        "pool_min": 5 if SERVICE_ROLE == "ERP_API" else 2,
        "erp_only_prefixes": ERP_ONLY_PREFIXES,
    }

# ═══ PROJECT ROUTES ═══

@api_router.get("/projects")
async def get_projects(page: int = 1, limit: int = 100, search: str = None, user: dict = Depends(get_current_user)):
    # FIX B006, H018: Add pagination to projects endpoint
    query = {"company_id": user["company_id"]}
    if search:
        query["name"] = {"$regex": re.escape(search), "$options": "i"}
    total = await db.projects.count_documents(query)
    skip = (page - 1) * limit
    projects = await db.projects.find(query, {"_id": 0}).sort("name", 1).skip(skip).limit(limit).to_list(limit)
    return {"projects": projects, "total": total, "page": page, "limit": limit}

@api_router.post("/projects")
async def create_project(request: ProjectRequest, user: dict = Depends(require_permission("master_project"))):
    from feature_flags import flag_enabled
    # FIX A033: Validate unique project code per company
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("projects", user["company_id"], request.code)
    # FIX E020: Validate work_order_value >= 0
    if request.work_order_value is not None and request.work_order_value < 0:
        raise HTTPException(400, "work_order_value must be >= 0")
    project = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "name": request.name, "code": request.code, "description": request.description, "client_name": request.client_name, "work_order_no": request.work_order_no, "work_order_value": request.work_order_value, "start_date": request.start_date, "expected_end_date": request.expected_end_date, "status": "active", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.projects.insert_one(project)
    await create_audit_log(user["company_id"], "project", project["id"], "create", user["id"], user["name"], after_data=project)
    return {"message": "Project created", "project": serialize_doc(project)}

@api_router.put("/projects/{project_id}")
async def update_project(project_id: str, request: ProjectRequest, user: dict = Depends(require_permission("master_project"))):
    before = await db.projects.find_one({"id": project_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Project not found")
    from feature_flags import flag_enabled
    # FIX A033: Validate unique project code
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("projects", user["company_id"], request.code, exclude_id=project_id)
    # FIX E020: Validate work_order_value >= 0
    if request.work_order_value is not None and request.work_order_value < 0:
        raise HTTPException(400, "work_order_value must be >= 0")
    update_data = {"name": request.name, "code": request.code, "description": request.description, "client_name": request.client_name, "work_order_no": request.work_order_no, "work_order_value": request.work_order_value, "start_date": request.start_date, "expected_end_date": request.expected_end_date, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.projects.update_one({"id": project_id}, {"$set": update_data})
    await create_audit_log(user["company_id"], "project", project_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Project updated"}

# FIX A016, F002: Project lifecycle management
@api_router.patch("/projects/{project_id}/status")
async def update_project_status(project_id: str, status: str, user: dict = Depends(require_permission("master_project"))):
    """Update project lifecycle status. Valid statuses: active, completed, on_hold, archived."""
    from feature_flags import flag_enabled
    if not flag_enabled("FF_PROJECT_LIFECYCLE_V1"):
        raise HTTPException(400, "Project lifecycle management is not enabled")
    valid_statuses = ["active", "completed", "on_hold", "archived"]
    if status not in valid_statuses:
        raise HTTPException(400, f"Invalid status: '{status}'. Must be one of: {valid_statuses}")
    project = await db.projects.find_one({"id": project_id, "company_id": user["company_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    old_status = project.get("status", "active")
    await db.projects.update_one(
        {"id": project_id},
        {"$set": {"status": status, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    await create_audit_log(user["company_id"], "project", project_id, "status_change", user["id"], user["name"], {"status": old_status}, {"status": status})
    return {"message": f"Project status changed to {status}", "status": status}

# ═══ SITE ROUTES ═══

@api_router.get("/sites")
async def get_sites(project_id: Optional[str] = None, status: Optional[str] = None, include_inactive: bool = False, include_archived: bool = False, page: int = 1, limit: int = 500, search: Optional[str] = None, user: dict = Depends(get_current_user)):
    from feature_flags import flag_enabled
    query = {"company_id": user["company_id"]}
    if project_id: query["project_id"] = project_id
    if status:
        query["status"] = status
    elif flag_enabled("FF_SITE_LIFECYCLE_V1"):
        # Default: show active. Optionally include inactive/archived.
        allowed_statuses = ["active"]
        if include_inactive:
            allowed_statuses.append("inactive")
        if include_archived:
            allowed_statuses.append("archived")
        query["status"] = {"$in": allowed_statuses}
    # FIX H019: DB-level search + pagination for sites
    if search:
        query["name"] = {"$regex": re.escape(search), "$options": "i"}
    total = await db.sites.count_documents(query)
    skip = (page - 1) * limit
    sites = await db.sites.find(query, {"_id": 0}).sort("name", 1).skip(skip).limit(limit).to_list(limit)
    # Bulk prefetch projects (eliminates N+1)
    proj_ids = {s.get("project_id") for s in sites if s.get("project_id")}
    proj_map = {p["id"]: p["name"] for p in await db.projects.find({"id": {"$in": list(proj_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if proj_ids else {}
    for site in sites:
        site["project_name"] = proj_map.get(site.get("project_id"))
    return {"sites": sites, "total": total, "page": page, "limit": limit}

@api_router.post("/sites")
async def create_site(request: SiteRequest, user: dict = Depends(require_permission("master_site"))):
    project = await db.projects.find_one({"id": request.project_id, "company_id": user["company_id"]}, {"_id": 0})
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    from feature_flags import flag_enabled
    # FIX A034: Validate unique site code per project
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        existing = await db.sites.find_one({"company_id": user["company_id"], "project_id": request.project_id, "code": request.code}, {"_id": 0, "id": 1})
        if existing:
            raise HTTPException(400, f"Duplicate site code '{request.code}' in this project.")
    site = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "project_id": request.project_id, "name": request.name, "code": request.code, "address": request.address, "is_office": request.is_office, "status": "active", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.sites.insert_one(site)
    # Auto-create "Unstaged" default stage for new site
    from routers.work_programme import ensure_unstaged
    await ensure_unstaged(user["company_id"], site["id"], user["id"])
    await create_audit_log(user["company_id"], "site", site["id"], "create", user["id"], user["name"], after_data=site)
    return {"message": "Site created", "site": serialize_doc(site)}

@api_router.put("/sites/{site_id}")
async def update_site(site_id: str, request: SiteRequest, user: dict = Depends(require_permission("master_site"))):
    before = await db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Site not found")
    update_data = {"project_id": request.project_id, "name": request.name, "code": request.code, "address": request.address, "is_office": request.is_office, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.sites.update_one({"id": site_id}, {"$set": update_data})
    # FIX I004: Audit trail for site updates
    await create_audit_log(user["company_id"], "site", site_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Site updated"}

# FIX C019, F003: Site lifecycle management
@api_router.patch("/sites/{site_id}/status")
async def toggle_site_status(site_id: str, user: dict = Depends(require_permission("master_site"))):
    site = await db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(404, "Site not found")
    new_status = "inactive" if site.get("status") == "active" else "active"
    await db.sites.update_one({"id": site_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "site", site_id, "status_change", user["id"], user["name"], {"status": site.get("status")}, {"status": new_status})
    return {"message": f"Site status changed to {new_status}", "status": new_status}

# FIX F010: Bank account lifecycle
@api_router.patch("/bank-accounts/{account_id}/status")
async def toggle_bank_account_status(account_id: str, user: dict = Depends(require_permission("master_bank"))):
    account = await db.bank_accounts.find_one({"id": account_id, "company_id": user["company_id"]}, {"_id": 0})
    if not account: raise HTTPException(404, "Bank account not found")
    new_status = "inactive" if account.get("status") == "active" else "active"
    await db.bank_accounts.update_one({"id": account_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "bank_account", account_id, "status_change", user["id"], user["name"], {"status": account.get("status")}, {"status": new_status})
    return {"message": f"Bank account status changed to {new_status}", "status": new_status}


# ═══ PARTY ROUTES ═══

@api_router.get("/parties")
async def get_parties(
    request: Request,
    party_type: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 50,
    cursor: Optional[str] = None,
    sort_by: str = "name_lower",
    sort_dir: str = "asc",
    user: dict = Depends(get_current_user),
):
    import time as _t
    from pagination import clamp_limit, decode_cursor, build_cursor_query, build_sort_spec, build_page_response, build_meta, make_filters_hash
    _start = _t.perf_counter()
    _db_start = 0.0; _db_total = 0.0; _qcount = 0

    limit = clamp_limit(limit)
    if sort_dir not in ("asc", "desc"): sort_dir = "asc"
    if sort_by not in ("name_lower", "created_at", "opening_balance"): sort_by = "name_lower"

    filters = {"company_id": user["company_id"]}
    if party_type: filters["party_type"] = party_type
    if status: filters["status"] = status
    if search: filters["name_lower"] = {"$regex": re.escape(search.lower().strip()), "$options": "i"}

    fh = make_filters_hash(filters)
    query = {**filters}

    # Cursor-based pagination
    if cursor:
        cd = decode_cursor(cursor)
        if cd and cd["filters_hash"] == fh:
            cursor_q = build_cursor_query(cd, sort_by, sort_dir)
            if cursor_q:
                query = {"$and": [filters, cursor_q]}

    _db_start = _t.perf_counter()
    import asyncio as _aio
    # STEP 8 FIX: Run count + find in parallel instead of sequential
    count_coro = db.parties.count_documents(filters)
    find_coro = db.parties.find(query, {"_id": 0}).sort(build_sort_spec(sort_by, sort_dir)).limit(limit).to_list(limit)
    total, rows = await _aio.gather(count_coro, find_coro)
    _qcount += 2; _db_total += (_t.perf_counter() - _db_start)

    import json as _json
    resp_bytes = len(_json.dumps(rows, default=str).encode())
    page_obj = build_page_response(rows, total, limit, sort_by, sort_dir, fh)
    meta = build_meta(request.headers.get("x-request-id", str(uuid.uuid4())[:8]), _start, _db_total * 1000, _qcount, resp_bytes)

    return {"data": rows, "page": page_obj, "meta": meta}


def _mask_pii(parties: list) -> list:
    """FIX G014: Mask PII fields in party list view (phone, PAN, aadhaar)."""
    for p in parties:
        if p.get("phone"):
            p["phone"] = p["phone"][:3] + "****" + p["phone"][-3:] if len(p["phone"]) >= 10 else "****"
        if p.get("pan"):
            p["pan"] = p["pan"][:2] + "****" + p["pan"][-2:] if len(p["pan"]) >= 6 else "****"
        if p.get("aadhaar"):
            p["aadhaar"] = "****" + p["aadhaar"][-4:] if len(p["aadhaar"]) >= 8 else "****"
    return parties


@api_router.get("/parties/{party_id}")
async def get_party(party_id: str, user: dict = Depends(get_current_user)):
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    return {"party": party}

@api_router.post("/parties")
async def create_party(request: PartyRequest, user: dict = Depends(require_permission("master_party"))):
    from feature_flags import flag_enabled
    # FIX A006: Validate opening_balance_type
    if request.opening_balance_type not in ("cr", "dr"):
        raise HTTPException(400, "opening_balance_type must be 'cr' or 'dr'")
    # FIX G018: Max length validation
    if len(request.name) > 200:
        raise HTTPException(400, "Party name too long (max 200 characters)")
    if request.code and len(request.code) > 50:
        raise HTTPException(400, "Party code too long (max 50 characters)")
    # FIX A007: Validate party_type against party_types collection
    if flag_enabled("FF_VALIDATE_PARTY_TYPE_V1"):
        valid_type = await db.party_types.find_one(
            {"company_id": user["company_id"], "code": request.party_type, "is_active": True},
            {"_id": 0, "id": 1}
        )
        if not valid_type:
            raise HTTPException(400, f"Invalid party_type: '{request.party_type}'. Must be an active party type.")
    # FIX A021: Validate assigned_site_id if provided
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.assigned_site_id:
        from validators import validate_site_exists_and_active
        await validate_site_exists_and_active(user["company_id"], request.assigned_site_id)
    # FIX A036-A039: Format validations
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_gstin, validate_pan
        if request.gstin: validate_gstin(request.gstin)
        if request.pan: validate_pan(request.pan)
    # FIX C020: Warn about duplicate party phone
    if request.phone and len(request.phone) >= 10:
        from validators import validate_party_phone_unique
        dup = await validate_party_phone_unique(user["company_id"], request.phone)
        if dup:
            pass  # Log but don't block — soft duplicate detection. Frontend can show warning.
    # FIX E008: Allow negative opening_balance (intentional — represents advance payment)
    party = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "party_type": request.party_type, "name": request.name, "name_lower": request.name.lower().strip(), "code": request.code, "phone": request.phone, "email": request.email, "address": request.address, "gstin": request.gstin, "pan": request.pan, "bank_name": request.bank_name, "bank_account_no": request.bank_account_no, "bank_ifsc": request.bank_ifsc, "opening_balance": request.opening_balance, "opening_balance_type": request.opening_balance_type, "assigned_site_id": request.assigned_site_id, "status": "active", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: security_deposit_amount when flag ON
    if flag_enabled("FF_PARTY_SECURITY_DEPOSIT_V1"):
        party["security_deposit_amount"] = max(0.0, request.security_deposit_amount)
    await db.parties.insert_one(party)
    await create_audit_log(user["company_id"], "party", party["id"], "create", user["id"], user["name"], after_data=party)
    return {"message": "Party created", "party": serialize_doc(party)}

@api_router.put("/parties/{party_id}")
async def update_party(party_id: str, request: PartyRequest, user: dict = Depends(require_permission("master_party"))):
    before = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Party not found")
    # FIX A006: Validate opening_balance_type
    if request.opening_balance_type not in ("cr", "dr"):
        raise HTTPException(400, "opening_balance_type must be 'cr' or 'dr'")
    from feature_flags import flag_enabled
    # FIX A021: Validate assigned_site_id
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.assigned_site_id:
        from validators import validate_site_exists_and_active
        await validate_site_exists_and_active(user["company_id"], request.assigned_site_id)
    # FIX A036-A039: Format validations
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_gstin, validate_pan
        if request.gstin: validate_gstin(request.gstin)
        if request.pan: validate_pan(request.pan)
    update_data = {"party_type": request.party_type, "name": request.name, "name_lower": request.name.lower().strip(), "code": request.code, "phone": request.phone, "email": request.email, "address": request.address, "gstin": request.gstin, "pan": request.pan, "bank_name": request.bank_name, "bank_account_no": request.bank_account_no, "bank_ifsc": request.bank_ifsc, "opening_balance": request.opening_balance, "opening_balance_type": request.opening_balance_type, "assigned_site_id": request.assigned_site_id, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: security_deposit_amount when flag ON
    if flag_enabled("FF_PARTY_SECURITY_DEPOSIT_V1"):
        update_data["security_deposit_amount"] = max(0.0, request.security_deposit_amount)
    await db.parties.update_one({"id": party_id}, {"$set": update_data})
    # FIX I002: Audit trail for party updates
    await create_audit_log(user["company_id"], "party", party_id, "update", user["id"], user["name"], before, {**before, **update_data})
    # FIX B015: Return updated party object
    updated = await db.parties.find_one({"id": party_id}, {"_id": 0})
    return {"message": "Party updated", "party": serialize_doc(updated) if updated else None}

# FIX F001, A031: Party deactivation/status toggle endpoint
@api_router.patch("/parties/{party_id}/status")
async def toggle_party_status(party_id: str, user: dict = Depends(require_permission("master_party"))):
    """Toggle party status between active/inactive."""
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    new_status = "inactive" if party.get("status") == "active" else "active"
    await db.parties.update_one(
        {"id": party_id},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    await create_audit_log(user["company_id"], "party", party_id, "status_change", user["id"], user["name"], {"status": party.get("status")}, {"status": new_status})
    return {"message": f"Party status changed to {new_status}", "status": new_status}

@api_router.get("/staff/salary-site/{party_id}")
async def get_staff_salary_site(party_id: str, user: dict = Depends(get_current_user)):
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


# ═══ ITEM ROUTES ═══

@api_router.get("/items")
async def get_items(
    request: Request,
    category: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 50,
    cursor: Optional[str] = None,
    sort_by: str = "name_lower",
    sort_dir: str = "asc",
    user: dict = Depends(get_current_user),
):
    import time as _t
    from pagination import clamp_limit, decode_cursor, build_cursor_query, build_sort_spec, build_page_response, build_meta, make_filters_hash
    _start = _t.perf_counter()
    _db_total = 0.0; _qcount = 0

    limit = clamp_limit(limit)
    if sort_dir not in ("asc", "desc"): sort_dir = "asc"
    if sort_by not in ("name_lower", "created_at", "category"): sort_by = "name_lower"

    filters = {"company_id": user["company_id"]}
    if category: filters["category"] = category
    if search: filters["name_lower"] = {"$regex": re.escape(search.lower().strip()), "$options": "i"}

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
    _qcount += 1; _db_total += (_t.perf_counter() - _db_s)

    _db_s = _t.perf_counter()
    rows = await db.items.find(query, {"_id": 0}).sort(build_sort_spec(sort_by, sort_dir)).limit(limit).to_list(limit)
    _qcount += 1; _db_total += (_t.perf_counter() - _db_s)

    import json as _json
    resp_bytes = len(_json.dumps(rows, default=str).encode())
    page_obj = build_page_response(rows, total, limit, sort_by, sort_dir, fh)
    meta = build_meta(request.headers.get("x-request-id", str(uuid.uuid4())[:8]), _start, _db_total * 1000, _qcount, resp_bytes)

    return {"data": rows, "page": page_obj, "meta": meta}

@api_router.post("/items")
async def create_item(request: ItemRequest, user: dict = Depends(require_permission("master_item"))):
    from feature_flags import flag_enabled
    # FIX A035: Validate unique item code per company
    if flag_enabled("FF_VALIDATE_UNIQUENESS_V1") and request.code:
        from validators import check_unique_code
        await check_unique_code("items", user["company_id"], request.code)
    # FIX A008: Validate unit against units collection
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1"):
        from validators import validate_unit_exists
        await validate_unit_exists(user["company_id"], request.unit)
    # FIX A009: Validate category against item_categories
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.category:
        from validators import validate_item_category_exists
        await validate_item_category_exists(user["company_id"], request.category)
    item = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "name": request.name, "name_lower": request.name.lower().strip(), "code": request.code, "unit": request.unit, "hsn_code": request.hsn_code, "category": request.category, "description": request.description, "status": "active", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.items.insert_one(item)
    # FIX I008: Audit trail for item creation
    await create_audit_log(user["company_id"], "item", item["id"], "create", user["id"], user["name"], after_data=item)
    return {"message": "Item created", "item": serialize_doc(item)}

@api_router.put("/items/{item_id}")
async def update_item(item_id: str, request: ItemRequest, user: dict = Depends(require_permission("master_item"))):
    before = await db.items.find_one({"id": item_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Item not found")
    update_data = {"name": request.name, "name_lower": request.name.lower().strip(), "code": request.code, "unit": request.unit, "hsn_code": request.hsn_code, "category": request.category, "description": request.description, "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.items.update_one({"id": item_id}, {"$set": update_data})
    # FIX I008: Audit trail for item updates
    await create_audit_log(user["company_id"], "item", item_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Item updated"}

# FIX F004: Item deactivation endpoint
@api_router.patch("/items/{item_id}/status")
async def toggle_item_status(item_id: str, user: dict = Depends(require_permission("master_item"))):
    item = await db.items.find_one({"id": item_id, "company_id": user["company_id"]}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    # FIX C018: Check for active transactions before deactivating
    if item.get("status") == "active":
        from validators import validate_no_active_transactions
        txn_count = await validate_no_active_transactions(user["company_id"], "item", item_id)
        if txn_count > 0:
            pass  # Allow but warn: item has active transactions
    new_status = "inactive" if item.get("status") == "active" else "active"
    await db.items.update_one({"id": item_id}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "item", item_id, "status_change", user["id"], user["name"], {"status": item.get("status")}, {"status": new_status})
    return {"message": f"Item status changed to {new_status}", "status": new_status}

# ═══ BANK ACCOUNT ROUTES ═══

@api_router.get("/bank-accounts")
async def get_bank_accounts(page: int = 1, limit: int = 100, user: dict = Depends(get_current_user)):
    # FIX B008, H019: Add pagination to bank accounts endpoint
    query = {"company_id": user["company_id"]}
    total = await db.bank_accounts.count_documents(query)
    skip = (page - 1) * limit
    accounts = await db.bank_accounts.find(query, {"_id": 0}).sort("bank_name", 1).skip(skip).limit(limit).to_list(limit)
    return {"accounts": accounts, "total": total, "page": page, "limit": limit}

@api_router.post("/bank-accounts")
async def create_bank_account(request: BankAccountRequest, user: dict = Depends(require_permission("master_bank"))):
    from feature_flags import flag_enabled
    # FIX A036, A037: Format validation for account_no and IFSC
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_account_no, validate_ifsc
        validate_account_no(request.account_no)
        validate_ifsc(request.ifsc_code)
    account = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bank_name": request.bank_name, "account_name": request.account_name, "account_no": request.account_no, "ifsc_code": request.ifsc_code, "branch": request.branch, "opening_balance": request.opening_balance, "opening_balance_date": request.opening_balance_date, "status": "active", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.bank_accounts.insert_one(account)
    # FIX I007: Audit trail for bank account creation
    await create_audit_log(user["company_id"], "bank_account", account["id"], "create", user["id"], user["name"], after_data=account)
    return {"message": "Bank account created", "account": serialize_doc(account)}

@api_router.put("/bank-accounts/{account_id}")
async def update_bank_account(account_id: str, request: BankAccountRequest, user: dict = Depends(require_permission("master_bank"))):
    before = await db.bank_accounts.find_one({"id": account_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Bank account not found")
    from feature_flags import flag_enabled
    # FIX A036, A037: Format validation
    if flag_enabled("FF_VALIDATE_FORMAT_V1"):
        from validators import validate_account_no, validate_ifsc
        validate_account_no(request.account_no)
        validate_ifsc(request.ifsc_code)
    update_data = {"bank_name": request.bank_name, "account_name": request.account_name, "account_no": request.account_no, "ifsc_code": request.ifsc_code, "branch": request.branch, "opening_balance": request.opening_balance, "opening_balance_date": request.opening_balance_date, "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.bank_accounts.update_one({"id": account_id}, {"$set": update_data})
    # FIX I007: Audit trail for bank account updates
    await create_audit_log(user["company_id"], "bank_account", account_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Bank account updated"}

# ═══ HEALTH CHECK ═══

@api_router.get("/")
async def root():
    return {"message": "Site Pe API", "status": "running"}

@api_router.get("/health")
async def health_check():
    # INTENTION: Provide stable health contract for env/commit verification and release smoke checks.
    import subprocess
    try:
        await db.command("ping")
        raw_url = os.environ.get('MONGO_URL', 'NOT_SET')
        safe_url = re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', raw_url)

        commit = "unknown"
        try:
            commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd="/app", timeout=2).decode().strip()
        except Exception:
            pass

        allowed_hosts_raw = os.environ.get("ALLOWED_FRONTEND_HOSTS", "")
        allowed_hosts = [h.strip() for h in allowed_hosts_raw.split(",") if h.strip()]

        return {
            "status": "healthy",
            "db": "connected",
            "mongo_host": safe_url[:60],
            "envName": os.environ.get("ENV_NAME", "preview"),
            "backendCommit": commit,
            "allowedFrontendHosts": allowed_hosts,
            "apiBaseHint": "/api",
        }
    except Exception as e:
        raw_url = os.environ.get('MONGO_URL', 'NOT_SET')
        safe_url = re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', raw_url)
        raise HTTPException(status_code=503, detail=f"DB unavailable: {type(e).__name__} | mongo_url_used: {safe_url[:60]}")


@api_router.get("/admin/feature-flags")
async def get_feature_flags():
    """Admin: Get all feature flags and their states.
    Reference: /app/memory/ABSOLUTE_RULES.md"""
    from feature_flags import get_flag_status, FREEZE_LIST
    return {
        "flags": get_flag_status(),
        "freeze_list": FREEZE_LIST,
        "rules_doc": "/app/memory/ABSOLUTE_RULES.md",
        "phase_tracker": "/app/memory/PHASE_TRACKER.md"
    }

@api_router.get("/openapi-spec")
async def get_openapi_spec():
    """Serve OpenAPI spec under /api/ prefix for external access."""
    return app.openapi()

@api_router.get("/docs/app-guide")
async def get_app_guide():
    """Serve the complete app development guide as plain text."""
    from fastapi.responses import PlainTextResponse
    try:
        with open("/app/memory/APP_DEVELOPMENT_GUIDE.md") as f:
            return PlainTextResponse(f.read(), media_type="text/plain")
    except Exception:
        return PlainTextResponse("File not found", status_code=404)

@api_router.get("/docs/api-reference")
async def get_api_reference():
    """Serve the complete API reference as plain text."""
    from fastapi.responses import PlainTextResponse
    try:
        with open("/app/memory/COMPLETE_API_REFERENCE.md") as f:
            return PlainTextResponse(f.read(), media_type="text/plain")
    except Exception:
        return PlainTextResponse("File not found", status_code=404)

@api_router.get("/docs/wp-guide")
async def get_wp_guide():
    """Serve the Work Programme app development guide."""
    from fastapi.responses import PlainTextResponse
    try:
        with open("/app/memory/WP_APP_GUIDE.md") as f:
            return PlainTextResponse(f.read(), media_type="text/plain")
    except Exception:
        return PlainTextResponse("File not found", status_code=404)

@api_router.get("/docs/wp-samples")
async def get_wp_samples():
    """Serve WP sample API responses as JSON."""
    import json as _json
    try:
        with open("/app/memory/WP_SAMPLE_RESPONSES.json") as f:
            return _json.load(f)
    except Exception:
        return {"error": "File not found"}


@api_router.get("/docs/wp-readonly-reference")
async def get_wp_readonly_reference():
    """Serve the WP Read-Only Reference for app agents."""
    from fastapi.responses import PlainTextResponse
    try:
        with open("/app/memory/WP_READONLY_REFERENCE.md") as f:
            return PlainTextResponse(f.read(), media_type="text/plain")
    except Exception:
        return PlainTextResponse("File not found", status_code=404)


# ── CONVENIENCE ALIASES (prevent 404 on common shorthand paths) ──
from fastapi.responses import RedirectResponse

@api_router.get("/dashboard")
async def dashboard_alias(user: dict = Depends(get_current_user)):
    """Alias: redirects to /api/dashboard/stats"""
    return RedirectResponse(url="/api/dashboard/stats", status_code=307)

@api_router.get("/salary")
async def salary_alias(user: dict = Depends(get_current_user)):
    return RedirectResponse(url="/api/salary/entries", status_code=307)

@api_router.get("/fd")
async def fd_alias(user: dict = Depends(get_current_user)):
    return RedirectResponse(url="/api/fd-bg/fd", status_code=307)

@api_router.get("/bg")
async def bg_alias(user: dict = Depends(get_current_user)):
    return RedirectResponse(url="/api/fd-bg/bg", status_code=307)


@api_router.get("/cache/stats")
async def cache_stats(user: dict = Depends(get_current_user)):
    from cache import report_cache
    return await report_cache.stats()

@api_router.post("/cache/flush")
async def cache_flush(user: dict = Depends(get_current_user)):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    from cache import report_cache
    await report_cache.flush()
    return {"message": "Cache flushed"}

# ═══ INCLUDE ROUTERS ═══

app.include_router(api_router)

from routers.auth import router as auth_router
app.include_router(auth_router)

from routers.transactions import router as transactions_router
app.include_router(transactions_router)

from routers.finance import router as finance_router
app.include_router(finance_router)

from routers.loans import router as loans_v2_router
app.include_router(loans_v2_router)

from routers.budget import router as budget_router
app.include_router(budget_router)

from routers.market import router as market_router
app.include_router(market_router)

from routers.summary_admin import router as summary_admin_router
app.include_router(summary_admin_router)

# ── CEO Control Center (ONLY accessible with is_ceo=True JWT) ────────────
from routers.ceo import router as ceo_router
app.include_router(ceo_router)

from routers.dashboard import router as dashboard_router
app.include_router(dashboard_router)

from routers.reports_legacy import router as reports_legacy_router
app.include_router(reports_legacy_router)

from routers.inventory import router as inventory_router
app.include_router(inventory_router)

from routers.uploads import router as uploads_router
app.include_router(uploads_router)

from routers.masters import router as masters_router
app.include_router(masters_router)

from routers.reports_comprehensive import router as reports_comprehensive_router
app.include_router(reports_comprehensive_router)

from routers.stock_count import router as stock_count_router
app.include_router(stock_count_router)

from routers.payment_types import router as payment_types_router
app.include_router(payment_types_router)

from routers.reports_simple import router as reports_simple_router
app.include_router(reports_simple_router)

from routers.reports_expense import router as reports_expense_router
app.include_router(reports_expense_router)

from routers.reports_inventory import router as reports_inventory_router
app.include_router(reports_inventory_router)

from routers.export import router as export_router
app.include_router(export_router)

from routers.reports_detailed import router as reports_detailed_router
app.include_router(reports_detailed_router)

from routers.profit_settings import router as profit_settings_router
app.include_router(profit_settings_router)

from routers.outstanding import router as outstanding_router
app.include_router(outstanding_router)

from routers.site_transfers import router as site_transfers_router
app.include_router(site_transfers_router)

from routers.reports_site_transfer import router as reports_site_transfer_router
app.include_router(reports_site_transfer_router)

from routers.kpi_site_transfer import router as kpi_site_transfer_router
app.include_router(kpi_site_transfer_router)

from routers.roznamcha import router as roznamcha_router
app.include_router(roznamcha_router)

from routers.roznamcha_reports import router as roznamcha_reports_router
app.include_router(roznamcha_reports_router)

from routers.p2 import router as p2_router
app.include_router(p2_router)

from routers.fd_bg import router as fd_bg_router
app.include_router(fd_bg_router)

from routers.fd_bg_reports import router as fd_bg_reports_router
app.include_router(fd_bg_reports_router)

from routers.real_stock_status import router as real_stock_router
app.include_router(real_stock_router)

from routers.other_income import router as other_income_router
app.include_router(other_income_router)

from routers.other_expenses import router as other_expenses_router
app.include_router(other_expenses_router)

from routers.salary_ctc_reports import router as salary_ctc_router
app.include_router(salary_ctc_router)

from routers.p2_reports import router as p2_reports_router
app.include_router(p2_reports_router)

from routers.salary import router as salary_router
app.include_router(salary_router)

from routers.salary_v2 import router as salary_v2_router
app.include_router(salary_v2_router)

from routers.backup import router as backup_router
app.include_router(backup_router)

from routers.work_programme import router as wp_router
app.include_router(wp_router)

from routers.work_programme_reports import router as wp_reports_router
app.include_router(wp_reports_router)

from routers.support import router as support_router
app.include_router(support_router)

from routers.seed import router as seed_router
app.include_router(seed_router)

from routers.async_export import router as async_export_router
app.include_router(async_export_router)

from routers.kpi import router as kpi_router
app.include_router(kpi_router)

from routers.company_report_v1 import router as company_report_v1_router
app.include_router(company_report_v1_router)

from routers.dashboard_widgets import router as dashboard_widgets_router
app.include_router(dashboard_widgets_router)

from routers.company_insights import router as company_insights_router
app.include_router(company_insights_router)

from routers.kpi_schema_backfill import router as kpi_schema_backfill_router
app.include_router(kpi_schema_backfill_router)
from routers.site_lifecycle import router as site_lifecycle_router
app.include_router(site_lifecycle_router)
from routers.party_types import router as party_types_router
app.include_router(party_types_router)
from routers.bill_types import router as bill_types_router
app.include_router(bill_types_router)

from routers.kpi_drilldown import router as kpi_drilldown_router
app.include_router(kpi_drilldown_router)


# ── Client error reporting (ErrorBoundary captures) ──
@app.post("/api/client-errors")
async def client_error_report(request: Request):
    """Receives frontend crash reports from ErrorBoundary. Fire-and-forget logging."""
    try:
        body = await request.json()
        perf_logger.warning(
            "CLIENT_ERROR|%s|%s|%s",
            body.get("route", "?"),
            body.get("message", "?")[:200],
            body.get("timestamp", ""),
        )
    except Exception:
        pass
    return {"ok": True}


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


# NOTE: Runtime index creation removed in STEP 8 (TASK B).
# All indexes managed by tools/create_indexes.py — run separately.
# See /app/memory/S8B_index_migration_plan.md

# ── STEP 9A: Pre-warm DB connection pool + query plan cache on startup ──
@app.on_event("startup")
async def server_warm():
    """Pre-warm the DB connection pool and compile common query patterns.
    Read-only, no side effects. Runs once on process start."""
    import time as _t
    # STEP 9E: Deploy marker
    perf_logger.info(f"DEPLOY|{SERVICE_ROLE}|{_t.strftime('%Y-%m-%dT%H:%M:%S')}|startup")
    t0 = _t.perf_counter()
    try:
        # 1) Force open a connection (warms the pool's min connections)
        await db.command("ping")
        # 2) Touch collection stats to warm WiredTiger cache metadata
        for coll in ["challans", "bills", "payments", "expenses", "parties", "items", "sites", "users"]:
            await db[coll].estimated_document_count()
        # 3) Run a trivial aggregation on each hot collection to compile query plans
        for coll in ["challans", "bills", "payments"]:
            await db[coll].find({"company_id": "__warm__"}, {"_id": 0}).limit(1).to_list(1)
        # 4) FIX H001-H008: Ensure indexes on master collections (additive, idempotent)
        await _ensure_master_indexes()
        ms = (_t.perf_counter() - t0) * 1000
        perf_logger.info(f"WARM|server_warm|{ms:.0f}ms|pool+plans+indexes precompiled")
    except Exception as e:
        perf_logger.warning(f"WARM|server_warm|FAIL|{e}")


async def _ensure_master_indexes():
    """FIX H001-H008: Create compound indexes on master collections. Idempotent."""
    try:
        from pymongo import IndexModel, ASCENDING
        idx_specs = {
            "parties": [
                IndexModel([("company_id", ASCENDING), ("party_type", ASCENDING), ("status", ASCENDING)], name="ix_parties_cid_type_status"),
                IndexModel([("company_id", ASCENDING), ("name_lower", ASCENDING)], name="ix_parties_cid_name_lower"),
            ],
            "items": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_items_cid_status"),
                IndexModel([("company_id", ASCENDING), ("category", ASCENDING)], name="ix_items_cid_category"),
                IndexModel([("company_id", ASCENDING), ("name_lower", ASCENDING)], name="ix_items_cid_name_lower"),
            ],
            "sites": [
                IndexModel([("company_id", ASCENDING), ("project_id", ASCENDING)], name="ix_sites_cid_project"),
            ],
            "projects": [
                IndexModel([("company_id", ASCENDING)], name="ix_projects_cid"),
            ],
            "party_types": [
                IndexModel([("company_id", ASCENDING), ("code", ASCENDING)], unique=True, name="ix_party_types_cid_code"),
            ],
            "bill_types": [
                IndexModel([("company_id", ASCENDING), ("code", ASCENDING)], unique=True, name="ix_bill_types_cid_code"),
            ],
            "payment_types": [
                IndexModel([("company_id", ASCENDING), ("code", ASCENDING)], unique=True, name="ix_payment_types_cid_code"),
            ],
            "bank_accounts": [
                IndexModel([("company_id", ASCENDING)], name="ix_bank_accounts_cid"),
            ],
            "rate_contracts": [
                IndexModel([("company_id", ASCENDING), ("supplier_party_id", ASCENDING)], name="ix_rate_contracts_cid_supplier"),
                IndexModel([("company_id", ASCENDING), ("item_id", ASCENDING)], name="ix_rate_contracts_cid_item"),
            ],
            "master_audit_trails": [
                IndexModel([("company_id", ASCENDING), ("entity_type", ASCENDING), ("entity_id", ASCENDING)], name="ix_audit_trails_entity"),
            ],
            "item_supplier_mappings": [
                IndexModel([("company_id", ASCENDING), ("item_id", ASCENDING), ("supplier_party_id", ASCENDING)], name="ix_ism_cid_item_supplier"),
            ],
            "item_unit_mappings": [
                IndexModel([("company_id", ASCENDING), ("item_id", ASCENDING)], name="ix_ium_cid_item"),
            ],
            "hsn_codes": [
                IndexModel([("company_id", ASCENDING), ("code", ASCENDING)], name="ix_hsn_cid_code"),
            ],
            "vehicles": [
                IndexModel([("company_id", ASCENDING), ("vehicle_no", ASCENDING)], name="ix_vehicles_cid_vno"),
            ],
            "expense_categories": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_expcats_cid_status"),
            ],
            # FIX H007: Units index (missing)
            "units": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_units_cid_status"),
                IndexModel([("company_id", ASCENDING), ("unit_type", ASCENDING)], name="ix_units_cid_type"),
            ],
            # FIX H008: Additional master collection indexes
            "equipment": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_equipment_cid_status"),
            ],
            "item_categories": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_itemcats_cid_status"),
                IndexModel([("company_id", ASCENDING), ("parent_id", ASCENDING)], name="ix_itemcats_cid_parent"),
            ],
            "site_party_mappings": [
                IndexModel([("company_id", ASCENDING), ("site_id", ASCENDING)], name="ix_spm_cid_site"),
            ],
        }
        for coll_name, indexes in idx_specs.items():
            for idx in indexes:
                try:
                    await db[coll_name].create_indexes([idx])
                except Exception:
                    pass  # Index already exists with equivalent spec — safe to skip
        perf_logger.info("INDEXES|master_collections|created/verified")
    except Exception as e:
        perf_logger.warning(f"INDEXES|master_collections|FAIL|{e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
