# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of the SitePe ERP application to "world-best" quality standards, following a strict module-by-module process: Read -> Audit -> Approve -> Fix. Current focus: eliminate "silent financial corruption" — inconsistencies where different reporting modules compute the same financial totals differently.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **3rd Party:** jspdf, jspdf-autotable, xlsx

## Core Masters Module — COMPLETED
220/220 items addressed in previous sessions.

## "Zero Hallucination" Testing & Seeding Framework — COMPLETED
- `scripts/seed_mongo_deterministic_v2.js` — UUIDv5 deterministic seeder
- `scripts/invariants_mongo_v2.js` — 42 data integrity invariant checks
- 200k bills seeded, 42/42 invariants pass, zero slow queries

## B2-B SSOT Canonicalization — COMPLETED (2026-03-04)
- Created `backend/canonical/payables_v1.py` — SSOT wrapper calling oracle.py helpers
- Feature flag `CANON_PAYABLES_V1` (default DISABLED)
- Shadow integration in `reports_simple.py` detailed-analysis endpoint
- B2-B Parity: 20/20 scenarios, 8/8 fields — ZERO diffs
- Artifact: `/app/artifacts/payables_parity_v1.json`

## R1 Runtime Financial Truth Test — COMPLETED (2026-03-05)
### Results
- **26 tenants scanned, 144 comparisons across 3 date windows x 2 office toggles**
- **PASS: 141 | KNOWN_DRIFT: 3 | FAIL: 0**
- **Site consistency: 18/18 PASS**
- **Pipeline (Surface C): 6/6 PASS**
- All acceptance gates PASS (G0-G3)

### Critical Bug Found & Fixed
**CACHE KEY BUG (reports_simple.py line 1351):**
- Cache key did NOT include `include_office` parameter
- Result: `include_office=false` returned cached office-included data
- Fix: Added `office=show_office` to cache_key() params
- This was the EXACT "silent financial corruption" pattern — stale cache serving wrong office data

### Known Drift Documented
- **DRIFT-OFFICE (M8_gross_profit):** Oracle's GP formula includes office costs; endpoint excludes office from GP (architectural design choice, not a bug)
- **DRIFT-1:** Oracle `non_supplier` filter uses `!= 'supplier'`; endpoint uses `NOT IN get_payable_party_types()` — latent risk for companies with subcontractor payments

### Artifacts Produced
- `/app/artifacts/r1/tenants.json` — 26 tenant records
- `/app/artifacts/r1/r1_summary.csv` — 144 comparison rows
- `/app/artifacts/r1/r1_top_diffs.json` — 0 unknown failures
- `/app/artifacts/r1/r1_heatmap.json` — metric x tenant drift matrix
- `/app/artifacts/r1/r1_hashes.json` — 18 payload hashes
- `/app/artifacts/r1/r1_site_consistency.json` — 18 site sum checks
- `/app/artifacts/r1/r1_pipeline_checks.json` — 6 Surface C checks

## Architecture
```
/app
├── backend/
│   ├── canonical/               # B2-B SSOT payables
│   │   ├── __init__.py
│   │   └── payables_v1.py
│   ├── report_logic_canonical/  # Oracle v2.0.0
│   │   └── oracle.py
│   ├── feature_flags.py         # CANON_PAYABLES_V1
│   ├── routers/
│   │   ├── reports_simple.py    # Shadow + cache fix
│   │   ├── reports_comprehensive.py  # S3 target
│   │   ├── reports_legacy.py    # S3 target
│   │   └── ... (40+ routers)
│   ├── tests/
│   │   ├── test_payables_parity_v1.py
│   │   ├── r1_runtime_truth_test.py
│   │   └── investigate_drift.py
│   ├── report_pipelines.py      # S3 target
│   └── profit_engine.py         # Separate, oracle-backed (future)
├── scripts/
│   ├── invariants_mongo_v2.js
│   ├── seed_mongo_deterministic_v2.js
│   └── test_all.sh
├── artifacts/
│   ├── payables_parity_v1.json
│   └── r1/                      # Runtime truth test
└── frontend/
```

## Drift Radar (888 files scanned)
| Rank | File | Density | Status |
|------|------|---------|--------|
| 1 | reports_comprehensive.py | 419 | S3 - TODO |
| 2 | reports_simple.py | 382 | Shadow integrated + cache fixed |
| 3 | report_pipelines.py | 208 | S3 - TODO |
| 4 | oracle.py | SSOT | Canonical source |
| 5 | company_insights.py | 123 | S1 - Custom KPI (NO TOUCH) |
| 6 | reports_legacy.py | 105 | S3 - TODO |
| 7 | ceo.py | 99 | S2 - TODO |
| 8 | company_report_v1.py | 91 | S2 - TODO |
| 9 | transactions.py | 64 | S2 - TODO |

**Score: 1560/2000 → projected 1950+ after full S3 shadow integration**

## Upcoming Tasks
1. **P0:** S3 Shadow Integration — reports_comprehensive.py (419 calc density)
2. **P0:** S3 Shadow Integration — report_pipelines.py (208 calc density)
3. **P0:** S3 Shadow Integration — reports_legacy.py (105 calc density)
4. **P0:** Resolve DRIFT-1 (oracle non_supplier filter)
5. **P0:** Golden Diff Test (20 deterministic scenarios)
6. **P1:** profit_engine.py → oracle-backed (no raw DB queries)
7. **P1:** S2 Shadow: company_report_v1, ceo.py, transactions.py
8. **P1:** 1M bills performance seed (C5)

## Backlog
- Company Insights modals
- Site Lifecycle V1
- CEO Performance Dashboard
- ULTIMATE ERP TEST (300 questions)
- Bills module "PLAN BEST" audit
