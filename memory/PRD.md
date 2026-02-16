# Construction ERP - Product Requirements Document

## Core Accounting Rules (Immutable)
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Challans = NEVER expense.
- Site-to-site transfers: eliminated at company level by default.
- Roznamcha: Only DEBIT-as-EXPENSE entries count. Wallet transfers != expense.
- P2 commission = Office Site expense -> company P&L overhead.
- FD principal = Asset (NOT expense). FD interest = Income (site or office).
- BG charges = Site expense -> site P&L + company P&L. Unpaid BG charges appear in Outstanding Payables.
- Staff salary site: assigned_site_id on party -> salary posts to that site. Default = Office.

## System Scale
- 343 API endpoints across 28 modules
- 66 frontend pages
- 50 DB collections, 119 indexes
- 161 report endpoints across 13 sections
- 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## Security
- JWT auth with 24h token expiry
- Rate limiting: 10 attempts/60s per IP, 5min lockout
- Login audit logging (module=auth, action=login)
- RBAC: 55+ permissions across 14 modules
- New permissions: salary, FD, BG, P2, roznamcha, site_transfer, export

## Mobile
- ResponsiveTable component: Desktop table + Mobile card view (md: breakpoint)
- Mobile sidebar collapse with hamburger menu
- Grid-based filter layouts
- Skeleton loading states

## Export
- Excel, PDF, and CSV export support
- CSV export on Outstanding Payables page (client-side)
- Server-side CSV via POST /api/export/report format=csv
- Filter-respecting exports

## Auth
Login: company_code + phone. Test: 1234 / 9876543210

## Completed (Feb 2026)
- [x] Salary Entry Module with auto site resolution
- [x] BG unpaid charges in Outstanding Payables
- [x] Nightly CI pipeline with 218-test harness
- [x] Load testing at 375K+ rows — all SLAs pass
- [x] Mobile responsive tables (ResponsiveTable component)
- [x] RBAC: 13 new permissions for newer modules + migration
- [x] Auth: Rate limiting (10/60s, 5min lockout) + login audit
- [x] CSV export support (server + client-side)
- [x] Zero performance regressions verified

## Upcoming/Future
- Mobile optimization for remaining pages
- Saved Filters/Views for reports
- Enhanced audit trail with detailed logging
- Scale to 1M+ rows with sharding strategy
- Token refresh + session rotation
