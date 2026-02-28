# Stage 1 Rollback Plan

## Rollback: 1-step
Set `FF_SITE_LIFECYCLE_V1` to `DISABLED` in `backend/feature_flags.py`.

## Effect
- guard_site_active() becomes no-op (all writes pass through)
- get_sites returns all sites (no status filtering)
- PUT /{site_id}/lifecycle returns 400 "flag disabled"
- Frontend badges still show but all sites remain visible
- No data migration needed (status field persists harmlessly)

## Verified
G6 tested: flag OFF → old behavior restored immediately.
