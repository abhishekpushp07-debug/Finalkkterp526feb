# FE-I3.1 Rollback — KPI Detail Modal Shell

## Rollback Steps
1. Revert `frontend/src/pages/CompanyInsightsPage.js` to pre-FE-I3.1 state
   - Git: `git checkout a250622a -- frontend/src/pages/CompanyInsightsPage.js`
   - Or use Emergent Platform "Rollback" feature to any checkpoint before FE-I3.1

## What Gets Removed
- `KpiDetailModal` component (Radix Dialog based)
- `ModalStyles` keyframe injection component
- `selectedKpi` state + `catalogMap` lookup
- `onCardClick` prop on `SectionBlock`, `MetallicKpiCard`, `InsightCard`
- Cards revert from `cursor: pointer` to `cursor: default`

## What Stays Unchanged
- All card rendering, themes, icons, tab logic
- API fetching (insights_v1 + registry_v1)
- Feature flag gating (?insights=1)
- Backend — zero changes made

## Risk: NONE
Modal is purely additive. Removal causes zero regressions.
