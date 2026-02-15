# Construction ERP - Product Requirements Document

## Original Problem Statement
Production-ready ERP web app for Indian Government Contractor.

## CRITICAL: Profit Calculation Rules (Feb 2026 Fix)
- **Supplier expense** = BILL value (accrual) — suppliers give credit, bill = expense even if unpaid
- **Non-supplier expense** = PAYMENT value (cash basis) — labour, subcontractor, staff, interest
- **Daily Kharch** (fuel, travel, petty) = expense from Expenses module
- **Challans** = NEVER expense (receiving record only)
- **Supplier payments** = cashflow/dues only, NOT profit expense
- Single source of truth: `profit_engine.py` → `calculate_profit()` and `calculate_profit_by_site()`
- All reports call the profit engine. Reconciliation view proves challan exclusion.

## Architecture
```
/app/backend/
  profit_engine.py        - THE profit calculation engine (single source of truth)
  routers/
    profit_settings.py    - Configurable profit rules + Reconciliation view
    reports_comprehensive.py - 60 reports (Financial Summary, Profitability, Site Performance CORRECTED)
    reports_simple.py     - 25 reports (Gross Profit, Net Profit CORRECTED)
    + auth, transactions, inventory, masters, finance, dashboard, export, etc.
```

## Active Accounts
- Sharma Construction: code=1234, phone=9876543210
- Kkt Constructions: code=8589, phone=7004186276

## Auth Flow (No Passwords)
- Company Signup: name + phone → 4-digit code
- Login: code + phone only
- Employee Signup: code + name + phone → pending approval

## Features Summary
- Full ERP: Challans, Bills, Payments, Daily Kharch, Receipts, Checking, Ledgers
- Inventory: GRN, Consumption, Transfer, Stock Count + Challan auto-inventory
- Enhanced Pricing: discount, GST, charges in Challan+Bill forms
- 18 configurable Payment Types with inline add-new
- 111 Reports: Hub + Quick(25) + Full(60) + Expense(10) + Inventory(10) + Detailed(6)
- Universal PDF/Excel export
- Vibrant Dashboard with widget customization + side filters
- Full Audit Trail with designation tracking
- Checked challan → auto-checked bill conversion
