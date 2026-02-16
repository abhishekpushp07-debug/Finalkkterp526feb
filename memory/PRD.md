# Construction ERP - Product Requirements Document

## System Scale
- 343 API endpoints, 66 pages, 50 DB collections, 119 indexes
- 161 report endpoints, 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## Verification Cooldown (30s)
- Server-enforced: HTTP 429 if `now < created_at + 30s`
- UI countdown timer on CheckingPage: shows "Xs" badge + disables verify button
- Countdown in verify dialog: amber warning with live seconds
- Both Approve and Reject disabled during cooldown

## Roznamcha Entry Visibility
- Wallet cards: Transfer + Spend quick-action buttons visible directly
- Empty state: "Create First Wallet" CTA button
- Quick actions: `?action=transfer/expense` auto-open modals on ledger
- Ledger page: Transfer + Spend (Expense) buttons in header

## Remarks
- Stored in all transaction types (challan, bill, payment, expense, receipt, salary)
- Forms: textarea input already present in all create/edit forms
- Tables: grey italic subtext via ResponsiveTable `remarkKey` prop (Bills, Payments, Challans, Expenses)
- Checking page: remarks shown below entry number
- Ledger view: remarks shown below description in grey italic
- CSV exports: included in all exports

## Report Caching (4 hot endpoints)
- Dashboard stats: 60s TTL (92% speedup)
- Site profit: 120s TTL (92% speedup)
- Expense summary: 90s TTL (99% speedup)
- Financial summary: 90s TTL (98% speedup)

## Auth
Login: company_code + phone | Test: 1234 / 9876543210
JWT 24h expiry + auto-refresh (20h) + rate limiting (10/60s, 5min lockout)

## Completed (Feb 2026)
- [x] Full ERP: 10 modules, 161 reports, 10 responsive table pages
- [x] 30s verification cooldown (server + UI countdown timer)
- [x] Roznamcha wallet quick actions (Transfer/Spend on cards)
- [x] Remarks in all forms + tables + ledger + checking + exports
- [x] Report caching layer (4 endpoints, 92-99% speedup)
- [x] SavedFilters on Bills, Payments, Challans, Expenses
- [x] Token refresh + RBAC (55+ permissions)
- [x] 218/218 V&V tests pass, zero regressions

## Upcoming
- Enhanced audit trail with IP logging
- Scale to 1M+ with Redis + MongoDB sharding
