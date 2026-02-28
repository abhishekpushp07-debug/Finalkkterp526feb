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
    └── company_insights/           # CS8 proof artifacts
```

## Completed Stages
| Stage | Description | Date | Status |
|-------|-------------|------|--------|
| CS1-CS5-S7 | Current Status governance suite + regression | 2026-02-27/28 | FROZEN |
| CS6-S1 | Born-Versioned v2 Skeleton | 2026-02-28 | FROZEN |
| CS8-S1 | Company Insights v1 Skeleton | 2026-02-28 | FROZEN |
| CS8-S2 | Insights Financial Summary Real Data | 2026-02-28 | PENDING REVIEW |

## Key Endpoints
### Current Status (dashboard_widgets.py)
- GET /api/dashboard/company-report/summary_v1 (ENABLED)
- GET /api/dashboard/company-report/current_status_v1-v2 + contracts (all DISABLED)

### Company Insights (company_insights.py)
- GET /api/dashboard/company-insights/insights_v1 (DISABLED)
  - Sub-flag: FF_DASH_INSIGHTS_V1_REALDATA_S1 (DISABLED) → financial_summary real data
- GET /api/dashboard/company-insights/insights_registry_v1 (DISABLED)

## Financial Summary KPIs (CS8-S2)
| KPI | Formula | Source |
|-----|---------|--------|
| total_revenue | gross_received + income_from_source | compute_partb_site_table |
| total_expenditure | total_expense | compute_partb_site_table |
| net_position | status_value | compute_partb_site_table |
Parity verified against summary_v1: ALL MATCH ✓

## Pending Issues
- P1: Data inconsistency (total_amount vs grand_total) — deferred
- P2: Dead code (company_report_v1.py) — deferred
- P3: lucide-react + react-window crash root cause — deferred

## Upcoming
- P0: Await PASS for CS8-S2
- P1: CS8-S3+: More KPI sections (financial_kpis, operational, adhoc)
- P2: Address data inconsistency
- LAST: CEO Performance Dashboard
