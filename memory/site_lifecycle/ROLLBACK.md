# Site Lifecycle V1 — Rollback Plan

## Rollback: 1-Step
Set `FF_SITE_LIFECYCLE_V1` to `DISABLED` in `backend/feature_flags.py`.

## Step-by-Step
1. Open `backend/feature_flags.py`
2. Change: `"FF_SITE_LIFECYCLE_V1": ("ENABLED", ...)` → `"FF_SITE_LIFECYCLE_V1": ("DISABLED", ...)`
3. Save. Backend hot-reloads in ~3 seconds.

## How to Verify Rollback Worked
- [ ] `PUT /api/sites/{id}/lifecycle` returns `400 "FF_SITE_LIFECYCLE_V1 is DISABLED"`
- [ ] `POST /api/bills` with any site succeeds (guard is no-op)
- [ ] `POST /api/expenses` with any site succeeds (guard is no-op)
- [ ] `GET /api/sites` returns ALL sites (no status filtering)
- [ ] Frontend loads all sites without status badges affecting behavior

## Data Impact
- `status`, `inactivated_at`, `archived_at`, `status_reason` fields remain in DB but are harmless
- No data migration needed for rollback
- If full code revert needed: revert commits from `670ca25d` onwards
