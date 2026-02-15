# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor with multi-site inventory management, smart data entry, comprehensive reports center, and physical stock counting.

## Demo: Company Code 1234 | Phone 9876543210 | Password password123

## Implemented Features

### Core ERP
- Auth (company/employee signup, JWT, RBAC with 7 designations, PermissionGate)
- Challans CRUD + approval + convert-to-bill + detail view + attachments
- Bills CRUD + edit + detail view + line items + tax + attachments
- Payments CRUD + edit + cash/bank toggle
- Expenses CRUD + edit + 14 categories
- Government Receipts + TDS/GST/Retention deductions
- Checking Dashboard (verify/reject with comments)
- Dashboard Analytics (4 Recharts: monthly trend, site spending, party distribution, expense categories)

### Inventory Management
- Inventory Dashboard, GRN, Consumption, Stock Transfer, Adjustment
- Current Stock, Stock Ledger, Reports (Valuation, Movement)
- Reorder Levels
- **Physical Stock Counting** (NEW Feb 2026): Create count sessions, auto-compare system vs physical qty, variance calculation, approve/reject with auto-adjustment

### Smart Masters & Data Entry
- Data Masters Page with 7 tabs (Units, Categories, Vehicles, etc.)
- Smart Selector Components for typeahead data entry
- Mapping Tables: Item-Unit, Item-Supplier, Site-Party

### Comprehensive Reports Center (60 Reports)
- 5 sections × 12 reports each, all querying real MongoDB data
- Financial, Inventory, Project & Site, Party & Vendor, Operations & Compliance
- Drill-down navigation, Period/Site/Date filters, Excel/PDF export

### Financial Modules
- Loans & Interest, Staff Advances

### Settings & Admin
- Projects, Sites, Parties, Items, Banks, Designations, Users
- Audit Trail Viewer

## Technical Architecture

### Backend (`/app/backend`) - Modular Router Architecture
- `deps.py` - Shared dependencies (db, auth helpers, utility functions)
- `server.py` (~2,544 lines) - Settings, Transactions, Dashboard, Legacy Reports, Uploads
- `routers/auth.py` (251 lines) - Auth, Users, Designations, Permissions
- `routers/inventory.py` (287 lines) - Inventory Management
- `routers/stock_count.py` - Physical Stock Counting
- `routers/masters.py` - Smart Masters APIs
- `routers/reports_comprehensive.py` - 60 Report endpoints
- `auth.py` - JWT/bcrypt auth logic
- `models.py` - Pydantic models

### Frontend (`/app/frontend/src`)
- `pages/ReportsCenterPage.js` - 60-report Reports Center
- `pages/StockCountPage.js` - Physical Stock Count UI
- `pages/MastersPage.js` - Master data management
- `components/SmartSelectors.js` - Typeahead selectors

### Database (MongoDB)
Core: companies, users, projects, sites, parties, items, bank_accounts
Transactions: challans, bills, payments, expenses, govt_receipts
Inventory: inventory_stock, stock_transactions, stock_transfers, **stock_counts**
Financial: loans, interest_entries, staff_advances
Masters: units, item_categories, expense_categories, vehicles, labour_categories, equipment, hsn_codes
System: audit_logs, number_series

## Testing
- 176 pytest tests all passing
- E2E testing via testing_agent: iterations 10, 11 (100% pass rates)

## Completed Backlog
- [x] Smart Selectors in all forms
- [x] Comprehensive Reports Center (60 reports)
- [x] Backend refactoring (Auth + Inventory → routers)
- [x] Fix pytest suite (BASE_URL fallback)
- [x] Physical Stock Counting workflow

## Remaining Backlog
### P1
- [ ] Continue server.py refactoring (Transactions, Dashboard, Uploads → routers)

### P2
- [ ] Auto-GRN from Challan creation
- [ ] Bill → cost finalization on GRN items
- [ ] Mobile optimization
- [ ] Site-Party mapping management UI
- [ ] Rate Contracts management UI
- [ ] Full audit trail for all modules
