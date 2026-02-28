# FE-I3.2 Rollback — KPI Detail Modal Real Content

## Rollback Steps
1. Revert `frontend/src/pages/CompanyInsightsPage.js` to FE-I3.1 state
   - Git: Compare FE_I3_1_DIFF.patch vs FE_I3_2_DIFF.patch to isolate FE-I3.2 changes
   - Or use Emergent Platform "Rollback" to any checkpoint after FE-I3.1 but before FE-I3.2

## What Gets Removed (FE-I3.2 additions only)
- `SOURCE_LABELS` constant (friendly compute_source mapping)
- `FILTER_CHIP_LABELS` constant
- `FilterChip` component
- `sectionHeadingStyle` / `sectionBodyStyle` shared style objects
- Value display row with null handling (badge logic)
- Friendly data source label with raw source below
- Filter chips with apply/ignore styling

## What Remains (FE-I3.1 shell)
- Modal open/close behavior (X/ESC/backdrop)
- Category chip + #ID header
- 4 section headings (placeholder content reverts)
- Footer close button

## Risk: LOW
Changes are purely display enhancements within existing modal shell.
