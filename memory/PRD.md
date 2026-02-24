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
- ci_frozen_guard: Tier-1 backend frozen files (including WP)
- ui_contract_guard: Tier-2 UI page data contracts locked
- report_shell_guard: Report page UI consistency enforced
- canonical_integrity_gate: Master gate — **44/44 checks passing**

### WP Read-Only Documentation — Complete (Feb 2026)
- WP_READONLY_REFERENCE.md: 869-line read-only reference for app agents
- API endpoints: GET /api/docs/wp-readonly-reference, /api/docs/wp-guide, /api/docs/wp-samples

### P1-A: Filter Logic Audit — Complete (Feb 2026)
- 120+ report endpoints audited across 11 catalogs
- reports_filter_contract.csv: Full filter contract for every endpoint
- filters_audit_report.md: 0 critical issues, 3 non-breaking observations
- regression_test_cases_reports.md: 35 regression test cases
- evidence_bundle_reports/: 31/31 tests passed + filter effect comparisons verified
- **No canonical KPI logic changed**

### P1-B: Nightly CI Pipeline — Complete (Feb 2026)
- ci/nightly.py: Full pipeline with 5 jobs (lint, smoke, regression, perf, canonical gate)
- 53/53 tests passing on initial run
- ci/baseline_performance.json: Initial performance baseline (10 endpoints)
- ci/nightly.yml: Schedule config for GitHub Actions/GitLab/cron (02:00 IST)
- ci/instructions.md: Complete usage and maintenance docs
- Supports: --smoke-only, --reports-only, --update-baseline flags

## Protection Layers
1. **Tier-1 Frozen**: 13 canonical backend files (incl. WP) in freeze_policy.yml
2. **SHA256 Checksum**: All canonical files checksummed in canonical_integrity_gate.py (44 checks)
3. **UI Contract Guard**: Frontend data contracts locked
4. **Report Shell Guard**: Report page consistency enforced
5. **Nightly CI**: 53 automated regression tests + performance monitoring

## Prioritized Backlog

### P0 (All Completed)
- WP Read-Only Documentation + Freeze Lock
- Filter Logic Audit (120+ endpoints, 0 issues)
- Nightly CI Pipeline (53/53 PASS)

### P1
- Mobile optimization
- Configure production nightly CI cron

### P2
- CEO Dashboard ("Site Pe" Project)
- Saved Filters/Views feature
- Enhanced audit trail UI
- Session rotation security
