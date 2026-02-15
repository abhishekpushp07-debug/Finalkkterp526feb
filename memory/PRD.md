# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor with multi-site inventory management, smart data entry, and comprehensive reports center.

## Demo: Company Code 1234 | Phone 9876543210 | Password password123

## Implemented Features

### Core ERP
- Auth (company/employee signup, JWT, RBAC with 7 designations, PermissionGate)
- Challans CRUD + approval + convert-to-bill + detail view + attachments
- Bills CRUD + edit + detail view + line items + tax + attachments
- Payments CRUD + edit + cash/bank toggle
- Expenses CRUD + edit + 14 categories
- Government Receipts + TDS/GST/Retention deductions
- Checking Dashboard (verify/reject with comments, unchecked=RED)
- Dashboard Analytics (4 Recharts: monthly trend, site spending, party distribution, expense categories)

### Inventory Management
- Inventory Dashboard: Stats, quick actions, site-wise summary, recent transactions
- GRN, Consumption, Stock Transfer, Adjustment, Current Stock, Stock Ledger
- Reports: Stock Valuation, Movement Report
- Reorder Level: Min stock and reorder levels per item per site

### Smart Masters & Data Entry
- Data Masters Page (`/settings/masters`) with 7 tabs (Units, Categories, Vehicles, etc.)
- Smart Selector Components (SmartSelectors.js) for typeahead data entry
- Mapping Tables: Item-Unit, Item-Supplier, Site-Party, Rate Contracts

### Comprehensive Reports Center (NEW - Feb 2026)
- **60 reports across 5 sections**, all querying real MongoDB data
- **Section 1: Financial Reports (12)**: Financial Summary, Bills Analysis, Payments Analysis, Govt Receipts Analysis, Expenses Analysis, Cash Flow, Profitability, Budget vs Actual, Tax Summary, Bank Reconciliation, Outstanding Payables, Outstanding Receivables
- **Section 2: Inventory Reports (12)**: Stock Summary, Movement Summary, GRN Register, Consumption Analysis, Transfer Register, Reorder Analysis, ABC Analysis, Dead Stock, Rate Variance, Supplier-wise Purchase, Site-wise Stock, Expiry Tracking
- **Section 3: Project & Site Reports (12)**: Project Overview, Site Performance, Cost Analysis, Progress Tracking, Resource Utilization, Material vs Budget, Labour Analysis, Equipment Utilization, Subcontractor Performance, Daily/Weekly/Monthly Reviews
- **Section 4: Party & Vendor Reports (12)**: Supplier Analysis, Party Ledger, Subcontractor Analysis, Labour Contractor Analysis, Outstanding Summary, Payment History, Credit Analysis, New/Inactive Parties, Rate Comparison, Compliance Status, Transaction Summary
- **Section 5: Operations & Compliance (12)**: Challan Register, Checking Status, Approval Workflow, Audit Trail, User Activity, Data Quality, Document Aging, Exception Report, Compliance Checklist, KPI Dashboard, Challan-Bill Mismatch, Operations Summary
- **Features**: Drill-down navigation (Home → Section → Report), Period/Site/Date filters, Excel/PDF export, Summary cards, Data tables, Charts (monthly trends)
- **Backend**: `/app/backend/routers/reports_comprehensive.py` with 60+ endpoints
- **Frontend**: `/app/frontend/src/pages/ReportsCenterPage.js`

### Financial Modules
- Loans & Interest, Staff Advances

### Ledgers & Reports
- Party Ledger, Original 9 Report Types (old), Excel + PDF Export

### Settings
- Projects, Sites, Parties, Items, Banks, Designations, Users (all CRUD)
- Data Masters, Mappings, Audit Trail

## Technical Architecture

### Backend (`/app/backend`)
- `server.py` - Main FastAPI app (~3500 lines)
- `routers/masters.py` - Smart Masters API router
- `routers/reports_comprehensive.py` - 60 report endpoints
- `models.py` - All Pydantic models
- `seed_masters.py` - Seeds standard master data
- `auth.py` - Authentication logic

### Frontend (`/app/frontend/src`)
- `pages/ReportsCenterPage.js` - Comprehensive Reports Center UI
- `pages/MastersPage.js` - Master management UI
- `components/SmartSelectors.js` - Reusable smart selectors
- `services/api.js` - API service

### Database Collections (MongoDB)
Core: `companies`, `users`, `projects`, `sites`, `parties`, `items`, `banks`
Transactions: `challans`, `bills`, `payments`, `expenses`, `govt_receipts`
Inventory: `inventory_stock`, `stock_transactions`, `stock_transfers`
Financial: `loans`, `interest_entries`, `staff_advances`
Masters: `units`, `item_categories`, `expense_categories`, `vehicles`, `labour_categories`, `equipment`, `hsn_codes`, `item_unit_mappings`, `item_supplier_mappings`, `site_party_mappings`
System: `audit_logs`, `number_series`

## Completed Backlog

### P0 - All Complete
- [x] Smart Selectors in all forms
- [x] Attachment uploads on Payments/Expenses
- [x] Comprehensive Reports Center (60 reports, 5 sections)

### P1 - All Complete
- [x] Item-Supplier/Unit Mapping UI
- [x] Stock Ledger and Inventory Reports pages
- [x] Backend refactoring started (masters.py + reports_comprehensive.py routers)

## Remaining Backlog

### P1 - Medium Priority
- [ ] Continue server.py refactoring (move inventory, auth, challan_bill to own routers)
- [ ] Fix pytest/bcrypt test suite dependency issue

### P2 - Future Enhancements
- [ ] Auto-GRN from Challan creation
- [ ] Bill → cost finalization on GRN items
- [ ] Mobile optimization
- [ ] Physical stock counting workflow
- [ ] Site-Party mapping management UI
- [ ] Rate Contracts management UI
- [ ] Full audit trail for all modules
