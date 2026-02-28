# FE-I3.2 Contract — KPI Detail Modal Real Content

## Scope
Populate modal sections with real data from `insights_registry_v1` catalog and `insights_v1` response.
No new API calls. No backend changes. Display-only.

## Changes
| File | Change |
|------|--------|
| `frontend/src/pages/CompanyInsightsPage.js` | Enhanced `KpiDetailModal` with: VALUE display row, friendly SOURCE_LABELS mapping, FilterChip component with apply/ignore/tbd/na/derived styling, null value handling with contextual badge, shared section heading/body styles |

## New Components
| Component | Purpose |
|-----------|---------|
| `FilterChip` | Renders a single filter chip with active (green) or muted styling |
| `SOURCE_LABELS` | Maps `compute_source` keys to human-friendly labels |

## Data Sources (no new fetches)
| Section | Source | Field |
|---------|--------|-------|
| WHAT IS THIS? | registry.catalog_v1[].definition | definition |
| FORMULA | registry.catalog_v1[].formula_text | formula_text (monospace, as-is) |
| DATA SOURCE | registry.catalog_v1[].compute_source | Mapped via SOURCE_LABELS + raw shown below |
| FILTERS APPLIED | registry.catalog_v1[].filter_matrix | Per-filter chips with apply/ignore/na/tbd/derived |
| Current Value | insights_v1 sections[].kpis[].value + unit | Displayed with theme color |

## Null Value Handling
| Condition | Display |
|-----------|---------|
| formula_text starts with "TBD" | "—" + "Not available (pending schema)" badge |
| value is null, formula exists | "—" + "Insufficient data" badge |
| value present | Formatted value + unit |

## Filter Chip Styles
| filter_matrix value | Display | Style |
|---------------------|---------|-------|
| apply | Active | Green chip, full opacity |
| ignore | Ignored | Muted grey, 0.7 opacity |
| na | N/A | Muted grey, 0.7 opacity |
| tbd | TBD | Muted grey, 0.7 opacity |
| derived | Derived | Muted grey, 0.7 opacity |

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS — 3 KPIs verified: Financial (#4), Operational (#14), Adhoc (#31) |
| G2 | PASS — formula_text matches registry exactly (see SAMPLE_KPI.json) |
| G3 | PASS — Filter chips reflect registry filter_matrix with muted ignored |
| G4 | PASS — Zero extra API calls on modal open/close |
| G5 | PASS — PNG proofs saved |
| G6 | PASS — No regressions, console clean |

## Rollback
Revert to FE-I3.1 state by restoring `KpiDetailModal` to its I3.1 placeholder version.
