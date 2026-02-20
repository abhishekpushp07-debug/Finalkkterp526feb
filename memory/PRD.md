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
- **Remaining pages for Phase 3+**: See dropdown_inventory.json for full phased plan

### UI Theme + Multi-select Migration — Phase 0 Complete (Feb 2026)
- Feature flags: `/app/frontend/src/utils/featureFlags.js` (FF_UI_THEME_V1, FF_MULTISELECT_V1 + per-module flags)
- Theme tokens skeleton: `/app/frontend/src/styles/theme-tokens.css` (CSS variables, imported in index.css)
- Full dropdown inventory: `/app/memory/dropdown_inventory.json` (47 entries + metadata)
- Exemptions register: `/app/memory/dropdown_exemptions.md` (80 exempt form fields documented)
- **Summary:** 132 total dropdowns, 56 filter dropdowns convertible, 76 form dropdowns exempt
- **Next:** Phase 1 — Dashboard theme uniformity (FF_THEME_DASHBOARD_V1)

## Prioritized Backlog

### P0 (In Progress)
- Multi-select Phase 3: Apply to remaining report/filter pages

### P1
- Mobile optimization, CI pipeline

### P2
- CEO Dashboard, Saved Filters, Audit trail UI, Session rotation security
