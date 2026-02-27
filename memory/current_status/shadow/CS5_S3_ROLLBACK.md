# CS5-S3 Rollback

## 1-Step Rollback

**No rollback needed.** All flags are already DISABLED by default.

### Current state (final):
- `FF_DASH_CURRENT_STATUS_V1`: DISABLED
- `FF_DASH_CURRENT_STATUS_CONTRACT_V1`: DISABLED
- `FF_DASH_CURRENT_STATUS_REGISTRY_V1`: DISABLED

### Frontend rollback path:
Since the registry flag is DISABLED:
1. Frontend calls `fetchRegistrySafe(tenantKey)`
2. Backend returns `{"error": "...DISABLED"}`
3. `source = 'disabled'` → uses `LOCAL_DEFAULT_SPEC`
4. UI renders identically to pre-CS5-S3

### If you need to disable spec drift guard entirely:
- Option A: Keep flag OFF (already the case) → guard never triggers
- Option B: Revert the 3 search_replace edits in `CompanyReportPage.js` to CS5-S2 state

### Emergency: Revert to single-cache (CS5-S2 state):
- Replace `_registryCacheByTenant` back to `_registryCache` (single variable)
- Replace `_registryMetaByTenant` back to `_registryMeta`
- Remove `EXPECTED_SPEC_VERSION`, `EXPECTED_BASE_SPEC_HASH` constants
- Remove `clearRegistryCache()`, `getRegistryMeta()` helper functions

## Date
2026-02-27
