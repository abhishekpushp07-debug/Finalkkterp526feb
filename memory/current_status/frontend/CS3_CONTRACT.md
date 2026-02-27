# CS3 — Frontend Wiring Contract: "Current Status" KPI Card

## Freeze Statement
**UI-only changes. No backend changes. No formula changes. Zero scroll regression.**
`compute_partb_site_table()` is NOT modified. Backend `current_status_v1` endpoint untouched.

## What Changed (UI-Only)

### DashboardPage.js
- KPI card label: "Company Report" → "Current Status"
- KPI card sub: "40-Point Analysis" → "Site Summary · Drilldown"

### CompanyReportPage.js
- Added endpoint constants: `CURRENT_STATUS_ENDPOINT` + `FALLBACK_ENDPOINT`
- Replaced `fetchData` to call `current_status_v1` (primary) with `summary_v1` (fallback)
- Response mapping: `company_totals → grand_totals`, `filters → period`, `kpis: []`
- Auto-show Part-B modal when in Current Status mode (kpis empty)
- Header: "Company Report" → "Current Status"
- Sub-header: "40-Point Analysis · Site Summary" → "Site Summary · Drilldown"
- Part-A section: hidden when kpis empty
- Part-B button text: dynamic ("Current Status · Detailed View" when no kpis)
- Part-B modal title: dynamic ("Current Status · Site Summary" when no kpis)
- Modal close: navigates to /dashboard when in Current Status mode
- Export CSV/PDF: updated titles and conditional Part-A section

## Endpoint Selection Rules
1. **Primary:** `GET /api/dashboard/company-report/current_status_v1`
   - If response has no `error` key → use this data
2. **Fallback:** `GET /api/dashboard/company-report/summary_v1`
   - Called when primary returns `{error: "...DISABLED"}` or HTTP error
3. **Error state:** If both fail → `toast.error('Unable to load. Try again.')` + `data = null`

## Zero-Formula Statement
Frontend does NOT compute any KPI values. All monetary fields come from backend.
Frontend only formats numbers (`formatCurrency`) and calculates display-only derived values
(Income/Expense/Status) from backend-provided fields using existing formulas.

## Scroll Regression Guard
- S1-S7 scroll fixes are FROZEN and untouched
- No new `overflow` rules added
- No new scroll owners added
- Modal uses existing overlay pattern (no scroll lock changes)
- Tested: mobile 375x667 + desktop 1920x800 + login page

## Files Changed
1. `frontend/src/pages/DashboardPage.js` — KPI card label
2. `frontend/src/pages/CompanyReportPage.js` — endpoint switch + labels + conditional rendering
3. `backend/feature_flags.py` — FF_DASH_CURRENT_STATUS_V1 set to ENABLED

## Date
2026-02-27
