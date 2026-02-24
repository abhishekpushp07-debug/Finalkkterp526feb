# Site Pe ERP — Product Requirements Document

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878

## Implemented Modules

### Core ERP — Complete
Bills, Challans, Payments, Expenses, Govt Receipts, Inventory, P2, Roznamcha, Loans, Staff Advances, Checking, Reports

### Work Programme V2 — Complete + FROZEN
Stage-month planning, material planning, 13 reports (10 original + 3 stage-inventory)
**Status: TIER-1 FROZEN** — Both `work_programme.py` and `work_programme_reports.py` locked with SHA256 checksums.

### Site-to-Site Transfer — Complete
Source stock picker, company-wide rate, depreciation/appreciation, accounting entries, WP stage enforcement, 10 reports + 8 KPI dashboard

### Salary Module V2 — Complete
Staff Master (site allocation %), Payroll Run, Salary Slips (editable), Payments (partial), Staff Ledger, 6 Reports

### UI Theme + Multi-select Migration — Complete
- 83+ pages migrated to FloatCard-based theme with theme-tokens.css
- Portal-based MultiSelectDropdown globally fixed
- ReportShell + ReportFilterPanel standardized across all report pages

### CI/CD Guard System — Complete
- Two-tier freeze policy (freeze_policy.yml)
- ci_frozen_guard, ui_contract_guard, report_shell_guard, canonical_integrity_gate
- **44/44 checks passing**

### WP Read-Only Documentation — Complete (Feb 2026)
- WP_READONLY_REFERENCE.md: Complete read-only reference for app agents
- API endpoints: /api/docs/wp-readonly-reference, /api/docs/wp-guide, /api/docs/wp-samples
- WP files Tier-1 frozen + SHA256 locked

### P1-A: Filter Logic Audit — Complete (Feb 2026)
- 120+ report endpoints audited across 11 catalogs
- 0 critical issues, 3 non-breaking observations
- reports_filter_contract.csv, filters_audit_report.md, 35 regression test cases
- 31/31 evidence tests passed

### P1-B: Nightly CI Pipeline — Complete (Feb 2026)
- ci/nightly.py: 5 jobs (lint, smoke, regression, perf, canonical gate)
- 53/53 tests passing
- ci/cron_wrapper.sh: Production cron wrapper with log rotation
- Baseline updated, 02:00 IST daily schedule configured

### Mobile Optimization — Complete (Feb 2026)
- 15-phase mobile CSS optimization in /app/frontend/src/styles/mobile.css
- Phase 1: Global foundation (overflow, tap highlight, safe area)
- Phase 2: Layout & sidebar (touch targets 44px, compact header)
- Phase 3: Dashboard (KPI grid, chart containers)
- Phase 4: List page headers (action bar wrapping)
- Phase 5: Filter panels (stack vertically, full-width)
- Phase 6: Tables (horizontal scroll, compact cells, sticky first column)
- Phase 7: Forms (single column, iOS zoom prevention, 44px inputs)
- Phase 8: Report Hub (responsive card grid)
- Phase 9: Simple/Company Reports (KPI grid responsive)
- Phase 10: Detailed/Expense/Inventory Reports (filters, breadcrumbs)
- Phase 11: FD/BG, P2, Roznamcha (page-specific tweaks)
- Phase 12: Site Transfers (KPI grid, form width, stock picker)
- Phase 13: Salary & WP (matrix scroll, stage cards)
- Phase 14: Settings/Masters (modal full-width, grid responsive)
- Phase 15: Login, modals, toasts, typography, print styles
- **Desktop: ZERO regression — all media queries scoped to mobile only**

## Protection Layers
1. Tier-1 Frozen: 13 canonical backend files in freeze_policy.yml
2. SHA256 Checksum: 44 checks in canonical_integrity_gate.py
3. UI Contract Guard: Frontend data contracts locked
4. Report Shell Guard: Report page consistency enforced
5. Nightly CI: 53 automated regression tests + performance monitoring

## Prioritized Backlog

### P0 (All Completed)
- WP Read-Only Documentation + Freeze Lock
- Filter Logic Audit (120+ endpoints, 0 issues)
- Nightly CI Pipeline (53/53 PASS)
- Production Cron Setup
- Mobile Optimization (15 phases)

### P1
- N/A — all P1 items completed

### P2
- CEO Dashboard ("Site Pe" Project)
- Saved Filters/Views feature
- Enhanced audit trail UI
- Session rotation security
