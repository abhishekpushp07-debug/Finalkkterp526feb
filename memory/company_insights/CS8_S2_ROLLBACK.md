# CS8-S2 Rollback Plan

## What Changed

| File | Change |
|------|--------|
| `backend/feature_flags.py` | +1 flag: FF_DASH_INSIGHTS_V1_REALDATA_S1 (DISABLED) |
| `backend/routers/company_insights.py` | Added `_compute_financial_summary()`, updated `insights_v1()` with sub-flag logic |

## 1-Step Rollback

**Flip `FF_DASH_INSIGHTS_V1_REALDATA_S1` to DISABLED** (already the default).
When OFF: insights_v1 returns all placeholders, 0 DB queries. No code removal needed.

## Files NOT Changed
- `backend/routers/dashboard_widgets.py` — ZERO changes (compute_partb_site_table untouched)
- `backend/server.py` — ZERO changes (router already registered in CS8-S1)
- Frontend — ZERO changes
- Dependencies — ZERO new deps
- .env files — ZERO changes
