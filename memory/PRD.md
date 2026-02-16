# Construction ERP - Product Requirements Document

## System Scale
- 343 API endpoints, 66 pages, 50 DB collections, 119 indexes
- 161 report endpoints, 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## ResponsiveTable Coverage (10 pages)
Bills, Payments, Challans, Salary, Outstanding Payables, Expenses, Receipts, FD, BG, P2

## Caching Layer
- In-memory TTL cache (Redis-compatible interface, swaps to Redis in production)
- Dashboard stats: 60s TTL (265ms → 22ms = 92% speedup)
- Site profit report: 120s TTL (356ms → 28ms = 92% speedup)
- Cache stats: GET /api/cache/stats | Flush: POST /api/cache/flush (admin)

## Auth: company_code + phone | Test: 1234 / 9876543210

## Completed (Feb 2026)
- [x] Core ERP + 10 modules + 161 reports
- [x] ResponsiveTable on all 10 data pages
- [x] SavedFilters on Bills, Payments, Challans, Expenses
- [x] Token refresh + auto-refresh (20h)
- [x] Rate limiting + login audit
- [x] CSV export on all list pages
- [x] RBAC: 55+ permissions
- [x] Report caching (dashboard 92%, site-profit 92% speedup)
- [x] Load tested at 375K+ rows, 218/218 tests pass

## Upcoming
- Enhanced audit trail with IP logging
- Scale to 1M+ rows with Redis + MongoDB sharding
