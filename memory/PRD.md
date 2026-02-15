# Construction ERP - Product Requirements Document

## Original Problem Statement
Build a production-ready ERP web app for an Indian Government Contractor with multi-site ERP, Challan-to-Bill workflow, Checking Dashboard, and accrual-based profit calculation. 7 RBAC roles with custom auth and company codes.

## Tech Stack
- **Frontend**: React, React Router, Tailwind CSS, Shadcn UI, Axios, Recharts
- **Backend**: FastAPI, Pydantic, Motor (async MongoDB driver), JWT auth
- **Database**: MongoDB
- **Testing**: Pytest (backend), Playwright (E2E via testing agent)

## Architecture
```
/app/backend/
  server.py              - Slim FastAPI app orchestrator (~260 lines)
  deps.py                - Shared deps: DB, auth helpers, update_stock
  auth.py                - Password hashing, JWT, permissions
  routers/
    auth.py              - Auth, Users, Designations
    transactions.py      - Challans, Bills, Payments, Expenses, Receipts, Checking, Ledgers
    inventory.py         - GRN, Consumption, Transfer, Adjustment, Stock
    masters.py           - Units, Categories, Mappings, HSN, Equipment, etc.
    finance.py           - Loans, Advances, Audit
    dashboard.py         - Dashboard analytics
    reports_comprehensive.py - 60 comprehensive reports + catalog + export
    reports_simple.py    - 25 simple reports + catalog
    reports_expense.py   - 10 expense reports + catalog (NEW)
    reports_inventory.py - 10 inventory reports + catalog (NEW)
    stock_count.py       - Physical stock count workflow
    payment_types.py     - Configurable payment types
    uploads.py           - File uploads
    
/app/frontend/src/
  pages/                 - ~40+ page components
  components/            - Layout, SmartSelectors, UI components
  context/               - AuthContext, SiteContext
  services/api.js        - Axios API client
```

## What's Been Implemented

### Core Features (DONE)
- Multi-company auth with RBAC (7 roles, company codes)
- Projects & Sites management
- Parties (suppliers, subcontractors, labour contractors)
- Items & Categories with unit management
- Bank Accounts
- Challan-to-Bill workflow with approval flow
- Payments with cash/bank modes
- Expenses with categories
- Government Receipts with deduction tracking
- Checking/Verification dashboard
- Party Ledgers
- Loans & Staff Advances
- Audit Trail

### Inventory System (DONE)
- Inventory Dashboard
- Stock tracking per site
- GRN (Goods Received Note)
- Material Consumption recording
- Inter-site Stock Transfer with approval
- Stock Adjustment
- Physical Stock Count workflow
- **Challan auto-updates inventory** (Fixed Feb 2026)

### Reports System (DONE - ALL COEXIST)
- **Quick Reports (25)**: 5 sections x 5 reports at /reports
- **Full Reports (60)**: 5 sections x 12 reports at /reports/advanced
- **Expense Reports (10)**: Dynamic filterable at /reports/expenses (NEW Feb 2026)
- **Inventory Reports (10)**: Dynamic filterable at /reports/inventory (NEW Feb 2026)
- Total: **105 reports** across 4 report sections

### Smart Features (DONE)
- Smart Item/Supplier/Party/Vehicle selectors with relevance ranking
- Smart Unit Selector with item-specific unit filtering + all-units fallback
- Rate auto-fill from contracts and last transactions
- Enhanced pricing: discount, GST, transport, labour, other charges

## Credentials
- **Admin**: phone=9876543210, password=password123, company_code=1234
- **Company**: Sharma Construction Pvt Ltd

## Bugs Fixed (Feb 2026)
1. **Inventory Logic (P1)**: Challan creation now auto-updates inventory_stock and creates stock_transaction
2. **Unit Mapping (P0)**: SmartUnitSelector properly falls back to all units when no item-specific mappings exist
3. **Comprehensive Reports Restored (P0)**: All 60 reports accessible at /reports/advanced alongside other report sections

## Remaining Tasks

### P2 - Frontend Enhancements
- Complete frontend for enhanced pricing in Challan/Bill forms (backend ready, frontend partially done)
- Wire up configurable Payment Types dropdown in Payment form

### Future/Backlog
- Full audit trail for all data modifications
- Mobile optimization
- Saved Filters/Views for reports
- PDF/Excel export for new report sections
