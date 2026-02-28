# FE-R0: Rollback to Safe State

## Date: 2026-02-28

## What Was Reverted
The previous FAIL delivery merged FE-I1+FE-I2, enabled flags, and added a nav route.
All unsafe actions have been rolled back.

## Rollback Actions
| Action | File | What Changed |
|--------|------|-------------|
| A | `backend/feature_flags.py` | 5 flags reverted: ENABLED → DISABLED |
| B | `frontend/src/pages/DashboardPage.js` | Removed "Company Insights" KpiCard nav entry |
| C | `frontend/src/App.js` | Removed lazy import of CompanyInsightsPage |
| D | `frontend/src/App.js` | Removed Route path="company-insights" |

## Files NOT Touched (preserved for future FE-I1)
- `frontend/src/pages/CompanyInsightsPage.js` — kept but unreachable (no route, no import)
- `backend/routers/company_insights.py` — no changes; _CATALOG_V1 and _BASE_SPEC expansion preserved

## Acceptance Gates
| Gate | Description | Result |
|------|-------------|--------|
| R1 | All flags remain OFF by default | PASS |
| R2 | Dashboard UI identical to before | PASS |
| R3 | No extra Insights API calls on dashboard load | PASS |
| R4 | Console clean (no errors/warnings) | PASS |

## Artifacts
1. `/app/memory/company_insights_frontend/proofs/FE_R0_FLAGS_OFF.txt`
2. `/app/memory/company_insights_frontend/proofs/FE_R0_DASHBOARD_NOCHANGE.png`
3. `/app/memory/company_insights_frontend/proofs/FE_R0_NO_EXTRA_CALLS.txt`
4. `/app/memory/company_insights_frontend/proofs/FE_R0_CONSOLE_CLEAN.txt`
