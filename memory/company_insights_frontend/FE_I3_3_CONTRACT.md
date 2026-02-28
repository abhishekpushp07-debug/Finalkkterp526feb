# FE-I3.3 Contract — Breakdown Panel + Schema-Pending UX

## Scope
- Add BREAKDOWN section to KPI Detail Modal (below Filters)
- Enhance null/schema-pending UX with field-level notes and action hints
- No backend changes. No new dependencies. No charts/sparklines.

## Changes
| File | Change |
|------|--------|
| `frontend/src/pages/CompanyInsightsPage.js` | Added BREAKDOWN section in `KpiDetailModal`, enhanced null detection via `kpi.meta.source === 'schema_pending'`, added `schemaPendingNote` from `kpi.meta.note`, "vNext" action hint |

## Breakdown Logic
| Condition | Display |
|-----------|---------|
| `catalogEntry.drilldown` exists | "Drilldown available" card with source monospace + "Breakdown coming soon" |
| `catalogEntry.drilldown` is null | "Breakdown coming soon" (muted italic) |
| No data fetched | Pure display — zero API calls |

## Null/Schema-Pending UX
| Condition | Badge | Note | Hint |
|-----------|-------|------|------|
| `kpi.meta.source === 'schema_pending'` | "Pending schema" (amber) | `kpi.meta.note` (e.g. "bills lack retention_amount field") | "Will be enabled after schema update (vNext)" |
| `catalogEntry.formula_text` starts with "TBD" | "Pending schema" (amber) | TBD details from formula | "Will be enabled after schema update (vNext)" |
| value null, neither above | "Insufficient data" (grey) | — | — |

## KPIs Tested
| KPI | Type | Verified |
|-----|------|----------|
| #4 outstanding_payables | Has drilldown (bills_aggregate) | Breakdown section shows |
| #1 total_revenue | No drilldown | "Breakdown coming soon" |
| #31 retention_money | Null, schema_pending | Badge + note + hint |

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS — Breakdown section renders for drilldown KPIs + "coming soon" for others |
| G2 | PASS — Null KPIs #31 shows "Pending schema" badge with field note |
| G3 | PASS — Zero extra API calls |
| G4 | PASS — No regressions, console clean |
| G5 | PASS — PNG proofs saved |
