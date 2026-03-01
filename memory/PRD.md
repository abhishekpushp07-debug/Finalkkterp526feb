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
- 39 KPIs from `detailed-analysis` endpoint (user's custom formulas)
- 3 tabs: Revenue & Cost (15), Profit & Dues (11), Finance & Reports (12+)
- Metallic + abstract card design, LIVE data, modal with formula/breakdown
- 6 specialized drilldown modals: SupplierAggModal (#33), PartyAggModal (#34), ConcurrentSupplierModal (#35), ConcurrentPartyModal (#36), LoanAggregateModal (#37), ExpenseAggregateModal (#38)

### KPI Drilldown Modals — ALL COMPLETE
- **KPI #33 (Supplier Aggregate):** Dynamic grand total, styled PDF/Excel, collapsible sections, multi-select filters
- **KPI #34 (Concurrent Party Except Suppliers):** Same features + multi-select party type, site, individual (dependent) filters. Bug fix: party_type filter now uses party_id from parties collection
- **KPI #35 (Concurrent Site Report):** Inverted data (Site -> Suppliers), same advanced features
- **KPI #36 (Concurrent Party):** Full modal with site filter, search, collapsible breakdowns
- **KPI #37 (Loan Aggregate):** Loan cards with interest tracking, progress bars
- **KPI #38 (Expense Aggregate):** Expense breakdown modal

### Bug Fix: KPI #34 Party Type Filter (Mar 2026)
- **Root cause:** Backend API `party-individual-aggregate` filtered bills/payments by `party_type != 'supplier'` but ALL bills/payments had `party_type: 'supplier'` regardless of actual party type
- **Fix:** Changed to filter by `party_id: {$in: non_supplier_party_ids}` derived from parties collection
- **Result:** API now returns all non-supplier types: lender, staff, subcontractor, staff (salary)
- **Testing:** 100% backend (11/11), 90% frontend (9/10)

### Site Lifecycle V1 — Stage 1 (Feb 2026) — AWAITING USER PASS
- `active`/`inactive`/`archived` status with flag-gated write-blocking
- Backend guards on 9 write endpoints (409 SITE_INACTIVE/SITE_ARCHIVED)
- UI: status badges, lifecycle controls in edit modal
- Flag: `FF_SITE_LIFECYCLE_V1` (DISABLED)
- 7-file Acceptance Pack delivered, awaiting user PASS/FAIL

### Dashboard UX Fix (Feb 2026) — DONE
- Added "Company Insights" button to dashboard header for easy navigation

## Prioritized Backlog

### P1 — Site Lifecycle
- User PASS/FAIL verdict on Site Lifecycle V1 Stage 1
- Site Lifecycle V1 — Stage 2 (archived state, pre-closure checklist) — awaiting MASTER PROMPT

### P2 — Future
- CEO Performance Dashboard

## Key Files
- Backend API: `/app/backend/routers/reports_simple.py`
- Drilldown Modals: `/app/frontend/src/components/KpiDrilldownModals.js`
- Company Insights Page: `/app/frontend/src/pages/CompanyInsightsPage.js`

## Credentials
- Company 0001: code=0001, phone=9000000001
- Company 0002: code=0002, phone=9000000002
