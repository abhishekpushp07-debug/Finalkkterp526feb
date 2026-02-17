# Site Pe ERP — Product Requirements Document

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878

## Implemented Modules

### Core ERP — Complete
Bills, Challans, Payments, Expenses, Govt Receipts, Inventory, P2, Roznamcha, Loans, Staff Advances, Checking, Reports

### Work Programme V2 — Complete
Stage-month planning, material planning, 10 reports

### Site-to-Site Transfer — Complete
Source stock picker, company-wide rate, depreciation/appreciation, accounting entries, WP stage enforcement, 10 reports + 8 KPI dashboard

### Salary Module V2 — Complete (Feb 2026)
Staff Master (site allocation %), Payroll Run, Salary Slips (editable), Payments (partial), Staff Ledger, 6 Reports

### Multi-select Dropdowns — Phase 2 Complete (Feb 2026)
- Reusable `MultiSelectDropdown` component with Search + "Select All" + checkboxes
- Applied to: **Bills, Challans, Payments, Expenses, Checking** page site filters
- Backend updated: comma-separated `site_id` support on all list endpoints
- **Remaining pages for Phase 3**: Report pages (Inventory Reports, Expense Reports, Detailed Reports, Site Transfer Reports, Salary Reports), Receipts page, Transfer list page, Ledger pages, BG/FD pages

## Prioritized Backlog

### P0 (In Progress)
- Multi-select Phase 3: Apply to remaining report/filter pages

### P1
- Mobile optimization, CI pipeline

### P2
- CEO Dashboard, Saved Filters, Audit trail UI, Session rotation security
