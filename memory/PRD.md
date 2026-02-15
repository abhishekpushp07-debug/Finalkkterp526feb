# Construction ERP - Product Requirements Document

## Profit Calculation Rules
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Daily Kharch = entries. Challans = NEVER expense.
- Site-to-site transfers: expense at destination, income at source. Company-level: net zero (eliminated).
- Roznamcha: Only DEBIT entries marked as EXPENSE count as company cost. Wallet transfers are NEVER expense.
- Single source: `profit_engine.py` with `include_internal_transfers` toggle.

## Site-to-Site Transfer Flow
Create → Approve → Dispatch (stock OUT source + challan) → Receive (stock IN dest + bill) → Close

## Roznamcha (Daily Cash Register) Module
- Wallets: STAFF/SITE/OFFICE with opening balance and running balance
- Transfers: Double-entry engine (DEBIT source + CREDIT destination)
- Expenses: DEBIT entries with detailed payment form (paid_to, category, site allocation)
- Reports: 5 reports + profit engine integration

## Auth (No Passwords)
Login: company_code + phone.

## Accounts
- Sharma Construction: 1234 / 9876543210

## Report Sections (126+ total)
- Reports Hub, Quick (12+), Comprehensive (10), Expense (10), Inventory (10), Detailed (6), Site-to-Site (10), Roznamcha (5), Legacy (9)

## Completed Features
- All backend modules (profit engine, site transfers, outstanding, roznamcha)
- All frontend pages (site transfers, outstanding, roznamcha, reports)
- Full QA harness: 38 tests covering Reports, Invariants, Security, Performance, Data Integrity, CRUD, Edge Cases

## QA Results (Feb 15, 2026)
- **38/38 tests PASSED** across 7 test layers
- Data integrity fixes: 44 duplicate document numbers fixed, 1 negative stock corrected, 19 amount inconsistencies fixed
- All 50+ report endpoints tested (catalogs + individual)
- Security: Auth enforcement, IDOR, SQLi, XSS, stack trace leak prevention — all PASSED
- Performance: All list endpoints <800ms, all reports <15s, dashboard <2s, search <500ms
- Business invariants: Bill/challan math, inventory non-negative, roznamcha double-entry, wallet balance consistency — all PASSED

## Future/Backlog
- Mobile optimization
- Saved Filters/Views for reports
- Enhanced audit trail logging
- Number series atomicity for concurrent access
