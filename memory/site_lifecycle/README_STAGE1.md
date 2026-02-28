# Site Lifecycle V1 — Stage 1 README

## Scope
Site lifecycle: `active` / `inactive` / `archived` status with flag-gated write-blocking on non-active sites.

## Endpoints Guarded (write-block when site non-active)
| # | Endpoint | Router File |
|---|----------|-------------|
| 1 | `POST /api/challans` | transactions.py |
| 2 | `POST /api/bills` | transactions.py |
| 3 | `POST /api/payments` | transactions.py |
| 4 | `POST /api/expenses` | transactions.py |
| 5 | `POST /api/govt-receipts` | transactions.py |
| 6 | `POST /api/inventory/grn` | inventory.py |
| 7 | `POST /api/inventory/consumption` | inventory.py |
| 8 | `POST /api/inventory/transfer` | inventory.py (both from + to sites) |
| 9 | `POST /api/inventory/adjustment` | inventory.py |

## Error Contract (write-block)
```
HTTP 409
Content-Type: application/json

{
  "detail": {
    "code": "SITE_INACTIVE" | "SITE_ARCHIVED",
    "message": "Site '<name>' is inactive. New transactions are blocked.",
    "site_id": "<uuid>",
    "site_status": "inactive" | "archived"
  }
}
```

Fields are stable:
- `code`: machine-readable enum (`SITE_INACTIVE` or `SITE_ARCHIVED`)
- `message`: human-readable, includes site name
- `site_id`: UUID of the blocked site
- `site_status`: current status of the site

## Rollback Procedure
1. Set `FF_SITE_LIFECYCLE_V1` to `DISABLED` in `backend/feature_flags.py`
2. Backend hot-reloads in ~3 seconds
3. Verify: `PUT /api/sites/{id}/lifecycle` returns 400 "disabled"
4. Verify: write endpoints pass through (no guard)

## Known Exclusions
- `POST /api/work-programme/*` endpoints not yet guarded (not site-scoped in current schema)
- Closure checklist validation not implemented (Stage 2 scope)
- Frontend form-level warnings (site dropdown) not implemented (Stage 2 scope)
