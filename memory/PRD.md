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
- Critical bug: missing @router.get("/staff") → 405→200
- Validations: negative net guard, duplicate payment (409), over-payment (400)
- CSV Export: /api/salary-v2/export/salary-register
- **Testing: 17/17 PASS**

### STEP 2: Party Fetching Bug Fix COMPLETE
- Root Cause 1: Frontend SmartSelectors.js wrong URL prefix
- Root Cause 2: Backend masters.py NameError: 're' not defined
- **Testing: 10/10 PASS**

### STEP 3: Async Export System COMPLETE
- Job-based async exports: Items, Parties, Ledger, Bills, Payments
- **Testing: 10/10 PASS**

### STEP 4: Operator Verification UX COMPLETE (2026-02-26)
- 30-second minimum timer, page session tracking
- Confirmation checkbox, rich popup, dedupe, audit logging
- **Testing: 12/12 PASS**

### STEP 5: KPI Fast Path COMPLETE (2026-02-26)
- **Single KPI Pack endpoint** (/api/kpi/pack) replaces 3 separate dashboard API calls
  - Stats + Activity + Analytics + Charts in ONE call
  - N+1 per-site/per-month queries → $group aggregations (~25 queries vs 60+)
  - Response time: ~150ms (was 0.4s sequential / 0.175s parallel)
- **Dues Summary N+1 fix**: 2 queries total instead of 2×N per party (0.7s → 0.12s, 5.8x faster)
- **Compound DB indexes**: 9 indexes on date+company+site and company+checked_status
- **Feature flags**: kpi_fast_path=ENABLED, kpi_cache=DISABLED
- **All endpoints under 200ms p95**, well within 2s target
- **Testing: 14/14 PASS**

## Test Reports
- iteration_52: Seed center (11/11 PASS)
- iteration_53: P0 security+expenses+virtualization (15/15 PASS)
- iteration_54: STEP 1 Salary module (17/17 PASS)
- iteration_55: STEP 2 Party fetching (10/10 PASS)
- iteration_56: STEP 3 Async exports (10/10 PASS)
- iteration_57: STEP 4 Operator Verification UX (12/12 PASS)
- iteration_58: STEP 5 KPI Fast Path (14/14 PASS)

## Prioritized Backlog

### P1 — Customer Stability
- [x] STEP 1: Salary Module Fix
- [x] STEP 2: Party Fetching Bug Fix
- [x] STEP 3: Export Endpoints (async)
- [x] STEP 4: Operator Verify Popup UX

### P2 — Performance Polish
- [x] STEP 5: KPI Fast Path (all KPI pages <200ms)
- [ ] STEP 6: UI Shell Polish (lucide tree-shake + code splitting)
- [ ] STEP 7: DB EXPLAIN + Indexes

### P3/P4 — Hardening & Operability
- [ ] STEP 8: Reliability + Crash Proofing
- [ ] STEP 9: Release SOP documentation

### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
