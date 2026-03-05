# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS + CRA (craco) — **same-origin /api**
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **Serving:** static_server.mjs + env-inject.sh (SPA fallback + URL patching)

## Company Code Format (6-char)
- Format: `<2 letters><4 digits>` (e.g. KK5524)
- Letters: First 2 letters from company name (uppercase, padded with X if needed)
- Digits: Owner chooses 4 digits (0000-9999)
- Example: "KKT Constructions" + "5524" → KK5524
- Login: company_code (6-char) + phone number
- Identity unique: (company_code + phone)

## Completed Work

### Core Foundation (Previous sessions)
- 220/220 masters, Zero Hallucination framework, R1 Runtime Truth Test
- B2-B SSOT, page loading fixes, audit/non-audit classification

### DEPLOY-S0: Env Drift Immunity (2026-03-05) — FROZEN
- Same-origin /api (78 files patched), build stamp, forbidden domain scan
- /api/health contract, S0_STRICT_BACKEND_MATCH guard (ENABLED)
- Production domains: sitepe.app, www.sitepe.app in ALLOW_MAP

### S3: Financial Canonicalization (2026-03-05)
- profit_engine → oracle.py (ENABLED)
- Pipeline drift fixes: 5 pipelines (ENABLED)
- Legacy export canonical fix (ENABLED)

### Production Hardening (2026-03-05)
- Auth refresh interceptor (single-flight, loop killer)
- ErrorBoundary (app-wide crash protection)
- /api/client-errors endpoint

### 6-Character Company Code (2026-03-05)
- Backend: _normalize_prefix(), _build_company_code(), _validate_company_code()
- Backend: signup/company generates 6-char code, login validates 6-char format
- Frontend: Login page — placeholder "e.g. KK5524", maxLength=6, auto-uppercase
- Frontend: Login page — golden shining scrollers on BOTH sides
- Frontend: Signup page — live preview shows generated code as user types

### MongoDB Data Reset Script (2026-03-05)
- backend/tools/reset_mongo_data.py — DRY RUN default, 3 safety guards
- Preserves indexes/collections, only deletes documents

### WP Page Bug Fixes (2026-03-05)
- Fixed /work-programme/reports crash (null-ref on catalog.sections)
- Fixed /work-programme/reports stray '})' text (removed orphaned JSX closing)
- Verified /work-programme/materials/:siteId loads correctly (was reported broken but page code was functional)
- Testing: iteration_74 — 100% pass

## Key Feature Flags
| Flag | State | Purpose |
|------|-------|---------|
| S3_PROFIT_ENGINE_ORACLE_V1 | ENABLED | profit_engine → oracle.py |
| S3_PIPELINE_EXCLUDE_TRANSFERS_V1 | ENABLED | Pipeline transfer exclusion |
| S0_STRICT_BACKEND_MATCH | ENABLED | Frontend host match guard |

## Upcoming Tasks
1. **P1:** Loan Module Business Rules — lender dropdown from Masters, canonical counterparty_id
2. **P1:** Salary Module Business Rules — staff from Masters, Add Staff redirects to master
3. **P1:** S3 Shadow Integration — refactor reports_comprehensive.py, report_pipelines.py, reports_legacy.py to oracle.py
4. **P2:** Refactor profit_engine.py to consume oracle.py snapshot
5. **P2:** Bills Module "PLAN BEST" audit
6. **P2:** Large-Scale Seed Test (C5 - 1M bills)
7. **P2:** ULTIMATE ERP TEST (300-question validation suite)

## Backlog
- Employee registration endpoint + company selector
- Company Insights modals, Site Lifecycle V1, CEO Dashboard
- DNS: redirect www.sitepe.app → sitepe.app

## Test Credentials
- Company code: TE5678, Phone: +919999999999 (no password needed)
