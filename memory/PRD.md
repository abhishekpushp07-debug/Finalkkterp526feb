# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards. Env drift immunity achieved — stale URL bug class eliminated.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS + CRA (craco) — **same-origin /api**
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **Serving:** static_server.mjs (SPA fallback on port 3000) + env-inject.sh

## Completed Work

### Core Masters + Performance + Testing Framework (Previous)
- 220/220 masters items, frontend perf optimization
- "Zero Hallucination" seeding framework (42/42 invariants pass)

### B2-B SSOT Canonicalization (2026-03-04)
- Canonical payables wrapper, 20/20 parity pass

### R1 Runtime Financial Truth Test (2026-03-05)
- 26 tenants, 144 comparisons, 141 PASS / 3 KNOWN_DRIFT / 0 FAIL

### Page Loading + Audit/Non-Audit + Production Hardening (2026-03-05)
- All P0 fixes, audit feature, ErrorBoundary, auth refresh interceptor
- Testing: 16/16 + 14/14 + 14/14 all passed

### S3: profit_engine → oracle.py (2026-03-05) — ENABLED
- profit_engine delegates to oracle.py canonical_snapshot
- Pipeline drift fixes: 5 pipelines + legacy export fixed

### DEPLOY-S0: Env Drift Immunity (2026-03-05) ✅ FROZEN
**Problem:** CRA bakes `REACT_APP_BACKEND_URL` at build time. Fork/domain change → 404s.
**Solution:** 7-task guard rail pack eliminates this bug class:

| Task | Description | Status |
|------|-------------|--------|
| S0-T1 | Same-origin `/api` — removed absolute URLs from 78 source files | ✅ PASS |
| S0-T2 | Build stamp (`build-info.json`) with commit/time/apiMode | ✅ PASS |
| S0-T3 | Forbidden domain scan (`verify-build.mjs`) — fails build if stale domains found | ✅ PASS |
| S0-T4 | Enhanced `/api/health` — returns envName, backendCommit, allowedFrontendHosts | ✅ PASS |
| S0-T5 | Flag-gated startup guard (`S0_STRICT_BACKEND_MATCH`, DISABLED by default) | ✅ PASS |
| S0-T6 | Release smoke test — login + 4 key routes, 5/5 PASS | ✅ PASS |
| S0-T7 | Acceptance gates G1-G6 all PASS | ✅ FROZEN |

**Guard Rails:**
- `env-inject.sh` — startup script patches any stale URLs in build (defense-in-depth)
- `scripts/verify-build.mjs` — CI gate scans for forbidden domains
- `scripts/build-stamp.sh` — generates build-info.json
- `/api/health` — health contract with env/commit/host verification
- `S0_STRICT_BACKEND_MATCH` flag — when ENABLED, blocks UI on host mismatch

## Key Feature Flags
| Flag | State | Purpose |
|------|-------|---------|
| S3_PROFIT_ENGINE_ORACLE_V1 | ENABLED | profit_engine → oracle.py |
| S3_PIPELINE_EXCLUDE_TRANSFERS_V1 | ENABLED | Pipeline transfer exclusion |
| S3_LEGACY_EXPORT_CANONICAL_V1 | ENABLED | Legacy export canonical logic |
| S0_STRICT_BACKEND_MATCH | DISABLED | Frontend host match guard (enable for prod) |

## Architecture
```
/app
├── backend/
│   ├── server.py                      # Enhanced /api/health + /api/client-errors
│   ├── feature_flags.py               # All flags including S0_*
│   ├── profit_engine.py               # oracle.py delegate (ENABLED)
│   ├── report_pipelines.py            # transfer exclusion (ENABLED)
│   └── routers/
├── frontend/
│   ├── env-inject.sh                  # Startup URL patcher (defense-in-depth)
│   ├── scripts/
│   │   ├── build-stamp.sh             # Generates build-info.json
│   │   ├── verify-build.mjs           # Forbidden domain CI gate
│   │   └── static_server.mjs
│   ├── public/
│   │   ├── index.html                 # Loads env-config.js
│   │   └── env-config.js              # Runtime config (written by env-inject)
│   └── src/
│       ├── services/
│       │   ├── api.js                 # BACKEND_URL='' → same-origin /api
│       │   └── runtimeConfig.js       # Runtime config reader (future-proof)
│       └── components/
│           └── ErrorBoundary.js       # App-wide crash protection
```

## Upcoming Tasks
1. **P2:** Bills Module "PLAN BEST" audit
2. **P2:** Large-Scale Seed Test (C5 - 1M bills)
3. **P2:** ULTIMATE ERP TEST (300-question validation suite)

## Backlog
- Company Insights modals
- Site Lifecycle V1
- CEO Performance Dashboard
- Feature Flag Dashboard
- Enable S0_STRICT_BACKEND_MATCH for production
