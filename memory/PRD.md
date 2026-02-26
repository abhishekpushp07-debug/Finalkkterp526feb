# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application. Multi-stage optimization plan with customer-ready gates.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)

## What's Been Implemented

### Stage 0–3 — Performance Foundation DONE
- Performance logging middleware, feature flags
- Virtualization Safe Mode (lists=OFF, ledger=ON)
- Cursor-based pagination for parties/items

### P0 Customer-Ready Gates ALL DONE
- Security Gate (admin-only seed endpoints + audit)
- Other Expenses (12 entries, totals verified)
- Virtualization Safe Mode (zero-crash, split flags)

### Golden Dataset Wizard v1 COMPLETE
- Phases A-M: Company, sites, items, parties, mappings, stock, challans, bills, payments, transfers, expenses, salary, bulk stress
- Login: company_code=0001, phone=9000000001

### STEP 1: Salary Module Fix COMPLETE
- **Testing: 17/17 PASS**

### STEP 2: Party Fetching Bug Fix COMPLETE
- **Testing: 10/10 PASS**

### STEP 3: Async Export System COMPLETE
- **Testing: 10/10 PASS**

### STEP 4: Operator Verification UX COMPLETE
- 30s timer, page session, checkbox, dedupe, audit
- **Testing: 12/12 PASS**

### STEP 5: KPI Fast Path COMPLETE
- Single /api/kpi/pack endpoint (3 calls → 1, N+1 → $group)
- Dues Summary N+1 fix (0.7s → 0.12s)
- 9 compound DB indexes
- **Testing: 14/14 PASS**

### WEB6P: Web Frontend Request Polish COMPLETE (2026-02-26)
- All 65+ frontend files migrated from raw axios to managed API client
- requestManager.js: Max 4 concurrent, FIFO queue, write priority, GET dedupe, cancel groups
- **Testing: 15/15 PASS**

### STEP 7A: Backend Isolation COMPLETE (2026-02-26)
- Two runtime services: erp-api (port 8001) + app-api (port 8002)
- Routing isolation, ERP-only enforcement, resource isolation
- **Testing: 19/19 PASS**

### STEP 8: DB Perf + Scalability COMPLETE (2026-02-26)
- EXPLAIN-driven optimization: 80-95% p95 reduction on 5 worst endpoints
- Idempotent index migration, read replica support (OFF by default)
- **Gates: G1-G4 all PASS**

### STEP 9: Post-Deploy Speed + Stability COMPLETE (2026-02-26)
- Auto-warmup, asset caching, readiness gate
- **Gates: G1-G5 all PASS**

### STEP 9+ (9A-9F): World-Best Backend/DB Stability COMPLETE (2026-02-26)
- **9.0 Security Patch:** Cache-Control public→private + Vary header ✅
- **9A Server Warm:** Pre-warm DB pool + WiredTiger + query plans on startup (33-53ms) ✅
- **9B Hot Cache:** In-process TTL cache, company-scoped, LRU, X-Cache header (DISABLED, ready) ✅
- **9C Pool Guardrails:** Statement timeouts + POOL_SLOW logging (DISABLED, ready) ✅
- **9D Release Gates:** 7-gate SOP + 4-level rollback playbook ✅
- **9E Observability:** /api/metrics endpoint + deploy markers ✅
- **9F Stage-6 Regression:** erp-api 26/26 PASS, app-api 26/26 PASS ✅

## Test Reports
- iteration_52-53: Seed center + P0 gates
- iteration_54-58: STEPs 1-5
- iteration_59-62: STEP 6, 7A, WEB6P
- S9F: Stage-6 regression (26/26 both services)

## Prioritized Backlog

### P1-P4 ALL DONE ✅

### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
- [ ] Verification Leaderboard (backlog)

### Known Issues
- lucide-react + react-window crash: "Safe Mode" workaround in place
