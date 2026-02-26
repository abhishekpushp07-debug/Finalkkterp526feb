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
- **Root Cause 1:** Frontend SmartSelectors.js called wrong URL prefix for ALL smart endpoints (items, parties, suppliers, vehicles, units, rate). API variable was already `/api/masters`, but code had redundant `/masters/smart/` path. Fixed to `/smart/` since API includes prefix.
- **Root Cause 2:** Backend masters.py had `NameError: 're' not defined` in smart search functions. Fixed with `import re` at module level.
- **Impact:** ALL dropdown selectors in Bill/Challan/GRN forms were broken (404/500). Party/Item/Supplier dropdowns, rate auto-fill, vehicle search — ALL fixed.
- **Pagination verified:** 0 duplicates across 10 pages (500 IDs), stable sorting, party_type parity (519 = 510+5+3+1)
- **Testing: 10/10 PASS (100%)**
- Files fixed: SmartSelectors.js, BillFormPage.js, ChallanFormPage.js, GRNFormPage.js, masters.py

## Test Reports
- iteration_52: Seed center (11/11 PASS)
- iteration_53: P0 security+expenses+virtualization (15/15 PASS)
- iteration_54: P1.1 Salary module (17/17 PASS)
- iteration_55: P1.2 Party fetching (10/10 PASS)

## Prioritized Backlog

### P1 — Customer Stability
- [x] P1.1 Salary Module Fix
- [x] P1.2 Party Fetching Bug Fix
- [ ] P1.3 Export Endpoints (items/parties/ledger async)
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
- [ ] Health panel
- [ ] Backup/restore drill

### P5 — Growth (Last)
- [ ] Saved Filters/Views
- [ ] Impersonation "View as company"
- [ ] CEO Performance Dashboard
