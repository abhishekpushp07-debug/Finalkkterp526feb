# Construction ERP - Product Requirements Document

## System: 343+ APIs, 66 pages, 50 collections, 161 reports, 218 V&V tests, 375K+ rows

## Searchable Dropdowns
- Patched Shadcn Select component globally: all 280+ dropdowns across 51 pages now have built-in search
- Auto-activates when >5 options, type-to-filter, keyboard navigation, "No matches" state
- Zero page-level code changes — single component patch

## Advanced Filters
- AdvancedFilters component on: ReportsCenterPage (60 reports), DetailedReportsPage, LedgersPage
- Collapsible section with: amount min/max, keyword search, payment mode, check status
- Active filter count badge, Clear All button

## Quick-Complete (2-Step Transfer)
- SiteTransferDetailPage: "Quick Complete (2-Step)" button for requested/approved transfers
- Atomic: stock OUT + stock IN + bill creation + close in one operation
- Confirmation dialog before execution

## Auth: company_code + phone | Test: 1234 / 9876543210
## V&V: 218/218 PASS, 0/17 performance regressions
