# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application. Multi-stage optimization plan with customer-ready gates.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)
- **Services:** erp-api (port 8001) + app-api (port 8002), isolated pools

## What's Been Implemented

### Stage 0–7: Performance, Isolation, Polish ALL DONE
### STEP 8: DB Perf + Scalability COMPLETE (G1-G4 PASS)
### STEP 9: Post-Deploy Speed + Stability COMPLETE (G1-G5 PASS)
### STEP 9+ (9A-9F): World-Best Stability COMPLETE (G1-G10 PASS)
### STEP 9G-9N: DB Foundations for Reports COMPLETE (G1-G8 PASS)

### STEP 10A: Company Report v1 Backend COMPLETE (2026-02-27)
- **Contract:** `/api/report/company/v1/{summary|section/{id}|export}`
- **Summary:** Canonical totals + 7 section list, snapshot-first logic
- **Sections:** Progressive (cost_breakup, party_summary, site_comparison, monthly_trend, outstanding, expense_analysis, stock_overview)
- **Export:** Async job via 9K foundation, dedup within 5min TTL
- **Snapshot-first:** 80% latency reduction when snapshot_v1=ENABLED (3.5ms → 0.7ms)
- **Parity:** Identical filters_hash + totals on erp-api and app-api
- **Security:** private + Vary headers on all report endpoints
- **Stage-6:** erp-api 29/29 PASS, app-api 29/29 PASS

### Test Gates
| Gate | Status |
|------|--------|
| T1 Correctness parity (Golden dataset) | PASS |
| T2 Cross-service parity (erp-api vs app-api) | PASS |
| T3 Snapshot proof (snapshot_used=true, speedup) | PASS |
| T4 Job proof (export + dedup) | PASS |
| T5 Security (private + Vary headers) | PASS |
| T6 Stage-6 regression (29/29 both services) | PASS |

## Prioritized Backlog
### P5 — Growth
- [ ] STEP 10B: Company Report Frontend (Web ERP)
- [ ] STEP 11: Company Report world-best performance
- [ ] CEO Performance Dashboard
- [ ] Verification Leaderboard (backlog)

### Known Issues
- lucide-react + react-window crash: "Safe Mode" workaround in place
