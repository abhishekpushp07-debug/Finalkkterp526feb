# CS3 — Rollback Instructions

## 1-Line Rollback (Backend Flag)

In `backend/feature_flags.py`, set:
```python
"FF_DASH_CURRENT_STATUS_V1": ("DISABLED", ...)
```

**Effect:** Frontend `fetchData` tries `current_status_v1` → gets `{error: "DISABLED"}` →
automatically falls back to `summary_v1`. UI continues to work with identical data.
Labels still say "Current Status" but data comes from `summary_v1`.

## Full UI Rollback (Revert Labels)

To restore "Company Report" labels:

1. **DashboardPage.js line 322:**
   ```
   "Current Status" → "Company Report"
   "Site Summary · Drilldown" → "40-Point Analysis"
   ```

2. **CompanyReportPage.js:**
   - Header h1: "Current Status" → "Company Report"
   - Sub-header: "Site Summary · Drilldown" → "40-Point Analysis · Site Summary"

## Nuclear Rollback

Revert `CompanyReportPage.js` fetchData to use `detailed-analysis` endpoint.
This restores full Part-A + Part-B mode with original data source.
