# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP with Instagram-grade performance. Multi-stage refactoring using proof-only, flag-gated, rollback-ready methodology.

## Completed Stages
| Stage | Description | Date | Status |
|-------|-------------|------|--------|
| CS1-CS5-S7 | Current Status governance + regression | 2026-02-27/28 | FROZEN |
| CS6-S1 | Born-Versioned v2 Skeleton | 2026-02-28 | FROZEN |
| CS8-S1 | Company Insights v1 Skeleton | 2026-02-28 | FROZEN |
| CS8-S2 | Financial Summary Real Data (3 KPIs) | 2026-02-28 | FROZEN |
| CS8-S3 | Financial KPIs Real Data (10 KPIs) | 2026-02-28 | FROZEN |
| CS8-S4 | Operational Summary Real Data (8 KPIs) | 2026-02-28 | FROZEN |
| FE-I1+I2 | Company Insights Frontend (Shell + API Hook) | 2026-02-28 | DONE |

## FE-I1 + FE-I2 Deliverables
- **CompanyInsightsPage.js**: 3-tab layout (Financial, Operational, Ad-Hoc), gradient KPI cards with locked theme spec
- **DashboardPage.js**: Added "Company Insights" navigation card (violet, value=41, "3-Tab · 41 KPIs")
- **App.js**: Added lazy import + route at `/company-insights`
- **Feature Flags**: Enabled `FF_DASH_INSIGHTS_V1`, `REALDATA_S1`, `S2`, `O1`
- **Progressive Rendering**: 21 live KPIs rendered, 20 placeholders show "Coming Soon" gracefully
- **Testing**: 100% pass (backend 11/11, frontend all flows verified)

## Key Metrics
- 21 real KPIs across 3 sections (financial_summary 3 + financial_kpis 10 + operational_summary 8)
- db_queries=22, perf ~25ms
- Tab counts: Financial 13/13, Operational 8/9, Ad-Hoc 0/3

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          # Feature flags (Insights V1 ENABLED)
│   └── routers/
│       ├── dashboard_widgets.py  # Current Status (v1, v2)
│       ├── company_report_v1.py  # S10A KPIs (dual-logic via flag)
│       └── company_insights.py   # Company Insights v1 API
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── DashboardPage.js       # Main dashboard + Insights nav card
│       │   ├── CompanyInsightsPage.js  # NEW: 3-tab Insights UI
│       │   └── CompanyReportPage.js    # Current Status UI
│       └── components/
│           └── Theme.jsx              # Shared theme components
└── memory/
    ├── INSIGHTS_41_FORMULA_BOOK.md    # Canonical spec for 41 KPIs
    └── S10A_kpi_formulas_and_api.md   # Canonical spec for 45 KPIs
```

## Upcoming Tasks (P0)
- **CS8-S5**: Backend — Implement 9 operational_kpis (KPI #22-30: avg_payment_days, bills_per_month_avg, etc.)
- **CS8-S6**: Backend — Implement adhoc_summary + adhoc_kpis (KPI #31-41)

## Future/Backlog
- P1: KPI Detail Modal (formula breakdowns on click)
- P2: Data inconsistency fix (kpi.py total_amount vs dashboard_widgets.py grand_total)
- P3: lucide-react + react-window crash root cause
- LAST: CEO Performance Dashboard

## Known Issues
- Data inconsistency between kpi.py (total_amount) vs dashboard_widgets.py (grand_total) — DEFERRED
- lucide-react + react-window crash — workaround in place (Safe Mode)
