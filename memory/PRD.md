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

### COMPLETED: Ultimate 300-Question ERP Test (March 5, 2026)

**200K Seed:** `backend/tests/seed_200k.py` — 195,643 documents across all collections
(50K bills, 80K payments, 30K expenses, 5K receipts, 3K challans, 5K salary, 100 loans, 1K FD/BG, 2K other income, 3K roznamcha, 2K site transfers, 10K inventory)

**378 Tests — 100% Pass Rate (2m 15s):**

| Section | Tests | Coverage |
|---------|-------|----------|
| Server | 25 | Health, CORS, auth middleware, error handling, routing |
| Database | 25 | Schema, integrity, indexes, cascades, 150K+ threshold |
| Backend API | 328 | All 27 KPI drilldowns, 71 comprehensive reports, 13 simple reports, 15 WP reports, CRUD for bills/challans/payments/expenses/receipts/salary/loans/transfers/inventory/FD-BG/P2/outstanding/budget/market/WP/CEO/masters |
| Oracle Manual | 10 | DK sum, salary sum, bills excl transfers, payments excl dual-write, govt expense formula, overhead positive, GP formula, outstanding per party, no double-count salary, transfer P&L neutral |
| Cross-Module | 10 | FK integrity, KPI count, drilldown types, cashflow, supplier aggregate |

**Test files:**
- `backend/tests/ultimate_erp_300.py` — Main test suite
- `backend/tests/seed_200k.py` — 200K seed script
- `test_reports/ultimate_300_report.json` — Results summary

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
