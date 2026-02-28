# FE-I1 Rollback Playbook

## 1-Step Revert
To remove FE-I1 UI shell:

### Option A: Remove URL param gating (Recommended)
In `frontend/src/pages/DashboardPage.js`:
1. Remove `useSearchParams` import
2. Remove `CompanyInsightsShell` lazy import
3. Remove `showInsights` variable and conditional return block

Effect: `?insights=1` will be ignored. Dashboard always shows normal view.
CompanyInsightsPage.js remains on disk but unreachable (no route, no import elsewhere).

### Option B: Delete component
1. Do Option A
2. Delete `frontend/src/pages/CompanyInsightsPage.js`

## Impact Assessment
- Dashboard: ZERO impact when ?insights=1 not in URL
- Backend: ZERO impact (no backend touched)
- Other pages: ZERO impact
- No feature flags changed
