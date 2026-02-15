# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor with multi-site inventory management.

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

### Inventory Management (NEW - Feb 2026)
- **Inventory Dashboard**: Stats (items, value, qty, sites), quick actions, site-wise summary, recent transactions
- **GRN (Goods Received Note)**: Receive materials at site, auto-update stock with weighted avg rate
- **Consumption/Issue**: Record materials consumed, auto-deduct stock
- **Stock Transfer**: Site-to-site transfer with pending → approved flow (deducts source, adds destination)
- **Stock Adjustment**: Increase/decrease for physical count reconciliation
- **Current Stock View**: Real-time stock per item per site with search, filter, view ledger
- **Stock Ledger**: Item-wise movement history with inbound/outbound/running balance
- **Stock Valuation Report**: Item-wise total value across sites
- **Movement Report**: Summary by transaction type
- **Reorder Level**: Set min stock and reorder levels per item per site
- All inventory transactions go to Checking Dashboard
- Full audit trail for every inventory action

### Financial Modules
- Loans & Interest (interest entries with auto-status: due/paid/advance)
- Staff Advances (settlement workflow: outstanding → partially_settled → settled)

### Ledgers & Reports
- Party Ledger, 9 Report Types, Excel + PDF Export

### Settings
- Projects, Sites, Parties, Items, Banks, Designations, Users (all CRUD)
- Audit Trail Viewer with entity type + employee ID filter

## Remaining Backlog
- Attachment upload on Payments/Expenses detail pages
- Stock ledger frontend page (API exists)
- Inventory reports frontend page (APIs exist)
- Auto-GRN from Challan creation
- Bill → cost finalization on GRN items
- Mobile optimization
