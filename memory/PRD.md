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
| CS8-S5 | Catalog Freeze — 41-KPI Registry v1 | 2026-02-28 | FROZEN |
| FE-R0 | Rollback: flags OFF, route/nav removed | 2026-02-28 | FROZEN |
| FE-I1 | UI Shell: tabs + grid + metallic icons | 2026-02-28 | FROZEN |
| FE-I1.1 | Icon Policy: summary=metallic, KPI=abstract | 2026-02-28 | FROZEN |

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          # ALL flags DISABLED by default
│   └── routers/
│       ├── dashboard_widgets.py  # Current Status (v1, v2)
│       ├── company_report_v1.py  # S10A KPIs (dual-logic via flag)
│       └── company_insights.py   # Company Insights v1 + Registry v1
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── DashboardPage.js       # ?insights=1 → shell (no new route)
│       │   ├── CompanyInsightsPage.js  # UI Shell: 41 cards, 3 tabs, 0 API calls
│       │   └── CompanyReportPage.js    # Current Status UI
└── memory/
    ├── company_insights/              # Backend artifacts (CS8-S5)
    └── company_insights_frontend/     # Frontend artifacts (FE-R0, FE-I1, FE-I1.1)
```

## Stage Discipline
- One stage per delivery
- Flags default OFF (enable only after proof + approval)
- No scope expansion without prior PASS gate
- Proofs in /app/memory only

## Next Stage: FE-I2
- Hook UI shell to insights_v1 API (progressive data wiring)
- Still flags OFF by default
- Separate delivery

## Future Tasks
- FE-I3: KPI Detail Modal (formula breakdowns on click)
- CS8-S6: Backend — Implement operational_kpis (9 KPIs: #22-30)
- CS8-S7: Backend — Implement adhoc KPIs (#31-41)
- Data inconsistency fix (kpi.py vs dashboard_widgets.py)
- CEO Performance Dashboard

## Known Issues
- Data inconsistency: kpi.py (total_amount) vs dashboard_widgets.py (grand_total) — DEFERRED
- lucide-react + react-window crash — workaround in place (Safe Mode)
