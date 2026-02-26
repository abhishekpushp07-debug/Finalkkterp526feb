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
- managedAxios.js: Drop-in axios replacement routing through requestManager
- api.js: Centralized API layer fully migrated
- Route-change cancellation: Layout.js auto-cancels all page GET requests on navigation
- Auto-tagging: All GETs tagged with 'page' cancel group (zero per-component boilerplate)
- Debounce: All search inputs upgraded to ≥300ms (SmartSelectors 200→300ms, SearchableSelect 250→300ms)
- Telemetry: 200-event ring buffer for debugging (window.__rmStats())
- Proof artifacts: WEB6P_before_waterfall.png, WEB6P_after_waterfall.png, WEB6P_queue_logs.txt, WEB6P_summary.md
- **Testing: 15/15 PASS (iteration_62) — concurrency, cancellation, dedupe, navigation all verified**

### STEP 7A: Backend Isolation COMPLETE (2026-02-26)
- **Two runtime services** from same codebase:
  - erp-api (port 8001, SERVICE_ROLE=ERP_API, pool=20/5)
  - app-api (port 8002, SERVICE_ROLE=APP_API, pool=8/2)
- **Routing isolation**: nginx /app-api/* → 8002 with rewrite to /api/*
- **Client identity**: X-Client (erp/mobile), X-Service (erp-api/app-api), enhanced PERF logs
- **ERP-only enforcement**: 6 prefix guards (seed, checking, ceo, admin/backups, cache/flush, summary-rebuild) return 403 on app-api
- **Resource isolation**: Separate DB connection pools per service
- **Safety-net flag**: client_protect_v1=DISABLED (ready to enable)
- **Spike test**: ERP p95 unaffected during 10x app flood (0.004s vs 0.031s baseline)
- **Testing: 19/19 PASS**

## Test Reports
- iteration_52-53: Seed center + P0 gates
- iteration_54: STEP 1 Salary (17/17 PASS)
- iteration_55: STEP 2 Party fixing (10/10 PASS)
- iteration_56: STEP 3 Async exports (10/10 PASS)
- iteration_57: STEP 4 Verification UX (12/12 PASS)
- iteration_58: STEP 5 KPI Fast Path (14/14 PASS)
- iteration_59: STEP 6 UI Shell Polish (14/14 + 100% frontend PASS)
- iteration_60: STEP 7A Backend Isolation (19/19 PASS)
- iteration_61: WEB6P Web Frontend Request Polish (10/10 PASS)
- iteration_62: WEB6P Full Proof (15/15 PASS — concurrency, cancellation, debounce, navigation)

### STEP 8: DB Perf + Scalability COMPLETE (2026-02-26)
**TASK A — Perf Baseline:**
- 46 endpoints profiled, worst 10 identified, worst 5 targeted
**TASK B — Startup Index Removal:**
- Zero create_index on startup. All 65 indexes managed via idempotent migration script
**TASK C — EXPLAIN-Driven Optimization (Worst 5):**
- checking/pending: 20 queries → 8 (60% reduction), p50 44ms → 9ms (-80%)
- dashboard/analytics: 54+ queries → 10 (80% reduction), p50 159ms → 14ms (-91%)
- dashboard/recent-activity: 3 sequential → 3 parallel, p50 59ms → 3ms (-95%)
- parties: 2 sequential → 2 parallel, p50 84ms → 5ms (-94%)
- outstanding/receivables: 5 sequential → 5 parallel, p50 85ms → 6ms (-93%)
**TASK D — Read Replica (OFF by default):**
- Feature flag db_replica_reads=DISABLED, READ_REPLICA_URL env support
**TASK E — Flood Isolation:**
- Warm: ERP sub-60ms during 10-thread app flood (1114 requests in 12s)
**Gates:** G1-G4 all PASS. erp-api 25/25, app-api 14/15 (1 expected 403)

### STEP 9: Post-Deploy Speed + Stability COMPLETE (2026-02-26)
**TASK A — Cold Baseline:** 7 key endpoints profiled pre-optimization
**TASK B — Safe Warmup:** Auto-runs post-deploy, 20 endpoints, erp-api first, read-only, 845ms total
**TASK C — Asset Caching:** Cache-Control headers (masters 60s, KPI 10s), nginx config ready, 49% transfer reduction on reload
**TASK D — Readiness Gate:** /api/readyz (503→200 after warmup), /api/livez (always 200), file-based gate
**TASK E — After Proof:** Server-side p95: analytics 192→14ms (-93%), checking 236→14ms (-94%), KPI 164→23ms (-86%)
**Gates:** G1-G5 all PASS. erp-api 27/27, app-api 16/16

## Prioritized Backlog

### P1 — Customer Stability (ALL DONE)
- [x] STEP 1-4: Salary, Party, Exports, Verification

### P2 — Performance Polish (ALL DONE)
- [x] STEP 5: KPI Fast Path
- [x] STEP 6: UI Shell Polish
- [x] WEB6P: Web Frontend Request Polish (managed API client, concurrency limiter, dedupe)
- [x] STEP 7 Prep: API Inventory & Classification (567 endpoints mapped)
- [ ] STEP 7: DB EXPLAIN + Indexes (partially done — compound indexes added in STEP 5)

### P3/P4 — Hardening & Operability
- [x] STEP 7A: Backend Isolation (erp-api + app-api, two services)
- [x] STEP 8: DB Perf + Scalability (query optimization, index migration, replica prep, flood proof)
- [x] STEP 9: Post-Deploy Speed + Stability (warmup, caching, readiness gate)
- [ ] STEP 7B: App Isolation (mobile app frontend isolation)
- [ ] STEP 9: Release SOP documentation

### P5 — Growth (Last)
- [ ] STEP 10: CEO Performance Dashboard
