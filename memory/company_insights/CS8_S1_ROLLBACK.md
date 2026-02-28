# CS8-S1 Rollback Plan

## What Changed

| File | Change |
|------|--------|
| `backend/feature_flags.py` | +2 flags: FF_DASH_INSIGHTS_V1, FF_DASH_INSIGHTS_REGISTRY_V1 (both DISABLED) |
| `backend/routers/company_insights.py` | NEW file: Company Insights router with 2 endpoints |
| `backend/server.py` | +2 lines: import + include_router for company_insights |

## 1-Step Rollback

### Option A: Flag OFF (instant)
Both flags are already DISABLED by default. No action needed.

### Option B: Code Revert
```bash
rm /app/backend/routers/company_insights.py
# Remove the 2 flag entries from feature_flags.py
# Remove the 2 lines (import + include_router) from server.py
sudo supervisorctl restart backend
```

## Files NOT Changed
- `backend/routers/dashboard_widgets.py` — ZERO changes
- `compute_partb_site_table()` — ZERO changes
- All Current Status endpoints (v1/v2) — ZERO changes
- Frontend — ZERO changes
- Dependencies — ZERO new deps
- .env files — ZERO changes

## Verification After Rollback
1. `curl /api/dashboard/company-report/summary_v1` → same data as before
2. `curl /api/dashboard/company-insights/insights_v1` → 404 (endpoint removed)
3. No console errors, no frontend changes
