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
- **Reporting**: `reports_simple.py` (Insights dashboard, 40 KPIs), `dashboard_widgets.py` (Current Status)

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

### Phase 6: Business Rules Implementation (Current Session - March 5, 2026)
- **Rule 3 Implementation**: Added "Govt Expense" (TDS+GST+Other deductions) as a new component of Other Cost
  - Per-site computation from govt_receipts
  - Added to `other_expense_by_site` in reports_simple.py
  - Added to dashboard_widgets.py (Current Status)
  - Updated oracle.py: `canonical_govt_expense()` + `canonical_overhead()` includes it
- **Revenue Base Change**: Profit now uses `Effective Revenue = Gross - Retention` (not Net)
  - Avoids double-counting since govt deductions are now in expenses
  - Mathematically identical profit values — only presentation changes
- **D5 Cashflow Fix**: Added `source_module: {"$nin": ["salary", "loan"]}` to payments query
- **Expense Aggregate Update**: Frontend modal shows Govt Expense as component #9
- **Testing**: 16/16 tests passed (iteration_80)

## Prioritized Backlog

### P0 (Critical)
- None currently

### P1 (Important)
- Deep modal drilldowns for all KPIs (Revenue, Cost, Profit, Dues, Finance groups) — following the theme of #36/#37/#38/#39 concurrent reports
- Bills Module Audit

### P2 (Nice to Have)
- Run Large-Scale Seed (C5 - 1M bills)
- 300-question "ULTIMATE ERP TEST"
- Company Insights modals
- Site Lifecycle V1
- CEO Performance Dashboard

## Key Technical Decisions
- **Effective Revenue**: `Gross Receipt - Retention` used for profit calculations. Retention is a receivable, not a loss.
- **Govt Expense in Other Cost**: TDS/GST/Other deductions treated as real expenses. This is a management accounting choice (not strict financial accounting), which is appropriate for a contractor's internal ERP.
- **Dual-Write with Defensive Querying**: Payments from Loan/Salary modules are dual-written to db.payments with `source_module` tag, then excluded from general aggregations using `$nin` filters.

## Test Credentials
- Company Code: TE5678
- Phone: +919999999999
