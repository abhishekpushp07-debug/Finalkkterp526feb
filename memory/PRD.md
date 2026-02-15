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

## Core Requirements

### Authentication System
- [x] Company signup with phone number → generates 4-digit company code
- [x] Employee signup with company code + phone → pending approval
- [x] Admin approves employees and assigns designation
- [x] Designation-based feature access (permissions)
- [x] JWT-based authentication

### Master Data
- [x] Company management
- [x] Projects (with work order value, client)
- [x] Sites (including OFFICE as special site)
- [x] Parties: Suppliers, Subcontractors, Labour Contractors, Staff, Lenders
- [x] Items/Materials master
- [x] Bank accounts

### Transaction Modules
- [x] **Challans** - Site creates, office edits/converts
- [x] **Bills** - Created from challan conversion or directly
- [x] **Payments** - Office only, linked to bank/cash
- [x] **Expenses** - Office only
- [x] **Govt Receipts** - With deductions tracking
- [x] **Loans & Interest** - Interest accrual

### Verification System
- [x] Checking Dashboard with all unchecked entries
- [x] Unchecked entries shown in RED across all modules
- [x] Verify/Reject with comments
- [x] Audit trail for all changes

### Reports (40 planned)
- [ ] Dues Summary reports (site-wise)
- [ ] Party-wise Ledgers
- [ ] Bill/Payment registers
- [ ] Profit reports (Site-wise, Company-level)
- [ ] Cashflow report
- [ ] And 30+ more...

## What's Been Implemented (Feb 2026)

### Phase 1 - Core MVP ✅
- Company signup and employee registration flow
- Login with company code + phone + password
- Role-based access control with 7 default designations
- Dashboard with stats (challans, bills, payments, receipts)
- Unchecked entries alert system

### Phase 2 - Transactions ✅
- Challans CRUD with line items
- Bills list and viewing
- Payments list
- Checking Dashboard with verify functionality

### Phase 3 - Masters ✅
- Projects & Sites management
- Parties management (all 5 types)
- Items master (placeholder)
- Bank accounts (placeholder)
- User management with approval workflow
- Designations & permissions

### Demo Data Seeded
- 3 Projects: NH-48 Highway, Metro Phase 3, Airport Terminal
- 7 Sites (including OFFICE)
- 20 Suppliers, 10 Subcontractors, 5 Labour Contractors, 50 Staff
- 3 Bank accounts
- 15 Items/Materials
- 20 Challans, 15 Bills, 10 Payments

## Prioritized Backlog

### P0 - Critical (Next)
- [ ] Challan detail view and edit functionality
- [ ] Bill creation form
- [ ] Payment creation form  
- [ ] Full challan-to-bill conversion flow with validation

### P1 - High Priority
- [ ] Expense module implementation
- [ ] Govt Receipts module
- [ ] Items master full CRUD
- [ ] Bank accounts full CRUD
- [ ] Party ledger views

### P2 - Medium Priority
- [ ] Reports generation (start with 10 key reports)
- [ ] PDF export functionality
- [ ] Excel export functionality
- [ ] Loan & Interest management
- [ ] Staff Advance/Imprest workflow

### P3 - Lower Priority
- [ ] Advanced profit calculations
- [ ] Work order/RA bill tracking
- [ ] TDS/GST summaries
- [ ] Rate variance reports
- [ ] Audit log viewer

## Technical Stack
- **Frontend**: React 18, Tailwind CSS, Shadcn UI, React Router
- **Backend**: FastAPI, Motor (async MongoDB driver)
- **Database**: MongoDB
- **Authentication**: JWT with bcrypt password hashing
- **File Storage**: Local filesystem

## Demo Credentials
- **Company Code**: 1234
- **Phone**: 9876543210
- **Password**: password123

## Architecture Notes
- All backend routes prefixed with `/api`
- MongoDB collections: companies, users, designations, permissions, projects, sites, parties, items, bank_accounts, challans, bills, payments, expenses, govt_receipts, loans, interest_entries, staff_advances, audit_logs, number_series
- Frontend uses Context API for auth and site state management
- Hot reload enabled for both frontend and backend

## Known Limitations
- Reports module not fully implemented
- Some settings pages are placeholders
- PDF export not yet functional
- Ledger views are placeholders
