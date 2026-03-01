# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an ERP application following ultra-detailed, proof-only "MASTER PROMPTS" under quality framework "PLAN X". Stage-based delivery with feature flags, proof artifacts, and formal PASS/FAIL gates.

## Architecture
- **Frontend:** React (CRA) + Shadcn/UI + MUI + Recharts
- **Backend:** FastAPI + Motor (async MongoDB)
- **DB:** MongoDB
- **Feature Flags:** `backend/feature_flags.py` — all new features gated

## Completed Features

### Dynamic Party Types System (Mar 2026) — LIVE
- Backend CRUD API: `/api/party-types` with auto-seeded defaults
- PartiesPage: Dynamic tabs from API + "+" button to create custom types
- Bill, Challan, Payment forms: Dynamic "Party Type" dropdown before party selector
- Reports pages: All party type filters now dynamic from API

### KPI #24 Total Party Dues Drilldown (Mar 2026) — LIVE
- Backend API: `/api/simple-reports/company/total-party-dues` returns all party types with per-individual, per-site bill/payment/outstanding
- Includes salary staff data from salary module
- Frontend: `TotalDuesModal` in Company Insights Status tab
- Features: 3-level hierarchy (Type → Party → Site), dynamic grand total, multi-select party type/site filters, search, date range, collapsible sections, styled PDF/Excel export, drill panel
- Design: Warm orange/brown theme matching #33/#35 modals

### KPI #34 Bug Fix: Party Type Filter (Mar 2026) — FIXED
- Backend now filters by `party_id` instead of `party_type` in bills/payments

### Company Insights Dashboard — LIVE
- 39 KPIs, 3 tabs, 7 specialized drilldown modals (including new #24)

### Site Lifecycle V1 — Stage 1 — AWAITING USER PASS

## Prioritized Backlog

### P0 — Salary Module ↔ Party Master Linkage
- salary_staff.party_id = None, needs manual linking

### P1 — Site Lifecycle V1 Stage 1 PASS/FAIL + Stage 2

### P2 — CEO Performance Dashboard

## Key Files
- Party Types API: `/app/backend/routers/party_types.py`
- Total Dues API: `/app/backend/routers/reports_simple.py` (end of file)
- Drilldown Modals: `/app/frontend/src/components/KpiDrilldownModals.js`
- Company Insights: `/app/frontend/src/pages/CompanyInsightsPage.js`
- Parties Page: `/app/frontend/src/pages/PartiesPage.js`
- Bill/Challan/Payment Forms: `/app/frontend/src/pages/BillFormPage.js`, `ChallanFormPage.js`, `PaymentFormPage.js`

## Credentials
- Company 0001: code=0001, phone=9000000001
