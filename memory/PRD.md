# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor with multi-site inventory management and smart data entry.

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
- **Inventory Dashboard**: Stats (items, value, qty, sites), quick actions, site-wise summary, recent transactions
- **GRN (Goods Received Note)**: Receive materials at site, auto-update stock with weighted avg rate
- **Consumption/Issue**: Record materials consumed, auto-deduct stock
- **Stock Transfer**: Site-to-site transfer with pending → approved flow
- **Stock Adjustment**: Increase/decrease for physical count reconciliation
- **Current Stock View**: Real-time stock per item per site with search, filter
- **Stock Ledger**: Item-wise movement history with running balance
- **Reports**: Stock Valuation, Movement Report
- **Reorder Level**: Min stock and reorder levels per item per site

### Smart Masters & Data Entry (NEW - Feb 2026)
- **Data Masters Page** (`/settings/masters`) with 7 tabs:
  - Units of Measurement (26 standard units: Kg, MT, Bags, Cum, Sqm, etc.)
  - Item Categories (15 categories: Cement, Steel, Aggregates, etc.)
  - Expense Categories (16 categories with GL codes, reimbursable flags)
  - Vehicles (registration, type, owner type)
  - Labour Categories (12 types with daily/OT rates)
  - Equipment (heavy/light/tools with hourly/daily rates)
  - HSN Codes (15 common codes with GST rates)
- **Backend Models & APIs**:
  - New collections: `units`, `item_categories`, `expense_categories`, `vehicles`, `labour_categories`, `equipment`, `hsn_codes`, `departments`, `cost_centers`, `rate_contracts`, `item_unit_mappings`, `item_supplier_mappings`, `site_party_mappings`
  - Full CRUD for all masters
  - Smart selector endpoints with relevance ranking
- **Smart Selector Components** (`SmartSelectors.js`):
  - `SmartItemSelector` - Typeahead search with category/supplier filters, shows valid units & last rate
  - `SmartSupplierSelector` - Filters by item, shows preferred suppliers & site associations
  - `SmartPartySelector` - All party types with site association boost
  - `SmartVehicleSelector` - Vehicle number search with auto-suggest
  - `SmartUnitSelector` - Dynamic units based on selected item
- **Mapping Tables**:
  - Item-Unit: Valid units per item with primary unit marking
  - Item-Supplier: Which suppliers provide which items + last rates
  - Site-Party: Which parties work at which sites
  - Rate Contracts: Pre-negotiated rates with validity

### Financial Modules
- Loans & Interest (interest entries with auto-status)
- Staff Advances (settlement workflow)

### Ledgers & Reports
- Party Ledger, 9 Report Types, Excel + PDF Export

### Settings
- Projects, Sites, Parties, Items, Banks, Designations, Users (all CRUD)
- **Data Masters** - NEW comprehensive master management
- Audit Trail Viewer

## Technical Architecture

### Backend (`/app/backend`)
- `server.py` - Main FastAPI app (monolith, ~3500 lines)
- `routers/masters.py` - NEW: Smart Masters API router
- `models.py` - All Pydantic models including new master models
- `seed_masters.py` - Seeds standard master data for new companies
- `auth.py` - Authentication logic

### Frontend (`/app/frontend/src`)
- `pages/MastersPage.js` - NEW: Tabbed master management UI
- `components/SmartSelectors.js` - NEW: Reusable smart selector components
- `services/api.js` - API service including mastersAPI

### Database Collections (MongoDB)
Core: `companies`, `users`, `projects`, `sites`, `parties`, `items`, `banks`
Transactions: `challans`, `bills`, `payments`, `expenses`, `receipts`
Inventory: `inventory_items`, `stock_transactions`, `warehouses`
Financial: `loans`, `interest_entries`, `staff_advances`
**Masters (NEW)**: `units`, `item_categories`, `expense_categories`, `vehicles`, `labour_categories`, `equipment`, `hsn_codes`, `item_unit_mappings`, `item_supplier_mappings`, `site_party_mappings`, `rate_contracts`
System: `audit_logs`, `number_series`

## Remaining Backlog

### P0 - High Priority - ALL COMPLETE ✅
- [x] ~~Integrate SmartSelectors into ChallanFormPage.js~~ ✅ DONE
- [x] ~~Integrate SmartSelectors into GRNFormPage.js~~ ✅ DONE
- [x] ~~Add attachment upload to PaymentDetailPage and ExpenseDetailPage~~ ✅ DONE
- [x] ~~Integrate SmartSelectors into BillFormPage.js~~ ✅ DONE
- [x] ~~Integrate SmartSelectors into ConsumptionFormPage.js~~ ✅ DONE
- [x] ~~Integrate SmartSelectors into TransferFormPage.js~~ ✅ DONE

### P1 - Medium Priority - ALL COMPLETE ✅
- [x] ~~Item-Supplier Mapping Management UI~~ ✅ DONE (MappingsPage with rates, preferred suppliers)
- [x] ~~Item-Unit Mapping Management UI~~ ✅ DONE (MappingsPage with unit-item relationships)
- [x] ~~Stock Ledger frontend page~~ ✅ DONE (StockLedgerPage with item selection, site filter, date range)
- [x] ~~Inventory Reports frontend page~~ ✅ DONE (InventoryReportsPage with Valuation & Movement tabs)

### P2 - Future Enhancements
- [ ] Auto-GRN from Challan creation
- [ ] Bill → cost finalization on GRN items
- [ ] Mobile optimization
- [ ] Complete 40 specific reports from original requirements
- [ ] Physical stock counting workflow
- [ ] Site-Party mapping management UI
- [ ] Rate Contracts management UI
