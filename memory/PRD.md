# Construction ERP - Product Requirements Document

## System: 351 APIs, 66 pages, 51 collections, 161 reports, 218 V&V tests, 375K+ rows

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

## ServerSelect Component (Feb 2026)
- React Portal rendering (escapes glass-card backdrop-blur stacking context)
- Debounced server-side search (200ms) via /api/masters/smart/* endpoints
- MongoDB regex search with relevance scoring (exact=100, prefix=50, contains=10)
- Pages: PaymentForm, P2DealForm, SalaryEntry, StaffAdvances, AdjustmentForm, DetailedReports, ReportsCenter, P2Dashboard, P2Reports, Ledgers, Loans, OutstandingReceivables, RoznamchaLedger

## Mobile Optimization (Feb 2026)
- Global CSS utility classes: page-header, hero-amount, hero-row, filter-bar
- Responsive page headers stack on mobile (< 640px)
- Hero amounts scale down on mobile
- Filter bars wrap with flex-grow
- KPI cards compact on mobile
- Glass-card padding reduced on mobile
- Detail pages: BillDetail, ChallanDetail, PaymentDetail, ExpenseDetail, P2DealDetail, SiteTransferDetail
- Filter pages: FDPage, BGPage
- Layout: Mobile hamburger menu + slide-in sidebar already in place

## CI Pipeline (Feb 2026)
- Script: /app/backend/ci_pipeline.sh (279 lines)
- Modes: --smoke (66 tests, ~1min), full (218 tests, ~2min), --report-only
- Stages: Preflight → Discovery → V&V Harness → DB Invariants → Performance SLA → Flight Readiness Report
- Reports: /app/test_reports/ci/vv_report_*.json
- Schedule: `0 2 * * * cd /app/backend && ./ci_pipeline.sh >> /var/log/ci_pipeline.log 2>&1`
- Verdict: GO (smoke: 66/66 passed, full: 218/218 passed)

## Auth: company_code + phone | Test: 1234 / 9876543210
## V&V: 218/218 PASS, 0 performance regressions
## Smart endpoints: p95 < 125ms on 375K+ dataset
