# CS6-S1 Rollback Plan

## What Changed

| File | Change |
|------|--------|
| `backend/feature_flags.py` | Added 2 flags: FF_DASH_CURRENT_STATUS_V2, FF_DASH_CURRENT_STATUS_CONTRACT_V2 (both DISABLED) |
| `backend/routers/dashboard_widgets.py` | Added v2 skeleton endpoint + v2 contract registry endpoint (appended at end of file) |

## 1-Step Rollback

### Option A: Flag OFF (instant, no restart needed if flags are runtime-checked)
Both flags are already DISABLED by default. No action needed.

### Option B: Code Revert
```bash
# Apply the reverse patch:
cd /app && git diff HEAD~2..HEAD -- backend/feature_flags.py backend/routers/dashboard_widgets.py | git apply -R
sudo supervisorctl restart backend
```

### Option C: Manual Removal
1. Remove the 2 flag entries from `feature_flags.py`
2. Remove everything after line 728 in `dashboard_widgets.py` (CS6 section)
3. Restart backend: `sudo supervisorctl restart backend`

## Files NOT Changed
- `compute_partb_site_table()` — UNCHANGED (hash verified)
- `summary_v1` endpoint — UNCHANGED (hash verified)
- `current_status_v1` endpoint — UNCHANGED (hash verified)
- `current_status_contract_v1` — UNCHANGED
- `current_status_registry_v1` — UNCHANGED
- Frontend — ZERO changes
- Dependencies — ZERO new deps
- .env files — ZERO changes

## Verification After Rollback
1. `curl /api/dashboard/company-report/summary_v1` → same data as before
2. `curl /api/dashboard/company-report/current_status_v2` → 404 (endpoint removed)
3. No console errors, no frontend changes
