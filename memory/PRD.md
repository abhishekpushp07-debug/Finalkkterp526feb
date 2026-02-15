# Construction ERP - Product Requirements Document

## Profit Calculation Rules
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Daily Kharch = entries. Challans = NEVER expense.
- Site-to-site transfers: expense at destination, income at source. Company-level: net zero (eliminated).
- Single source: `profit_engine.py` with `include_internal_transfers` toggle.

## Site-to-Site Transfer Flow
Create → Approve → Dispatch (stock OUT source + challan) → Receive (stock IN dest + bill) → Close
- Challan/Bill get `document_type: "site_to_site"`
- Bill gets `bill_type: "site_transfer_bill"`
- Profit engine excludes site_to_site from supplier_bill_expense

## Auth (No Passwords)
Signup: name + phone → 4-digit code. Login: code + phone.

## Accounts
- Sharma Construction: 1234 / 9876543210
- Kkt Constructions: 8589 / 7004186276

## Report Sections (121 total)
- Reports Hub, Quick (25), Full (60), Expense (10), Inventory (10), Detailed (6), Site-to-Site (10)

## Key Modules
- Outstanding Payables: Universal (all party types)
- Outstanding Receivables: Govt (expected-received) + Party receivable entries
- Expense Reports: Total company expenses (supplier bills + payments + daily kharch)
- Reconciliation view at /api/profit-settings/reconciliation

## Completed Features (Feb 2026)

### Backend (All Complete)
- Configurable profit/expense engine
- Site-to-Site transfer workflow with inventory & accounting
- Universal Outstanding Payables/Receivables
- Custom date filters on all report endpoints
- 10 Site Transfer Reports
- Universal PDF/Excel export
- Passwordless auth flow
- Reports Hub (105+ reports)

### Frontend (Feb 15, 2026)
- Site Transfers: List page, Create form, Detail page with status timeline & workflow actions
- Outstanding Payables: Universal view with Party Type/Site/Date filters, summary tiles
- Outstanding Receivables: Universal view with filters, Receivable Entry creation modal
- Site Transfer Reports: 10-report catalog with date filters and PDF/Excel export
- Navigation: Sidebar updated with Site Transfers, Payables, Receivables, Site Transfer Reports

## Upcoming Tasks
- **P1: Roznamcha (Daily Cash Register) Module** — Full stack
  - Backend: Wallet schema, double-entry transfer engine, expense capture
  - Frontend: Wallet setup, staff/site ledger views, transfer forms, expense entry
  - Integration with profit engine + Roznamcha reports

## Future/Backlog
- Mobile optimization
- Saved Filters/Views for reports
- Enhanced audit trail logging
