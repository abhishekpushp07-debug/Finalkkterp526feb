# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application with sub-1s UI shell loading, sub-2s data display, and buttery-smooth scrolling. The user has provided a multi-stage "MASTER PROMPT v2" optimization plan.

## Core Requirements
1. **Performance Optimization** — Execute multi-stage plan (Stages 0-6)
2. **Golden Dataset Wizard** — Deterministic, idempotent seeding for regression testing
3. **Salary Module** — Record salary payments
4. **Party Fetching** — Fix dropdown population
5. **CEO Performance Dashboard** — Real-time metrics behind feature flag

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)
- **Key Libraries:** react-window (virtualization), lucide-react (icons)

## What's Been Implemented

### Stage 0 — Baseline & Bottleneck Mapping ✅
- Performance logging middleware (`perf_logging.py`)
- Feature flag management (`feature_flags.py`)

### Stage 2 — Table Virtualization ✅ (CONDITIONAL)
- `react-window` integration in `ResponsiveTable.js`
- Known issue: `lucide-react` icons crash inside virtualized rows
- Workaround: virtualization only active for lists >200 rows

### Stage 3 — API Pagination ✅ ACCEPTED
- Cursor-based pagination for `/api/parties` and `/api/items`
- Response contract: `{data, page, meta}`
- Frontend infinite scroll for PartiesPage and ItemsPage

### Golden Dataset Wizard v1 ✅ COMPLETE (2026-02-26)
- **Backend:** `POST /api/seed/golden-v1/run` — Deterministic seeder
  - Phase A: Company GOLDEN_A (code 0001) + Project + OFFICE + SITE_A1 + SITE_A2
  - Phase B: 25 deterministic items (Cement, Steel, Electrical, Plumbing, etc.)
  - Phase C: 19 parties (10 Suppliers + 5 Staff + 3 Subcontractors + 1 Lender)
  - Phase D: 24 Supplier-Item mappings with default rates + GST
  - Phase E: Opening stock per site
  - Phase F: 5 Challans
  - Phase G: Convert Challan-1 + Challan-3 into bills
  - Phase H: 3 Direct Bills
  - Phase I: 4 Payments (partial + full + overpay settlement)
  - Phase J: 2 Site-to-Site Transfers with paired bills
  - Phase L: Bulk stress data (500 extra parties + 2000 extra items)
- **Backend:** `POST /api/seed/golden-v1/rollback` — Delete by seed_run_id
- **Backend:** `GET /api/seed/golden-v1/report` — Counts + verification checksums
- **Frontend:** Seed Center page at `/settings/seed-center` with Run/Report/Rollback
- **Properties:** Idempotent, deterministic (uuid5-based IDs), tagged with seed_run_id + seed_version
- **Login:** company_code=0001, phone=9000000001
- **Testing:** 11/11 tests PASSED (100% backend + frontend)

## Prioritized Backlog

### P0 — Critical
- [x] Golden Dataset Wizard v1
- [ ] Stage 6 Regression & Parity Testing (using golden dataset)
- [ ] Stage 1 — Instagram UI Shell (Code Splitting)
- [ ] Stage 4 — DB Query Fixes

### P1 — Important  
- [ ] Stage 2 Virtualization Stress Proof (2000+ items scroll test)
- [ ] Fix lucide-react crash in react-window virtualized rows
- [ ] Stage 5 — Caching & Aggregation

### P2 — Future
- [ ] CEO Real-Time Performance Dashboard (perf_dashboard_ceo flag)
- [ ] Salary Module fix
- [ ] Party Fetching Bug investigation
- [ ] "View as company" (Impersonation) feature
- [ ] "Saved Filters/Views" for reports
- [ ] Session rotation security model

## Key Files
- `backend/routers/seed.py` — Golden Dataset Wizard endpoints
- `backend/golden_dataset_v1.py` — Dataset definitions (items, parties, challans, etc.)
- `backend/feature_flags.py` — Feature flag management (seed_center=ENABLED)
- `backend/tools/pagination.py` — Cursor pagination utility
- `backend/tools/perf_logging.py` — Performance logging middleware
- `frontend/src/pages/SeedCenterPage.js` — Seed Center UI
- `frontend/src/components/global/ResponsiveTable.js` — Virtualization logic

## Test Reports
- `/app/test_reports/iteration_52.json` — Golden Dataset Wizard tests (11/11 PASS)
- `/app/backend/tests/test_seed_center.py` — Pytest test file for seed center

## Verification Checksums (Golden Dataset v1)
- Total bills grand_total: 88,484
- Total payments amount: 113,656
- Supplier-1 (Ambuja): Opening DR 50K + Billed 51,456 - Paid 78,656 = Due 22,800
- Total parties: 519 (19 core + 500 bulk)
- Total items: 2,025 (25 core + 2,000 bulk)
