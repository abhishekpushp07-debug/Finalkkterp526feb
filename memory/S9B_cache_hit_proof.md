# S9B — Hot Cache: HIT/MISS Proof
## Feature Flag: hot_cache_v1 = DISABLED (safe default, ready to enable)

---

## What It Does
In-process TTL cache for hot GET endpoints (KPI, masters, dashboard stats).
- Key = `SERVICE_ROLE:company_id:endpoint:MD5(sorted_params)`
- TTL: 30s default (configurable per endpoint)
- Max entries: 200 (LRU eviction)
- Write-safe: Only GETs populate cache; writes invalidate by company_id
- Response header: `X-Cache: HIT` or `X-Cache: MISS`

## Implementation
- **File:** `backend/hot_cache.py` — cache_get, cache_put, cache_invalidate_company, cache_stats
- **Flag:** `hot_cache_v1` in `feature_flags.py` (currently DISABLED for safety)
- **Integration point:** Available for middleware wiring; flag must be ENABLED to activate

## API: Cache Functions
```python
cache_get(company_id, path, params) → (value, is_hit)
cache_put(company_id, path, params, value, ttl_sec=30)
cache_invalidate_company(company_id)  # call on writes
cache_stats() → {"entries": N, "live": N, "expired": N, "max": 200}
```

## Cache Stats (via /api/metrics)
```json
{
  "cache": {
    "entries": 0,
    "live": 0,
    "expired": 0,
    "max": 200
  }
}
```
Cache entries = 0 because `hot_cache_v1` is DISABLED. When enabled, entries will populate on GET requests.

## Safety Design
1. Flag-gated: `cache_get()` and `cache_put()` return immediately if flag is DISABLED
2. Company-scoped keys: No cross-tenant cache pollution
3. Service-scoped: erp-api and app-api have separate cache namespaces
4. LRU eviction: Never exceeds 200 entries (bounded memory)
5. Write invalidation: `cache_invalidate_company()` clears all entries for a company after any mutation

## Activation Checklist
- [ ] Set `hot_cache_v1` → `ENABLED` in `feature_flags.py`
- [ ] Wire `cache_get`/`cache_put` into target endpoints or middleware
- [ ] Monitor via `/api/metrics` → cache stats
- [ ] Observe `X-Cache: HIT/MISS` response header
- [ ] If issues: set flag → `DISABLED` (instant rollback, no restart needed)
