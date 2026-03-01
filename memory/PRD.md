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
- Backend CRUD API: `/api/party-types` with auto-seeded defaults (supplier, subcontractor, labour_contractor, staff, lender)
- PartiesPage: Dynamic tabs from API + "+" button to create custom party types
- BillFormPage: New "Party Type" dropdown (dynamic) before party selector
- ChallanFormPage: Party Type dropdown now dynamic (was hardcoded to 3 types)
- PaymentFormPage: New "Party Type" dropdown (dynamic)
- SimpleReportsPage, DetailedReportsPage, OutstandingPayablesPage: All party type filters now dynamic
- Custom types supported (e.g., "electrician", "transporter")

### KPI #34 Bug Fix: Party Type Filter (Mar 2026) — FIXED
- Root cause: Backend API filtered bills/payments by `party_type != 'supplier'` but ALL bills had `party_type: 'supplier'`
- Fix: Changed to filter by `party_id: {$in: non_supplier_party_ids}` from parties collection
- API now returns all non-supplier types: lender, staff, subcontractor, staff (salary)

### Company Insights Dashboard — LIVE (Real Part A KPIs)
- 39 KPIs from `detailed-analysis` endpoint (user's custom formulas)
- 3 tabs: Revenue & Cost (15), Profit & Dues (11), Finance & Reports (12+)
- 6 specialized drilldown modals: SupplierAggModal (#33), PartyAggModal (#34), ConcurrentSupplierModal (#35), ConcurrentPartyModal (#36), LoanAggregateModal (#37), ExpenseAggregateModal (#38)

### Site Lifecycle V1 — Stage 1 (Feb 2026) — AWAITING USER PASS
- `active`/`inactive`/`archived` status with flag-gated write-blocking
- Flag: `FF_SITE_LIFECYCLE_V1` (DISABLED)

## Prioritized Backlog

### P0 — Salary Module ↔ Party Master Linkage
- salary_staff collection has `party_id: None` for all staff
- Need to link salary_v2 staff records to party master (type=staff)
- User specified: manual linking (no auto-migrate)

### P1 — Site Lifecycle
- User PASS/FAIL verdict on Site Lifecycle V1 Stage 1
- Stage 2 (archived state, pre-closure checklist)

### P2 — Future
- CEO Performance Dashboard
- Company Insights KPIs completion (after Party Master fix)

## Key Files
- Backend Party Types API: `/app/backend/routers/party_types.py`
- Backend Reports: `/app/backend/routers/reports_simple.py`
- Drilldown Modals: `/app/frontend/src/components/KpiDrilldownModals.js`
- Company Insights: `/app/frontend/src/pages/CompanyInsightsPage.js`
- Parties Page: `/app/frontend/src/pages/PartiesPage.js`
- Bill Form: `/app/frontend/src/pages/BillFormPage.js`
- Challan Form: `/app/frontend/src/pages/ChallanFormPage.js`
- Payment Form: `/app/frontend/src/pages/PaymentFormPage.js`
- API Service: `/app/frontend/src/services/api.js`

## Credentials
- Company 0001: code=0001, phone=9000000001
- Company 0002: code=0002, phone=9000000002
