# Construction ERP - Product Requirements Document

## System: 343+ APIs, 66 pages, 50 collections, 161 reports, 218 V&V tests, 375K+ rows

## All Fixes Completed (Feb 2026)
- [x] Bill/Challan detail: grand_total with discount/freight/labour/other/GST breakdown
- [x] P2 supplier-only validation (server-side)
- [x] P2 supplier summary endpoint + Dashboard toggle (Deals ↔ Supplier Summary)
- [x] P2 deal form filters to suppliers only
- [x] Site-to-site transfers shown in Bills list with "Site Transfer" badge
- [x] Bill detail shows source/dest site for site_to_site document_type
- [x] 2-step site transfer: POST /api/site-transfers/{id}/quick-complete (atomic)
- [x] SearchableSelect component (debounced, keyboard search, large dataset support)
- [x] 30s verification cooldown (server + UI countdown)
- [x] Roznamcha quick-actions on wallet cards
- [x] Remarks in tables + ledger + checking
- [x] Report caching (4 hot endpoints, 92-99% speedup)
- [x] ResponsiveTable on 10 pages, SavedFilters, CSV export, token refresh, RBAC

## Auth: company_code + phone | Test: 1234 / 9876543210
