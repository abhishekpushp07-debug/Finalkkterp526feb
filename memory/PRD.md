# Construction ERP - Product Requirements Document

## Original Problem Statement
Production-ready ERP web app for Indian Government Contractor. Multi-site ERP with Challan-to-Bill workflow, Checking Dashboard, accrual-based profit calculation. 7 RBAC roles with company codes.

## Auth Flow (Simplified - NO passwords)
- **Company Signup**: Company name + Admin name + Phone → auto-generates 4-digit company code
- **Employee Signup**: Company code + Name + Phone → pending approval by admin
- **Login**: Company code + Phone number (admin auto-approved, employees need admin approval + designation)
- **Admin approves** employees via Users page, assigns designation → employee can then login

## Tech Stack
- React + Tailwind + Shadcn UI + Recharts | FastAPI + Motor + MongoDB | JWT auth

## Architecture
```
Backend routers: auth, transactions, inventory, masters, finance, dashboard,
  reports_comprehensive(60), reports_simple(25), reports_expense(10), reports_inventory(10),
  export(universal PDF/Excel), stock_count, payment_types, uploads
```

## Implemented Features
- Full ERP: Challans, Bills, Payments, Expenses, Govt Receipts, Checking, Ledgers
- Inventory: GRN, Consumption, Transfer, Adjustment, Stock Count + Challan auto-inventory
- Enhanced Pricing: discount(flat/%), transport, labour, other charges, GST in Challan+Bill forms
- 17 Configurable Payment Types with party-type filtering
- 105 Reports: Hub page + Quick(25) + Full(60) + Expense(10) + Inventory(10) with PDF/Excel export
- Vibrant Dashboard: 1-year default, side filter panel (sites, time frame, party types, verification)
- Smart Selectors, Rate Contracts, Item-Unit/Supplier mappings

## Active Accounts
- Sharma Construction: code=1234, phone=9876543210 (Rajesh Sharma)
- Kkt Constructions: code=8589, phone=7004186276 (Abhishek Pushp)

## Remaining/Future
- Mobile optimization
- Saved Filters/Views for reports
- Full audit trail
- Bulk import/export of master data
