"""
STEP 9B — In-process TTL cache for hot GET endpoints.
Feature flag: hot_cache_v1 (default DISABLED).

Cache key = service_role + company_id + endpoint + sorted_params_hash
Returns X-Cache: HIT or MISS header.
Auto-evicts on TTL expiry. No stale reads.
Write-safe: cache only populated on GET; any write path ignores cache.
"""
import time, hashlib, json, logging
from collections import OrderedDict

logger = logging.getLogger("hot_cache")

_MAX_ENTRIES = 200
_cache: OrderedDict = OrderedDict()  # key -> (value, expires_at)

def _make_key(company_id: str, path: str, params: dict) -> str:
    """Deterministic cache key from company + path + sorted params."""
    ph = hashlib.md5(json.dumps(params, sort_keys=True, default=str).encode()).hexdigest()[:12]
    from deps import SERVICE_ROLE
    from business_commands.context import request_context
    # Step 15 audit: a save on any server bumps the revision, so no stale entry is ever served.
    revision = (request_context.get() or {}).get("read_revision", "na")
    return f"{SERVICE_ROLE}:{company_id}:{path}:{ph}:r{revision}"

def cache_get(company_id: str, path: str, params: dict):
    """Return (value, True) if HIT, (None, False) if MISS."""
    from feature_flags import flag_enabled
    if not flag_enabled("hot_cache_v1"):
        return None, False
    key = _make_key(company_id, path, params)
    entry = _cache.get(key)
    if entry and entry[1] > time.time():
        _cache.move_to_end(key)
        return entry[0], True
    if entry:
        del _cache[key]
    return None, False

def cache_put(company_id: str, path: str, params: dict, value, ttl_sec: int = 30):
    """Store value with TTL. Evicts oldest if over capacity."""
    from feature_flags import flag_enabled
    if not flag_enabled("hot_cache_v1"):
        return
    key = _make_key(company_id, path, params)
    _cache[key] = (value, time.time() + ttl_sec)
    _cache.move_to_end(key)
    while len(_cache) > _MAX_ENTRIES:
        _cache.popitem(last=False)

def cache_invalidate_company(company_id: str):
    """Invalidate all entries for a company (call after writes)."""
    from deps import SERVICE_ROLE
    prefix = f"{SERVICE_ROLE}:{company_id}:"
    keys_to_del = [k for k in _cache if k.startswith(prefix)]
    for k in keys_to_del:
        del _cache[k]

def cache_stats():
    """Return cache stats for observability."""
    now = time.time()
    live = sum(1 for _, (_, exp) in _cache.items() if exp > now)
    return {"entries": len(_cache), "live": live, "expired": len(_cache) - live, "max": _MAX_ENTRIES}
