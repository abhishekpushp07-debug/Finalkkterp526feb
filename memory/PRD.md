# Construction ERP - Product Requirements Document

## System: 343 APIs, 66 pages, 50 collections, 161 reports, 218 V&V tests, 375K+ rows

## Critical Fixes (Feb 2026)
- [x] Bill/Challan detail: Shows grand_total (not total_amount), displays discount/freight/labour/other/GST breakdown
- [x] P2 supplier-only: Server rejects non-supplier party_type with clear error
- [x] P2 supplier summary: GET /api/p2/supplier-summary (aggregation per supplier)
- [x] 30s verification cooldown (server + UI countdown)
- [x] Roznamcha quick-actions on wallet cards
- [x] Remarks in tables + ledger + checking page
- [x] Report caching (4 hot endpoints, 92-99% speedup)
- [x] ResponsiveTable on 10 pages, SavedFilters, CSV export, token refresh, RBAC

## Upcoming
- Searchable dropdowns (SearchableSelect component)
- Advanced report filters (collapsible section)
- Site-to-site transfer as bill in bill list
- 2-step site transfer workflow

## Auth: company_code + phone | Test: 1234 / 9876543210
