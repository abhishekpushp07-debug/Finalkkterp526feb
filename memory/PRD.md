# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a "world-best" ERP application for government contractors. Features include multi-module financial management (Bills, Payments, Salary, Loans, Expenses, Govt Receipts), site-level tracking, and comprehensive reporting dashboards.

## Core Business Rules (User-Defined, Immutable)
1. **Site Transfers**: Don't affect company profit. Only affect site-level status (receiving = expense, sending = income).
2. **Profit from Net Revenue**: Profit always calculated from Effective Revenue (Gross - Retention). Govt deductions (TDS+GST+Other) are now in Other Cost.
3. **Govt Expense**: TDS + GST + Other deductions from Gross Receipt are permanent expenses ("Govt Expense"). Retention is a receivable (money will come back) — excluded from expenses.
4. **Cascade Effect**: Adding Govt Expense to Other Cost cascades to overhead, Total Expense, and all Profit KPIs.
5. **No Double-Counting**: Supplier payments NOT in overhead. Dual-write payments (salary/loan) excluded from general payment aggregations via `source_module` filter.
6. **Every Entry on a Site**: Every bill, payment, expense must be attached to a site. No site = "office" as default.

## Architecture
- **Backend**: FastAPI + MongoDB
- **Frontend**: React + Shadcn UI
- **Canonical Logic**: `oracle.py` — single source of truth for all financial formulas
- **Reporting**: `reports_simple.py` (Insights dashboard, 41 KPIs), `dashboard_widgets.py` (Current Status)
- **Universal Drilldown**: `kpi_drilldown.py` (backend) + `UniversalDrilldownModal.js` (frontend) — scalable system for deep-dive KPI analysis

## What's Been Implemented

### Phase 1-4: Core ERP (Previous Sessions)
- Authentication, Company/Site/Party management
- Bills, Payments, Expenses, Govt Receipts modules
- Salary V2 with staff linked to Masters
- Loans V2 with schedule and repayment
- Site Transfers V2
- FD/BG management
- P2 Deals, Other Income
- Material tracking
- Work Programme

### Phase 5: Data Integrity & Unification (Previous Session)
- Dual-write pattern: Loan/Salary payments → db.payments with `source_module` tag
- Reverse-link: Main payments → linked back to loans/salary slips
- Oracle.py as canonical data source
- Double-counting fix in oracle.py and reports

### Phase 6: Business Rules Implementation (March 5, 2026)
- **Rule 3 Implementation**: Added "Govt Expense" (TDS+GST+Other deductions) as a new component of Other Cost
- **Revenue Base Change**: Profit now uses `Effective Revenue = Gross - Retention` (not Net)
- **D5 Cashflow Fix**: Added `source_module: {"$nin": ["salary", "loan"]}` to payments query
- **Expense Aggregate Update**: Frontend modal shows Govt Expense as component #9
- **Testing**: 16/16 tests passed (iteration_80)

### Phase 7: Universal KPI Drilldown System (March 5, 2026)
- **Backend**: `kpi_drilldown.py` — universal endpoint `GET /api/simple-reports/kpi-drilldown?type=...` with ~27 drilldown types
  - Each type returns: config (title, gradient, search_placeholder), grand_totals, columns, groups, filters, period
  - Unique gradients per KPI type (purple for salary, amber for profit, teal for payments, etc.)
- **Frontend**: `UniversalDrilldownModal.js` — rich, themed modal with:
  - Custom gradient headers per KPI type with KPI-specific icons
  - Grand Total banner cards with currency/count formatting
  - Date range filters (FROM/TO) with Apply functionality
  - Search bar with real-time group filtering
  - Site filter dropdown
  - Export (PDF + Excel) in header
  - Sticky column headers
  - Expandable group accordion with numbered badges, colored left borders, status tags (DUE/ADVANCE/PROFIT/LOSS)
  - Subtotals per group with prominent display
  - Row-level drill panel (click row → sliding detail overlay)
  - Reconciliation footer (dark, monospace summary)
  - Escape key to close modal
  - Hover effects and slide-up animation
- **Legacy Modals Preserved**: SupplierAggModal, PartyAggModal, ConcurrentSupplierModal, ConcurrentPartyModal, LoanAggregateModal, ExpenseAggregateModal, TotalDuesModal — all still route correctly
- **Testing**: Backend 19/19 (100%), Frontend 95% — iteration_82

## Prioritized Backlog

### P0 (Critical)
- None currently

### P1 (Important)
- Bills Module Audit

### P2 (Nice to Have)
- Run Large-Scale Seed (C5 - 1M bills)
- 300-question "ULTIMATE ERP TEST"
- Site Lifecycle V1
- CEO Performance Dashboard

## Key Technical Decisions
- **Universal Drilldown Architecture**: One backend endpoint + one frontend modal serves ~27 KPI types. Each type's personality comes from unique config data (gradients, columns, grand totals, status tags) rather than separate code per KPI.
- **Effective Revenue**: `Gross Receipt - Retention` used for profit calculations.
- **Govt Expense in Other Cost**: TDS/GST/Other deductions treated as real expenses.
- **Dual-Write with Defensive Querying**: Payments from Loan/Salary modules dual-written with `source_module` tag, excluded from general aggregations.

## Test Credentials
- Golden Company: Code=0001, Phone=9000000001
- Original Test: Code=TE5524, Phone=9999999001

## Key Files
- `backend/routers/kpi_drilldown.py` — Universal drilldown endpoint
- `backend/routers/reports_simple.py` — Insights KPI definitions with drilldown_type assignments
- `backend/services/oracle.py` — Canonical financial logic
- `frontend/src/components/UniversalDrilldownModal.js` — Rich universal drilldown modal
- `frontend/src/components/KpiDrilldownModals.js` — Legacy specialized modals
- `frontend/src/pages/CompanyInsightsPage.js` — Insights page with modal routing
