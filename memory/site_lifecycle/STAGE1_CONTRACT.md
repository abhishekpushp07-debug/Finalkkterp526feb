# Stage 1 Contract — Sites Lifecycle V1

## Scope
Site lifecycle: active/inactive/archived with write-blocking on non-active sites.

## New Flag
`FF_SITE_LIFECYCLE_V1` (default DISABLED)

## Changes
| File | Change |
|------|--------|
| `backend/feature_flags.py` | New flag: FF_SITE_LIFECYCLE_V1 |
| `backend/routers/site_lifecycle.py` | NEW: guard_site_active() + PUT /{site_id}/lifecycle |
| `backend/server.py` | Updated get_sites: include_inactive/include_archived params; registered site_lifecycle_router |
| `backend/routers/transactions.py` | guard_site_active() added to: create_challan, create_bill, create_payment, create_expense, create_govt_receipt |
| `backend/routers/inventory.py` | guard_site_active() added to: create_grn, create_consumption, create_transfer, create_adjustment |
| `frontend/src/pages/ProjectsSitesPage.js` | Status badges (Active/Inactive/Archived), lifecycle controls in edit modal |
| `frontend/src/services/api.js` | getSites updated to accept params object |

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| PUT | /api/sites/{site_id}/lifecycle | Change site status (flag-gated) |
| GET | /api/sites?include_inactive=true&include_archived=true | Filtered site listing |

## Status Transitions
| From | Allowed To |
|------|-----------|
| active | inactive |
| inactive | active, archived |
| archived | inactive |

## OFFICE Invariant
Cannot deactivate or archive the Office site (is_office=true).

## Guard Behavior
- Flag OFF: no-op (ZERO impact)
- Flag ON + site active: pass
- Flag ON + site inactive: 409 SITE_INACTIVE
- Flag ON + site archived: 409 SITE_ARCHIVED
- ZERO extra DB queries (reuses already-fetched site doc)

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS — Flag OFF: zero behavior change |
| G2 | PASS — Flag ON: inactive blocks bill/payment/expense/challan with 409 |
| G3 | PASS — Historical reports/ledgers still show inactive site data |
| G4 | PASS — include_inactive param works, tenant-safe |
| G5 | PASS — Zero extra queries (guard reuses existing site fetch) |
| G6 | PASS — Rollback: flag OFF restores old behavior |
