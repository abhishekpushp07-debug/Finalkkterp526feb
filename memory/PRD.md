# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          # All FF_DASH_* flags (DISABLED)
│   └── routers/dashboard_widgets.py
├── frontend/src/
│   ├── components/debug/
│   │   └── DebugSpecPanel.js     # CS5-S4/S5/S6: Spec panel + Coverage + ChangeRequest + Shadow Compare
│   ├── utils/specCoverage.js     # CS5-S4: Coverage guard utility
│   └── pages/CompanyReportPage.js
└── memory/current_status/        # All proof artifacts
    ├── shadow/                   # CS5 governance proofs
    └── v2/                       # CS6 v2 skeleton proofs
```

## Completed Stages
| Stage | Description | Date | Status |
|-------|-------------|------|--------|
| CS1 | Alias endpoint current_status_v1 | 2026-02-27 | FROZEN |
| CS2 | Parity proof | 2026-02-27 | FROZEN |
| CS3/3.1 | Frontend wiring + fallback | 2026-02-27 | FROZEN |
| CS4 | Contract registry | 2026-02-27 | FROZEN |
| CS5-S1 | UI Registry backend | 2026-02-27 | FROZEN |
| CS5-S2 | Frontend registry consumption | 2026-02-27 | FROZEN |
| CS5-S3 | Spec drift guard + tenant caching | 2026-02-27 | FROZEN |
| CS5-S4 | Coverage guard + lazy-load (P0) | 2026-02-27 | FROZEN |
| CS5-S5 | ChangeRequest JSON + Auto Classifier | 2026-02-27 | FROZEN |
| CS5-S6 | Shadow Compare (Render Diff) | 2026-02-27 | FROZEN |
| CS5-S7 | Final Shadow Regression Pack | 2026-02-28 | FROZEN |
| CS6-S1 | Born-Versioned v2 Skeleton | 2026-02-28 | PENDING REVIEW |

## Key Endpoints
- GET /api/dashboard/company-report/summary_v1 (ENABLED, canonical)
- GET /api/dashboard/company-report/current_status_v1 (DISABLED, alias)
- GET /api/dashboard/company-report/current_status_contract_v1 (DISABLED)
- GET /api/dashboard/company-report/current_status_registry_v1 (DISABLED)
- GET /api/dashboard/company-report/current_status_v2 (DISABLED, CS6-S1)
- GET /api/dashboard/company-report/current_status_contract_v2 (DISABLED, CS6-S1)

## Pending Issues
- P1: Data inconsistency (total_amount vs grand_total) — deferred
- P2: Dead code (company_report_v1.py) — deferred
- P3: lucide-react + react-window crash root cause — deferred

## Upcoming
- P0: Await PASS for CS6-S1, then CS6-S2+ (v2 formula evolution)
- P1: Company Insights KPI card (41 KPIs, 3 tabs)
- P2: Address data inconsistency (total_amount vs grand_total)
- P3: Remove dead code (company_report_v1.py)
- LAST: CEO Performance Dashboard
