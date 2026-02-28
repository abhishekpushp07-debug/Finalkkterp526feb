# FE-I2 Contract — Hook UI to insights_v1 (Progressive Data Wiring)

## What Changed

### 1. CompanyInsightsPage.js — API Wiring
- Added `axios` import and API data fetching via `useEffect` on mount
- Fetches both `insights_v1` and `insights_registry_v1` endpoints using `Promise.allSettled`
- Loading skeletons shown while data loads
- Graceful error handling: falls back to shell with warning badge if APIs fail
- Real values rendered for 30/41 implemented KPIs
- Placeholder ("--") for 11 pending KPIs (adhoc sections)
- Registry labels used when available (display_name from catalog)

### 2. Value Formatting
- `formatValue()` helper: INR (₹ with Indian locale), %, days, count
- Tabular numerals for clean alignment

### 3. Metallic Card Color Refinement
- **REMOVED**: `matte_black` palette entirely
- **ADDED**: 3 new light metallic palettes: `champagne`, `lavender`, `peach`
- **UNIQUE per section**: Every metallic card in a section has a unique color
  - financial_summary (3): gold, rose_gold, chrome_blue
  - operational_summary (8): emerald, silver, chrome_blue, gold, rose_gold, champagne, lavender, peach
  - adhoc_summary (5): chrome_blue, silver, gold, lavender, rose_gold

### 4. DashboardPage.js — Early Insights Check
- Moved `showInsights` check BEFORE the loading skeleton
- Insights shell renders immediately on `?insights=1` without waiting for dashboard data

### 5. Section Status Badges
- "LIVE" (green) for sections with real data
- "COMING SOON" (amber) for placeholder sections
- "PARTIAL" for degraded sections
- Dynamic tab counts from API response

### 6. Footer
- Shows "v1 live · DB queries · perf_ms" when connected to API
- Falls back to "v1 shell · 0 DB queries · Static UI" otherwise

## Proof Artifacts
1. `/app/memory/company_insights_frontend/proofs/FE_I2_FINANCIAL_LIVE.png` — Financial tab with live data
2. `/app/memory/company_insights_frontend/proofs/FE_I2_OPERATIONAL_LIVE.png` — Operational tab with live data
3. `/app/memory/company_insights_frontend/proofs/FE_I2_ADHOC_COMING_SOON.png` — Ad-Hoc tab with placeholders

## Files Modified
- `frontend/src/pages/CompanyInsightsPage.js` — API wiring + metallic colors
- `frontend/src/pages/DashboardPage.js` — Early insights check

## Flags
All flags reset to DISABLED (governance default). Enable via feature_flags.py for testing.
