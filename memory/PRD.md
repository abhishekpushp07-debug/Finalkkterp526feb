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

### P0 Customer-Ready Gates ALL DONE (2026-02-26)
- Security Gate (admin-only seed endpoints + audit)
- Other Expenses (12 entries, totals verified)
- Virtualization Safe Mode (zero-crash, split flags)

### Golden Dataset Wizard v1 COMPLETE
- Phases A-M: Company, sites, items, parties, mappings, stock, challans, bills, payments, transfers, expenses, salary, bulk stress
- Login: company_code=0001, phone=9000000001

### P1.1 Salary Module Fix COMPLETE (2026-02-26)
- Critical bug: missing @router.get("/staff") → 405→200
- Validations: negative net guard, duplicate payment (409), over-payment (400)
- CSV Export: `/api/salary-v2/export/salary-register`
- Golden dataset salary: 5 staff, 5 slips, 2 payments
- **Testing: 17/17 PASS**

### P1.2 Party Fetching Bug Fix COMPLETE (2026-02-26)
- **Root Cause 1:** Frontend SmartSelectors.js called wrong URL prefix
- **Root Cause 2:** Backend masters.py had `NameError: 're' not defined`
- **Impact:** ALL dropdown selectors fixed (party/item/supplier/vehicle/unit/rate)
- **Testing: 10/10 PASS**

### P1.3 Async Export System COMPLETE (2026-02-26)
- Job-based async exports: Items, Parties, Ledger, Bills, Payments
- Authorization + audit logging
- **Testing: 10/10 PASS**

### P1.4 Operator Verification UX COMPLETE (2026-02-26)
- **30-second minimum timer** before Verify/Reject enabled (was 45s)
- **Page session tracking**: close/reopen popup = timer continues; page refresh = timer resets (via page_session_id)
- **Confirmation checkbox**: "I confirm this entry matches the physical records" required before verify/reject
- **Rich popup**: site, party, operator name, item breakdown table, subtotal/grand total, remarks, attachments
- **Dedupe**: Converted challans filtered from queue + bills supersede source challans
- **Comprehensive audit logging**: verification_audit collection with request_id, operator_id, time_spent_seconds, block_reason
- **New endpoint**: GET /api/checking/audit for verification audit logs
- **Testing: 12/12 PASS (100%)**

## Test Reports
- iteration_52: Seed center (11/11 PASS)
- iteration_53: P0 security+expenses+virtualization (15/15 PASS)
- iteration_54: P1.1 Salary module (17/17 PASS)
- iteration_55: P1.2 Party fetching (10/10 PASS)
- iteration_56: P1.3 Async exports (10/10 PASS)
- iteration_57: P1.4 Operator Verification UX (12/12 PASS)

## Prioritized Backlog

### P1 — Customer Stability
- [x] P1.1 Salary Module Fix
- [x] P1.2 Party Fetching Bug Fix
- [x] P1.3 Export Endpoints (async)
- [x] P1.4 Operator Verify Popup UX (30s timer + checkbox + audit)

### P2 — Performance Polish
- [ ] STEP 5: KPI Fast Path (all KPI pages <2s p95)
- [ ] STEP 6: UI Shell Polish (lucide tree-shake + code splitting)
- [ ] STEP 7: DB EXPLAIN + Indexes

### P3 — Security + Compliance
- [ ] Session rotation + device login
- [ ] Audit logs (money-impact actions)
- [ ] Role-based access refinement

### P4 — Operability
- [ ] STEP 8: Reliability + Crash Proofing (error boundary + crash reporting)
- [ ] STEP 9: Release SOP documentation

### P5 — Growth (Last)
- [ ] Saved Filters/Views
- [ ] Impersonation "View as company"
- [ ] STEP 10: CEO Performance Dashboard
