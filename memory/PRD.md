# Construction ERP - Product Requirements Document

## System: 343+ APIs, 66 pages, 51 collections, 161 reports, 218 V&V tests, 375K+ rows

## Searchable Dropdowns (ALL 280+ across 51 pages)
- Patched Shadcn SelectContent globally — auto search when >5 items (client-side)
- ServerSelect component for large datasets — server-side MongoDB regex search via Portal
- Deployed to 13 pages (5 form + 8 filter/report pages)
- Backend smart endpoints optimized: /api/masters/smart/{parties,items,suppliers,vehicles}

## AdvancedFilters (9 report pages + Ledger)
- ReportsCenterPage (60 reports), DetailedReportsPage (6), ExpenseReportsPage (10)
- FDBGReportsPage (6), P2ReportsPage (5), RoznamchaReportsPage (5)
- SiteTransferReportsPage (10), InventoryReportsNewPage (10), LedgersPage
- Filters: amount min/max, keyword, check status, payment mode (per page context)
- SimpleReportsPage excluded (already has 26 rich filters)

## ServerSelect Component (NEW - Feb 2026)
- React Portal rendering (escapes glass-card backdrop-blur stacking context)
- Debounced server-side search (200ms) via /api/masters/smart/* endpoints
- MongoDB regex search with relevance scoring (exact=100, prefix=50, contains=10)
- Initial options loaded on mount (top 30 alphabetically)
- Pages: PaymentForm, P2DealForm, SalaryEntry, StaffAdvances, AdjustmentForm, DetailedReports, ReportsCenter, P2Dashboard, P2Reports, Ledgers, Loans, OutstandingReceivables, RoznamchaLedger

## Auth: company_code + phone | Test: 1234 / 9876543210
## V&V: 218/218 PASS, 0 performance regressions
## Smart endpoints: p95 < 125ms on 375K+ dataset
