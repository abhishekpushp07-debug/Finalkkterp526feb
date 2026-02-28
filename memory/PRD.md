# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Completed Stages
| Stage | Description | Status |
|-------|-------------|--------|
| CS8-S2→S8 | Backend KPIs (41 total, 6 stages) | FROZEN |
| CS8-S9 | Regression Pack (8/8 tests PASS) | FROZEN |
| FE-I1.1 | UI Shell + Metallic Cards | FROZEN |
| FE-I2 | Hook UI to Backend API | FROZEN |
| FE-I3.1 | Modal Shell (Open/Close) | DELIVERED |
| FE-I3.2 | Modal Real Content | DELIVERED |
| FE-I3.3 | Breakdown Panel + Null UX | DELIVERED |
| **S-KPI1** | **Schema Spec for 4 Pending KPIs** | **DELIVERED (docs only)** |

## S-KPI1 Key Discovery
- `bills.due_date` ALREADY EXISTS in schema (nullable, user-entered). Backend comment "bills lack due_date" is incorrect — field exists but unpopulated.
- Only 2 truly new fields needed: `bills.retention_amount` (float, default 0) + `parties.security_deposit_amount` (float, default 0)
- Overdue KPIs (#35, #37) need NO new bill fields — compute outstanding from `payments.bill_references`

## Flag Governance
All 8 insight flags: DISABLED

## Next Tasks
- S-KPI2: Add retention_amount to bill model + security_deposit_amount to party model (behind flags)
- S-KPI3: Update KPI logic for 4 pending KPIs
- LAST: CEO Performance Dashboard

## Known Issues
- None.
