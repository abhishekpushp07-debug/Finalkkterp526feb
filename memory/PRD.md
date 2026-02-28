# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Completed Stages
| Stage | Description | Date | Status |
|-------|-------------|------|--------|
| CS8-S2 | Financial Summary Real Data (3 KPIs) | 2026-02-28 | FROZEN |
| CS8-S3 | Financial KPIs Real Data (10 KPIs) | 2026-02-28 | FROZEN |
| CS8-S4 | Operational Summary Real Data (8 KPIs) | 2026-02-28 | FROZEN |
| CS8-S5 | Catalog Freeze — 41-KPI Registry v1 | 2026-02-28 | FROZEN |
| CS8-S6 | Operational KPIs Real Data (9 KPIs #22-30) | 2026-02-28 | PASS |
| CS8-S7 | Adhoc Summary Real Data (5 KPIs #31-35) | 2026-02-28 | DELIVERED |
| FE-I1.1 | Icon Policy + Metallic Cards | 2026-02-28 | FROZEN |
| FE-I2 | Hook UI to insights_v1 API | 2026-02-28 | DELIVERED |

## KPI Implementation Status (35/41 backend done)
| Section | KPIs | Stage | Flag |
|---------|------|-------|------|
| financial_summary | #1-3 (3) | CS8-S2 | S1 |
| financial_kpis | #4-13 (10) | CS8-S3 | S2 |
| operational_summary | #14-21 (8) | CS8-S4 | O1 |
| operational_kpis | #22-30 (9) | CS8-S6 | O2 |
| adhoc_summary | #31-35 (5) | CS8-S7 | A1 (2 real, 3 schema-pending) |
| adhoc_kpis | #36-41 (6) | CS8-S8 TODO | A2 |

## Next Stages
- CS8-S8: Backend adhoc_kpis (#36-41) — 6 KPIs
- Insights regression freeze
- FE-I3: KPI Detail Modal

## Known Issues
- Data inconsistency: kpi.py vs dashboard_widgets.py — DEFERRED
- lucide-react + react-window crash — DEFERRED
- Schema-pending KPIs (#31, #34, #35): Need retention_amount, security_deposit, due_date fields
