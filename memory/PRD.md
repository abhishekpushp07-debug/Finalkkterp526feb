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

### STEP 6: UI Shell Polish COMPLETE (2026-02-26)
- **Lazy-loaded recharts** via React.lazy DashboardCharts — 403KB recharts chunk deferred (Phase 2)
- **Route prefetch on idle** after login (Ledger, Payments, Bills via requestIdleCallback)
- **Sidebar hover prefetch** — hovering nav items triggers early chunk download
- **Memoized KPI cards** (React.memo) — reduced re-render storms
- **Enhanced gzip compression** via nginx (gzip_comp_level 6, all content types)
- **Named webpack chunks** (dashboard-charts, ledger, payments, bills) — better browser caching
- **Feature flags**: ui_shell_v2=ENABLED, kpi_cache=ENABLED
- **Bundle metrics**:
  - main.js: 163KB gzip (~140KB brotli) < 250KB budget
  - dashboard-charts: 2KB wrapper → recharts loads only when charts visible
  - KPI cards visible without waiting for 403KB recharts chunk
- **Testing: 14/14 backend + 100% frontend PASS**

## Test Reports
- iteration_52-53: Seed center + P0 gates
- iteration_54: STEP 1 Salary (17/17 PASS)
- iteration_55: STEP 2 Party fixing (10/10 PASS)
- iteration_56: STEP 3 Async exports (10/10 PASS)
- iteration_57: STEP 4 Verification UX (12/12 PASS)
- iteration_58: STEP 5 KPI Fast Path (14/14 PASS)
- iteration_59: STEP 6 UI Shell Polish (14/14 + 100% frontend PASS)

## Prioritized Backlog

### P1 — Customer Stability (ALL DONE)
- [x] STEP 1-4: Salary, Party, Exports, Verification

### P2 — Performance Polish (ALL DONE)
- [x] STEP 5: KPI Fast Path
- [x] STEP 6: UI Shell Polish
- [x] STEP 7 Prep: API Inventory & Classification (567 endpoints mapped)
- [ ] STEP 7: DB EXPLAIN + Indexes (partially done — compound indexes added in STEP 5)

### P3/P4 — Hardening & Operability
- [ ] STEP 7A/7B: ERP+App Isolation (canonical endpoint map ready)
- [ ] STEP 8: Reliability + Crash Proofing
- [ ] STEP 9: Release SOP documentation

### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
