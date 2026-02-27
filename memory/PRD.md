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
│   │   └── DebugSpecPanel.js     # CS5-S4/S5: Spec panel + Coverage + ChangeRequest
│   ├── utils/specCoverage.js     # CS5-S4: Coverage guard utility
│   └── pages/CompanyReportPage.js
└── memory/current_status/        # All proof artifacts
```

## Completed Stages
| Stage | Description | Date |
|-------|-------------|------|
| CS1 | Alias endpoint current_status_v1 | 2026-02-27 |
| CS2 | Parity proof | 2026-02-27 |
| CS3/3.1 | Frontend wiring + fallback | 2026-02-27 |
| CS4 | Contract registry | 2026-02-27 |
| CS5-S1 | UI Registry backend | 2026-02-27 |
| CS5-S2 | Frontend registry consumption | 2026-02-27 |
| CS5-S3 | Spec drift guard + tenant caching | 2026-02-27 |
| CS5-S4 | Coverage guard + lazy-load (P0) | 2026-02-27 |
| CS5-S5 | ChangeRequest JSON + Auto Classifier | 2026-02-27 |

## Pending Issues
- P1: Data inconsistency (total_amount vs grand_total) — deferred
- P2: Dead code (company_report_v1.py) — deferred

## Upcoming
- P0: Await PASS for CS5-S5, then next stage
- P1: Company Insights KPI card (41 KPIs, 3 tabs)
- LAST: CEO Performance Dashboard
