# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Multi-company ERP named "Site Pe" for government contractors. Features include Bills, Challans, Payments, Inventory, Site-to-Site Transfers, Work Programme, Salary Module, and multi-company auth.

## Core Architecture
- **Backend**: FastAPI + Motor (async MongoDB)
- **Frontend**: React + Tailwind CSS + Shadcn UI
- **Database**: MongoDB with stage-tagged inventory

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878
- 15 Suppliers, 15 Items, 7 Bank Accounts, 8 P2 Deals
- Loans: Bablu Sharma 9Cr@24%, Axis Bank 35Cr@12%

## Implemented Modules

### Core ERP (Complete)
- Multi-company auth, Bills, Challans, Payments, Expenses, Govt Receipts
- Inventory with stage tags, P2, Roznamcha, Loans, Staff Advances
- Checking dashboard, Reports center

### Work Programme (Complete - V2)
- Stage-month overlap planning, stage-wise material planning, 10 reports

### Site-to-Site Transfer (Complete)
- Source stock-driven item picker, company-wide rate auto-fetch
- Depreciation/appreciation, stock movements, accounting entries
- WP stage-material enforcement popup, 10 reports + 8 KPI dashboard

### Salary Module V2 (Complete - Feb 2026)
- **Staff Master**: Name, phone, designation, salary type (monthly/daily/contract), base salary, site allocation % (must total 100%), PF/ESI flags
- **Payroll Run**: One-click generate slips for all active staff for a month. Auto-calculates Basic + HRA(10%) = Gross, minus PF(12%)/ESI(0.75%) = Net. Site costs split by allocation %
- **Salary Slips**: View, edit earnings/deductions (fully editable), lock/unlock
- **Payments**: Partial payments allowed, multi-mode (bank/cash/UPI/wallet). Creates expense entries for each site's cost share
- **Staff Salary Ledger**: Running balance with dues and payments
- **6 Reports**: Salary Register, Site-wise Cost, Staff Ledger Summary, Payment Status, Components Breakdown, Designation Summary — all with advanced filters (month, site, designation, payment_status)
- **Attendance NOT attached to salary** (per user spec)

## Prioritized Backlog

### P0 (Next)
- Universal multi-select dropdowns with "Select All"

### P1
- Full mobile optimization pass
- CI pipeline configuration

### P2
- CEO Dashboard, Saved Filters/Views, Audit trail UI, Session rotation security
