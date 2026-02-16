# Construction ERP - Product Requirements Document

## System: 351+ APIs, 67 pages, 52 collections, 161 reports, 218 V&V tests, 375K+ rows

## Recent: Block B+C+A Implementation (Feb 2026)

### Block B: Ledger Site Filter + Export
- `/api/ledgers/{party_id}` — added `site_ids` param (comma-separated, optional)
- `/api/ledgers/{party_id}/export/excel` — Export with same filters as screen
- `/api/ledgers/{party_id}/export/pdf` — Export with same filters as screen  
- Frontend: LedgersPage with multi-select site filter, Excel/PDF buttons, Site column in table
- Backward compatible: existing calls without site_ids work unchanged

### Block C: Company Detailed 40-Point Analysis + Site Summary
- New endpoint: `/api/simple-reports/company/detailed-analysis`
- Part A: 40 KPIs (revenue, expenses, profit, counts, cash position, outstanding, FD/BG/Loans)
- Part B: 9-Column Site Summary Table (Bill Value, Non-Supplier Cost, Total Cost, Gross/Cheque Received, Difference, Status)
- Office treated as site, execution sites first
- Filters: date range, site_ids, include/exclude office
- Export via existing universal export system
- Added to Simple Reports catalog under "Company Profit & Summary"

### Block A: Backup & Restore System
- Backend: `/app/backend/routers/backup.py` — full BackupService
- mongodump + gzip archive → dual-write to local + server paths
- SHA256 checksums with integrity validation
- 90-day retention with safe cleanup (never deletes last 2 days)
- Daily scheduler at 2 AM UTC (background thread)
- Admin APIs: list, run-now, restore, cleanup, restore-yesterday
- Frontend: `/settings/backups` — BackupPage with history table, Run Now, Restore dialog
- Restore requires typed confirmation: "RESTORE ERP TO <DATE>"
- backup_logs collection tracks all operations

## Previous Features
### Searchable Dropdowns (ALL 280+)
- Client-side patch on Shadcn Select + ServerSelect for large datasets
### AdvancedFilters (9 report pages + Ledger)
### Mobile Optimization (CSS utilities)
### CI Pipeline (ci_pipeline.sh — 218 tests)

## Auth: company_code + phone | Test: 1234 / 9876543210
## V&V: 218/218 PASS, 0 regressions
