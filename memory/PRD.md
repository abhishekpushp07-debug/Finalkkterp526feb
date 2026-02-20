# Site Pe ERP — Product Requirements Document

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878

## Implemented Modules

### Core ERP — Complete
Bills, Challans, Payments, Expenses, Govt Receipts, Inventory, P2, Roznamcha, Loans, Staff Advances, Checking, Reports

### Work Programme V2 — Complete
Stage-month planning, material planning, 10 reports

### Site-to-Site Transfer — Complete
Source stock picker, company-wide rate, depreciation/appreciation, accounting entries, WP stage enforcement, 10 reports + 8 KPI dashboard

### Salary Module V2 — Complete (Feb 2026)
Staff Master (site allocation %), Payroll Run, Salary Slips (editable), Payments (partial), Staff Ledger, 6 Reports

### Multi-select Dropdowns — Phase 2 Complete (Feb 2026)
- Reusable `MultiSelectDropdown` component with Search + "Select All" + checkboxes
- Applied to: **Bills, Challans, Payments, Expenses, Checking** page site filters
- Backend updated: comma-separated `site_id` support on all list endpoints
- **Remaining pages for Phase 3+**: See dropdown_inventory.json for full phased plan

### UI Theme + Multi-select Migration — Phase 0 Complete (Feb 2026)
- Feature flags: `/app/frontend/src/utils/featureFlags.js` (FF_UI_THEME_V1, FF_MULTISELECT_V1 + per-module flags)
- Theme tokens skeleton: `/app/frontend/src/styles/theme-tokens.css` (CSS variables, imported in index.css)
- Full dropdown inventory: `/app/memory/dropdown_inventory.json` (47 entries + metadata)
- Exemptions register: `/app/memory/dropdown_exemptions.md` (80 exempt form fields documented)

### UI Theme — Phase 1 Complete (Feb 2026) — Dashboard
- `FF_THEME_DASHBOARD_V1 = true` enabled
- DashboardPage wired to CSS token variables (T object) — visual parity confirmed, zero regression
- UI Smoke tests: `tests/ui_smoke_phase1.py` — 17/17 PASS (5 priority areas + visual snapshots)
- Multi-select verified: Sites (5 checkboxes), Party Types — Select All, single, multi, reset all PASS
- All gates PASS: ci_frozen_guard ✅ | route_drift (UNCOVERED=0) ✅ | T1 14/14 ✅ | T3 26/26 ✅ | T4 79/79 ✅ | canonical_integrity 40/40 ✅
### UI Theme — Phase 2 Complete (Feb 2026) — Ledgers
- Two-tier freeze policy: `/app/backend/freeze_policy.yml`
- `ci_frozen_guard.py` v2: Tier-1 backend-only frozen, Tier-2 UI-guarded (4 frontend pages)
- `ui_contract_guard.py`: NEW — locks API endpoints/methods/params of Tier-2 pages; FAIL on any contract change
- Baseline: `ui_contract_baseline.json` — 4 pages, hashes locked
- `canonical_integrity_gate.py` extended: CHECK 2b added (ui_contract_guard), now 41/41
- `FF_THEME_LEDGERS_V1 = true` — LedgersPage wired to CSS tokens, visual parity confirmed
- UI Smoke Phase 2: `tests/ui_smoke_phase2.py` — 15/15 PASS
- All gates PASS: frozen ✅ | ui_contract (4/4) ✅ | canonical_integrity (41/41) ✅ | T1 14/14 ✅ | T3 26/26 ✅ | T4 79/79 ✅
- **Next:** Phase 3 — Govt Receipts theme + multi-select

## Prioritized Backlog

### P0 (In Progress)
- Multi-select Phase 3: Apply to remaining report/filter pages (Receipts, SiteTransfers, Inventory etc.)

### P1
- Mobile optimization, CI pipeline

### P2
- CEO Dashboard, Saved Filters, Audit trail UI, Session rotation security
