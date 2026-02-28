# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## MILESTONE: Company Insights Feature FROZEN (CS8 Complete)

## Completed Stages
| Stage | Description | Status |
|-------|-------------|--------|
| CS8-S2 | Financial Summary (3 KPIs) | FROZEN |
| CS8-S3 | Financial KPIs (10 KPIs) | FROZEN |
| CS8-S4 | Operational Summary (8 KPIs) | FROZEN |
| CS8-S5 | Catalog Freeze (41 KPIs) | FROZEN |
| CS8-S6 | Operational KPIs (9 KPIs) | FROZEN |
| CS8-S7 | Adhoc Summary (5 KPIs) | FROZEN |
| CS8-S8 | Adhoc KPIs (6 KPIs) | FROZEN |
| FE-I1.1 | UI Shell + Metallic Cards | FROZEN |
| FE-I2 | Hook UI to Backend API | FROZEN |
| CS8-S9 | Regression Pack + Freeze (8/8 PASS) | FROZEN |
| FE-I3.1 | KPI Detail Modal Shell (Open/Close) | DELIVERED |
| **FE-I3.2** | **KPI Detail Modal Real Content** | **DELIVERED** |

## FE-I3.2 Summary (2026-02-28)
- Value display row: formatted value + unit, or "—" with contextual null badge
- WHAT IS THIS: registry definition (read-only)
- FORMULA: registry formula_text (monospace, copy-friendly, exact as stored)
- DATA SOURCE: friendly label (4 mappings) + raw compute_source
- FILTERS APPLIED: chips per filter_matrix key with Active/Ignored/N-A/TBD/Derived styling
- Null KPIs: "Not available (pending schema)" for TBD formulas, "Insufficient data" otherwise
- All 6 gates PASS

## Flag Governance
All 8 insight flags: DISABLED (post-regression default)

## Next Stages
- P0: FE-I3.3 — Breakdown Panel + Null/Schema-Pending UX
- P1: Schema additions for 4 pending KPIs
- LAST: CEO Performance Dashboard

## Known Issues
- None.
