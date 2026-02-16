# Construction ERP - Product Requirements Document

## System: 358 APIs, 67 pages, 52 collections, 160+ reports
## Status: PRODUCTION READY — Clean system, multi-company

## Auth Flow (Production - Feb 2026)
- **Admin Signup**: Company Name + Owner Name + Choose 4-Digit Code + Phone → Company created, admin is ACTIVE
- **Employee Signup**: Company Code + Phone + Name → PENDING until admin approves
- **Login**: Company Code + Phone → JWT with company_id scope
- Company code: unique, 4 digits, chosen by admin (not auto-generated)
- Phone: unique per company
- Employee approval: admin approves from Users page → ACTIVE
- Multi-tenant: strict company_id isolation on all APIs

## Production Data Wipe (Feb 2026)
- `/api/admin/backups/wipe` — dry_run mode + confirmed wipe
- Takes backup before wipe automatically
- 375,960 documents wiped, backup preserved
- System clean for real companies

## Previous Features (All Intact)
- Ledger site filter + Excel/PDF export
- 40-Point Company Analysis + Site Summary
- Backup & Restore (dual-write, 90-day retention, daily scheduler)
- Searchable dropdowns (280+ client-side, 13 server-side)
- AdvancedFilters on 9 report pages
- Mobile optimization
- CI Pipeline (218+ tests when seeded)
- ResponsiveTable on all list pages

## Test Credentials (Production)
- Company: Sharma Construction Pvt Ltd, Code: 3345, Phone: 9876543210
- Company: Kumar Builders, Code: 7777, Phone: 7777777777
