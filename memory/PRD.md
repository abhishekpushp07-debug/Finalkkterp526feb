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

## Prioritized Backlog

### P1 (Important)
- Bills Module Audit

### P2 (Nice to Have)
- Site Lifecycle V1
- CEO Performance Dashboard

### COMPLETED: Ultimate Full-Coverage ERP Test (March 6, 2026)

**667 Tests — 100% Pass Rate (2m 30s) — 98.2% API Coverage:**

Built on top of the 300-test base, added comprehensive mutation test suite covering ALL HTTP methods:

| Suite | Tests | Coverage |
|-------|-------|----------|
| Base (ultimate_erp_300) | 378 | GET endpoints, Oracle manual calc, cross-module |
| Mutations (test_ultimate_erp_mutations) | 289 | POST/PUT/PATCH/DELETE + remaining GETs |

**HTTP Methods Tested:**
- GET: 435 routes | POST: 121 routes | PUT: 39 routes | PATCH: 18 routes | DELETE: 11 routes

**Backend Bugs Fixed During Testing:**
1. `payment_types.py`: DuplicateKeyError not caught → 500 (fixed: returns 409)
2. `salary_v2.py`: slip['gross'] KeyError → 500 (fixed: safe .get())
3. `salary_v2.py`: slip['payment_status'] KeyError in export → 500 (fixed: safe .get())
4. `salary_v2.py`: slip['month'], slip['staff_name'] KeyError in ledger → 500 (fixed: safe .get())
5. `reports_comprehensive.py`: projects/overview NoneType in sum → 500 (fixed: `or 0`)
6. `server.py`: timedelta NameError in snapshots/jobs → 500 (fixed: use alias `_td`)

**Test files:**
- `backend/tests/ultimate_erp_300.py` — Base test suite (378 tests)
- `backend/tests/test_ultimate_erp_mutations.py` — Mutations test suite (289 tests)
- `test_reports/iteration_85.json` — Results summary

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
