# FE-I3.1 Contract — KPI Detail Modal Shell (Open/Close + Structure)

## Scope
- Modal shell that opens on any KPI card click across all 3 tabs (Financial, Operational, Ad-Hoc)
- Close via 3 methods: X button, backdrop click, ESC key
- Placeholder content with correct KPI identity (key/label/id from registry)
- Background scroll locked when modal open, modal content scrolls independently
- No extra API calls — uses already-fetched registry + insights data

## Changes
| File | Change |
|------|--------|
| `frontend/src/pages/CompanyInsightsPage.js` | Added `KpiDetailModal` component, `ModalStyles`, `selectedKpi` state, `catalogMap` lookup, `onCardClick` prop threading through `SectionBlock` → `MetallicKpiCard` / `InsightCard` |

## Dependencies Added
- None. Uses existing `@radix-ui/react-dialog` (already in node_modules via shadcn).

## API Changes
- None. Zero backend changes.

## UI Structure (Locked)
```
Header: [Category chip + #ID]         [X close]
Title:  KPI Label (e.g., "Total Revenue")
Body:
  - WHAT IS THIS?     → registry.definition or placeholder
  - FORMULA           → registry.formula_text (monospace) or "—"
  - DATA SOURCE       → registry.compute_source or "—"
  - FILTERS APPLIED   → registry.filter_matrix keys or "—"
Footer: [Close button, full-width, themed]
```

## Data Flow
```
Card click → setSelectedKpi(kpi) → KpiDetailModal opens
             catalogMap[kpi.kpi_key] → catalogEntry for header/body content
             Zero API calls triggered
Close (X/ESC/backdrop/footer) → setSelectedKpi(null)
```

## Test Results
- G1: Open/Close via X + backdrop + ESC + footer button: PASS
- G2: Zero extra API calls when opening modal: PASS
- G3: Theme matches Insights aesthetic (rounded, clean typography, colored accents): PASS
- G4: Works in all 3 tabs (Financial, Operational, Ad-Hoc): PASS
- G5: PNG proofs saved: PASS

## Rollback
Revert `CompanyInsightsPage.js` to commit `a250622a` (pre-FE-I3.1 state).
