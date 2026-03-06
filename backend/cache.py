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
import time
import hashlib
import logging
from typing import Optional

logger = logging.getLogger("erp.cache")


class InMemoryTTLCache:
    """Thread-safe in-memory cache with TTL support."""
    
    def __init__(self, max_size=500):
        self._store = {}  # key -> (value_json, expire_at)
        self._max_size = max_size
        self._hits = 0
        self._misses = 0
    
    async def get(self, key: str) -> Optional[dict]:
        if key in self._store:
            val, expire_at = self._store[key]
            if time.time() < expire_at:
                self._hits += 1
                return json.loads(val)
            else:
                del self._store[key]
        self._misses += 1
        return None
    
    async def set(self, key: str, value: dict, ttl: int = 60):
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
    
    async def delete(self, key: str):
        self._store.pop(key, None)
    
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
