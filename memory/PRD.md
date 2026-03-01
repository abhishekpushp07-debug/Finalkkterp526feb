# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an ERP application following ultra-detailed, proof-only "MASTER PROMPTS" under quality framework "PLAN X". Stage-based delivery with feature flags, proof artifacts, and formal PASS/FAIL gates.

## Architecture
- **Frontend:** React (CRA) + Shadcn/UI + MUI + Recharts
- **Backend:** FastAPI + Motor (async MongoDB)
- **DB:** MongoDB
- **Feature Flags:** `backend/feature_flags.py` — all new features gated

## Completed Features

### Company Insights Dashboard (Feb-Mar 2026) — LIVE (Real Part A KPIs)
- 38 KPIs from `detailed-analysis` endpoint (user's custom formulas)
- 3 tabs: Revenue & Cost (15), Profit & Dues (11), Finance & Reports (12)
- Metallic + abstract card design, LIVE data, modal with formula/breakdown
- Previously had 41 generic KPIs, now replaced with real Part A KPIs
- Dashboard card shows company name + "38 KPIs · Live Data"

### Site Lifecycle V1 — Stage 1 (Feb 2026) — AWAITING USER PASS
- `active`/`inactive`/`archived` status with flag-gated write-blocking
- Backend guards on 9 write endpoints (409 SITE_INACTIVE/SITE_ARCHIVED)
- UI: status badges, lifecycle controls in edit modal
- Flag: `FF_SITE_LIFECYCLE_V1` (DISABLED)
- 7-file Acceptance Pack delivered, awaiting user PASS/FAIL

### Dashboard UX Fix (Feb 2026) — DONE
- Added "Company Insights" button to dashboard header for easy navigation
- Previously only accessible via `?insights=1` URL param

## Prioritized Backlog

### P0 — Immediate
- User PASS/FAIL verdict on Site Lifecycle V1 Stage 1

### P0 — After PASS
- Site Lifecycle V1 — Stage 2 (archived state, pre-closure checklist) — awaiting MASTER PROMPT

### P1 — Future
- CEO Performance Dashboard

## Credentials
- Company 0001: code=0001, phone=9000000001
- Company 0002: code=0002, phone=9000000002
