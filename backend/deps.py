"""
Shared dependencies for all routers: db connection, auth helpers, utility functions.
"""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import os, uuid, logging, time

logger = logging.getLogger("erp.deps")

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env', override=False)

from auth import decode_access_token, DEFAULT_PERMISSIONS

ROOT_DIR = Path(__file__).parent

# ── SERVICE_ROLE — determines if this is erp-api or app-api ─────────────
SERVICE_ROLE = os.environ.get("SERVICE_ROLE", "ERP_API")  # ERP_API | APP_API

# ── MongoDB — pool sized per service role (TASK 5: Resource Isolation) ───
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
if not mongo_url:
    raise RuntimeError("MONGO_URL environment variable is required")
db_name = os.environ.get('DB_NAME', 'site_pe_db')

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
db = client[db_name]

# ── STEP 9C: Pool guardrail logger ──────────────────────────────────────
_pool_warn_threshold_ms = int(os.environ.get("POOL_WARN_THRESHOLD_MS", "50"))

async def guarded_db_command(collection_name, operation, *args, **kwargs):
    """Wrapper that logs slow pool waits. Used sparingly for HEAVY operations."""
    from feature_flags import flag_enabled
    if not flag_enabled("pool_guard_v1"):
        coll = db[collection_name]
        return await getattr(coll, operation)(*args, **kwargs)
    import time as _t
    t0 = _t.perf_counter()
    coll = db[collection_name]
    result = await getattr(coll, operation)(*args, **kwargs)
    wait_ms = (_t.perf_counter() - t0) * 1000
    if wait_ms > _pool_warn_threshold_ms:
        logger.warning(f"POOL_SLOW|{collection_name}.{operation}|{wait_ms:.0f}ms|service={SERVICE_ROLE}")
    return result

# ── STEP 8D: Read Replica support (OFF by default) ──────────────────────
# When READ_REPLICA_URL is set and db_replica_reads flag is ENABLED,
# HEAVY GET endpoints on app-api can route reads to the replica.
# Writes ALWAYS go to primary. ERP remains primary by default.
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

def get_read_db():
    """Return the read DB — replica if flag enabled, else primary."""
    from feature_flags import flag_enabled
    if _read_replica_url and flag_enabled("db_replica_reads"):
        return db_read
    return db

# Upload dir
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Security / logging
security = HTTPBearer(auto_error=False)
logger = logging.getLogger("erp")

# ── Auth in-memory cache (Fix 4: eliminate 2 DB hits per API request) ──
# JWT signature is verified locally; user doc cached with 5-min TTL.
# 95%+ DB reduction for any user with an active session.
_USER_CACHE: dict = {}   # {user_id: (user_dict, expires_at_epoch)}
_USER_CACHE_TTL = 300    # 5 minutes — balances freshness vs DB load

def _auth_cache_get(user_id: str):
    entry = _USER_CACHE.get(user_id)
    if entry and time.time() < entry[1]:
        return entry[0]
    return None

def _auth_cache_set(user_id: str, data: dict):
    _USER_CACHE[user_id] = (data, time.time() + _USER_CACHE_TTL)
    # LRU-style prune: evict expired entries when cache grows > 500 users
    if len(_USER_CACHE) > 500:
        now = time.time()
        expired = [k for k, v in _USER_CACHE.items() if now > v[1]]
        for k in expired:
            _USER_CACHE.pop(k, None)

def auth_cache_invalidate(user_id: str):
    """Call this when user is updated/approved/rejected."""
    _USER_CACHE.pop(user_id, None)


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
    result = {k: v for k, v in doc.items() if k != "_id"}
    for key, value in result.items():
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("user_id")

    # ── CEO Fast-lane: skip DB lookup for CEO token ───────────────────────
    if payload.get("is_ceo") and user_id == "ceo-sitepe-system":
        ceo_user = {
            "id": "ceo-sitepe-system", "name": "SitePe CEO",
            "company_id": "sitepe-platform", "is_owner": False,
            "role": "ceo", "is_ceo": True, "status": "approved",
            "permissions": ["ceo_access"],
        }
        return ceo_user

    # ── Cache hit: skip 2 DB queries (users + designations) ────────────
    cached = _auth_cache_get(user_id)
    if cached:
        return cached

    # ── Cache miss: DB lookup (cold or post-TTL) ────────────────────────
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if user.get("status") != "approved":
        raise HTTPException(status_code=403, detail="User not approved")
    permissions = []
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
        if designation:
            permissions = designation.get("permissions", [])
            user["is_admin"] = designation.get("is_admin", False)
    if user.get("is_owner"):
        user["is_admin"] = True
        permissions = [p["code"] for p in DEFAULT_PERMISSIONS]
    user["permissions"] = permissions

    _auth_cache_set(user_id, user)
    return user


def require_permission(permission: str):
    async def check(user: dict = Depends(get_current_user)):
        if user.get("is_admin") or user.get("is_owner"):
            return user
        if permission not in user.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Permission denied: {permission}")
        return user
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
    if before_data and "_id" in before_data:
        before_data = {k: v for k, v in before_data.items() if k != "_id"}
    if after_data and "_id" in after_data:
        after_data = {k: v for k, v in after_data.items() if k != "_id"}
    changes = None
    if before_data and after_data:
        changes = {}
        for key in set(list(before_data.keys()) + list(after_data.keys())):
            if before_data.get(key) != after_data.get(key):
                changes[key] = {"before": before_data.get(key), "after": after_data.get(key)}
    # Enrich with user designation
    designation_name = ""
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
    cache_key = f"{company_id}:{category or 'all'}"
    cached = _PARTY_TYPE_CACHE.get(cache_key)
    if cached and time.time() < cached[1]:
        return cached[0]

    types = await db.party_types.find(
        {"company_id": company_id, "is_active": True},
        {"_id": 0, "code": 1}
    ).to_list(100)
    codes = [t["code"] for t in types]

    # If no types found (first run, no seed yet), return hardcoded defaults
    if not codes:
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
        # Exclude staff, lender, bank, government from payable types by default
        non_payable = {"staff", "lender", "bank", "government"}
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



async def update_stock(company_id: str, site_id: str, item_id: str, item_name: str, unit: str, qty_change: float, rate: float = 0, wp_stage_id: str = None):
    """Update inventory_stock materialized view. If wp_stage_id provided, stock is tracked per stage."""
    # FIX: When item_id is empty, use item_name as fallback identifier to avoid duplicate key issues
    # The unique index is on (company_id, site_id, item_id) so we need to handle empty item_id consistently
    effective_item_id = item_id if item_id else f"__name__{item_name}"
    
    # Build query — always use effective_item_id for consistent querying and indexing
    query = {"company_id": company_id, "site_id": site_id, "item_id": effective_item_id}
    if wp_stage_id:
        query["wp_stage_id"] = wp_stage_id

    existing = await db.inventory_stock.find_one(query, {"_id": 0})
    if existing:
        new_qty = existing.get("quantity", 0) + qty_change
        # FIX E031: Prevent negative stock — clamp to 0 with warning log
        if new_qty < 0:
            import logging
            logging.getLogger("stock").warning(f"Negative stock prevented: item={item_id or item_name}, site={site_id}, qty would be {new_qty}")
            new_qty = 0
        if qty_change > 0 and rate > 0:
            old_val = existing.get("quantity", 0) * existing.get("avg_rate", 0)
            new_val = qty_change * rate
            total_qty = existing.get("quantity", 0) + qty_change
            # FIX E030: Round avg_rate to 2 decimal places
            avg_rate = round((old_val + new_val) / total_qty, 2) if total_qty > 0 else rate
        else:
            avg_rate = existing.get("avg_rate", 0)
        await db.inventory_stock.update_one(
            query,
            {"$set": {"quantity": round(new_qty, 4), "avg_rate": avg_rate, "value": round(new_qty * avg_rate, 2), "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    else:
        safe_qty = max(0, qty_change)
        await db.inventory_stock.insert_one({
            "id": str(uuid.uuid4()), "company_id": company_id, "site_id": site_id,
            "item_id": effective_item_id, "item_name": item_name, "unit": unit,
            "wp_stage_id": wp_stage_id,
            "quantity": round(safe_qty, 4), "avg_rate": round(rate, 2), "value": round(safe_qty * rate, 2),
            "min_stock": 0, "reorder_level": 0,
            "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
        })
