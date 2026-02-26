# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application. Multi-stage optimization plan with customer-ready gates.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)

## What's Been Implemented

### Stage 0 — Baseline & Bottleneck Mapping DONE
- Performance logging middleware, feature flags

### Stage 2 — Table Virtualization DONE (Safe Mode)
- `perf_v2_virtualize_tables_lists=DISABLED`, `perf_v2_virtualize_tables_ledger=ENABLED`
- VirtualErrorBoundary auto-fallback

### Stage 3 — API Pagination ACCEPTED
- Cursor-based pagination for parties/items

### P0 Customer-Ready Gates ALL DONE (2026-02-26)
- **Security Gate:** Seed endpoints admin-only + audit logged
- **Other Expenses:** 12 deterministic entries (A1=23200, A2=17050, total=40250)
- **Virtualization Safe Mode:** Zero-crash, split flags

### Golden Dataset Wizard v1 COMPLETE
- Phases A-M: Company, sites, items, parties, mappings, stock, challans, bills, payments, transfers, expenses, bulk stress, salary
- Login: company_code=0001, phone=9000000001

### P1.1 Salary Module Fix COMPLETE (2026-02-26)
- **Critical Bug Fixed:** Missing `@router.get("/staff")` decorator (405→200)
- **Negative Net Guard:** Block if deductions > gross
- **Duplicate Payment Prevention:** 409 if same slip+amount within 2min
- **Over-Payment Prevention:** 400 if amount > balance
- **CSV Export:** `/api/salary-v2/export/salary-register` with totals
- **Golden Dataset Salary:** 5 staff, 5 slips (PF/ESI deductions), 2 payments (full+partial)
- **Calculations verified:**
  - Rajesh (PF+ESI): net=21,812.50
  - Mohan (PF): net=15,840
  - Suresh (daily, no deductions): net=15,600
  - Priya (PF+ESI): net=19,195
  - Amit (no deductions): net=20,000
- **Testing: 17/17 PASS (100%)**

## Test Reports
- iteration_52: Seed center initial (11/11 PASS)
- iteration_53: P0 security+expenses+virtualization (15/15 PASS)
- iteration_54: P1.1 Salary module fix (17/17 PASS)

## Prioritized Backlog

### P1 — Customer Stability
- [x] P1.1 Salary Module Fix
- [ ] P1.2 Party Fetching Bug
- [ ] P1.3 Export Endpoints (items/parties/ledger)
- [ ] P1.4 Operator Verify Popup UX (30s timer)

### P2 — Performance Polish
- [ ] Stage 1 UI Shell (lucide tree-shake + code splitting)
- [ ] Stage 4 DB EXPLAIN + Indexes
- [ ] Stage 5 Caching & Aggregation

### P3 — Security + Compliance
- [ ] Session rotation + device login
- [ ] Audit logs (money-impact actions)
- [ ] Role-based access refinement

### P4 — Operability
- [ ] Error boundary + crash reporting
- [ ] Health panel (endpoint p95 + error rate)
- [ ] Backup/restore drill

### P5 — Growth (Last)
- [ ] Saved Filters/Views
- [ ] Impersonation "View as company"
- [ ] CEO Performance Dashboard (perf_dashboard_ceo flag)
