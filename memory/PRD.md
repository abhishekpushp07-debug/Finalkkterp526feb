# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards. Current focus: production hardening + canonical financial SSOT.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS + CRA (craco)
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **Serving:** static_server.mjs (SPA fallback on port 3000)

## Completed Work

### Core Masters + Performance + Testing Framework (Previous)
- 220/220 masters items, frontend perf optimization
- "Zero Hallucination" seeding framework (42/42 invariants pass)

### B2-B SSOT Canonicalization (2026-03-04)
- Canonical payables wrapper, 20/20 parity pass

### R1 Runtime Financial Truth Test (2026-03-05)
- 26 tenants, 144 comparisons, 141 PASS / 3 KNOWN_DRIFT / 0 FAIL
- CACHE KEY BUG FIXED (include_office not in cache key)

### Page Loading Fix (2026-03-05)
- Frontend build was MISSING — yarn build regenerated it
- MastersPage crash — DialogHeader/DialogTitle import missing - fixed
- ALL deep URLs now return 200

### Audit/Non-Audit Classification (2026-03-05)
- Challan/Bill: is_audit field — default ON if GST% > 0
- Payment: is_audit = !is_cash (ACCOUNT=audit, CASH=non-audit)
- Testing: 16/16 tests passed

### Audit Payment Report with P2 Deals (2026-03-05)
- Endpoint: GET /api/audit-payment-report — audit payments + P2 deal GST bills

### Theme/Workflow Alignment (2026-03-05)
- MappingsPage dialogs: themed headers with gradient icons (amber/sky)

### S3: profit_engine → oracle.py (2026-03-05) — ENABLED
- profit_engine.py delegates to oracle.py canonical_snapshot
- Flag: S3_PROFIT_ENGINE_ORACLE_V1 (ENABLED)

### S3: Pipeline Drift Fixes (2026-03-05) — ENABLED
- report_pipelines.py: 5 pipelines fixed with site_transfer_bill exclusion
- reports_legacy.py: dues-summary Excel fixed with canonical logic
- Flags: S3_PIPELINE_EXCLUDE_TRANSFERS_V1, S3_LEGACY_EXPORT_CANONICAL_V1

### Production Hardening (2026-03-05) ✅
- **Auth Refresh Interceptor:** Single-flight token refresh in api.js rawAxios. __retry guard prevents infinite 401 loops. Auto-logout on refresh failure.
- **ErrorBoundary:** App-wide React ErrorBoundary wraps entire app. Reports crashes to POST /api/client-errors backend endpoint.
- **Global Error Handlers:** window.addEventListener for unhandledrejection + error events.
- **Client Error Endpoint:** POST /api/client-errors logs frontend crashes server-side.
- **SPA Fallback:** Already working via K8s ingress + catch-all route.
- **CORS:** Already configured via CORSMiddleware.
- Testing: 14/14 tests passed (iteration_72)

## Key Feature Flags
| Flag | State | Purpose |
|------|-------|---------|
| S3_PROFIT_ENGINE_ORACLE_V1 | ENABLED | profit_engine → oracle.py |
| S3_PIPELINE_EXCLUDE_TRANSFERS_V1 | ENABLED | Pipeline transfer exclusion |
| S3_LEGACY_EXPORT_CANONICAL_V1 | ENABLED | Legacy export canonical logic |

## Upcoming Tasks
1. **P2:** Bills Module "PLAN BEST" audit
2. **P2:** Large-Scale Seed Test (C5 - 1M bills)
3. **P2:** ULTIMATE ERP TEST (300-question validation suite)

## Backlog
- Company Insights modals
- Site Lifecycle V1
- CEO Performance Dashboard
- Feature Flag Dashboard
