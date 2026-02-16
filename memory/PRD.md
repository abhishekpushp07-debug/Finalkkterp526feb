# Construction ERP - Product Requirements Document

## System Scale
- 343 API endpoints, 66 pages, 50 DB collections, 119 indexes
- 161 report endpoints, 218 automated V&V tests
- 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## V&V Status (Feb 2026)
- 218/218 V&V tests PASS
- 226/226 GET endpoints return 200 (0 server errors)
- 15/15 key pages render without React Error Overlay
- Console "hydration errors" = Emergent Platform dev instrumentation (not our code)
- All 4 cached reports: 92-99% speedup on warm hits

## Key Features
- 10 modules: Bills, Challans, Payments, Expenses, Receipts, Salary, FD, BG, P2, Roznamcha
- ResponsiveTable on 10 pages (mobile card view)
- Report caching (4 hot endpoints)
- 30s verification cooldown (server + UI countdown)
- Saved Filters, CSV export, token refresh, RBAC

## Auth: company_code + phone | Test: 1234 / 9876543210
