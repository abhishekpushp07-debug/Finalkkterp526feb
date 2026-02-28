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
| CS8-S5 | Catalog Freeze — 41-KPI Registry v1 | 2026-02-28 | FROZEN |

## CS8-S5 Deliverables
- Expanded `_BASE_SPEC.kpi_catalog` from 22 to 41 entries (complete)
- Created `_CATALOG_V1` — frozen 41-KPI metadata list with: id, kpi_key, label, tab, section, format, unit, definition, formula_text, compute_source, filter_matrix, status_semantics, parity_map, theme, drilldown, tap_label
- Updated `insights_registry_v1` endpoint to return full catalog with catalog_stats, hashes, and 0 DB queries
- All 7 acceptance gates PASSED (G1-G7)
- Generated 7 proof artifacts under `/app/memory/company_insights/`

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          # Feature flags (Insights V1 all ENABLED)
│   └── routers/
│       ├── dashboard_widgets.py  # Current Status (v1, v2)
│       ├── company_report_v1.py  # S10A KPIs (dual-logic via flag)
│       └── company_insights.py   # Company Insights v1 API + Registry v1
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── DashboardPage.js       # Main dashboard + Insights nav card
│       │   ├── CompanyInsightsPage.js  # 3-tab Insights UI
│       │   └── CompanyReportPage.js    # Current Status UI
│       └── components/
│           └── Theme.jsx              # Shared theme components
└── memory/
    ├── company_insights/              # All CS8 stage artifacts
    │   ├── CS8_S5_CONTRACT.md
    │   ├── CS8_S5_DIFF.patch
    │   ├── CS8_S5_ROLLBACK.md
    │   └── proofs/
    │       ├── CS8_S5_REGISTRY_SAMPLE.json (1866 lines, full response)
    │       ├── CS8_S5_DBQ0.txt
    │       ├── CS8_S5_HEADERS.txt
    │       └── CS8_S5_UNIQUENESS.txt
    ├── INSIGHTS_41_FORMULA_BOOK.md
    └── S10A_kpi_formulas_and_api.md
```

## Key Registry Stats
- Total: 41 KPIs (ids 1..41 unique, keys unique)
- By tab: financial=13, operational=17, adhoc=11
- By section: fin_summary=3, fin_kpis=10, op_summary=8, op_kpis=9, adhoc_summary=5, adhoc_kpis=6
- Compute sources: partb_wrapper, insights_own_query, derived_only
- Parity: MUST=2, SHOULD=9, INSIGHTS_ONLY=30

## Upcoming Tasks (P0)
- **CS8-S6**: Backend — Implement operational_kpis (9 KPIs: #22-30)
- **CS8-S7**: Backend — Implement adhoc_summary + adhoc_kpis (11 KPIs: #31-41)

## Future/Backlog
- P1: KPI Detail Modal (formula breakdowns on click)
- P2: Data inconsistency fix (kpi.py total_amount vs dashboard_widgets.py grand_total)
- P3: lucide-react + react-window crash root cause
- LAST: CEO Performance Dashboard

## Known Issues
- Data inconsistency between kpi.py (total_amount) vs dashboard_widgets.py (grand_total) — DEFERRED
- lucide-react + react-window crash — workaround in place (Safe Mode)
