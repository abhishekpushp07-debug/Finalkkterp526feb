# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP web application for Indian Government Contractor companies managing multiple construction sites/projects.

## Technical Stack
- **Frontend**: React 18, Tailwind CSS, Shadcn UI, React Router, Recharts
- **Backend**: FastAPI, Motor (async MongoDB), XlsxWriter, ReportLab
- **Database**: MongoDB
- **Auth**: JWT + bcrypt

## Demo Credentials
- **Company Code**: 1234 | **Phone**: 9876543210 | **Password**: password123

## What's Been Implemented

### Auth & Foundation
- [x] Company signup, employee registration, login with phone+company code
- [x] RBAC with 7 designations, JWT auth
- [x] PermissionGate component for frontend RBAC enforcement
- [x] Demo data seeded (20 challans, 15 bills, 10 payments, suppliers, subcontractors, staff, banks, items)

### Transaction CRUD (All with Create + Edit + List + Detail View)
- [x] Challans: CRUD + line items + approval + convert-to-bill workflow
- [x] Bills: CRUD + line items + tax calc + detail view with source challan link
- [x] Payments: CRUD + cash/bank toggle + pending bills reference
- [x] Expenses: CRUD + 14 categories + detail/edit
- [x] Government Receipts: CRUD + TDS/GST/Retention deductions

### Detail Views
- [x] Challan Detail Page: status badges, info cards, line items, approve/convert actions
- [x] Bill Detail Page: type badge, info cards, line items with subtotal/tax/total

### Dashboard Analytics
- [x] Monthly Bills vs Payments area chart
- [x] Site-wise Spending bar chart
- [x] Bills by Party Type donut chart
- [x] Expense Categories pie chart

### Ledgers & Reports
- [x] Party Ledger with opening/closing balance, Dr/Cr entries
- [x] Reports Center with 9 dynamic report types
- [x] Excel export (Bill Register, Payment Register, Dues Summary)
- [x] PDF export (Bill Register, Payment Register, Dues Summary)

### Settings & Masters (All with full CRUD)
- [x] Projects & Sites, Parties (5 types), Items, Bank Accounts
- [x] Users with approval workflow, Designations with permission checkboxes

### Financial Modules
- [x] Loans & Interest management with create dialog
- [x] Staff Advances/Imprest with create dialog, status tracking

### Verification
- [x] Checking Dashboard with verify/reject + comments

## Prioritized Backlog

### P0 - Next
- [ ] Attachment uploading for challans/bills/payments
- [ ] Edit challan form (pre-fill from existing data via :id param)

### P1
- [ ] Full audit trail viewer
- [ ] Interest accrual calculation for loans
- [ ] Staff advance settlement workflow

### P2
- [ ] Work order/RA bill tracking, TDS/GST summaries
- [ ] Mobile-optimized views, company profile settings
- [ ] Remaining 30+ reports
