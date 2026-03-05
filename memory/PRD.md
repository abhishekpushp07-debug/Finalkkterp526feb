# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards. Current session: Fix ALL broken pages + implement Audit/Non-Audit classification for Challans, Bills, and Payments.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS + CRA (craco)
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **Serving:** static_server.mjs (SPA fallback on port 3000)

## Completed Work

### Core Masters + Performance + Testing Framework (Previous)
- 220/220 masters items, frontend perf optimization
- "Zero Hallucination" seeding framework (42/42 invariants pass)

### B2-B SSOT Canonicalization (2026-03-04)
- Canonical payables wrapper, 20/20 parity pass

### R1 Runtime Financial Truth Test (2026-03-05)
- 26 tenants, 144 comparisons, 141 PASS / 3 KNOWN_DRIFT / 0 FAIL
- CACHE KEY BUG FIXED (include_office not in cache key)

### Page Loading Fix (2026-03-05)
- **Frontend build was MISSING** — `yarn build` regenerated it
- **MastersPage crash** — `DialogHeader`/`DialogTitle` import missing - fixed
- **Duplicate palette props** — 7 ReportModal instances had duplicate palette props - cleaned
- **inventory_stock bug** — `update_stock()` empty item_id causing duplicate key error - fixed by testing agent
- ALL deep URLs now return 200: /settings/masters, /settings/projects, /settings/mappings, /challans/new, /bills/new, /payments/new, /dashboard

### Audit/Non-Audit Classification (2026-03-05)
- **Challan**: `is_audit` field — default ON if GST% > 0, manual toggle allowed
- **Bill**: `is_audit` field — default ON if GST% > 0, manual toggle allowed
- **Bill from Challan**: inherits `is_audit` from source challan
- **Payment**: `is_audit = !is_cash` (ACCOUNT=audit, CASH=non-audit)
- **Backend**: All CRUD endpoints store `is_audit` field
- **Frontend**: Audit toggle UI on Challan/Bill forms, Audit status indicator on Payment form
- **Testing**: 16/16 tests passed (backend + frontend)

### Audit Payment Report with P2 Deals (2026-03-05)
- **Endpoint:** `GET /api/audit-payment-report` — combines audit payments + P2 deal GST bills
- **P2 Logic Fixed:** Uses `bill_amount` (full GST bill) instead of `commission_amount`
- **Party Name:** Fixed to use `counterparty_name` from p2_deals schema
- **Filtering:** Excludes CANCELLED p2_deals, uses `office_site_id` for site filtering
- **Enrichment:** P2 deal site names enriched from sites collection
- **Testing:** Verified via curl - 3 test cases (no filters, date filter, structure validation)

## Architecture
```
/app
├── backend/
│   ├── canonical/payables_v1.py     # B2-B SSOT
│   ├── report_logic_canonical/oracle.py  # Canonical v2.0.0
│   ├── feature_flags.py             # CANON_PAYABLES_V1
│   ├── routers/transactions.py      # Challan/Bill/Payment CRUD + audit-payment-report
│   ├── routers/p2.py                # P2 deals module
│   ├── deps.py                      # DB helpers (update_stock fixed)
│   └── tests/
├── frontend/
│   ├── src/pages/
│   │   ├── ChallanFormPage.js       # Audit toggle + GST auto-set
│   │   ├── BillFormPage.js          # Audit toggle + GST auto-set
│   │   ├── PaymentFormPage.js       # Audit status (cash/account)
│   │   └── MastersPage.js           # Fixed imports + palette
│   └── build/                       # Rebuilt static files
└── artifacts/
    ├── payables_parity_v1.json
    └── r1/                          # Runtime truth test
```

## Upcoming Tasks
1. **P1:** Theme/workflow alignment for New Project/New Site/Mapping dialogs (verify workflow consistency)
2. **P1:** S3 Shadow Integration (reports_comprehensive, report_pipelines, reports_legacy)
3. **P1:** DRIFT-1 fix (oracle non_supplier filter)
4. **P1:** profit_engine.py - oracle-backed
5. **P2:** Golden Diff Test, 1M bills seed, ULTIMATE ERP TEST

## Backlog
- Company Insights modals, Site Lifecycle V1, CEO Performance Dashboard
- Bills module "PLAN BEST" audit
- Feature Flag Dashboard
