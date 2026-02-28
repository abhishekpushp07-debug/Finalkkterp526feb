# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Completed Stages
| Stage | Description | Status |
|-------|-------------|--------|
| CS8-S2 to S8 | Backend KPIs (41 total, 6 stages) | FROZEN |
| CS8-S9 | Regression Pack (8/8 tests PASS) | FROZEN |
| FE-I1.1 to I3.3 | Frontend UI + Modal (3 stages) | DELIVERED |
| S-KPI1 | Schema Spec for 4 Pending KPIs (docs only) | DELIVERED |
| S-KPI2 | Write-path: retention_amount + security_deposit_amount + due_date auto-fill | DELIVERED |
| S-KPI3 | Backfill existing docs for new KPI schema fields | DELIVERED |
| **S-KPI4** | **KPI Compute Logic: 4 schema KPIs enabled (retention, deposit, overdue)** | **DELIVERED** |

## S-KPI4 Summary (2026-02-28)
- New flag: `FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1` (default OFF)
- 4 KPIs now compute real values when flag ON:
  - #31 retention_money = SUM(bills.retention_amount), excl site_transfer_bill
  - #34 security_deposit = SUM(parties.security_deposit_amount)
  - #35 overdue_bills_count = COUNT overdue bills (due_date < as_of, outstanding > 0)
  - #37 overdue_amount = SUM outstanding on overdue bills (shared $facet with #35)
- 3 new DB queries added (total 37 with all sections, under 50 budget)
- All 7 acceptance gates PASS
- Proofs: `/app/memory/company_insights/proofs/S_KPI4_*.{txt,json}`

## Flag Governance
- All 8 insight section flags: DISABLED
- All 3 S-KPI2 write-path flags: DISABLED
- S-KPI3 backfill flag: DISABLED
- S-KPI4 schema KPIs flag: DISABLED

## Next Tasks
- Awaiting user's next MASTER PROMPT
- LAST: CEO Performance Dashboard (P1)

## Known Issues
- None.
