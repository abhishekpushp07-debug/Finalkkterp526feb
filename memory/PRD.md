# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP web application for Indian Government Contractor companies managing multiple construction sites/projects.

## Original Problem Statement
Multi-site ERP where:
- Site staff create Material/Service Receiving Challans
- Central office verifies/edits challans and converts them into Bills
- Payments and Expense entries are created ONLY by central office
- Every transaction must be created after selecting a Site
- Checking Dashboard: entries must be marked Checked/Verified with unchecked entries in RED
- Profit calculations using ACCRUAL basis

## User Personas
1. **Super Admin (Owner)** - Full system access, company management
2. **Central Office Admin** - Full office access
3. **Accounts Manager** - Bills, payments, expenses, reports
4. **Challan Section** - Edit challans, convert to bills
5. **Checker/Verifier** - Mark entries checked/unchecked
6. **Site Supervisor** - Create challans for assigned sites
7. **Management/Viewer** - Read-only dashboards & reports

## Technical Stack
- **Frontend**: React 18, Tailwind CSS, Shadcn UI, React Router
- **Backend**: FastAPI, Motor (async MongoDB driver)
- **Database**: MongoDB
- **Authentication**: JWT with bcrypt password hashing

## Demo Credentials
- **Company Code**: 1234
- **Phone**: 9876543210
- **Password**: password123

## What's Been Implemented

### Phase 1 - Core Auth & Foundation (Complete)
- [x] Company signup and employee registration flow
- [x] Login with company code + phone + password
- [x] Role-based access control with 7 default designations
- [x] Dashboard with stats (challans, bills, payments, receipts)
- [x] Demo data seeded (20 challans, 15 bills, 10 payments, suppliers, subcontractors, staff, etc.)

### Phase 2 - Transaction CRUD (Complete)
- [x] Challans CRUD with line items + create form
- [x] Bills listing + create form (BillFormPage) with line items, tax calc
- [x] Payments listing + create form (PaymentFormPage) with cash/bank toggle
- [x] Challan → Bill conversion workflow
- [x] Challan approval workflow

### Phase 3 - Expenses & Receipts (Complete - Feb 2026)
- [x] Expenses listing page with category/site/status filters
- [x] Expense creation form with 14 categories, cash/bank mode
- [x] Government Receipts listing page with deduction columns
- [x] Receipt creation form with TDS/GST/Retention deduction auto-calc

### Phase 4 - Ledgers & Reports (Complete - Feb 2026)
- [x] Party Ledger page - select party type, search, view transaction history
- [x] Ledger shows opening balance, bills (Dr), payments (Cr), running balance, closing
- [x] Reports Center with 9 dynamic report types:
  - Dues Summary (grouped by party type, collapsible sections)
  - Site-wise P&L (accrual basis - revenue vs cost vs profit per site)
  - Bill Register (with site/type/date filters)
  - Payment Register (with cash/bank split summary)
  - Expense Register (with category breakdown)
  - Party Outstanding (sorted by outstanding amount)
  - Bank Book (per-bank opening/credits/debits/closing)
  - Checking Summary (verified vs unchecked per module with progress bars)
  - Challan Register (with workflow status)

### Phase 5 - Settings & Masters (Partial)
- [x] Projects & Sites management
- [x] Parties management (all 5 types)
- [x] Users management with approval workflow
- [ ] Items master full CRUD
- [ ] Bank accounts full CRUD
- [ ] Designations & permissions management

### Phase 6 - Verification (Complete)
- [x] Checking Dashboard with all unchecked entries
- [x] Unchecked entries shown in RED across all modules
- [x] Verify/Reject with comments dialog

## Prioritized Backlog

### P0 - Critical (Next)
- [ ] Enforce RBAC in frontend (hide/show based on user role)
- [ ] PDF/Excel export for reports
- [ ] Items master full CRUD page
- [ ] Bank accounts full CRUD page
- [ ] Designations management page

### P1 - High Priority
- [ ] Challan detail view (view individual challan with full details)
- [ ] Bill detail view (view individual bill)
- [ ] Edit existing bills/payments/expenses
- [ ] Loan & Interest management module
- [ ] Staff Advance/Imprest workflow

### P2 - Medium Priority
- [ ] Attachment uploading (local storage)
- [ ] Full audit trail viewer
- [ ] Advanced profit calculations (project-level)
- [ ] Work order/RA bill tracking
- [ ] TDS/GST summaries

### P3 - Lower Priority
- [ ] Rate variance reports
- [ ] Mobile-optimized views
- [ ] Dashboard charts/graphs
- [ ] Number series customization
- [ ] Company profile settings

## Architecture
```
/app
├── backend/
│   ├── server.py       # Main API routes (auth, CRUD, reports, ledgers)
│   ├── models.py       # Pydantic DB models
│   ├── auth.py         # Custom authentication logic
│   ├── seed_data.py    # Demo data generator
│   └── tests/          # pytest test files
└── frontend/
    └── src/
        ├── components/ui/  # Shadcn components
        ├── components/     # Layout.js
        ├── context/        # AuthContext.js, SiteContext.js
        ├── pages/          # All page components
        ├── services/       # api.js (API service layer)
        ├── App.js          # Router
        └── index.css       # Global styles
```

## API Endpoints
- Auth: `/api/auth/login`, `/api/auth/signup/company`, `/api/auth/signup/employee`, `/api/auth/me`
- Users: `/api/users`, `/api/users/pending`, `/api/users/approve`
- Masters: `/api/projects`, `/api/sites`, `/api/parties`, `/api/items`, `/api/bank-accounts`
- Challans: `/api/challans` (CRUD), `/api/challans/{id}/convert-to-bill`
- Bills: `/api/bills` (CRUD)
- Payments: `/api/payments` (CRUD)
- Expenses: `/api/expenses` (CRUD)
- Receipts: `/api/govt-receipts` (CRUD)
- Checking: `/api/checking/pending`, `/api/checking/{module}/{id}/verify`
- Ledgers: `/api/ledgers/{party_id}`
- Reports: `/api/reports/dues-summary`, `/api/reports/site-profit`, `/api/reports/bill-register`, `/api/reports/payment-register`, `/api/reports/expense-register`, `/api/reports/party-outstanding`, `/api/reports/bank-book`, `/api/reports/checking-summary`, `/api/reports/challan-register`
