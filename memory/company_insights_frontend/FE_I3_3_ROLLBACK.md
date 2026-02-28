# FE-I3.3 Rollback — Breakdown Panel + Schema-Pending UX

## Rollback Steps
1. Revert `frontend/src/pages/CompanyInsightsPage.js` to FE-I3.2 state
   - Compare FE_I3_2_DIFF.patch vs FE_I3_3_DIFF.patch to isolate I3.3-only changes
   - Or use Emergent Platform "Rollback" to checkpoint after FE-I3.2 delivery

## What Gets Removed (FE-I3.3 additions only)
- BREAKDOWN section (drilldown card + "coming soon" text)
- `hasDrilldown` variable
- `schemaPendingNote` variable + `kpi.meta.source/note` usage
- Schema hint block (`kpi-modal-schema-hint`)
- Enhanced null badge styling (amber vs grey differentiation)

## What Remains (FE-I3.2 state)
- Value display with basic null badge ("Not available (pending schema)")
- WHAT IS THIS / FORMULA / DATA SOURCE / FILTERS sections
- FilterChip component + SOURCE_LABELS mapping
- Modal shell (open/close/ESC/backdrop)

## Risk: LOW
Purely additive display section. No data flow changes.
