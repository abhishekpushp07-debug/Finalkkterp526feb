# CS5-S6 Rollback Plan

## One-Step Revert

```bash
# From /app root:
git diff 1c338a35..eabb42a7 -- frontend/src/components/debug/DebugSpecPanel.js | git apply -R
```

Or manually revert the specific additions:

## Files Touched

| File | What was added | How to revert |
|---|---|---|
| `frontend/src/components/debug/DebugSpecPanel.js` | `buildRenderPlan()` function (lines 119-151) | Remove lines 119-175 |
| `frontend/src/components/debug/DebugSpecPanel.js` | `diffRenderPlans()` function (lines 153-175) | (included above) |
| `frontend/src/components/debug/DebugSpecPanel.js` | Shadow state: `shadowSpecB`, `shadowResult` (lines 346-347) | Remove these 2 useState lines |
| `frontend/src/components/debug/DebugSpecPanel.js` | `handleShadowDiff()` handler (lines 423-434) | Remove handler function |
| `frontend/src/components/debug/DebugSpecPanel.js` | Section F JSX — Shadow Compare Mode (lines 617-641) | Remove JSX block |
| `frontend/src/components/debug/DebugSpecPanel.js` | `ShadowDiffReport` component + `SDR` styles (lines 676-748) | Remove component + styles |

## Files NOT Touched
- `frontend/src/pages/CompanyReportPage.js` — No changes in CS5-S6
- `backend/` — No backend changes
- `package.json` — No new dependencies
- `.env` files — No changes

## Impact of Rollback
- Shadow Compare section (F) disappears from debug panel
- All other debug sections (A-E) remain functional
- Production UI: ZERO impact (debug-only feature, lazy-loaded)

## Verification After Rollback
1. Navigate to `/company-report` → normal UI, no changes
2. Navigate to `/company-report?debugSpec=1` → sections A-E visible, section F gone
3. No console errors
