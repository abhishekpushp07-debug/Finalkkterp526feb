# Construction ERP - Product Requirements Document

## System: 358 APIs, 67 pages, 52 collections, 160+ reports, 266 V&V+FRR tests, 375K+ rows

## FRR Status: GO FOR LAUNCH (Feb 2026)
- 266/266 tests PASS (218 V&V + 48 FRR campaign)
- 0 crash, 0 data violations, 0 security bypasses
- All p95 within SLA, dropdown search < 180ms

## Block B: Ledger Site Filter + Export (Feb 2026)
- `/api/ledgers/{party_id}` — `site_ids` param (comma-separated, backward compatible)
- `/api/ledgers/{party_id}/export/excel` + `/export/pdf` with same filters
- Frontend: Multi-select site filter + Excel/PDF buttons

## Block C: 40-Point Analysis + Site Summary (Feb 2026)  
- `/api/simple-reports/company/detailed-analysis` — 40 KPIs + 9-column site table
- Status = Cheque Amount - (Bill Value + Payment), color-coded
- Office as site, execution sites first

## Block A: Backup & Restore (Feb 2026)
- mongodump + gzip → dual-write local + server → SHA256 checksums
- 90-day retention, daily scheduler 2AM UTC
- Admin UI at `/settings/backups`

## Previous: Searchable Dropdowns, AdvancedFilters, Mobile Optimization, CI Pipeline
## Auth: company_code + phone | Test: 1234 / 9876543210
