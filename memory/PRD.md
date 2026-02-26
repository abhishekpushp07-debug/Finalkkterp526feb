# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application with sub-1s UI shell loading, sub-2s data display, and buttery-smooth scrolling. Multi-stage "MASTER PROMPT v2" optimization plan.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)
- **Key Libraries:** react-window (virtualization), lucide-react (icons)

## What's Been Implemented

### Stage 0 — Baseline & Bottleneck Mapping DONE
- Performance logging middleware (`perf_logging.py`)
- Feature flag management (`feature_flags.py`)

### Stage 2 — Table Virtualization DONE (Safe Mode)
- `react-window` integration in `ResponsiveTable.js`
- **Virtualization Safe Mode** implemented (2026-02-26):
  - List pages (items/parties): `useVirtualization=false` (pagination max=200 sufficient)
  - Ledger/statements: `useVirtualization=true` with CSS-only badges (no lucide-react in virtual rows)
  - `VirtualErrorBoundary` auto-fallback on crash
  - Feature flags: `perf_v2_virtualize_tables_lists=DISABLED`, `perf_v2_virtualize_tables_ledger=ENABLED`

### Stage 3 — API Pagination ACCEPTED
- Cursor-based pagination for `/api/parties` and `/api/items`
- Response contract: `{data, page, meta}`
- Frontend infinite scroll

### Golden Dataset Wizard v1 COMPLETE (2026-02-26)
- Backend: `POST /api/seed/golden-v1/run`, `POST /api/seed/golden-v1/rollback`, `GET /api/seed/golden-v1/report`
- **Security Gate** (P0-1):
  - Admin-only (is_admin/is_owner required)
  - Feature flag: seed_center=ENABLED
  - Audit logging for every run/rollback
  - 401 for unauthenticated, 403 for non-admin
- **Data created** (all phases A-L):
  - Phase A: Company GOLDEN_A (code 0001) + OFFICE + SITE_A1 (Civil) + SITE_A2 (Finishing)
  - Phase B: 25 deterministic items
  - Phase C: 19 parties (10 suppliers + 5 staff + 3 subcontractors + 1 lender)
  - Phase D: 24 supplier-item mappings
  - Phase E: Opening stock per site
  - Phase F: 5 challans
  - Phase G: Convert Challan-1 + Challan-3 into bills
  - Phase H: 3 direct bills
  - Phase I: 4 payments (partial + full + overpay)
  - Phase J: 2 site-to-site transfers with paired bills
  - **Phase K: 12 Other Expenses** (P0-2, 2026-02-26):
    - SITE_A1: 6 entries (Diesel 8500, Transport 3200, Labour 2500, Repair 4200, Office 1800, Water 3000) = 23,200
    - SITE_A2: 6 entries (Electrical 1500, Plumbing 950, Tiles Transport 2800, Safety 6500, Tools 3800, Petty Cash 1500) = 17,050
    - Same-day entries test: 2026-01-27 has multiple expenses
    - Update test: GEXP/012 updated from 1200 to 1500
    - Grand total (after update): 40,250
  - Phase L: Bulk stress data (500 parties + 2000 items)
- Idempotent (re-run = no duplicates), deterministic (uuid5-based IDs)
- Rollback deletes all by seed_run_id
- Login: company_code=0001, phone=9000000001

## Verification Checksums (Golden Dataset v1)
- Total bills grand_total: 88,484
- Total payments amount: 113,656
- Supplier-1 (Ambuja): Due = 50K + 51,456 - 78,656 = 22,800
- Other Expenses A1: 23,200 | A2: 17,050 | Total: 40,250
- Total parties: 519 | Total items: 2,025

## Test Reports
- `/app/test_reports/iteration_52.json` — Initial seed center (11/11 PASS)
- `/app/test_reports/iteration_53.json` — P0 Security + Expenses + Virtualization (15/15 PASS)

## Feature Flags
- `seed_center=ENABLED`
- `perf_v2_virtualize_tables_lists=DISABLED`
- `perf_v2_virtualize_tables_ledger=ENABLED`
- `perf_v2_api_pagination=ENABLED`
- `perf_v2_shell=ENABLED`

## Prioritized Backlog

### P0 — DONE
- [x] Golden Dataset Wizard v1
- [x] Security Gate (admin-only + audit)
- [x] Other Expenses Seeding (12 entries)
- [x] Virtualization Safe Mode (zero-crash)

### P1 — Customer Stability (Next)
- [ ] Salary Module fix
- [ ] Party Fetching Bug investigation
- [ ] Export endpoints (items/parties)
- [ ] UX regression fixes

### P2 — Performance Polish
- [ ] Stage 1 UI Shell (tree-shake lucide + code splitting)
- [ ] Stage 4 DB Query Fixes (EXPLAIN-based indexes)
- [ ] Stage 5 Caching & Aggregation

### P3 — Last
- [ ] CEO Real-Time Performance Dashboard (perf_dashboard_ceo flag)
- [ ] "View as company" (Impersonation) feature
- [ ] "Saved Filters/Views" for reports
- [ ] Session rotation security model
