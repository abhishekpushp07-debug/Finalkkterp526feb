# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a "world-best" ERP application for government contractors. Features include multi-module financial management (Bills, Payments, Salary, Loans, Expenses, Govt Receipts), site-level tracking, and comprehensive reporting dashboards.

## Core Business Rules (User-Defined, Immutable)
1. **Site Transfers**: Don't affect company profit. Only affect site-level status.
2. **Profit from Net Revenue**: Profit = Effective Revenue (Gross - Retention) - Expenses. Govt deductions (TDS+GST+Other) are in Other Cost.
3. **Govt Expense**: TDS + GST + Other deductions = permanent expenses. Retention = receivable (excluded from expenses).
4. **Cascade Effect**: Govt Expense → Other Cost → overhead → Total Expense → Profit.
5. **No Double-Counting**: Dual-write payments excluded via `source_module` filter.
6. **Every Entry on a Site**: No orphan entries.

## Architecture
- **Backend**: FastAPI + MongoDB
- **Frontend**: React + Shadcn UI
- **Canonical Logic**: `oracle.py`
- **Reporting**: `reports_simple.py` (41 KPIs)
- **Drilldowns**: 27 dedicated modal components + 7 legacy modals = 34 total KPI drilldowns

## What's Been Implemented

### Phase 1-4: Core ERP (Previous Sessions)
- Auth, Company/Site/Party management, Bills, Payments, Expenses, Govt Receipts
- Salary V2, Loans V2, Site Transfers V2, FD/BG, P2 Deals, Other Income, Materials, Work Programme

### Phase 5: Data Integrity & Unification
- Dual-write pattern, Oracle.py canonical source, Double-counting fix

### Phase 6: Business Rules Implementation (March 5, 2026)
- Govt Expense (TDS+GST+Other) → Other Cost
- Profit from Effective Revenue = Gross - Retention
- D5 Cashflow salary fix
- Testing: 16/16 passed

### Phase 7: Dedicated KPI Drilldown Modals (March 5, 2026)
**Built 27 dedicated modal components, each with unique personality:**

| File | Modals | Theme |
|------|--------|-------|
| `RevenueModals.js` | RevenueGrossModal, RevenueRetentionModal, RevenueNetModal, RevenueDeductionModal (×3 variants) | Green/Amber/Blue receipt-book style |
| `CostModals.js` | CostDKModal, CostWalletModal, CostSalaryModal, CostP2Modal, CostOtherModal, CostTotalModal | Orange/Teal/Purple/Gold/Red expense-book style with category-colored cards |
| `ProfitModals.js` | ProfitGrossModal, ProfitGrossPctModal, ProfitNetModal, ProfitNetPctModal | Amber P&L with PROFIT/LOSS tags and margin bars |
| `PaymentDuesModals.js` | PaymentByTypeModal, PaymentAllModal, DuesByTypeModal | Cyan/Red ledger style |
| `FinanceModals.js` | FinanceFDModal, FinanceBGModal, FinanceInterestModal | Blue portfolio cards with maturity tracking |
| `MiscModals.js` | AnalysisBillPctModal, IncomeTotalModal, IncomeBySourceModal, MaterialRatesModal | Teal efficiency bars / Green income / Slate rate book |

**Shared infrastructure:**
- `DrilldownShared.js` — Utilities (fmt, StatusTag, ModalShell, GroupAccordion, DrillPanel, ExportBar, GrandTotalCards, useKpiDrilldown hook)
- `DrilldownRegistry.js` — Maps 27 drilldown_type strings → dedicated modal components
- Each modal features: unique gradient, icon, header, grand total banner, date/search/site filters, PDF+Excel export, expandable groups, status tags, row drill panel, reconciliation footer

**Bug Fix (March 5, 2026):** Date query mismatch — datetime objects vs string dates in MongoDB. Fixed to pass string dates ("YYYY-MM-DD") in all 27 drilldown handlers.

**Cleanup:** Deleted obsolete `UniversalDrilldownModal.js`

**Testing:** Backend 100% (35/35), Frontend 100% — iteration_84

### COMPLETED: Comprehensive Frontend Testing (March 5, 2026)

**116 frontend tests executed — 100% PASS**

| Batch | Tests | Passed |
|-------|-------|--------|
| Login & Dashboard | 15 | 15 |
| Core Modules (Bills, Payments, Expenses, Challans, Receipts) | 15 | 15 |
| Settings Pages (Parties, Items, Banks, Users, Designations, Sites) | 10 | 10 |
| Finance Pages (Loans, FD, BG, Other Income/Expenses) | 8 | 8 |
| Reports Modules | 9 | 9 |
| Specialized Pages (P2, Roznamcha, Transfers, WP, Audit) | 9 | 9 |
| Form Pages (Bill, Payment, Expense, Challan, Receipt) | 7 | 7 |
| Reports/Salary/Inventory | 14 | 14 |
| Mobile Responsiveness | 9 | 9 |
| Retest (previously missing testids) | 15 | 15 |
| **Total** | **116** | **116** |

**Added data-testid to 10 pages:** Budget, Banks, Users, Designations, Projects/Sites, Bill Form, Payment Form, Expense Form, Challan Form, Receipt Form.

**Test Reports:** `/app/test_reports/iteration_87.json`, `/app/test_reports/iteration_88.json`

### COMPLETED: Dashboard KPI Business Logic Verification & Bug Fix (March 5, 2026)

**Verification Scope:** 64 checks across 5 sections — 61 PASS, 0 FAIL, 0 BUG, 1 WARN, 2 INFO

| Section | Checks | Result |
|---------|--------|--------|
| Current Status (Part-B summary_v1) | 11 | 11/11 PASS |
| Insights v1 (41 KPIs) | 37 | 37/37 PASS |
| KPI Pack | 8 | 8/8 PASS |
| Formula Consistency | 3 | 3/3 PASS |
| Business Rules | 1 | 1/1 PASS |

**2 Bugs Found & Fixed:**
1. `avg_bill_value` — Data source mixing: Part-B numerator (active sites) / own-query denominator (ALL sites). Fixed to use consistent ALL-bills scope.
2. `outstanding_receivables` vs `outstanding_payables` — Scope inconsistency: payables used ALL bills, receivables used Part-B (active sites only). Fixed: receivables now queries ALL bills (excl transfers) - ALL receipts.

**Files Modified:** `backend/routers/company_insights.py` (lines 676-740)
**Test files:** `backend/tests/test_business_logic_v2.py`, `backend/tests/test_business_logic.py`
**Report:** `/app/test_reports/business_logic_v2.json`
**Regression:** 287 passed, 0 failed (test_ultimate_erp_mutations.py)

## Prioritized Backlog

### P1 (Important)
- Bills Module Audit

### P2 (Nice to Have)
- Site Lifecycle V1
- CEO Performance Dashboard

### COMPLETED: Ultimate Full-Coverage ERP Test (March 6, 2026)

**778 Tests — 100% Pass Rate — 100.0% API Coverage (624/624 routes):**

| Suite | Tests | Coverage |
|-------|-------|----------|
| Base (ultimate_erp_300) | 378 | GET endpoints, Oracle manual calc, cross-module, server health |
| Mutations (test_ultimate_erp_mutations) | 289 | POST/PUT/PATCH/DELETE + remaining GETs |
| Schema (test_ultimate_erp_schema) | 113 | 100% route coverage, response schema validation, ObjectId leak detection |

**HTTP Methods Tested:**
- GET: 435 | POST: 121 | PUT: 39 | PATCH: 18 | DELETE: 11

**Schema Validation:**
- Auth, Bills, Payments, Expenses, Challans, Receipts, Sites, Parties, Items, Loans, Salary, FD/BG, P2, Roznamcha
- 27 KPI drilldown types structure validated
- 23 endpoints bulk-scanned for MongoDB _id leaks
- Numeric integrity verified (no null amounts in financial records)

**Backend Bugs Fixed:**
1. payment_types.py: DuplicateKeyError → 409
2. salary_v2.py: 4 KeyError bugs (gross, payment_status, month, staff_name)
3. reports_comprehensive.py: NoneType in projects/overview sum
4. server.py: timedelta NameError in snapshots/jobs

**Test files:**
- `backend/tests/ultimate_erp_300.py`
- `backend/tests/test_ultimate_erp_mutations.py`
- `backend/tests/test_ultimate_erp_schema.py`
- `backend/tests/conftest.py` (shared fixtures)

## Key Files
- `backend/routers/kpi_drilldown.py` — Universal drilldown endpoint (27 handlers)
- `backend/routers/reports_simple.py` — 41 KPIs with drilldown_type assignments
- `backend/services/oracle.py` — Canonical financial logic
- `frontend/src/components/DrilldownShared.js` — Shared modal utilities
- `frontend/src/components/DrilldownRegistry.js` — Type→Component mapping
- `frontend/src/components/{Revenue,Cost,Profit,PaymentDues,Finance,Misc}Modals.js` — Dedicated modals
- `frontend/src/components/KpiDrilldownModals.js` — Legacy modals (Supplier, Party, etc.)
- `frontend/src/pages/CompanyInsightsPage.js` — Insights page with modal routing

## Test Credentials
- Golden Company: Code=0001, Phone=9000000001
