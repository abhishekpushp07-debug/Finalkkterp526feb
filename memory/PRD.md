# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## MILESTONE: All 41 KPIs Backend Complete

## KPI Implementation Status (41/41 backend done)
| Section | KPIs | Stage | Flag | Real/Pending |
|---------|------|-------|------|--------------|
| financial_summary | #1-3 (3) | CS8-S2 | S1 | 3 real |
| financial_kpis | #4-13 (10) | CS8-S3 | S2 | 10 real |
| operational_summary | #14-21 (8) | CS8-S4 | O1 | 8 real |
| operational_kpis | #22-30 (9) | CS8-S6 | O2 | 8 real, 1 null (no bill_refs) |
| adhoc_summary | #31-35 (5) | CS8-S7 | A1 | 2 real, 3 schema-pending |
| adhoc_kpis | #36-41 (6) | CS8-S8 | A2 | 5 real, 1 schema-pending |

**Total: 37 real values, 4 schema-pending (null)**
Schema-pending: #31 retention_money, #34 security_deposit, #35 overdue_bills_count, #37 overdue_amount

## Query Budget
All 8 flags ON: 34/50 DB queries, ~49ms

## Completed Stages
| Stage | Description | Status |
|-------|-------------|--------|
| CS8-S2 | Financial Summary (3 KPIs) | FROZEN |
| CS8-S3 | Financial KPIs (10 KPIs) | FROZEN |
| CS8-S4 | Operational Summary (8 KPIs) | FROZEN |
| CS8-S5 | Catalog Freeze (41 KPIs) | FROZEN |
| CS8-S6 | Operational KPIs (9 KPIs) | PASS |
| CS8-S7 | Adhoc Summary (5 KPIs) | DELIVERED |
| CS8-S8 | Adhoc KPIs (6 KPIs) | DELIVERED |
| FE-I1.1 | UI Shell + Metallic Cards | FROZEN |
| FE-I2 | Hook UI to Backend API | DELIVERED |

## Next Stages
- Insights regression freeze
- FE-I3: KPI Detail Modal
- Schema additions for pending KPIs

## Known Issues
- Data inconsistency: kpi.py vs dashboard_widgets.py — DEFERRED
- lucide-react + react-window crash — DEFERRED
