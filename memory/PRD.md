# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py            # All FF_DASH_* flags (DISABLED)
│   └── routers/
│       ├── dashboard_widgets.py    # Current Status endpoints (v1 + v2)
│       └── company_insights.py     # Company Insights endpoints (CS8)
├── frontend/src/
│   ├── components/debug/
│   │   └── DebugSpecPanel.js       # CS5 governance tools
│   ├── utils/specCoverage.js
│   └── pages/CompanyReportPage.js
└── memory/
    ├── current_status/             # CS1-CS6 proof artifacts
    │   ├── shadow/                 # CS5 governance proofs
    │   └── v2/                     # CS6 v2 skeleton proofs
    └── company_insights/           # CS8 proof artifacts
```

## Completed Stages
| Stage | Description | Date | Status |
|-------|-------------|------|--------|
| CS1-CS5-S6 | Current Status governance suite | 2026-02-27 | FROZEN |
| CS5-S7 | Final Shadow Regression Pack | 2026-02-28 | FROZEN |
| CS6-S1 | Born-Versioned v2 Skeleton | 2026-02-28 | FROZEN |
| CS8-S1 | Company Insights v1 Skeleton | 2026-02-28 | PENDING REVIEW |

## Key Endpoints
### Current Status (dashboard_widgets.py)
- GET /api/dashboard/company-report/summary_v1 (ENABLED)
- GET /api/dashboard/company-report/current_status_v1 (DISABLED)
- GET /api/dashboard/company-report/current_status_contract_v1 (DISABLED)
- GET /api/dashboard/company-report/current_status_registry_v1 (DISABLED)
- GET /api/dashboard/company-report/current_status_v2 (DISABLED, CS6)
- GET /api/dashboard/company-report/current_status_contract_v2 (DISABLED, CS6)

### Company Insights (company_insights.py)
- GET /api/dashboard/company-insights/insights_v1 (DISABLED, CS8)
- GET /api/dashboard/company-insights/insights_registry_v1 (DISABLED, CS8)

## Pending Issues
- P1: Data inconsistency (total_amount vs grand_total) — deferred
- P2: Dead code (company_report_v1.py) — deferred
- P3: lucide-react + react-window crash root cause — deferred

## Upcoming
- P0: Await PASS for CS8-S1, then next stages
- P1: Populate real KPI values in insights_v1 (CS8-S2+)
- P2: Address data inconsistency
- P3: Remove dead code
- LAST: CEO Performance Dashboard
