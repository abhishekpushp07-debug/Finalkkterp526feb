# Construction ERP - Product Requirements Document

## Profit Calculation Rules
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Daily Kharch = entries. Challans = NEVER expense.
- Site-to-site transfers: expense at destination, income at source. Company-level: net zero (eliminated).
- Roznamcha: Only DEBIT entries marked as EXPENSE count as company cost. Wallet transfers are NEVER expense.
- Single source: `profit_engine.py` with `include_internal_transfers` toggle.

## Site-to-Site Transfer Flow
Create → Approve → Dispatch (stock OUT source + challan) → Receive (stock IN dest + bill) → Close
- Challan/Bill get `document_type: "site_to_site"`
- Bill gets `bill_type: "site_transfer_bill"`
- Profit engine excludes site_to_site from supplier_bill_expense

## Roznamcha (Daily Cash Register) Module
- **Wallets**: STAFF / SITE / OFFICE types with opening balance and running balance
- **Transfers**: Double-entry engine (DEBIT source + CREDIT destination linked by transfer_id) — NOT expense
- **Expenses**: DEBIT entries marked as EXPENSE with detailed payment form (paid_to, category, site allocation, payment_mode)
- **Checking**: Expense entries flow to review (unchecked → checked/rejected)
- **Reports**: 5 reports (Wallet Balances, Transfers Summary, Site Cash Spent, Staff Cash Spent, Pending Unchecked)
- **Profit Integration**: roznamcha_expenses included in overhead bucket of profit engine
- **Collections**: roznamcha_wallets, roznamcha_entries, roznamcha_expenses

## Auth (No Passwords)
Signup: name + phone → 4-digit code. Login: code + phone.

## Accounts
- Sharma Construction: 1234 / 9876543210
- Kkt Constructions: 8589 / 7004186276

## Report Sections (126 total)
- Reports Hub, Quick (25), Full (60), Expense (10), Inventory (10), Detailed (6), Site-to-Site (10), Roznamcha (5)

## Key Modules
- Outstanding Payables: Universal (all party types)
- Outstanding Receivables: Govt (expected-received) + Party receivable entries
- Expense Reports: Total company expenses (supplier bills + payments + daily kharch + roznamcha expenses)
- Reconciliation view at /api/profit-settings/reconciliation

## Completed Features

### Backend
- Configurable profit/expense engine with roznamcha integration
- Site-to-Site transfer workflow with inventory & accounting
- Universal Outstanding Payables/Receivables
- Custom date filters on all report endpoints
- 10 Site Transfer Reports + 5 Roznamcha Reports
- Roznamcha: Wallets, Double-entry transfer engine, Expense capture, Ledger, Expense review
- Universal PDF/Excel export
- Passwordless auth flow
- Reports Hub (126+ reports)

### Frontend (Feb 15, 2026)
- Site Transfers: List, Create form, Detail with workflow actions
- Outstanding Payables/Receivables: Universal views with filters
- Site Transfer Reports: 10-report catalog
- Roznamcha Wallets: Setup page with wallet cards, create modal, click-to-ledger
- Roznamcha Ledger: Credit/Debit columns with running balance, Transfer modal, Expense modal
- Roznamcha Transfer: Quick transfer form with balance display
- Roznamcha Expense Review: Filterable list with check/reject actions
- Roznamcha Reports: 5-report catalog with date filters and export
- Sidebar organized into sections (Main, Roznamcha, Settings)

## Future/Backlog
- Mobile optimization
- Saved Filters/Views for reports
- Enhanced audit trail logging
