# Site Lifecycle V1 — Flag Specification

## Flag
| Key | Value |
|-----|-------|
| Name | `FF_SITE_LIFECYCLE_V1` |
| Default | `DISABLED` |
| File | `backend/feature_flags.py` |
| Added | 2026-02-28 |

## Environments
- Preview/Staging: DISABLED (default)
- Production: DISABLED (default)
- Testing: ENABLED only during proof runs, then reset to DISABLED

## Flag OFF = No Behavior Change
When `FF_SITE_LIFECYCLE_V1` is `DISABLED`:
- `guard_site_active(site)` is a no-op (returns immediately)
- `GET /api/sites` returns ALL sites with no status filtering
- `PUT /api/sites/{id}/lifecycle` returns HTTP 400 "FF_SITE_LIFECYCLE_V1 is DISABLED"
- All write endpoints (bills, payments, expenses, challans, inventory) work exactly as before
- ZERO extra DB queries added

## Flag ON = Guards Active
When `FF_SITE_LIFECYCLE_V1` is `ENABLED`:
- `guard_site_active(site)` checks `site.status`:
  - `active` → pass (no block)
  - `inactive` → HTTP 409 `SITE_INACTIVE`
  - `archived` → HTTP 409 `SITE_ARCHIVED`
- `GET /api/sites` default returns only `active` sites; use `include_inactive=true`/`include_archived=true` for more
- `PUT /api/sites/{id}/lifecycle` allows status transitions
- ZERO extra DB queries (guard reuses already-fetched site doc)
