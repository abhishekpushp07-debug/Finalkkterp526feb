"""
Shared dependencies for all routers: db connection, auth helpers, utility functions.
"""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import os, uuid, logging, time, asyncio

logger = logging.getLogger("erp.deps")

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env', override=False)

from auth import decode_access_token, DEFAULT_PERMISSIONS

# ── SERVICE_ROLE — determines if this is erp-api or app-api ─────────────
SERVICE_ROLE = os.environ.get("SERVICE_ROLE", "ERP_API")  # ERP_API | APP_API

# ── MongoDB — pool sized per service role (TASK 5: Resource Isolation) ───
mongo_url = os.environ.get('MONGO_URL')
if not mongo_url:
    raise RuntimeError("MONGO_URL environment variable is required")
db_name = os.environ.get('DB_NAME')
if not db_name:
    raise RuntimeError("DB_NAME environment variable is required")

_pool_max = 20 if SERVICE_ROLE == "ERP_API" else 8
_pool_min = 5 if SERVICE_ROLE == "ERP_API" else 2

client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=_pool_max,
    minPoolSize=_pool_min,
    maxIdleTimeMS=30000,
    serverSelectionTimeoutMS=30000,
    connectTimeoutMS=20000,
    socketTimeoutMS=45000,
    retryWrites=True,
    retryReads=True,
    waitQueueTimeoutMS=int(os.environ.get("POOL_WAIT_TIMEOUT_MS", "10000")),
)
raw_db = client[db_name]
from business_commands.journal import JournalDatabase
db = JournalDatabase(raw_db)

# ── STEP 9C: Pool guardrail logger ──────────────────────────────────────
_pool_warn_threshold_ms = int(os.environ.get("POOL_WARN_THRESHOLD_MS", "50"))

# ── STEP 8D: read replica (OFF by default): READ_REPLICA_URL + flag db_replica_reads -> heavy app-api GETs read it; writes always primary ──
_read_replica_url = os.environ.get('READ_REPLICA_URL', '')
if _read_replica_url:
    _replica_client = AsyncIOMotorClient(
        _read_replica_url,
        maxPoolSize=6,
        minPoolSize=1,
        maxIdleTimeMS=30000,
        serverSelectionTimeoutMS=30000,
        connectTimeoutMS=20000,
        retryReads=True,
        readPreference='secondaryPreferred',
    )
    db_read = _replica_client[db_name]
    logger.info(f"Read replica configured: {_read_replica_url[:30]}...")
else:
    db_read = db  # fallback to primary

# Upload dir
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Security / logging
security = HTTPBearer(auto_error=False)

def auth_cache_invalidate(user_id: str):
    """Compatibility hook: authorization has no cross-request cache to evict."""
    return None


async def require_ceo(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """CEO-only gate. Returns 403 for any non-CEO token. Use as dependency on /ceo/* routes."""
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    if not payload or not payload.get("is_ceo"):
        raise HTTPException(status_code=403, detail="CEO access only. Unauthorized.")
    return {
        "user_id": payload.get("user_id", "ceo-sitepe-system"),
        "name": payload.get("name", "SitePe CEO"),
        "is_ceo": True,
        "role": "ceo",
    }
def serialize_doc(doc: dict) -> dict:
    if doc is None:
        return None
    from bson import ObjectId
    def safe(value):
        if isinstance(value, dict):
            return {key: safe(child) for key, child in value.items() if key != "_id"}
        if isinstance(value, (list, tuple)):
            return [safe(child) for child in value]
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, ObjectId):
            return str(value)
        return value
    return safe(doc)


ACCESS_SHADOW = {"same": 0, "different": 0, "failed": 0}


def note_access_shadow(old, new):
    """SHADOW of ONE_TRIP_ACCESS_V1: the one-trip user/grant rows must equal today's rows exactly."""
    if isinstance(new, BaseException):
        ACCESS_SHADOW["failed"] += 1
        logger.warning("ONE_TRIP_ACCESS_V1 shadow failed: %s", type(new).__name__)
    elif new[0] == old:
        ACCESS_SHADOW["same"] += 1
    else:
        ACCESS_SHADOW["different"] += 1
        logger.warning("ONE_TRIP_ACCESS_V1 shadow differs (user %s)", (old[0] or {}).get("id"))


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("user_id")

    if payload.get("cps"):   # Client Portal session (owner plan 2026-12-03): read-only, site-limited, never a users row
        from business_commands.context import request_context as client_context
        from client_portal.door import session_user
        return await session_user(payload, client_context.get())

    # ── CEO Fast-lane: skip DB lookup for CEO token ───────────────────────
    if payload.get("is_ceo") and user_id == "ceo-sitepe-system":
        ceo_user = {
            "id": "ceo-sitepe-system", "name": "SitePe CEO",
            "company_id": "sitepe-platform", "is_owner": False,
            "role": "ceo", "is_ceo": True, "status": "approved",
            "permissions": ["ceo_access"],
        }
        return ceo_user

    # Authorization is fresh per request; reuse only within this same request.
    from business_commands.context import request_context
    context = request_context.get()
    if context and context.get("resolved_user", {}).get("id") == user_id:
        if context.get("authorized_permission"):   # R-BUG-474: the route's own call, after the guard allowed it: only an allowed save makes masters
            from company_masters import on_save
            await on_save(context["resolved_user"]["company_id"], context)
        return context["resolved_user"]
    from access_control.service import load_access, fetch_user_access, fetch_access_one_trip
    from business_commands.service import guard_company_access
    from feature_flags import flag_mode
    import emergency_lock
    cid = payload.get("company_id")
    mode = flag_mode("ONE_TRIP_ACCESS_V1", cid)
    if mode == "new":
        # One database command: user + grants + Emergency Lock row + read revision + save lock; then the very same checks, same order.
        (user, rows), read = await fetch_access_one_trip(raw_db, cid, user_id)
        await emergency_lock.session_gate(payload, context, read["emergency"])
        guarded = None
    else:
        # User row + designation, grants and the company save-lock guard need only token ids: one concurrent round trip.
        fetched, guarded, sealed, shadow = await asyncio.gather(
            fetch_user_access(raw_db, cid, user_id),
            guard_company_access(raw_db, {"company_id": cid}),
            emergency_lock.session_gate(payload, context),
            fetch_access_one_trip(raw_db, cid, user_id) if mode == "shadow" else asyncio.sleep(0),
            return_exceptions=True)
        if isinstance(sealed, BaseException):   # Emergency Lock: a closed company answers blank to everyone, before anything else
            raise sealed
        if isinstance(fetched, BaseException):
            raise fetched
        if mode == "shadow":
            note_access_shadow(fetched, shadow)
        user, rows = fetched
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if user.get("status") != "approved":
        raise HTTPException(status_code=403, detail="User not approved")
    # A session belongs to one PIN: making or resetting the PIN stops every older session.
    if int(payload.get("pv") or 0) != int(user.get("pin_version") or 0):
        raise HTTPException(status_code=401, detail="Your sign-in PIN changed. Please sign in again.")
    if isinstance(guarded, BaseException):
        raise guarded
    if mode == "new":
        await guard_company_access(raw_db, {"company_id": cid}, read)
    user.update(await load_access(raw_db, user, rows))
    if context is not None:
        context["resolved_user"] = user
        context["actor"] = {k: user.get(k) for k in ("id", "name", "company_id")}
    return user


def require_permission(permission: str):
    async def check(user: dict = Depends(get_current_user)):
        from business_commands.context import request_context
        if (request_context.get() or {}).get("authorized_permission") and not user.get("legacy_access", True):
            return user
        if user.get("is_admin") or user.get("is_owner"):
            return user
        if permission not in user.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Permission denied: {permission}")
        return user
    check.permission_code = permission
    return check


def get_financial_year() -> str:
    today = datetime.now(timezone.utc)
    if today.month >= 4:
        return f"{today.year}-{str(today.year + 1)[-2:]}"
    else:
        return f"{today.year - 1}-{str(today.year)[-2:]}"


async def require_not_ceo(user: dict = Depends(get_current_user)) -> dict:
    """Blocks CEO from any regular company endpoint (403).
    Must be defined AFTER get_current_user to avoid NameError.
    """
    if user.get("is_ceo"):
        raise HTTPException(status_code=403, detail="CEO account cannot access company modules.")
    return user


async def get_next_number(company_id: str, series_type: str, prefix: str = "") -> str:
    """FIX E045: Atomic number generation using find_one_and_update to prevent race conditions."""
    fy = get_financial_year()
    result = await db.number_series.find_one_and_update(
        {"company_id": company_id, "series_type": series_type, "financial_year": fy},
        {"$inc": {"current_number": 1}},
        upsert=True,
        return_document=True,
        projection={"_id": 0, "current_number": 1, "prefix": 1}
    )
    new_number = result["current_number"]
    return f"{prefix}{new_number:05d}/{fy}"


async def create_audit_log(company_id: str, entity_type: str, entity_id: str,
                           action: str, user_id: str, user_name: str,
                           before_data: dict = None, after_data: dict = None):
    # Strip MongoDB _id from snapshots to prevent ObjectId leaks
    from global_audit.service import clean
    before_data = clean(serialize_doc(before_data))
    after_data = clean(serialize_doc(after_data))
    changes = None
    if before_data and after_data:
        changes = {}
        for key in set(list(before_data.keys()) + list(after_data.keys())):
            if before_data.get(key) != after_data.get(key):
                changes[key] = {"before": before_data.get(key), "after": after_data.get(key)}
    # Enrich with user designation (the signed-in actor is already resolved for this request)
    from business_commands.context import request_context
    actor = (request_context.get() or {}).get("resolved_user") or {}
    designation_name = ""
    if actor.get("id") == user_id and actor.get("company_id") == company_id:
        user_doc = actor
        designation_name = (actor.get("legacy_designation") or "") if actor.get("designation_id") else ""
    else:
        user_doc = await db.users.find_one({"id": user_id, "company_id": company_id}, {"_id": 0, "designation_id": 1, "phone": 1})
        if user_doc and user_doc.get("designation_id"):
            desig = await db.designations.find_one({"id": user_doc["designation_id"]}, {"_id": 0, "name": 1})
            if desig:
                designation_name = desig["name"]
    log = {
        "id": str(uuid.uuid4()), "company_id": company_id,
        "entity_type": entity_type, "entity_id": entity_id,
        "action": action, "user_id": user_id, "user_name": user_name,
        "user_phone": user_doc.get("phone", "") if user_doc else "",
        "user_designation": designation_name,
        "before_data": before_data, "after_data": after_data,
        "changes": changes, "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.audit_logs.insert_one(log)


# FIX: FF_DYNAMIC_PARTY_TYPES_V1 — Helper to get party type codes from DB instead of hardcoding
_PARTY_TYPE_CACHE: dict = {}  # {company_id: (codes_list, expires_at)}
_PARTY_TYPE_CACHE_TTL = 300  # 5 minutes

async def get_party_type_codes(company_id: str, category: str = None) -> list:
    """Get active party type codes for a company from the party_types collection.
    Uses in-memory cache with 5min TTL to avoid repeated DB queries.
    category: optional filter (e.g., 'payable', 'receivable') — for future use.
    """
    # Step 15 audit: bound to the company's DB revision, so a new party type shows at once on every server.
    from business_commands.context import request_context
    revision = (request_context.get() or {}).get("read_revision", "na")
    cache_key = f"{company_id}:{category or 'all'}:{revision}"
    if len(_PARTY_TYPE_CACHE) > 500:
        _PARTY_TYPE_CACHE.clear()
    cached = _PARTY_TYPE_CACHE.get(cache_key)
    if cached and time.time() < cached[1]:
        return cached[0]

    types = await db.party_types.find(
        {"company_id": company_id, "is_active": True, **({"no_bill": True} if category == "no_bill" else {})},
        {"_id": 0, "code": 1}
    ).to_list(100)
    codes = [t["code"] for t in types]

    # If no types found (first run, no seed yet), return hardcoded defaults
    if not codes and category != "no_bill":
        codes = ["supplier", "subcontractor", "labour_contractor", "staff", "lender", "bank", "government"]

    _PARTY_TYPE_CACHE[cache_key] = (codes, time.time() + _PARTY_TYPE_CACHE_TTL)
    return codes



# FIX C001/D008: Convenience wrappers for common party type queries
PAYABLE_TYPES_DEFAULT = ["supplier", "subcontractor", "labour_contractor"]
LABOUR_TYPES_DEFAULT = ["labour_contractor", "subcontractor"]

async def get_payable_party_types(company_id: str) -> list:
    """Get party types that generate payable bills (suppliers, contractors, etc.)."""
    from feature_flags import flag_enabled
    if flag_enabled("FF_DYNAMIC_PARTY_TYPES_V1"):
        all_codes = await get_party_type_codes(company_id)
        # Staff and lenders have their own engines; government/bank parties settle bills like suppliers
        # Owner rule 2026-11-23: a type marked "Bill nahi banta" is an individual — its payment itself is the kharcha
        non_payable = {"staff", "lender", *await get_party_type_codes(company_id, "no_bill")}
        return [c for c in all_codes if c not in non_payable]
    return PAYABLE_TYPES_DEFAULT

async def get_labour_party_types(company_id: str) -> list:
    """Get party types for labour/subcontractor reports."""
    from feature_flags import flag_enabled
    if flag_enabled("FF_DYNAMIC_PARTY_TYPES_V1"):
        all_codes = await get_party_type_codes(company_id)
        return [c for c in all_codes if "labour" in c or "subcontract" in c or "contractor" in c]
    return LABOUR_TYPES_DEFAULT

async def get_bill_type_for_party(company_id: str, party_type: str) -> str:
    """Get the bill type code for a given party type."""
    bt = await db.bill_types.find_one(
        {"company_id": company_id, "party_type_code": party_type, "is_active": True},
        {"_id": 0, "code": 1}
    )
    if bt:
        return bt["code"]
    # Fallback convention
    return f"{party_type}_bill"



# Stock management — extracted to stock_service.py for clean separation
from stock_service import update_stock  # noqa: F401 — re-exported for backward compat
