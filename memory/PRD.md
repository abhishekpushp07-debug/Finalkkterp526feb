# SitePe ERP — Product Requirements & Progress

## Original Problem Statement
Build a "World-Best" ERP application with Instagram-grade performance and stability. Multi-stage refactoring of dashboard components using proof-only, flag-gated, rollback-ready development methodology.

## Current Focus: "Current Status" Shadow Governance (P5 - Growth & Reporting)
Refactor the "Company Report" card to "Current Status" and build a governance system for its UI spec.

## Architecture
```
/app
├── backend/
│   ├── feature_flags.py          # All FF_DASH_* flags (DISABLED by default)
│   └── routers/
│       └── dashboard_widgets.py  # current_status_v1, contract_v1, registry_v1
├── frontend/
│   └── src/
│       ├── components/
│       │   └── debug/
│       │       └── DebugSpecPanel.js  # CS5-S4: Governance panel
│       └── pages/
│           ├── DashboardPage.js        # UI label "Current Status"
│           └── CompanyReportPage.js    # Endpoint fallback + registry + drift guard + debug panel
└── memory/
    └── current_status/             # All proof artifacts
```

## Completed Stages

### CS1 — Alias Endpoint (2026-02-27)
- Created `current_status_v1` as flag-gated alias for `summary_v1`

### CS2 — Parity Proof (2026-02-27)
- Proved "normalized parity" between `summary_v1` and `current_status_v1`

### CS3/CS3.1 — Frontend Wiring (2026-02-27)
- Rewired frontend to use `current_status_v1` with safe fallback to `summary_v1`

### CS4 — Contract Registry (2026-02-27)
- Created zero-DB `current_status_contract_v1` endpoint

### CS5-S1 — UI Registry Backend (2026-02-27)
- Created zero-DB `current_status_registry_v1` endpoint
- Returns _BASE_SPEC + spec_version + base_spec_hash + hash_method

### CS5-S2 — Frontend Registry Consumption (2026-02-27)
- Non-blocking fetch with 800ms timeout, LOCAL_DEFAULT_SPEC fallback

### CS5-S3 — Spec Drift Guard + Tenant Caching (2026-02-27)
- Tenant-safe `_registryCacheByTenant` keyed by company_id
- Strict version + hash check (EXPECTED_SPEC_VERSION + EXPECTED_BASE_SPEC_HASH)
- Enhanced `?debugSpec=1` debug indicator

### CS5-S4 — Debug Spec Preview Panel (2026-02-27)
- NEW: `DebugSpecPanel.js` — governance panel visible only with `?debugSpec=1`
- Shows effective spec source (LOCAL/REGISTRY), tenant key, hashes
- Simulation: paste proposed spec JSON → validate → diff vs effective → classify SAFE/BREAKING/INVALID
- Core logic: stableStringify, sha256Hex (WebCrypto), validateSpecShape, diffSpec, classifyChange
- No backend changes, no new dependencies, no production impact
- All flags DISABLED

## Pending Issues
- **P1**: Data inconsistency (`total_amount` vs `grand_total`) in kpi.py — deferred
- **P2**: Dead code cleanup (`backend/routers/company_report_v1.py`) — deferred

## Upcoming Tasks
- **P0**: Await user PASS for CS5-S4, then next stage prompt
- **P1**: "Company Insights" KPI card (41 KPIs, 3 tabs)
- **P2**: Data inconsistency fix
- **P3**: Dead code removal
- **LAST**: CEO Performance Dashboard

## Key API Endpoints
- `GET /api/dashboard/company-report/summary_v1` (Frozen, Legacy)
- `GET /api/dashboard/company-report/current_status_v1` (Flag-gated alias)
- `GET /api/dashboard/company-report/current_status_contract_v1` (Flag-gated, Zero-DB)
- `GET /api/dashboard/company-report/current_status_registry_v1` (Flag-gated, Zero-DB)

## Test Credentials
- Company: `0001`, Phone: `9000000001`
- Cross-tenant: `0002`, Phone: `9000000002`
