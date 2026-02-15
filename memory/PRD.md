# Construction ERP - Product Requirements Document

## Overview
Production-ready ERP for Indian Government Contractor companies managing multiple construction sites/projects.

## Demo Credentials
- **Company Code**: 1234 | **Phone**: 9876543210 | **Password**: password123

## Technical Stack
- **Frontend**: React 18, Tailwind CSS, Shadcn UI, Recharts
- **Backend**: FastAPI, Motor (MongoDB), XlsxWriter, ReportLab
- **Database**: MongoDB | **Auth**: JWT + bcrypt

## Implemented Features

### Auth & RBAC
- [x] Company/employee signup, login with phone+company code+JWT
- [x] 7 designations with granular permissions, PermissionGate component
- [x] Admin approval workflow for new employees

### Transaction CRUD (Create + Edit + Detail View + List)
- [x] Challans: line items, approval, convert-to-bill, attachments
- [x] Bills: line items, tax calc, source challan link, attachments
- [x] Payments: cash/bank toggle, pending bills reference
- [x] Expenses: 14 categories, cash/bank mode
- [x] Government Receipts: TDS/GST/Retention deductions

### Attachments (Feb 2026)
- [x] File upload on Challans, Bills, Payments detail pages
- [x] Upload/download/delete attachments per entity
- [x] File serving via /api/files endpoint

### Dashboard Analytics
- [x] Monthly Bills vs Payments area chart
- [x] Site-wise Spending bar chart
- [x] Bills by Party Type donut chart
- [x] Expense Categories pie chart

### Ledgers & Reports
- [x] Party Ledger with Dr/Cr running balance
- [x] 9 dynamic report types in Reports Center
- [x] Excel + PDF export for Bill/Payment Registers, Dues Summary

### Financial Modules
- [x] Loans: create, view, interest entries with auto-status (due/paid/advance)
- [x] Staff Advances: create, settle (partial/full), auto-status tracking
- [x] Interest entry: enter due + paid → system calculates balance + status

### Audit Trail (Feb 2026)
- [x] Full audit trail viewer with all system changes
- [x] Filter by entity type, employee ID, date range
- [x] Shows before/after data for each change
- [x] Employee name + phone displayed

### Settings & Masters (All CRUD)
- [x] Projects, Sites, Parties, Items, Banks, Designations, Users

### Verification
- [x] Checking Dashboard with verify/reject + comments

## Remaining Backlog
- [ ] Edit challan form (pre-fill existing data)
- [ ] Attachment upload on Payments/Expenses
- [ ] Interest accrual auto-calculation from rate
- [ ] Work order/RA bill tracking
- [ ] TDS/GST summaries, mobile optimization
- [ ] Remaining 30+ reports
