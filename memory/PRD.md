# Construction ERP - Product Requirements Document

## Core Accounting Rules (Immutable)
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Challans = NEVER expense.
- Site-to-site transfers: eliminated at company level by default.
- P2 commission = Office Site expense. FD = Asset. BG charges = Site expense.
- Staff salary: assigned_site_id -> posts to that site, else Office.

## System Scale
- 343 API endpoints, 66 pages, 50 DB collections, 119 indexes
- 161 report endpoints, 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## Key Components
- **ResponsiveTable**: Desktop table + mobile card view (md: breakpoint), used on Bills, Payments, Challans, Salary, Outstanding Payables
- **SavedFilters**: Reusable filter preset component (max 10 per page per user), used on Bills, Payments, Challans
- **SkeletonTable**: Loading state for all table pages
- **Token Refresh**: Auto-refresh every 20h via AuthContext, POST /api/auth/refresh
- **Rate Limiting**: 10 attempts/60s per IP, 5-min lockout on login
- **CSV Export**: Client-side on list pages + server-side POST /api/export/report format=csv
- **RBAC**: 55+ permissions across 14 modules

## Auth
Login: company_code + phone. Test: 1234 / 9876543210. JWT 24h expiry with auto-refresh.

## QA Status
- 218/218 V&V tests pass at 375K+ scale
- Zero performance regressions across all endpoints
- All SLAs met (List <500ms, Reports <7s)
- All DB invariants pass

## Completed (Feb 2026)
- [x] Core ERP: Bills, Challans, Payments, Expenses, Receipts
- [x] Modules: Roznamcha, P2, FD, BG, Site Transfers, Inventory, Salary
- [x] 161 report endpoints across 13 sections
- [x] ResponsiveTable on 5 key pages (mobile card view)
- [x] Saved Filters system (CRUD + frontend component)
- [x] Token refresh + auto-refresh
- [x] Rate limiting on login + audit logging
- [x] CSV export on all list pages + server-side
- [x] RBAC: 55+ permissions, newer modules covered
- [x] Load tested at 375K+ rows, zero regressions

## Upcoming/Future
- Apply ResponsiveTable to remaining pages (Expenses, Receipts, FD, BG, P2)
- Enhanced audit trail with IP logging
- Scale to 1M+ rows with MongoDB sharding
- Redis caching for hot paths
