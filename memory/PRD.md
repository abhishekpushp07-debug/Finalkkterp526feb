# Construction ERP - Product Requirements Document

## Core Accounting Rules (Immutable)
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Challans = NEVER expense.
- Site-to-site transfers: eliminated at company level by default.
- Roznamcha: Only DEBIT-as-EXPENSE entries count. Wallet transfers = expense.
- P2 commission = Office Site expense -> company P&L overhead.
- FD principal = Asset (NOT expense). FD interest = Income (site or office).
- BG charges = Site expense -> site P&L + company P&L.
- Staff salary site: assigned_site_id on party -> salary posts to that site. Default = Office.

## Modules
1. **Challans/Bills/Payments** - Core transaction engine
2. **Site Transfers** - Inter-site material movement with stock tracking
3. **Outstanding Payables/Receivables** - Universal, includes P2 pending + BG unpaid charges
4. **Roznamcha** - Cash wallet management with double-entry transfers
5. **P2** - GST bill commission tracking with partial receipts
6. **FD** - Fixed Deposit asset tracking (NOT expense)
7. **BG** - Bank Guarantee with charges as site expenses, FD linkage
8. **Inventory** - Stock management with GRN, consumption, transfers
9. **Salary Entry** - Staff salary payments with auto site resolution
10. **Reports** - 85+ reports across 9 sections

## Report Sections (85+ total)
- Quick/Simple (12), Comprehensive (10), Expense (10), Inventory (10)
- Detailed (6), Site Transfer (10), Roznamcha (5), FD & BG (6), P2 (5)
- Legacy (9), Outstanding (2)

## DB Collections (45+)
- Critical: bills, challans, payments, expenses, govt_receipts, inventory_stock
- Roznamcha: roznamcha_wallets, roznamcha_entries, roznamcha_expenses
- P2: p2_deals, p2_receipts, p2_expenses
- FD/BG: fd_master, bg_master, bg_charges, bg_expenses, fd_income
- Salary: salary_entries

## QA Status (as of Feb 2026)
- 83-test QA harness (v1+v2): ALL PASS
- 40-test FD/BG module: ALL PASS
- 26-test P2 module: ALL PASS
- 19-test Salary module: ALL PASS
- Unique compound indexes on bills/challans/payments
- 25+ performance indexes across collections

## Auth
Login: company_code + phone. Test: 1234 / 9876543210

## Completed (Feb 2026)
- [x] Salary Entry Module with auto site resolution (staff_assigned / office_default / admin_override)
- [x] BG unpaid charges integrated into Outstanding Payables report
- [x] Salary Entry sidebar navigation
- [x] Comprehensive testing: 19/19 backend + frontend tests passing

## Upcoming Tasks
- Nightly CI pipeline for automated regression testing
- Mobile optimization for full app
- Saved Filters/Views for reports
- Enhanced audit trail with detailed logging

## Future/Backlog
- Load/soak testing with 500K-row dataset
- RBAC enforcement review across all new modules
- Export optimization for large datasets
