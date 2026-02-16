# Construction ERP - Product Requirements Document

## System: 343+ APIs, 66 pages, 50 collections, 161 reports, 218 V&V tests, 375K+ rows

## Searchable Dropdowns (ALL 280+ across 51 pages)
- Patched Shadcn SelectContent globally — auto search when >5 items
- Zero page-level code changes

## AdvancedFilters (9 report pages + Ledger)
- ReportsCenterPage (60 reports), DetailedReportsPage (6), ExpenseReportsPage (10)
- FDBGReportsPage (6), P2ReportsPage (5), RoznamchaReportsPage (5)
- SiteTransferReportsPage (10), InventoryReportsNewPage (10), LedgersPage
- Filters: amount min/max, keyword, check status, payment mode (per page context)
- SimpleReportsPage excluded (already has 26 rich filters)

## Auth: company_code + phone | Test: 1234 / 9876543210
## V&V: 218/218 PASS, 0/17 performance regressions
