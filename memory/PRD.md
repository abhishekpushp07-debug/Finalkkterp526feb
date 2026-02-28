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
| CS8-S6 | Operational KPIs Real Data (9 KPIs #22-30) | 2026-02-28 | DELIVERED |
| FE-R0 | Rollback: flags OFF, route/nav removed | 2026-02-28 | FROZEN |
| FE-I1 | UI Shell: tabs + grid + metallic icons | 2026-02-28 | FROZEN |
| FE-I1.1 | Icon Policy: summary=metallic SVG, KPI=abstract | 2026-02-28 | FROZEN |
| FE-I2 | Hook UI to insights_v1 API + metallic color fix | 2026-02-28 | DELIVERED |

## FE-I2 Details
- CompanyInsightsPage.js wired to insights_v1 + insights_registry_v1 APIs
- Loading skeletons + graceful error fallback
- Real data for 30/41 KPIs, placeholders for 11 adhoc KPIs
- Metallic colors: matte_black REMOVED, champagne/lavender/peach ADDED
- Unique color per section enforced
- DashboardPage.js: insights check moved before loading skeleton
- 3 PNG proof screenshots saved

## KPI Implementation Status (30/41 backend done)
| Section | KPIs | Backend Stage | Frontend |
|---------|------|---------------|----------|
| financial_summary | #1-3 (3) | CS8-S2 FROZEN | FE-I2 LIVE |
| financial_kpis | #4-13 (10) | CS8-S3 FROZEN | FE-I2 LIVE |
| operational_summary | #14-21 (8) | CS8-S4 FROZEN | FE-I2 LIVE |
| operational_kpis | #22-30 (9) | CS8-S6 DELIVERED | FE-I2 LIVE |
| adhoc_summary | #31-35 (5) | CS8-S7 TODO | FE-I2 COMING SOON |
| adhoc_kpis | #36-41 (6) | CS8-S8 TODO | FE-I2 COMING SOON |

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          (6 Insights flags: V1, REGISTRY, S1, S2, O1, O2)
│   └── routers/
│       └── company_insights.py   (insights_v1 + registry_v1 + 4 builder functions)
├── frontend/
│   └── src/pages/
│       ├── DashboardPage.js      (?insights=1 gating, early check)
│       └── CompanyInsightsPage.js (API-wired, metallic cards, live data)
└── memory/
    ├── company_insights/          (CS8-S2..S6 artifacts)
    └── company_insights_frontend/ (FE artifacts + proofs)
```

## Next Stages
- CS8-S7: Backend adhoc_summary (#31-35) — 5 KPIs
- CS8-S8: Backend adhoc_kpis (#36-41) — 6 KPIs
- Insights regression freeze
- FE-I3: KPI Detail Modal

## Known Issues
- Data inconsistency: kpi.py vs dashboard_widgets.py — DEFERRED
- lucide-react + react-window crash — DEFERRED
