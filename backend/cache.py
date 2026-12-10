"""
Report Cache — In-memory TTL cache for report results.

Usage:
    from cache import report_cache
    
    # Check cache
    cached = await report_cache.get("report:site-profit:company123")
    if cached:
        return cached
    
    # Compute and store
    result = await expensive_computation()
    await report_cache.set("report:site-profit:company123", result, ttl=60)
    return result
    
    # Invalidate on write
    await report_cache.invalidate_pattern("report:*:company123")
"""
import json
import re
import time
import hashlib
import logging
import asyncio
from weakref import WeakValueDictionary
from typing import Optional

logger = logging.getLogger("erp.cache")


def _versioned(key: str) -> Optional[str]:
    """Bind a cache key to the company's DB read revision (bumped by every save on any replica).
    Outside a revision-checked GET there is no safe version, so nothing is cached or served."""
    from business_commands.context import request_context
    import speed_rollout
    ctx = request_context.get() or {}
    way = speed_rollout.checking.get()
    if "read_revision" not in ctx or not ctx.get("company_id") or way == "old" or (way == "new" and not key.startswith(speed_rollout.OWN_COPIES)):
        return None   # old-way check: all afresh; new-way check: only the bundle's own copies (R-BUG-233)
    return f"{key}|db-rev:{ctx['company_id']}:{ctx['read_revision']}"


_SAFE_TEXT = re.compile(r"^(\d{4}-\d{2}(-\d{2})?([T ][0-9:.+Z-]*)?|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
_FIELD = re.compile(r"^[a-z][a-z0-9_]*$")


def figures_only(value):
    """Numbers, dates and ids only (field names as keys): anything with words, names or phone numbers stays local."""
    if isinstance(value, dict):
        return all(isinstance(k, str) and (_FIELD.match(k) or _SAFE_TEXT.match(k)) and figures_only(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return all(figures_only(v) for v in value)
    if isinstance(value, str):
        return bool(_SAFE_TEXT.match(value))
    return value is None or isinstance(value, (bool, int, float))


def _shared():
    """Redis second level (only when REDIS_URL is set). Keys carry the DB revision, so it can never serve stale data."""
    from shared_state import shared_cache
    return shared_cache()


class InMemoryTTLCache:
    """Thread-safe in-memory cache with TTL support."""
    
    def __init__(self, max_size=500):
        self._store = {}  # key -> (value_json, expire_at)
        self._max_size = max_size
        self._hits = 0
        self._misses = 0
        self._locks = WeakValueDictionary()
        self._revisions = {}
    
    async def get(self, key: str) -> Optional[dict]:
        key = _versioned(key)
        if key is None:
            self._misses += 1
            return None
        if key in self._store:
            val, expire_at = self._store[key]
            if time.time() < expire_at:
                self._hits += 1
                return json.loads(val)
            else:
                del self._store[key]
        shared = _shared()
        if shared:
            try:
                raw = await shared.cache_get(key)
            except Exception:
                raw = None
            if raw:
                self._hits += 1
                self._store[key] = (raw.decode() if isinstance(raw, bytes) else raw, time.time() + 30)
                return json.loads(raw)
        self._misses += 1
        return None
    
    async def set(self, key: str, value: dict, ttl: int = 60):
        import speed_rollout
        key = None if speed_rollout.checking.get() else _versioned(key)   # R-BUG-233: a quiet-check read never fills a kept copy
        if key is None:
            return
        # Evict expired entries if at capacity
        if len(self._store) >= self._max_size:
            now = time.time()
            expired = [k for k, (_, exp) in self._store.items() if now >= exp]
            for k in expired:
                del self._store[k]
            # If still full, evict oldest
            if len(self._store) >= self._max_size:
                oldest_key = min(self._store, key=lambda k: self._store[k][1])
                del self._store[oldest_key]
        self._store[key] = (json.dumps(value, default=str), time.time() + ttl)
        shared = _shared()
        if shared and figures_only(value):   # plan 10 Dec: names, phones, notes never leave this server
            try:
                await shared.cache_set(key, self._store[key][0], ttl)
            except Exception:
                logger.warning("CACHE|shared set failed; local copy kept")
    
    async def delete(self, key: str):
        versioned = _versioned(key)
        for k in [k for k in self._store if k == key or k == versioned or k.startswith(f"{key}|db-rev:")]:
            self._store.pop(k, None)

    async def invalidate_company(self, company_id: str):
        self._revisions[company_id] = self._revisions.get(company_id, 0) + 1
        for key in list(self._store):
            if f":{company_id}:" in key:
                self._store.pop(key, None)

    async def get_or_compute(self, key, company_id, compute, ttl=60):
        if _versioned(key) is None:
            return await compute()
        value = await self.get(key)
        if value is not None:
            return value
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            value = await self.get(key)
            if value is not None:
                return value
            revision = self._revisions.get(company_id, 0)
            value = await compute()
            # A write during a cold calculation must not republish a stale cache.
            if revision == self._revisions.get(company_id, 0):
                await self.set(key, value, ttl)
            return value
    
    async def invalidate_pattern(self, pattern: str):
        """Delete all keys matching pattern (supports * wildcard at end)."""
        prefix = pattern.rstrip("*")
        to_delete = [k for k in self._store if k.startswith(prefix)]
        for k in to_delete:
            del self._store[k]
        return len(to_delete)
    
    async def stats(self) -> dict:
        now = time.time()
        active = sum(1 for _, (_, exp) in self._store.items() if now < exp)
        return {
            "type": "in-memory",
            "entries": active,
            "total_stored": len(self._store),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(self._hits / max(self._hits + self._misses, 1) * 100, 1),
        }
    
    async def flush(self):
        self._store.clear()


# Export singleton
report_cache = InMemoryTTLCache(max_size=500)


def cache_key(prefix: str, company_id: str, **params) -> str:
    """Generate a deterministic cache key from prefix + params."""
    param_str = json.dumps(params, sort_keys=True, default=str)
    param_hash = hashlib.md5(param_str.encode()).hexdigest()[:12]
    return f"{prefix}:{company_id}:{param_hash}"
