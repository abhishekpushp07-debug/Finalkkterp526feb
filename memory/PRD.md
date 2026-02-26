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

### STEP 9+ (9A-9F): World-Best Backend/DB Stability COMPLETE (2026-02-26)
- **9.0 Security Patch:** Cache-Control public→private + Vary header ✅
- **9A Server Warm:** Pre-warm DB pool + WiredTiger + query plans (33-53ms) ✅
- **9B Hot Cache:** In-process TTL cache, company-scoped, LRU (DISABLED, ready) ✅
- **9C Pool Guardrails:** Statement timeouts + POOL_SLOW logging (DISABLED, ready) ✅
- **9D Release Gates:** 7-gate SOP + 4-level rollback playbook ✅
- **9E Observability:** /api/metrics + deploy markers (ENABLED) ✅
- **9F Stage-6 Regression:** erp-api 26/26 PASS, app-api 26/26 PASS ✅
- **All 19 required proof artifacts present under /app/memory/**

## Feature Flag States (STEP 9+)
| Flag | State | Phase |
|------|-------|-------|
| warmup_v1 | ENABLED | 9A |
| readiness_v1 | ENABLED | 9/9D |
| hot_cache_v1 | DISABLED | 9B |
| pool_guard_v1 | DISABLED | 9C |
| release_gates_v1 | DISABLED | 9D |
| observability_v1 | ENABLED | 9E |

## Prioritized Backlog
### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
- [ ] Verification Leaderboard (backlog)

### Known Issues
- lucide-react + react-window crash: "Safe Mode" workaround in place
