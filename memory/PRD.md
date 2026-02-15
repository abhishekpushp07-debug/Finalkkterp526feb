# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor with multi-site inventory management, smart data entry, comprehensive reports center, and physical stock counting.

## Demo: Company Code 1234 | Phone 9876543210 | Password password123

## Implemented Features

### Core ERP
- Auth, Challans, Bills, Payments, Expenses, Govt Receipts, Checking Dashboard, Dashboard Analytics

### Inventory Management
- Dashboard, GRN, Consumption, Stock Transfer, Adjustment, Current Stock, Stock Ledger, Reports
- Physical Stock Counting: Create sessions, auto-compare system vs physical qty, approve/reject with auto-adjustment

### Smart Masters & Data Entry
- 7 master types, Smart Selectors, Mapping Tables

### Comprehensive Reports Center (60 Reports)
- 5 sections x 12 reports, all querying real MongoDB data
- Drill-down navigation, Period/Site/Date filters, Excel/PDF export

### Financial: Loans, Staff Advances | Settings: Projects, Sites, Parties, Items, Banks, Audit Trail

## Technical Architecture — Fully Modular

### Backend (`/app/backend`)
```
server.py          (252 lines)  — Settings routes only + app setup + router includes
deps.py            (149 lines)  — Shared: db, auth helpers, utilities
routers/
  auth.py          (251 lines)  — Auth, Users, Designations, Permissions
  transactions.py  (446 lines)  — Challans, Bills, Payments, Expenses, Receipts, Checking, Ledgers
  finance.py       (142 lines)  — Loans, Staff Advances, Audit Logs
  dashboard.py     (82 lines)   — Dashboard Stats, Activity, Analytics
  inventory.py     (287 lines)  — Inventory CRUD, GRN, Consumption, Transfer, Adjustment
  stock_count.py   (196 lines)  — Physical Stock Counting workflow
  masters.py       (1219 lines) — Smart Masters APIs
  reports_comprehensive.py (2086 lines) — 60 Report endpoints
  reports_legacy.py (290 lines) — Original 9 reports + Excel/PDF export
  uploads.py       (55 lines)   — File upload/serve, attachments
```

### Testing
- 202 pytest tests all passing
- E2E testing via testing_agent: iterations 10, 11 (100% pass rates)

## Remaining Backlog
### P2 — Future
- Auto-GRN from Challan creation
- Bill → cost finalization on GRN items
- Mobile optimization
- Rate Contracts management UI
- Site-Party mapping management UI
