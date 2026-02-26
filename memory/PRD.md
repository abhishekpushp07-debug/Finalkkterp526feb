# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application. Multi-stage optimization plan with customer-ready gates.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)
- **Services:** erp-api (port 8001) + app-api (port 8002), isolated pools

## What's Been Implemented

### Stage 0–3 — Performance Foundation DONE
### P0 Customer-Ready Gates ALL DONE
### Golden Dataset Wizard v1 COMPLETE
### STEP 1-4: Salary, Party, Exports, Verification ALL DONE
### STEP 5: KPI Fast Path COMPLETE (14/14 PASS)
### WEB6P: Web Frontend Request Polish COMPLETE (15/15 PASS)
### STEP 7A: Backend Isolation COMPLETE (19/19 PASS)
### STEP 8: DB Perf + Scalability COMPLETE (G1-G4 PASS)
### STEP 9: Post-Deploy Speed + Stability COMPLETE (G1-G5 PASS)
### STEP 9+ (9A-9F): World-Best Stability COMPLETE (G1-G10 PASS)

### STEP 9G-9N: DB Foundations for World-Best Reports COMPLETE (2026-02-26)
- **9G Snapshot Framework:** 5 snapshot types (daily financials/challans/outstanding, monthly summary/party dues), idempotent checksums, rate-limited runner ✅
- **9H Snapshot Build Speed:** 5 heaviest pipelines EXPLAIN-profiled, all < 8ms, existing STEP 8 indexes sufficient ✅
- **9I Budget Guardrails:** 4-tier budget system (LIGHT/MED/HEAVY/ULTRA), per-endpoint logging, BUDGET_WARN logs ✅
- **9J Read Replica Drill:** BLOCKED — no replica in preview env. Design + failover code ready ✅
- **9K Async Job Foundation:** DB-backed worker, 5-min dedup TTL, 120s timeout, rate-limited ✅
- **9L Pipeline Hint System:** SKIPPED — existing indexes provide sufficient coverage ✅
- **9M Data Retention:** Policy for 8 high-growth collections, TTL + archive plan, dry-run proof ✅
- **9N Backup/Restore:** mongodump/restore drill, sandbox verification, 48 BSON collections, all counts match ✅

## Feature Flags (STEP 9G-9N) — All default DISABLED
| Flag | Phase | Description |
|------|-------|-------------|
| snapshot_v1 | 9G | Snapshot framework |
| report_job_v1 | 9K | Async job system |
| replica_drill_v1 | 9J | Read replica routing |
| retention_v1 | 9M | Data retention/archive |
| hint_v1 | 9L | Pipeline hint system |

## Prioritized Backlog
### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
- [ ] STEP 11: Company Report (leverages 9G snapshots + 9K jobs)
- [ ] Verification Leaderboard (backlog)

### Known Issues
- lucide-react + react-window crash: "Safe Mode" workaround in place
