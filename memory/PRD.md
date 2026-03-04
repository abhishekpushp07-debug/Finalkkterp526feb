# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of the SitePe ERP application to "world-best" quality standards, following a strict module-by-module process: Read -> Audit -> Approve -> Fix. Current focus: eliminate "silent financial corruption" — inconsistencies where different reporting modules compute the same financial totals differently.

## Application Overview
SitePe is a construction ERP platform managing sites, bills, challans, payments, inventory, ledgers, salary, loans, staff advances, and 100+ reports across 40+ modules.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **3rd Party:** jspdf, jspdf-autotable, xlsx

## User Personas
- **CEO:** Full access, company-wide analytics, all reports
- **Site Admin:** Site-scoped operations (challans, bills, payments)
- **Accountant:** Financial operations, ledgers, reconciliation

## Core Masters Module — COMPLETED (220/220 items addressed)
(Details in CHANGELOG.md)

## "Zero Hallucination" Testing & Seeding Framework — COMPLETED
- `scripts/seed_mongo_deterministic_v2.js` — UUIDv5 deterministic seeder
- `scripts/invariants_mongo_v2.js` — 42 data integrity invariant checks
- `scripts/tenant_audit_mongo.js` — multi-tenancy auditor
- `scripts/test_all.sh` — master test runner
- 200k bills seeded, 42/42 invariants pass, zero slow queries

## B2-B SSOT Canonicalization — COMPLETED (2026-03-04)
### Problem
Silent financial corruption risk: `reports_simple.py` (3490 lines) has inline compute logic for financial totals (purchase, paid, outstanding, profit). This is duplicated across multiple endpoints and does NOT call `report_logic_canonical/oracle.py`, creating drift risk.

### Solution Implemented
- Created `backend/canonical/payables_v1.py` — SSOT wrapper calling oracle.py helpers
- Feature flag `CANON_PAYABLES_V1` (default DISABLED, SHADOW for testing)
- Shadow integration in `reports_simple.py` detailed-analysis endpoint
- 20-scenario parity test with artifact at `/app/artifacts/payables_parity_v1.json`

### Acceptance Gates — ALL PASS
- G1: Flag OFF -> old behavior unchanged
- G2: 20/20 scenarios, 8/8 fields per scenario — ZERO diffs
- G3: Tenant isolation (company_id scoped)
- G4: Rollback = 1-line flag disable
- G5: No formula changes (oracle helpers only)

### Known Drift Documented (DRIFT-1)
oracle.canonical_payments(non_supplier) uses `party_type != 'supplier'`, but reports_simple uses `party_type NOT IN get_payable_party_types()` which includes ['supplier','subcontractor','labour_contractor']. Currently no impact (both return 0 for test data), but DRIFT-1 is a latent risk for companies with subcontractor payments.

### Files Created/Modified
- `backend/canonical/__init__.py` (NEW)
- `backend/canonical/payables_v1.py` (NEW)
- `backend/feature_flags.py` (MODIFIED — added CANON_PAYABLES_V1 + flag_state())
- `backend/routers/reports_simple.py` (MODIFIED — shadow integration)
- `backend/tests/test_payables_parity_v1.py` (NEW)
- `artifacts/payables_parity_v1.json` (NEW — proof artifact)

## Architecture
```
/app
├── backend/
│   ├── canonical/               # B2-B SSOT payables module (NEW)
│   │   ├── __init__.py
│   │   └── payables_v1.py       # compute_payables_core_v1, run_parity_check_v1
│   ├── report_logic_canonical/  # Oracle v2.0.0 (existing)
│   │   ├── __init__.py
│   │   └── oracle.py            # canonical_bills, payments, outstanding, snapshot
│   ├── deps.py                  # DB, auth, helpers
│   ├── server.py                # Main routes
│   ├── feature_flags.py         # Flags (CANON_PAYABLES_V1 added)
│   ├── routers/
│   │   ├── reports_simple.py    # 25 reports + shadow integration
│   │   ├── reports_detailed.py
│   │   ├── reports_comprehensive.py
│   │   └── ... (40+ routers)
│   ├── tests/
│   │   └── test_payables_parity_v1.py
│   └── profit_engine.py
├── scripts/
│   ├── invariants_mongo_v2.js
│   ├── seed_mongo_deterministic_v2.js
│   ├── tenant_audit_mongo.js
│   └── test_all.sh
├── artifacts/
│   └── payables_parity_v1.json  # B2-B parity proof
└── frontend/
```

## Upcoming Tasks (Prioritized)
1. **P0:** Resolve DRIFT-1 — oracle non_supplier filter vs get_payable_party_types() mismatch
2. **P0:** Extend B2-B to reports_detailed.py and reports_comprehensive.py
3. **P0:** Create and run "Golden Diff Test" (20 deterministic scenarios: bill -> payment -> reversal -> etc.)
4. **P1:** Run Large-Scale Seed (C5 — 1M bills) for performance at scale
5. **P1:** Begin "PLAN BEST" audit for Bills module (M04)

## Backlog
- Company Insights modals
- Site Lifecycle V1 enhancements
- CEO Performance Dashboard
- Feature Flag Dashboard
- Audit remaining 38 modules per priority list
