"""
Site Pe - Main FastAPI Application
Fully modularized: Only Settings routes remain here. All other modules in /routers/.
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from datetime import datetime, timezone
import os, time, logging, asyncio
import fast_json
import pdf_hindi
fast_json.install()
pdf_hindi.install()   # Hindi words in every PDF (only lines with Hindi letters are touched)

perf_logger = logging.getLogger("perf")
perf_logger.setLevel(logging.INFO)
if not perf_logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(message)s"))
    perf_logger.addHandler(_h)

# STEP 9E: Boot timestamp for uptime metric
_BOOT_TS = time.time()

from deps import db, client, get_current_user, SERVICE_ROLE

# Create the main app
app = FastAPI(title="Site Pe API")
from readiness import StartupReadiness
app.state.readiness = StartupReadiness()


from pymongo.errors import ConnectionFailure


@app.exception_handler(ConnectionFailure)
async def database_busy(request: Request, exc: ConnectionFailure):
    # Database briefly unreachable/overloaded: 503 + Retry-After lets the app retry reads quietly instead of a hard error.
    perf_logger.warning("DB_BUSY|%s|%s|%s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse({"detail": "Server is busy for a moment. Please try again."}, status_code=503, headers={"Retry-After": "2"})

from business_commands.dry_run import DryRunDone, dry_run_answer

app.add_exception_handler(DryRunDone, dry_run_answer)   # pipeline v4 "Jaanch": the undone save's answer


# ── TASK 4: ERP-Only Endpoint Enforcement ────────────────────────────────
# Paths that MUST NEVER be served by app-api
ERP_ONLY_PREFIXES = [
    "/api/seed/",            # Staging data seeder
    "/api/admin/backups",    # Backup/restore/wipe
    "/api/admin/factory-reset",  # Retired global reset boundary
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

# ── TASK 3 + TASK 4 + perf log: pure ASGI (asgi_middlewares.py) ──
from asgi_middlewares import ServiceIsolationMiddleware, PerfMiddleware, BusinessRequestMetadata
app.add_middleware(ServiceIsolationMiddleware, service_role=SERVICE_ROLE, is_erp_only=_is_erp_only)
app.add_middleware(PerfMiddleware, service_role=SERVICE_ROLE)

from bank_read_cache import BankWriteFenceMiddleware
app.add_middleware(BankWriteFenceMiddleware)
from request_limits import QueryLimitClampMiddleware
app.add_middleware(QueryLimitClampMiddleware)

# Settings router (Projects, Sites, Parties, Items, Banks)
api_router = APIRouter(prefix="/api")

# ── STEP 9: Readiness gate ──────────────────────────────────────────────
@api_router.get("/readyz")
async def readiness_check():
    """Ready only after this worker initialized and the database responds."""
    state = await app.state.readiness.check(db)
    return JSONResponse(state, status_code=200 if state["ready"] else 503)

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
        "shared_state": __import__("shared_state").status(),
        "pool": pool_info,
        "cache": cache_info,
        "db": db_info,
        "flags_9plus": {k: flags.get(k) for k in [
            "hot_cache_v1", "pool_guard_v1", "release_gates_v1",
            "observability_v1", "warmup_v1", "readiness_v1"
        ] if k in flags},
        "readiness": (await app.state.readiness.check(db))["ready"],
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
    today = _dt.now(_tz(_td(hours=5, minutes=30))).strftime("%Y-%m-%d")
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
    today = _dt.now(_tz(_td(hours=5, minutes=30))).strftime("%Y-%m-%d")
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

# ═══ SITE ROUTES (Extracted to routers/settings.py) ═══
# ═══ PARTY ROUTES (Extracted to routers/settings.py) ═══
# ═══ ITEM ROUTES (Extracted to routers/settings.py) ═══
# ═══ BANK ACCOUNT ROUTES (Extracted to routers/settings.py) ═══

# ═══ HEALTH CHECK ═══

@api_router.get("/")
async def root():
    return {"message": "Site Pe API", "status": "running"}

@api_router.get("/health")
async def health_check():
    # Step 19 audit: public, so it says only whether the app and DB answer (no DB host, no allowed-host list).
    import subprocess
    try:
        await db.command("ping")
        commit = "unknown"
        try:
            commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd="/app", timeout=2).decode().strip()
        except Exception:
            pass
        return {"status": "healthy", "db": "connected", "envName": os.environ.get("ENV_NAME", "preview"), "backendCommit": commit}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"DB unavailable: {type(e).__name__}")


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


# ── CONVENIENCE ALIASES (prevent 404 on common shorthand paths) ──
from fastapi.responses import RedirectResponse

@api_router.get("/dashboard")
async def dashboard_alias(user: dict = Depends(get_current_user)):
    """Alias: redirects to /api/dashboard/stats"""
    return RedirectResponse(url="/api/dashboard/stats", status_code=307)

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

# Settings (Projects, Sites, Parties, Items, BankAccounts) — extracted for modularity
from routers.settings import router as settings_router
app.include_router(settings_router)

from routers.auth import router as auth_router
app.include_router(auth_router)

from routers.transactions import router as transactions_router
app.include_router(transactions_router)

from routers.finance import router as finance_router
app.include_router(finance_router)

from routers.loans import router as loans_v2_router
app.include_router(loans_v2_router)
from routers.loan_lifecycle import router as loan_lifecycle_router
app.include_router(loan_lifecycle_router)
from routers.receipt_lifecycle import router as receipt_lifecycle_router
app.include_router(receipt_lifecycle_router)
from routers.vehicle_fuel import router as vehicle_fuel_router
app.include_router(vehicle_fuel_router)

from routers.budget import router as budget_router
app.include_router(budget_router)
from routers.employee_tracking import router as employee_tracking_router
app.include_router(employee_tracking_router)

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

from routers.site_works import router as site_works_router
app.include_router(site_works_router)

from routers.site_works_wp import router as site_works_wp_router
app.include_router(site_works_wp_router)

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
from routers.daily_kharch import router as daily_kharch_router
app.include_router(daily_kharch_router)
from routers.wallet_alerts import router as wallet_alerts_router
app.include_router(wallet_alerts_router)
from routers.wallet_access import router as wallet_access_router
app.include_router(wallet_access_router)
from routers.party_banks import router as party_banks_router
app.include_router(party_banks_router)
from routers.user_pin import router as user_pin_router
app.include_router(user_pin_router)
from routers.pc import router as pc_router
app.include_router(pc_router)
from routers.audit_book import router as audit_book_router
app.include_router(audit_book_router)
from routers.ca_book import router as ca_book_router
app.include_router(ca_book_router)
from routers.ca_portal import router as ca_portal_router
app.include_router(ca_portal_router)

from routers.roznamcha_reports import router as roznamcha_reports_router
app.include_router(roznamcha_reports_router)
from routers.wallet_adjustments import router as wallet_adjustments_router
app.include_router(wallet_adjustments_router)
from routers.stock_count_edit import router as stock_count_edit_router
app.include_router(stock_count_edit_router)

from routers.p2 import router as p2_router
app.include_router(p2_router)

from routers.fd_bg import router as fd_bg_router
app.include_router(fd_bg_router)

from routers.fd_bg_reports import router as fd_bg_reports_router
app.include_router(fd_bg_reports_router)

from routers.real_stock_status import router as real_stock_router
app.include_router(real_stock_router)
from routers.party_purchases import router as party_purchases_router
app.include_router(party_purchases_router)
from routers.universal_report import router as universal_report_router
app.include_router(universal_report_router)
from routers.dues_book import router as dues_book_router
app.include_router(dues_book_router)
from routers.rejected_counts import router as rejected_counts_router
app.include_router(rejected_counts_router)
from routers.tds_register import router as tds_register_router
app.include_router(tds_register_router)
from routers.salary_tds import router as salary_tds_router
app.include_router(salary_tds_router)
from routers.company_logo import router as company_logo_router
app.include_router(company_logo_router)
from routers.home_showcase import router as home_showcase_router
app.include_router(home_showcase_router)

from routers.other_income import router as other_income_router
app.include_router(other_income_router)
from routers.tax_office import router as tax_office_router
app.include_router(tax_office_router)

from routers.other_expenses import router as other_expenses_router
app.include_router(other_expenses_router)

from routers.salary_ctc_reports import router as salary_ctc_router
app.include_router(salary_ctc_router)

from routers.p2_reports import router as p2_reports_router
app.include_router(p2_reports_router)


from routers.salary_haazri import router as salary_haazri_router   # before salary_v2: its own /haazri paths
app.include_router(salary_haazri_router)
from routers.salary_bank_files import router as salary_bank_files_router   # before salary_v2: its own /bank-files paths
app.include_router(salary_bank_files_router)
from routers.salary_slip_send import router as salary_slip_send_router, public as salary_slip_link_router   # before salary_v2
app.include_router(salary_slip_send_router)
app.include_router(salary_slip_link_router)
from routers.salary_v2 import router as salary_v2_router
app.include_router(salary_v2_router)

from routers.backup import router as backup_router, ceo_router as ceo_backup_router
app.include_router(backup_router)
app.include_router(ceo_backup_router)
from routers.cron_jobs import router as cron_router
app.include_router(cron_router)
from routers.lender_statements import router as lender_statements_router
app.include_router(lender_statements_router)
from routers.site_trace import router as site_trace_router
app.include_router(site_trace_router)
from routers.rule_v26_sheet import router as rule_v26_router
app.include_router(rule_v26_router)
from routers.labour_register import router as labour_register_router
app.include_router(labour_register_router)
from routers.trip_register import router as trip_register_router
app.include_router(trip_register_router)
from routers.kiraya_register import router as kiraya_register_router
app.include_router(kiraya_register_router)
from routers.fee_register import router as fee_register_router
app.include_router(fee_register_router)
from routers.govt_demand import router as govt_demand_router
app.include_router(govt_demand_router)

from routers.subcontracts import router as subcontracts_router
app.include_router(subcontracts_router)

from routers.subcontract_bills import router as subcontract_bills_router
app.include_router(subcontract_bills_router)
from routers.supplier_invoices import router as supplier_invoices_router
app.include_router(supplier_invoices_router)
from routers.morning_mail import router as morning_mail_router
app.include_router(morning_mail_router)

from routers.cash_day_book import router as cash_day_book_router
app.include_router(cash_day_book_router)
from routers.documents import router as documents_router
app.include_router(documents_router)
from routers.drive import router as drive_router
app.include_router(drive_router)
from routers.storage_usage import router as storage_usage_router
app.include_router(storage_usage_router)
from routers.storage_shelf import router as storage_shelf_router
app.include_router(storage_shelf_router)
from routers.owner_alerts import router as owner_alerts_router
app.include_router(owner_alerts_router)
from routers.employee_score import router as employee_score_router
app.include_router(employee_score_router)

from routers.work_programme import router as wp_router
app.include_router(wp_router)

from routers.work_programme_reports import router as wp_reports_router
app.include_router(wp_reports_router)

from routers.support import router as support_router
app.include_router(support_router)

from routers.seed import router as seed_router
app.include_router(seed_router)

from routers.kpi import router as kpi_router
app.include_router(kpi_router)

from routers.dashboard_widgets import router as dashboard_widgets_router
app.include_router(dashboard_widgets_router)

from routers.company_insights import router as company_insights_router
app.include_router(company_insights_router)
from routers.kpi_schema_backfill import router as kpi_schema_backfill_router
app.include_router(kpi_schema_backfill_router)
from routers.site_lifecycle import router as site_lifecycle_router
app.include_router(site_lifecycle_router)
from routers.site_inactive import router as site_inactive_router
app.include_router(site_inactive_router)
from routers.site_photos import router as site_photos_router
app.include_router(site_photos_router)
from routers.party_types import router as party_types_router
app.include_router(party_types_router)
from routers.bill_types import router as bill_types_router
app.include_router(bill_types_router)
from routers.kpi_drilldown import router as kpi_drilldown_router
app.include_router(kpi_drilldown_router)
from routers.owner_app import router as owner_app_router   # Owner app "धर्म": report door (5.4: + background Check everything, Excel / PDF), Phase 3 phone link + Emergency Lock
app.include_router(owner_app_router)
from routers.owner_app_jobs import router as owner_app_jobs_router
app.include_router(owner_app_jobs_router)
from routers.owner_app_pins import router as owner_app_pins_router   # 5.6: Report Pin
app.include_router(owner_app_pins_router)
from routers.account import router as account_router   # Play Store: sign out everywhere, close an account (website + app)
app.include_router(account_router)
from routers.owner_app_phone import router as owner_app_phone_router
app.include_router(owner_app_phone_router)
from routers.client_portal import router as client_portal_router   # SitePe Client Portal (owner plan 2026-12-03): a client company reads its own sites, read only
app.include_router(client_portal_router)

# ── CI Pipeline Router ──
from routers.ci import router as ci_router
app.include_router(ci_router)

# ── Admin Router (Factory Reset) ──
from routers.admin import router as admin_router
app.include_router(admin_router)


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
    # This app uses explicit Bearer headers, not cookie-authenticated requests.
    # A wildcard origin must never be combined with credentialed CORS.
    allow_credentials=False,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
    # R-BUG-280: a browser on another origin may read the save counter and file headers the pages use
    expose_headers=["X-Company-Revision", "X-Business-Command-ID", "X-Business-Command-State", "Retry-After",
                    "Content-Disposition", "X-Statement-Closing", "X-Statement-Paid"],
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
    app.state.readiness.starting()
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
        app.state.readiness.complete()
        ms = (_t.perf_counter() - t0) * 1000
        perf_logger.info(f"WARM|server_warm|{ms:.0f}ms|pool+plans+indexes precompiled")
    except Exception as e:
        app.state.readiness.failed()
        perf_logger.warning(f"WARM|server_warm|FAIL|{e}")
        raise


ID_LOOKUP_COLLECTIONS = (
    "backup_records", "bank_accounts", "bg_charges", "bg_expenses", "bg_lien_events", "bg_master", "bill_types",
    "budget_categories", "ceo_broadcasts", "designations", "fd_income", "fd_master", "govt_receipt_events",
    "inventory_stock", "item_categories", "loan_disbursements_v2", "loan_payments_v2", "loan_rate_events",
    "loan_schedule_v2", "loans_v2", "opening_balances", "other_income", "p2_expenses", "p2_receipts", "party_types",
    "payment_types", "roznamcha_entries", "roznamcha_wallets", "salary_payments", "site_transfers_v2",
    "staff_advance_settlements", "staff_advances", "units", "wp_stage", "wp_stage_material_plan",
    "wp_stage_plan_monthly", "salary_slips", "salary_staff", "p2_deals", "sites", "projects", "parties", "items",
    "special_expenses", "monthly_budgets", "fd_cash_movements", "govt_receipts", "bg_purposes", "fd_bg_deleted", "site_works",
)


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
            # Stage 3 Audit: Production-critical indexes for growing collections
            "salary_payments": [
                IndexModel([("company_id", ASCENDING), ("payment_date", -1)], name="ix_salpay_cid_date"),
                IndexModel([("company_id", ASCENDING), ("staff_id", ASCENDING)], name="ix_salpay_cid_staff"),
            ],
            "salary_slips": [
                IndexModel([("company_id", ASCENDING), ("staff_id", ASCENDING), ("month", ASCENDING)], name="ix_salslip_cid_staff_month"),
                IndexModel([("company_id", ASCENDING), ("is_locked", ASCENDING)], name="ix_salslip_cid_locked"),
            ],
            "salary_staff": [
                IndexModel([("company_id", ASCENDING), ("status", ASCENDING)], name="ix_salstaff_cid_status"),
            ],
            "roznamcha_expenses": [
                IndexModel([("company_id", ASCENDING), ("site_id", ASCENDING), ("entry_date", -1)], name="ix_roz_cid_site_date"),
            ],
            "budget_categories": [
                IndexModel([("company_id", ASCENDING), ("category_key", ASCENDING)], name="ix_budgcat_cid_key"),
            ],
            "wp_stage": [
                IndexModel([("company_id", ASCENDING), ("site_id", ASCENDING)], name="ix_wpstage_cid_site"),
            ],
            "loan_schedule_v2": [
                IndexModel([("loan_id", ASCENDING), ("period_end_date", ASCENDING)], name="ix_loansched_loanid_period"),
            ],
            "other_income": [
                IndexModel([("company_id", ASCENDING), ("income_date", -1)], name="ix_otherinc_cid_date"),
            ],
            "p2_deals": [
                IndexModel([("company_id", ASCENDING), ("deal_date", -1)], name="ix_p2deals_cid_date"),
            ],
            "stock_transactions": [
                IndexModel([("company_id", ASCENDING), ("txn_date", -1)], name="ix_stocktxn_cid_date"),
                IndexModel([("company_id", ASCENDING), ("site_id", ASCENDING), ("txn_type", ASCENDING)], name="ix_stocktxn_cid_site_type"),
            ],
            # Step 11 audit: one series row, one company code, one login per phone inside a company.
            "number_series": [
                IndexModel([("company_id", ASCENDING), ("series_type", ASCENDING), ("financial_year", ASCENDING)], unique=True, name="ux_number_series_scope"),
            ],
            "companies": [
                IndexModel([("code", ASCENDING)], unique=True, partialFilterExpression={"code": {"$type": "string"}}, name="ux_companies_code"),
            ],
            "users": [
                IndexModel([("company_id", ASCENDING), ("phone", ASCENDING)], unique=True, partialFilterExpression={"phone": {"$type": "string"}}, name="ux_users_company_phone"),
            ],
        }
        # Step 11 audit: every record is opened by its id; without an index each open scans the collection.
        for coll_name in ID_LOOKUP_COLLECTIONS:
            existing = await db[coll_name].index_information()
            if not any(list(info["key"])[0][0] == "id" for info in existing.values()):
                idx_specs.setdefault(coll_name, []).append(IndexModel([("id", ASCENDING)], name=f"ix_{coll_name}_id"))
        from transaction_indexes import transaction_index_specs, migrate_deposit_event_indexes, migrate_advance_opening_indexes
        await migrate_advance_opening_indexes(db)
        await migrate_deposit_event_indexes(db)
        from stock_service import ensure_stock_index
        await ensure_stock_index(db)
        for collection, cursor_indexes in transaction_index_specs().items():
            idx_specs.setdefault(collection, []).extend(cursor_indexes)
        failed_indexes = []
        for coll_name, indexes in idx_specs.items():
            existing = await db[coll_name].index_information()
            for idx in indexes:
                desired = idx.document
                equivalent = any(list(info["key"]) == list(desired["key"].items())
                    and info.get("unique", False) == desired.get("unique", False)
                    and info.get("partialFilterExpression") == desired.get("partialFilterExpression")
                    for info in existing.values())
                if equivalent:
                    continue
                try:
                    await db[coll_name].create_indexes([idx])
                except Exception as exc:
                    failed_indexes.append(f"{coll_name}.{desired.get('name')}")
                    perf_logger.warning(f"INDEXES|{coll_name}|{desired.get('name')}|FAIL|{exc}")
        if failed_indexes:
            raise RuntimeError(f"Required indexes unavailable: {', '.join(failed_indexes)}")
        perf_logger.info("INDEXES|master_collections|created/verified")
    except Exception as e:
        perf_logger.warning(f"INDEXES|master_collections|FAIL|{e}")
        raise

@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.readiness.stopping()
    client.close()
    # Shutdown the CI scheduler
    try:
        if hasattr(app.state, "ci_scheduler"):
            app.state.ci_scheduler.shutdown(wait=False)
    except Exception:
        pass


# ── Existing CI Nightly Regression Scheduler ──
# Consolidated into server_warm startup for cleaner lifecycle management

@app.on_event("startup")
async def start_background_schedulers():
    """Opt-in CI regression scheduler. It runs pytest (incl. mutation suites) inside the web process,
    so it must never start in production replicas unless NIGHTLY_CI_SCHEDULER=enabled is set explicitly."""
    if os.environ.get("NIGHTLY_CI_SCHEDULER") != "enabled":
        perf_logger.info("CI_SCHEDULER|disabled|set NIGHTLY_CI_SCHEDULER=enabled to opt in")
        return
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
        from routers.ci import _run_in_background

        scheduler = AsyncIOScheduler()
        scheduler.add_job(
            _run_in_background,
            CronTrigger(hour=20, minute=30),  # 2:00 AM IST = 20:30 UTC
            args=["nightly_scheduler"],
            id="nightly_regression",
            name="Nightly Regression Suite",
            replace_existing=True,
            misfire_grace_time=3600,
        )
        scheduler.start()
        app.state.ci_scheduler = scheduler
        perf_logger.info("CI_SCHEDULER|started|nightly_at_0200_IST")
    except Exception as e:
        perf_logger.warning("CI_SCHEDULER|FAIL|%s", e)

    # Backups require the platform schedule + encrypted off-server recovery path.
    # Do not restart the legacy on-pod plaintext-copy loop or claim protection.
    perf_logger.warning("BACKUP_PROTECTION|blocked|secure_daily_setup_pending")


# Bounded, recoverable Phase-1 commands. No topology change or fake native ACID.
from business_commands.context import request_context
from business_commands.service import install_command_routes
from deps import raw_db
from routers.business_commands import router as business_commands_router
from routers.supplier_settlements import router as supplier_settlements_router

app.include_router(business_commands_router)
app.include_router(supplier_settlements_router)
from routers.access_control import router as access_control_router
from routers.global_audit import router as global_audit_router
app.include_router(access_control_router)
app.include_router(global_audit_router)
from routers.source_actions import router as source_actions_router
app.include_router(source_actions_router)
from routers.source_reports import router as source_reports_router
app.include_router(source_reports_router)
from access_control.catalog import build_catalog, register_catalog
from routers.opening_balances import router as opening_balances_router
app.include_router(opening_balances_router)
from routers.company_reset import router as company_reset_router
app.include_router(company_reset_router)
from access_control.guard import install_access_guards
build_catalog(app)
install_command_routes(app, raw_db)
install_access_guards(app)


@app.on_event("startup")
async def access_audit_indexes():
    await register_catalog(raw_db)   # R-BUG-479: a company's Super Admin role is made at sign-up / its first save (company_masters), never at start-up
    for collection, field in (("user_has_roles", "user_id"), ("user_has_direct_permissions", "user_id"), ("role_has_permissions", "role_id")):
        await raw_db[collection].create_index([("company_id", 1), (field, 1)], unique=True, name="access_relation_identity")
    await raw_db.roles.create_index([("company_id", 1), ("id", 1)], unique=True, name="access_role_identity")
    await raw_db.roles.create_index([("company_id", 1), ("name_key", 1)], unique=True, partialFilterExpression={"name_key": {"$type": "string"}}, name="access_role_name")
    for field in ("module_name", "record_id", "user_id"):
        await raw_db.audit_logs.create_index([("company_id", 1), ("audit_version", 1), (field, 1), ("created_at", -1), ("id", -1)], name=f"global_audit_{field}")
    await raw_db.audit_logs.create_index([("company_id", 1), ("audit_version", 1), ("created_at", -1), ("id", -1)], name="global_audit_cursor")
    # Sign-in counts / last sign-in per person read only sign-in rows, not the company's whole history.
    await raw_db.audit_logs.create_index([("company_id", 1), ("module", 1), ("action", 1), ("user_id", 1), ("created_at", -1)], name="audit_signins_by_user")
    await activate_granted_pending()


async def activate_granted_pending():
    """One-time repair, safe to repeat: sign-ups that were given access in Access Control but never left 'pending'."""
    from deps import auth_cache_invalidate
    now = datetime.now(timezone.utc).isoformat()
    async for person in raw_db.users.find({"status": "pending", "access_revision": {"$gt": 0}}, {"_id": 0, "id": 1, "company_id": 1}):
        key = {"company_id": person["company_id"], "user_id": person["id"]}
        roles = await raw_db.user_has_roles.find_one(key, {"_id": 0, "role_ids": 1, "updated_by": 1})
        grants = await raw_db.user_has_direct_permissions.find_one(key, {"_id": 0, "permission_keys": 1, "updated_by": 1})
        if not ((roles or {}).get("role_ids") or (grants or {}).get("permission_keys")):
            continue
        by = (roles or {}).get("updated_by") or (grants or {}).get("updated_by")
        await db.users.update_one({"id": person["id"], "company_id": person["company_id"], "status": "pending"},
                                  {"$set": {"status": "approved", "approved_by": by, "approved_at": now, "updated_at": now}})
        auth_cache_invalidate(person["id"])
        perf_logger.warning("ACCESS_REPAIR|activated pending user with granted access|%s|%s", person["company_id"], person["id"])


@app.on_event("startup")
async def command_and_settlement_indexes():
    from shared_state import ensure_ready
    await ensure_ready()
    await raw_db.business_commands.create_index([("company_id", 1), ("created_at", -1)])
    await raw_db.payments.create_index([("company_id", 1), ("allocations.bill_id", 1)],
                                      name="payment_invoice_allocations")
    await raw_db.bills.create_index([("company_id", 1), ("source_challan_id", 1)], name="receipt_invoice_links")
    await raw_db.stock_transactions.create_index([("company_id", 1), ("source_consumption_id", 1)], name="material_return_links")
    await raw_db.stock_transactions.create_index([("company_id", 1), ("site_id", 1), ("items.item_id", 1), ("txn_date", 1)], name="material_history_scope")
    await raw_db.site_transfers_v2.create_index([("company_id", 1), ("transfer_date", -1), ("_id", -1)], name="transfer_cursor_scope")
    from pc_entries import ensure_indexes as pc_indexes
    await pc_indexes()
    from ca_book.share import ensure_indexes as ca_indexes
    await ca_indexes()
    from ca_book.tally_register import ensure_indexes as tally_register_indexes
    await tally_register_indexes()
    from deposit_forfeits import ensure_indexes as forfeit_indexes
    await forfeit_indexes()
    from scale_indexes import ensure_indexes as company_first_indexes
    await company_first_indexes()
    from feature_flags import load_canary_sets
    await load_canary_sets(raw_db)
    from labour_register import ensure_indexes as lr_indexes
    await lr_indexes()
    from trip_register import ensure_indexes as trip_indexes
    await trip_indexes()
    from kiraya_register import ensure_indexes as kiraya_indexes
    await kiraya_indexes()
    from agreements import ensure_indexes as agreement_indexes
    await agreement_indexes()
    from direct_bills import ensure_indexes as direct_bill_indexes
    await direct_bill_indexes()
    from labour_deals import ensure_indexes as deal_indexes
    await deal_indexes()
    from subcontracts import ensure_indexes as subcontract_indexes
    await subcontract_indexes()
    from bill_switch import ensure_indexes as switch_indexes
    await switch_indexes()
    from haazri_summary import ensure_indexes as haazri_indexes
    await haazri_indexes()
    from bank_read_cache import ensure_indexes as bank_fence_indexes
    await bank_fence_indexes()
    from emergency_lock import ensure_indexes as emergency_indexes
    await emergency_indexes()
    from owner_app.phone import ensure_indexes as phone_indexes
    await phone_indexes()
    from client_portal.store import ensure_indexes as client_portal_indexes
    await client_portal_indexes()
    # Client Portal: when a report's own code changed, every client's Check runs again by itself (in the background).
    from client_portal.checker import after_change

    async def client_check_later():
        await asyncio.sleep(90)
        try:
            await after_change(app)
        except Exception:   # noqa: BLE001  a check never stops the server
            logging.getLogger(__name__).exception("CLIENT_PORTAL_AFTER_CHANGE")
    asyncio.get_running_loop().create_task(client_check_later())
    # A11: free companies whose save died with a server (lease lapsed); then keep checking in the background.
    from business_commands.recovery import sweep_forever
    asyncio.get_running_loop().create_task(sweep_forever(raw_db))
    # Old wallet spends to a party join that party's ledger once (backup first, owner report after); runs in the background.
    from wallet_payments import link_all_companies
    asyncio.get_running_loop().create_task(link_all_companies())
    # Photo / Drive storage is asked once now, behind the screen, so the first person to open a form does not wait for that check.
    from documents.drivers import choose, choose_drive

    async def warm_storage():
        for ask in (choose, choose_drive):
            try:
                await ask()
            except Exception:
                pass
    asyncio.get_running_loop().create_task(warm_storage())
    # Plan 10 Dec: the speed switch is read from MongoDB every few seconds (no restart) and saves made on other server copies are seen.
    import speed_rollout
    asyncio.get_running_loop().create_task(speed_rollout.run(raw_db))


app.add_middleware(BusinessRequestMetadata, request_context=request_context, raw_db=raw_db)
