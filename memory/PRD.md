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
| FE-I1.1 | Icon Policy: summary=metallic SVG, KPI=abstract | 2026-02-28 | FROZEN |
| FE-I1.2 | Metallic Credit Card surface for summary cards | 2026-02-28 | PENDING REVIEW |

## FE-I1.2 Details
- Summary section cards (16 total) now render as metallic credit card surfaces
- 6 metal palettes: gold, rose_gold, matte_black, silver, chrome_blue, emerald
- Features: brushed gradient, chip element, embossed text, hover sweep animation
- KPI section cards (25 total) unchanged: pastel gradient + abstract icons
- Zero API calls, zero new deps, zero backend changes
- Entry: ?insights=1 on /dashboard (unchanged)

## Architecture
```
/app
├── backend/ (unchanged)
│   └── routers/company_insights.py (CS8-S5 catalog frozen)
├── frontend/
│   └── src/pages/
│       ├── DashboardPage.js      (?insights=1 gating)
│       └── CompanyInsightsPage.js (metallic cards + abstract icons)
└── memory/
    ├── company_insights/          (backend artifacts)
    └── company_insights_frontend/ (FE artifacts + proofs)
```

## Next Stages
- FE-I2: Hook UI to insights_v1 API (data wiring)
- CS8-S6: Backend operational_kpis (#22-30)
- CS8-S7: Backend adhoc KPIs (#31-41)
- FE-I3: KPI Detail Modal

## Known Issues
- Data inconsistency: kpi.py vs dashboard_widgets.py — DEFERRED
- lucide-react + react-window crash — DEFERRED
