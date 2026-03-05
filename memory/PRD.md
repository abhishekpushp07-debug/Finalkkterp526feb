# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards. Current focus: eliminate financial calculation drift by canonicalizing all report sources through oracle.py SSOT.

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
- Frontend build was MISSING — yarn build regenerated it
- MastersPage crash — DialogHeader/DialogTitle import missing - fixed
- Duplicate palette props — 7 ReportModal instances cleaned
- inventory_stock bug — update_stock() empty item_id causing duplicate key error - fixed
- ALL deep URLs now return 200

### Audit/Non-Audit Classification (2026-03-05)
- Challan: is_audit field — default ON if GST% > 0, manual toggle
- Bill: is_audit field — default ON if GST% > 0, manual toggle
- Bill from Challan: inherits is_audit from source challan
- Payment: is_audit = !is_cash (ACCOUNT=audit, CASH=non-audit)
- Testing: 16/16 tests passed (backend + frontend)

### Audit Payment Report with P2 Deals (2026-03-05)
- Endpoint: GET /api/audit-payment-report — combines audit payments + P2 deal GST bills
- P2 Logic: Uses bill_amount (full GST bill), counterparty_name, excludes CANCELLED, uses office_site_id

### Theme/Workflow Alignment (2026-03-05) ✅
- MappingsPage dialogs: Added themed headers with gradient icons (amber for item-supplier, sky for item-unit)
- Button styling unified: gradient buttons matching app theme across all dialogs
- ProjectsSitesPage: Already themed with FloatCard, PALETTE, HEADER_CARD

### S3: profit_engine → oracle.py Refactoring (2026-03-05) ✅
- profit_engine.py now delegates to oracle.py canonical_snapshot when checked="all"
- Flag: S3_PROFIT_ENGINE_ORACLE_V1 (SHADOW mode — runs both, logs diffs, returns legacy)
- Shadow comparison verified: PARITY OK for test data
- Legacy fallback preserved for checked_status filter usage

### S3: Pipeline Drift Fixes (2026-03-05) ✅
- report_pipelines.py: Added _bill_transfer_exclude() helper
- Fixed 5 pipelines missing site_transfer_bill exclusion:
  - pipeline_money_summary, pipeline_due_summary, pipeline_supplier_due_summary
  - pipeline_site_money_snapshot, pipeline_site_cost_split
- Flag: S3_PIPELINE_EXCLUDE_TRANSFERS_V1 (ENABLED)

### S3: Legacy Export Canonical Fix (2026-03-05) ✅
- reports_legacy.py: Fixed dues-summary Excel export
  - Added site_transfer_bill exclusion to bill query
  - Fixed opening_balance_type logic (was checking "dr", now checks "credit"/"cr")
- Flag: S3_LEGACY_EXPORT_CANONICAL_V1 (ENABLED)

### Testing Status
- Iteration 71: 14/14 tests passed (100% backend, 100% frontend)
- All feature flags verified: SHADOW/ENABLED states confirmed

## Architecture
```
/app
├── backend/
│   ├── canonical/payables_v1.py        # B2-B SSOT
│   ├── report_logic_canonical/oracle.py # Canonical v2.0.0 SSOT
│   ├── profit_engine.py                # REFACTORED → oracle.py (flag-gated)
│   ├── feature_flags.py                # All flags including S3_*
│   ├── report_pipelines.py             # FIXED: site_transfer_bill exclusion
│   ├── routers/
│   │   ├── reports_simple.py           # Patched with flag-gated canonical
│   │   ├── reports_comprehensive.py    # Uses profit_engine (→ oracle)
│   │   ├── reports_legacy.py           # FIXED: export canonical logic
│   │   ├── report_pipelines.py         # FIXED: transfer exclusion
│   │   ├── transactions.py             # audit-payments with P2 deals
│   │   ├── challans.py                 # is_audit logic
│   │   ├── bills.py                    # is_audit logic
│   │   └── payments.py                 # is_audit logic
│   ├── models/
│   └── tests/
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── MappingsPage.js         # THEMED dialog headers
│       │   ├── ProjectsSitesPage.js    # Themed dialogs
│       │   ├── MastersPage.js          # Fixed imports + palette
│       │   ├── ChallanFormPage.js      # Audit toggle UI
│       │   ├── BillFormPage.js         # Audit toggle UI
│       │   └── PaymentFormPage.js      # Audit indicator UI
│       └── components/
│           └── Theme.jsx               # FloatCard, PALETTE, PAGE_BG
└── scripts/
    └── r1_runner.py                    # Runtime Financial Truth Test
```

## Key Feature Flags (S3 Shadow)
| Flag | State | Purpose |
|------|-------|---------|
| S3_PROFIT_ENGINE_ORACLE_V1 | SHADOW | profit_engine → oracle.py (runs both, logs diffs) |
| S3_PIPELINE_EXCLUDE_TRANSFERS_V1 | ENABLED | Pipeline bill queries exclude site_transfer_bill |
| S3_LEGACY_EXPORT_CANONICAL_V1 | ENABLED | Legacy export uses canonical logic |

## Upcoming Tasks
1. **P1:** Promote S3_PROFIT_ENGINE_ORACLE_V1 from SHADOW → ENABLED after validation
2. **P2:** Bills Module "PLAN BEST" audit
3. **P2:** Large-Scale Seed Test (C5 - 1M bills)
4. **P2:** ULTIMATE ERP TEST (300-question validation suite)

## Backlog
- Company Insights modals
- Site Lifecycle V1
- CEO Performance Dashboard
- Feature Flag Dashboard
