# Site Pe ERP — Product Requirements Document

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878

## Implemented Modules

### Core ERP — Complete
Bills, Challans, Payments, Expenses, Govt Receipts, Inventory, P2, Roznamcha, Loans, Staff Advances, Checking, Reports

### Work Programme V2 — Complete + FROZEN
Stage-month planning, material planning, 13 reports (10 original + 3 stage-inventory)
**Status: TIER-1 FROZEN** — Both `work_programme.py` and `work_programme_reports.py` are locked with SHA256 checksum verification.

### Site-to-Site Transfer — Complete
Source stock picker, company-wide rate, depreciation/appreciation, accounting entries, WP stage enforcement, 10 reports + 8 KPI dashboard

### Salary Module V2 — Complete (Feb 2026)
Staff Master (site allocation %), Payroll Run, Salary Slips (editable), Payments (partial), Staff Ledger, 6 Reports

### UI Theme + Multi-select Migration — Complete (Feb 2026)
- 83+ pages migrated to FloatCard-based theme with theme-tokens.css
- Portal-based MultiSelectDropdown globally fixed
- ReportShell + ReportFilterPanel standardized across all report pages

### CI/CD Guard System — Complete (Feb 2026)
- Two-tier freeze policy (freeze_policy.yml)
- ci_frozen_guard: Tier-1 backend frozen files
- ui_contract_guard: Tier-2 UI page data contracts locked
- report_shell_guard: Report page UI consistency enforced
- canonical_integrity_gate: Master gate — **44/44 checks passing**

### WP Read-Only Documentation — Complete (Feb 2026)
- **WP_READONLY_REFERENCE.md**: 869-line comprehensive read-only reference for app agents
- **WP_APP_GUIDE.md**: Full development guide with workflow
- **WP_SAMPLE_RESPONSES.json**: All sample API responses
- **WORK_PROGRAMME_PLAN.md**: Original planning document
- API endpoints: GET /api/docs/wp-readonly-reference, /api/docs/wp-guide, /api/docs/wp-samples
- WP backend files added to Tier-1 frozen + SHA256 checksum verification

## Protection Layers for WP Module
1. **Tier-1 Frozen**: work_programme.py and work_programme_reports.py in freeze_policy.yml
2. **SHA256 Checksum**: Both files checksummed in canonical_integrity_gate.py
3. **Git Diff Guard**: Any modification detected in git diff will fail CI
4. **Documentation**: ABSOLUTE RULES clearly state NO modifications allowed
5. **CI Gate**: 44/44 checks must pass before any deployment

## Prioritized Backlog

### P0 (Completed)
- WP Read-Only Documentation + Freeze Lock

### P1
- Final Filter Logic Audit on reports
- Mobile optimization
- Configure nightly CI pipeline

### P2
- CEO Dashboard ("Site Pe" Project)
- Saved Filters/Views feature
- Enhanced audit trail UI
- Session rotation security
