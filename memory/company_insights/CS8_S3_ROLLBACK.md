# CS8-S3 Rollback Plan

## What Changed

| File | Change |
|------|--------|
| `backend/feature_flags.py` | +1 flag: FF_DASH_INSIGHTS_V1_REALDATA_S2 (DISABLED) |
| `backend/routers/company_insights.py` | Refactored shared Part-B call, added `_build_financial_kpis()`, updated `insights_v1()`, expanded registry kpi_catalog to 10 financial_kpis |

## 1-Step Rollback

**Flip `FF_DASH_INSIGHTS_V1_REALDATA_S2` to DISABLED** (already the default).
When OFF: financial_kpis returns all placeholders, 0 extra DB queries.

## Files NOT Changed
- `backend/routers/dashboard_widgets.py` — ZERO changes (compute_partb_site_table untouched)
- `backend/server.py` — ZERO changes
- Frontend — ZERO changes
- Dependencies — ZERO new deps
