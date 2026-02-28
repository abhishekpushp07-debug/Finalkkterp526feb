# CS8-S4 Rollback Plan

## What Changed
| File | Change |
|------|--------|
| `backend/feature_flags.py` | +1 flag: FF_DASH_INSIGHTS_V1_REALDATA_O1 (DISABLED) |
| `backend/routers/company_insights.py` | +`_build_operational_summary()`, updated shared Part-B trigger, updated sections builder, expanded registry kpi_catalog |

## 1-Step Rollback
**Flip `FF_DASH_INSIGHTS_V1_REALDATA_O1` to DISABLED** (already default).
When OFF: operational_summary returns all placeholders, 0 extra DB queries.

## Files NOT Changed
- `backend/routers/dashboard_widgets.py` — ZERO (compute_partb_site_table untouched)
- `backend/server.py` — ZERO
- Frontend — ZERO
- Dependencies — ZERO
