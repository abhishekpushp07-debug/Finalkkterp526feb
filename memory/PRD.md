# Construction ERP - Product Requirements Document

## Original Problem Statement
Build a production-ready ERP web app for an Indian Government Contractor with multi-site ERP, Challan-to-Bill workflow, Checking Dashboard, and accrual-based profit calculation. 7 RBAC roles with custom auth and company codes.

## Tech Stack
- **Frontend**: React, React Router, Tailwind CSS, Shadcn UI, Axios, Recharts
- **Backend**: FastAPI, Pydantic, Motor (async MongoDB), JWT auth
- **Database**: MongoDB
- **Testing**: Pytest (backend), Playwright (E2E)

## Architecture
```
/app/backend/
  server.py              - FastAPI app orchestrator
  deps.py                - Shared deps: DB, auth, update_stock
  auth.py                - Password hashing, JWT, permissions
  routers/
    auth.py              - Auth, Users, Designations
    transactions.py      - Challans, Bills, Payments, Expenses, Receipts, Checking, Ledgers
    inventory.py         - GRN, Consumption, Transfer, Adjustment, Stock
    masters.py           - Units, Categories, Mappings, HSN, Equipment
    finance.py           - Loans, Advances, Audit
    dashboard.py         - Dashboard analytics
    reports_comprehensive.py - 60 reports + catalog + legacy export
    reports_simple.py    - 25 simple reports + catalog
    reports_expense.py   - 10 expense reports + catalog
    reports_inventory.py - 10 inventory reports + catalog
    export.py            - Universal export (Excel/PDF) for all reports
    stock_count.py       - Physical stock count workflow
    payment_types.py     - Configurable payment types (17 types)
    uploads.py           - File uploads

/app/frontend/src/
  pages/
    ReportsHubPage.js    - Unified 105-report hub with global search
    ExpenseReportsPage.js - 10 expense reports with export
    InventoryReportsNewPage.js - 10 inventory reports with export
    SimpleReportsPage.js - 25 quick reports with export
    ReportsCenterPage.js - 60 comprehensive reports with export
    BillFormPage.js      - Enhanced pricing (discount, GST, charges)
    PaymentFormPage.js   - Configurable payment types dropdown
    ChallanFormPage.js   - Enhanced pricing + auto inventory update
    + 35 more pages
```

## What's Implemented

### Core ERP (DONE)
- Multi-company auth with RBAC, company codes
- Projects, Sites, Parties, Items, Bank Accounts
- Challan-to-Bill workflow with approval
- Payments (cash/bank), Expenses, Govt Receipts
- Checking/Verification dashboard
- Party Ledgers, Loans, Staff Advances, Audit Trail

### Inventory System (DONE)
- Full inventory: GRN, Consumption, Transfer, Adjustment, Stock Count
- **Challan → auto inventory update** (creates grn_receive stock_transaction)

### Enhanced Pricing (DONE - Feb 2026)
- **Challan Form**: discount (flat/%), transport, labour, other charges, GST
- **Bill Form**: discount (flat/%), transport, labour, other charges, GST with live calculation
- Backend stores all pricing fields: discount_type, discount_value, discount_amount, transport_charge, labour_charge, other_charge, gst_percent, gst_amount, grand_total

### Configurable Payment Types (DONE - Feb 2026)
- 17 payment types (supplier, subcontractor, labour, salary, advance, loan, rent, equipment hire, etc.)
- Each type has applicable_party_types for smart filtering
- Payment form dynamically loads types from /api/payment-types

### Reports System (DONE - 105 total)
- **Reports Hub** (/reports/hub): Unified page with global search across all 105 reports
- **Quick Reports** (25): 5 sections × 5 reports at /reports
- **Full Reports** (60): 5 sections × 12 reports at /reports/advanced
- **Expense Reports** (10): Dynamic filterable at /reports/expenses
- **Inventory Reports** (10): Dynamic filterable at /reports/inventory
- **Universal Export**: All reports exportable to Excel (.xlsx) and PDF via POST /api/export/report

### Smart Features (DONE)
- Smart selectors with relevance ranking
- Rate auto-fill from contracts
- Unit selector with item-specific filtering + all-units fallback

## Credentials
- **Admin**: phone=9876543210, password=password123, company_code=1234

## Remaining / Future Tasks
- Full audit trail for all data modifications
- Mobile optimization
- Saved Filters/Views for reports
- Dashboard customization
