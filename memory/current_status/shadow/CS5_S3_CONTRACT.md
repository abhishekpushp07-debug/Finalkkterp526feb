# CS5-S3 — Spec Drift Guard + Tenant-Safe Caching Contract

## Intent
Harden the frontend's consumption of the UI registry with:
1. **Tenant-safe caching**: Registry spec cached per company_id (not global singleton)
2. **Spec drift guard**: Frontend rejects registry spec if version or hash doesn't match expected values
3. **Enhanced debug**: `?debugSpec=1` shows full comparison (expected vs received version + hash + tenant)

## Invariants (unchanged from CS5-S2)
1. Data fetch (`current_status_v1` / `summary_v1`) is NEVER blocked by registry fetch
2. Registry fetch failure (timeout, error, DISABLED, MISMATCH) → silent fallback to LOCAL_DEFAULT_SPEC
3. UI renders identically regardless of registry state
4. No new dependencies added
5. All flags default DISABLED

## What changed (CS5-S3 delta from CS5-S2)

### A) Tenant-safe caching
- **Before**: Single module-level `_registryCache` variable (shared across tenants)
- **After**: `_registryCacheByTenant = {}` map keyed by `company.id` (UUID from auth), fallback `company.code` only for edge cases (CEO path)
- `clearRegistryCache(tenantKey)` clears per-tenant or all
- On logout/company change: cache cleared via `useEffect` dependency on `tenantKey`
- **Token change path**: `logout()` → `setCompany(null)` → `tenantKey` becomes `null` → `useEffect` fires → `clearRegistryCache()` wipes all tenant entries. Re-login with same or different company triggers a fresh registry fetch.

### B) Spec drift enforcement
- Constants:
  - `EXPECTED_SPEC_VERSION = '1.0.0'`
  - `EXPECTED_BASE_SPEC_HASH = 'sha256:2844a46ea80a38ff...'`
- On registry response (flag ON, 200 OK, effective_spec present):
  - If `spec_version !== EXPECTED_SPEC_VERSION` → source='mismatch', use LOCAL_DEFAULT_SPEC
  - If `base_spec_hash !== EXPECTED_BASE_SPEC_HASH` → source='mismatch', use LOCAL_DEFAULT_SPEC
  - Only if BOTH match → source='registry', adopt spec
- On flag OFF → source='disabled', use LOCAL_DEFAULT_SPEC
- On timeout/error → source='timeout', use LOCAL_DEFAULT_SPEC

### C) Enhanced debug (`?debugSpec=1`)
- Shows: tenantKey, usedSpecSource, fetch_ms
- Shows: expected_v vs received_v
- Shows: expected_hash (truncated) vs received_hash (truncated)
- `data-testid="registry-debug"` preserved

## Possible `usedSpecSource` values
| Value | Meaning |
|-------|---------|
| `local_default` | Initial state before any fetch |
| `disabled` | Registry flag OFF → backend returned error |
| `timeout` | Fetch timed out or network error |
| `mismatch` | Spec fetched but version or hash didn't match expected |
| `registry` | Spec fetched and BOTH version AND hash matched → adopted |

## Files Changed
1. `frontend/src/pages/CompanyReportPage.js`
   - Added: EXPECTED_SPEC_VERSION, EXPECTED_BASE_SPEC_HASH constants
   - Replaced: _registryCache → _registryCacheByTenant (map)
   - Replaced: _registryMeta → _registryMetaByTenant (map)
   - Added: clearRegistryCache(), getRegistryMeta() helpers
   - Modified: fetchRegistrySafe(tenantKey) — accepts tenant key, performs drift guard
   - Modified: useEffect — passes tenantKey, clears on logout, supports debugSpec=1
   - Modified: Debug indicator — shows full comparison info

## Rollback
1. Backend: FF_DASH_CURRENT_STATUS_REGISTRY_V1 already DISABLED (default)
2. Frontend: Registry returns DISABLED → uses LOCAL_DEFAULT_SPEC → identical UI
3. 1-step: No action needed (flag already OFF)

## Date
2026-02-27
