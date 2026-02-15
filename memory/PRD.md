# Construction ERP - Product Requirements Document

## Original Problem Statement
Production-ready ERP web app for Indian Government Contractor. Multi-site ERP with Challan-to-Bill workflow, Checking Dashboard, accrual-based profit calculation. RBAC roles with company codes.

## Auth Flow (No Passwords)
- **Company Signup**: Company name + Admin name + Phone → auto-generates 4-digit code
- **Employee Signup**: Company code + Name + Phone → pending admin approval
- **Login**: Company code + Phone number only
- **Admin approves** employees, assigns designation → employee can login

## Implemented Features (All Tested)

### Core ERP
- Challans, Bills, Payments, Expenses, Govt Receipts, Checking, Ledgers
- **Checked challan → auto-checked bill** (1-click conversion, no re-checking)
- Enhanced pricing (discount flat/%, GST, transport, labour, other charges) in Challan + Bill forms
- 18 configurable payment types + inline "Add New Type" in payment form

### Inventory
- GRN, Consumption, Transfer, Adjustment, Stock Count
- Challan auto-updates inventory (creates stock_transaction)

### Dashboard
- Vibrant KPI cards (blue/rose/emerald/amber/violet), 12-month trend, site spending, party dist, expense categories, top parties
- **Widget customization**: Toggle 8 widgets on/off via settings (saved per-user)
- Side filter panel: Time frame (1M-2Y-All), Sites multi-select, Party types, Verification status

### Reports (111 total)
- **Reports Hub**: Unified search across all reports at /reports/hub
- **Quick Reports** (25) at /reports
- **Full Reports** (60) at /reports/advanced
- **Expense Reports** (10) at /reports/expenses
- **Inventory Reports** (10) at /reports/inventory
- **Detailed Reports** (6) at /reports/detailed — full transaction card view with all fields
- **Universal Export**: PDF/Excel for all reports

### Audit Trail
- Full audit with who entered/edited/deleted — captures employee name, phone, and designation
- Available at /audit-trail

### Smart Features
- Smart selectors with relevance ranking, rate auto-fill, unit selector with fallback

## Active Accounts
- Sharma Construction: code=1234, phone=9876543210
- Kkt Constructions: code=8589, phone=7004186276

## Remaining/Future
- Mobile optimization
- Saved Filters/Views for reports
- Bulk import/export of master data
