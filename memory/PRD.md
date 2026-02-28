# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Completed Stages
| Stage | Description | Status |
|-------|-------------|--------|
| CS8-S2 to S8 | Backend KPIs (41 total, 6 stages) | FROZEN |
| CS8-S9 | Regression Pack (8/8 tests PASS) | FROZEN |
| FE-I1.1 to I3.3 | Frontend UI + Modal (3 stages) | DELIVERED |
| S-KPI1 | Schema Spec for 4 Pending KPIs | DELIVERED |
| S-KPI2 | Write-path for new schema fields | DELIVERED |
| S-KPI3 | Backfill existing docs | DELIVERED |
| S-KPI4 | KPI Compute Logic: 4 schema KPIs | DELIVERED |
| S-KPI5 | Regression Pack + Final Freeze (T1-T6 PASS) | FROZEN |
| **SITE-L V1 Stage 1** | **Sites Lifecycle: active/inactive/archived** | **DELIVERED (USER VERIFICATION PENDING)** |

## Site Lifecycle V1 — Stage 1 (2026-02-28)
- Flag: `FF_SITE_LIFECYCLE_V1` (default DISABLED)
- Status transitions: active->inactive->active/archived, archived->inactive
- Write guard on 9 endpoints (bills, payments, expenses, challans, inventory x4, govt_receipt)
- ZERO extra DB queries (guard reuses existing site fetch)
- Frontend: status badges + lifecycle controls in edit modal
- include_inactive/include_archived params on GET /api/sites
- OFFICE invariant: cannot deactivate/archive office site
- All 6 acceptance gates PASS

## Flag Governance
All flags: DISABLED (default OFF)

## Next Tasks
- Awaiting user PASS/FAIL for Stage 1
- Stage 2 (if PASS): Closure checklist, archived mode, frontend form warnings
- CEO Performance Dashboard (P1 backlog)

## Known Issues
- None.
