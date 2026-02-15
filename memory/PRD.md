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

## Technical Stack
- **Frontend**: React 18, Tailwind CSS, Shadcn UI, React Router, Recharts
- **Backend**: FastAPI, Motor (async MongoDB driver), XlsxWriter
- **Database**: MongoDB
- **Authentication**: JWT with bcrypt password hashing

## Demo Credentials
- **Company Code**: 1234
- **Phone**: 9876543210
- **Password**: password123

## What's Been Implemented

### Phase 1 - Core Auth & Foundation (Complete)
- [x] Company signup, employee registration, login
- [x] RBAC with 7 designations, JWT auth
- [x] Demo data seeded

### Phase 2 - Transaction CRUD (Complete)
- [x] Challans CRUD with line items + conversion to bills
- [x] Bills listing + create form with line items + tax
- [x] Payments listing + create form with cash/bank toggle
- [x] Challan → Bill conversion + approval workflow

### Phase 3 - Expenses & Receipts (Complete)
- [x] Expenses module (listing + creation form, 14 categories)
- [x] Government Receipts module (listing + form with TDS/GST/Retention deductions)

### Phase 4 - Ledgers & Reports (Complete)
- [x] Party Ledger with opening/closing balance, Dr/Cr entries
- [x] Reports Center with 9 dynamic report types
- [x] Checking Dashboard with verify/reject workflow

### Phase 5 - Dashboard Analytics (Complete - Feb 2026)
- [x] Monthly Bills vs Payments area chart
- [x] Site-wise Spending horizontal bar chart
- [x] Bills by Party Type donut chart
- [x] Expense Categories pie chart

### Phase 6 - Settings & Masters (Complete - Feb 2026)
- [x] Items Master full CRUD with search, category filter, dialog form
- [x] Bank Accounts full CRUD with card layout, edit dialog
- [x] Designations Management with admin toggle, permission checkboxes by module
- [x] Projects & Sites management
- [x] Parties management (all 5 types)
- [x] Users management with approval workflow

### Phase 7 - Export (Complete - Feb 2026)
- [x] Excel export for Bill Register, Payment Register, Dues Summary reports

## Prioritized Backlog

### P0 - Next
- [ ] RBAC enforcement in frontend (hide/show actions by role)
- [ ] Challan detail view page
- [ ] Bill detail view page
- [ ] Edit existing bills/payments/expenses

### P1 - High Priority
- [ ] PDF export for reports
- [ ] Loan & Interest management module
- [ ] Staff Advance/Imprest workflow
- [ ] Attachment uploading (local storage)

### P2 - Medium Priority
- [ ] Full audit trail viewer
- [ ] Advanced profit calculations (project-level)
- [ ] Work order/RA bill tracking
- [ ] TDS/GST summaries
- [ ] Rate variance reports

### P3 - Lower Priority
- [ ] Mobile-optimized views
- [ ] Number series customization
- [ ] Company profile settings
- [ ] Remaining 30+ reports

## API Endpoints
- Auth: `/api/auth/login`, `/api/auth/signup/company`, `/api/auth/signup/employee`, `/api/auth/me`
- Users: `/api/users`, `/api/users/pending`, `/api/users/approve`
- Masters: `/api/projects`, `/api/sites`, `/api/parties`, `/api/items`, `/api/bank-accounts`, `/api/designations`, `/api/permissions`
- Challans: `/api/challans` (CRUD), `/api/challans/{id}/convert-to-bill`, `/api/challans/{id}/approve`
- Bills: `/api/bills` (CRUD)
- Payments: `/api/payments` (CRUD)
- Expenses: `/api/expenses` (CRUD)
- Receipts: `/api/govt-receipts` (CRUD)
- Checking: `/api/checking/pending`, `/api/checking/{module}/{id}/verify`
- Ledgers: `/api/ledgers/{party_id}`
- Reports: 9 endpoints under `/api/reports/`
- Export: `/api/reports/export/excel`
- Dashboard: `/api/dashboard/stats`, `/api/dashboard/analytics`, `/api/dashboard/recent-activity`
