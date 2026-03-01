# SitePe ERP — ARCHITECTURE AUDIT MASTER
## Plan X — Module-by-Module 300Q Test Bank Factory
**Last Updated:** Feb 2026
**Audit Standard:** World-Best ERP (Security, Safety, Correctness, Stability, Speed, APIs, Infra)
**Exclusions:** Current Status module, Company Insights module (custom logic — audited separately)

---

## LEGEND
| Symbol | Meaning |
|--------|---------|
| PASS | Meets world-best standard, proof exists |
| FAIL | Does not meet standard — fix required |
| UNKNOWN | Cannot determine — proof artifact missing |
| P0 | Critical — data integrity / money / security |
| P1 | High — visible logic / UX issue |
| P2 | Medium — optimization / consistency |
| P3 | Low — polish / future-proof |

---

# STAGE 0: MODULE REGISTRY (Auto-Discovered from Code) — COMPLETE

## Discovery Sources
- Backend routers: 53 files under `/app/backend/routers/`
- Backend core: `server.py`, `deps.py`, `auth.py`, `models.py`
- Backend engines: `profit_engine.py`, `materialization.py`, `snapshot_engine.py`, `cache.py`, `hot_cache.py`
- DB collections: 91 unique collections identified via `db.<name>` grep
- Frontend routes: `App.js` — 105 routes
- Frontend pages: 80+ page components under `/app/frontend/src/pages/`

---

## MODULE REGISTRY TABLE

| # | module_slug | module_name | backend_files | key_endpoints | db_collections | ui_routes | priority | status |
|---|-------------|-------------|---------------|---------------|----------------|-----------|----------|--------|
| M01 | `auth_access` | Auth & Access Control | `auth.py`, `deps.py`, `routers/auth.py` | `/api/auth/login`, `/api/auth/register-company`, `/api/auth/register-employee`, `/api/designations` | `users`, `companies`, `designations`, `permissions`, `user_settings` | `/login`, `/signup/company`, `/signup/employee`, `/settings/users`, `/settings/designations` | P1 | PENDING |
| M02 | `core_masters` | Core Masters (Projects, Sites, Parties, Items, Banks) | `server.py` (routes), `routers/masters.py`, `routers/party_types.py`, `routers/payment_types.py`, `models.py` | `/api/projects`, `/api/sites`, `/api/parties`, `/api/items`, `/api/bank-accounts`, `/api/party-types`, `/api/payment-types`, `/api/masters/*` | `projects`, `sites`, `parties`, `items`, `bank_accounts`, `party_types`, `payment_types`, `units`, `item_categories`, `expense_categories`, `vehicles`, `labour_categories`, `equipment`, `hsn_codes`, `departments`, `cost_centers`, `item_unit_mappings`, `item_supplier_mappings`, `site_party_mappings`, `rate_contracts` | `/settings/projects`, `/settings/sites`, `/settings/parties`, `/settings/items`, `/settings/banks`, `/settings/masters`, `/settings/mappings` | **P0** | PENDING |
| M03 | `challans` | Challans (Material Receipt / Delivery) | `routers/transactions.py` (challan section) | `/api/challans`, `/api/challans/{id}`, `/api/challans/{id}/convert` | `challans`, `stock_transactions`, `inventory_stock` | `/challans`, `/challans/new`, `/challans/:id`, `/challans/:id/edit` | **P0** | PENDING |
| M04 | `bills` | Bills (Invoicing) | `routers/transactions.py` (bill section) | `/api/bills`, `/api/bills/{id}` | `bills` | `/bills`, `/bills/new`, `/bills/:id`, `/bills/:id/edit` | **P0** | PENDING |
| M05 | `payments` | Payments | `routers/transactions.py` (payment section) | `/api/payments`, `/api/payments/{id}` | `payments` | `/payments`, `/payments/new`, `/payments/:id`, `/payments/:id/edit` | **P0** | PENDING |
| M06 | `expenses` | Expenses | `routers/transactions.py` (expense section) | `/api/expenses`, `/api/expenses/{id}` | `expenses` | `/expenses`, `/expenses/new`, `/expenses/:id`, `/expenses/:id/edit` | P1 | PENDING |
| M07 | `govt_receipts` | Govt Receipts | `routers/transactions.py` (receipt section) | `/api/govt-receipts` | `govt_receipts`, `receivable_entries` | `/receipts`, `/receipts/new` | P1 | PENDING |
| M08 | `checking` | Checking / Verification System | `routers/transactions.py` (checking section) | `/api/checking/*` | `verification_audit` | `/checking` | P1 | PENDING |
| M09 | `ledger` | Party Ledger | `routers/transactions.py` (ledger section) | `/api/ledger/{party_id}`, `/api/ledger/{party_id}/export/*` | (computed: reads `bills`, `payments`, `parties`) | `/ledgers` | **P0** | PENDING |
| M10 | `loans` | Loans & Interest | `routers/loans.py` | `/api/loans-v2/*` | `loans`, `loans_v2`, `loan_schedule_v2`, `loan_disbursements_v2`, `loan_payments_v2`, `interest_entries`, `loan_interest_audit` | `/loans` | P1 | PENDING |
| M11 | `staff_advances` | Staff Advances | `routers/finance.py` | `/api/staff-advances` | `staff_advances` | `/advances` | P1 | PENDING |
| M12 | `salary` | Salary Module | `routers/salary.py`, `routers/salary_v2.py`, `routers/salary_ctc_reports.py` | `/api/salary/*`, `/api/salary-v2/*` | `salary_entries`, `salary_staff`, `salary_templates`, `salary_slips`, `salary_payments` | `/salary`, `/salary/staff`, `/salary/payroll`, `/salary/slips`, `/salary/payments`, `/salary/ledger`, `/salary/reports` | P1 | PENDING |
| M13 | `inventory` | Inventory Management | `routers/inventory.py`, `routers/stock_count.py`, `routers/reports_inventory.py` | `/api/inventory/*`, `/api/stock-count/*`, `/api/inventory-reports/*` | `inventory_stock`, `stock_transactions`, `stock_counts`, `stock_status` | `/inventory`, `/inventory/stock`, `/inventory/ledger`, `/inventory/reports`, `/inventory/grn/new`, `/inventory/consumption/new`, `/inventory/transfer/new`, `/inventory/adjustment/new`, `/inventory/stock-count` | **P0** | PENDING |
| M14 | `site_transfers` | Site Transfers | `routers/site_transfers.py`, `routers/reports_site_transfer.py`, `routers/kpi_site_transfer.py` | `/api/site-transfers/*`, `/api/site-transfer-reports/*`, `/api/site-transfer-kpi/*` | `site_transfers_v2`, `stock_transfers`, `transfer_accounting` | `/site-transfers`, `/site-transfers/new`, `/site-transfers/:id`, `/site-transfers/kpi`, `/reports/site-transfers` | **P0** | PENDING |
| M15 | `roznamcha` | Roznamcha (Daily Cash Book / Wallet) | `routers/roznamcha.py`, `routers/roznamcha_reports.py` | `/api/roznamcha/*`, `/api/roznamcha-reports/*` | `roznamcha_wallets`, `roznamcha_entries`, `roznamcha_expenses` | `/roznamcha/wallets`, `/roznamcha/ledger/:walletId`, `/roznamcha/transfer`, `/roznamcha/expenses`, `/reports/roznamcha` | **P0** | PENDING |
| M16 | `p2` | P2 (Property/Land Deals) | `routers/p2.py`, `routers/p2_reports.py` | `/api/p2/*`, `/api/p2-reports/*` | `p2_deals`, `p2_expenses`, `p2_receipts` | `/p2`, `/p2/new`, `/p2/:dealId`, `/reports/p2` | **P0** | PENDING |
| M17 | `fd_bg` | FD & BG (Fixed Deposits & Bank Guarantees) | `routers/fd_bg.py`, `routers/fd_bg_reports.py` | `/api/fd-bg/*`, `/api/fd-bg-reports/*` | `fd_master`, `fd_income`, `bg_master`, `bg_charges`, `bg_expenses` | `/fd`, `/bg`, `/reports/fd-bg` | P2 | PENDING |
| M18 | `other_income` | Other Income | `routers/other_income.py` | `/api/other-income/*` | `other_income` | `/other-income` | P2 | PENDING |
| M19 | `other_expenses` | Other Expenses | `routers/other_expenses.py` | `/api/other-expenses/*` | (expenses-related) | `/other-expenses` | P2 | PENDING |
| M20 | `outstanding` | Outstanding (Payables & Receivables) | `routers/outstanding.py` | `/api/outstanding/*` | (computed: reads `bills`, `payments`, `govt_receipts`, `parties`) | `/outstanding/payables`, `/outstanding/receivables` | **P0** | PENDING |
| M21 | `dashboard` | Dashboard | `routers/dashboard.py`, `routers/dashboard_widgets.py` | `/api/dashboard/*`, `/api/dashboard/company-report/*` | `daily_summary` | `/dashboard` | P1 | PENDING |
| M22 | `reports` | Reports Engine (All Report Modules) | `routers/reports_simple.py` (3467L), `routers/reports_comprehensive.py` (2309L), `routers/reports_expense.py` (340L), `routers/reports_detailed.py` (847L), `routers/reports_inventory.py` (366L), `routers/reports_legacy.py` (356L) | `/api/simple-reports/*`, `/api/reports/*`, `/api/expense-reports/*`, `/api/detailed-reports/*`, `/api/inventory-reports/*` | (computed: reads from all transactional collections) | `/reports`, `/reports/hub`, `/reports/advanced`, `/reports/expenses`, `/reports/inventory`, `/reports/detailed`, `/reports/old` | **P0** | PENDING |
| M23 | `company_report` | Company Report | `routers/company_report_v1.py` (827L) | `/api/report/company/v1/*` | (computed: all sources) | `/company-report` | P1 | PENDING |
| M24 | `profit_engine` | Profit Engine & Settings | `profit_engine.py`, `routers/profit_settings.py` | `/api/profit-settings/*` | `profit_settings` | (embedded in reports) | **P0** | PENDING |
| M25 | `work_programme` | Work Programme | `routers/work_programme.py` (824L), `routers/work_programme_reports.py` (466L), `routers/real_stock_status.py` (251L) | `/api/work-programme/*`, `/api/wp-reports/*` | `wp_stage`, `wp_stage_plan_monthly`, `wp_stage_achieved_monthly`, `wp_stage_material_plan`, `wp_stage_material_exec`, `wp_site_config`, `wp_approvals`, `wp_alerts`, `wp_templates` | `/work-programme`, `/work-programme/matrix/:siteId`, `/work-programme/stage/:stageId`, `/work-programme/boq/:siteId`, `/work-programme/materials/:siteId`, `/work-programme/reconciliation/:siteId`, `/work-programme/reports`, `/work-programme/approvals`, `/work-programme/templates` | P2 | PENDING |
| M26 | `budget` | Budget Management | `routers/budget.py` (481L) | `/api/budgets/*`, `/api/budget-categories/*` | `budget_categories`, `monthly_budgets`, `budget_audit` | `/budget` | P2 | PENDING |
| M27 | `market` | Market Rates Intelligence | `routers/market.py` | `/api/market/*` | (market rates collection) | `/market-rates` | P3 | PENDING |
| M28 | `export` | Export & Async Export | `routers/export.py`, `routers/async_export.py` | `/api/export/*`, `/api/async-export/*` | `export_jobs` | (cross-cutting) | P2 | PENDING |
| M29 | `audit_trail` | Audit Trail | `deps.py` (create_audit_log) | `/api/audit-trail` | `audit_logs` | `/audit-trail` | P2 | PENDING |
| M30 | `backup` | Backup & Restore | `routers/backup.py` (599L) | `/api/admin/backups/*` | `backup_logs` | `/settings/backups` | P2 | PENDING |
| M31 | `seed` | Seed Center | `routers/seed.py` (917L) | `/api/seed/*` | (various) | `/settings/seed-center` | P3 | PENDING |
| M32 | `materialization` | Materialization Engine | `materialization.py` | (internal, called by transactions) | `daily_summary` | (internal) | P1 | PENDING |
| M33 | `ceo` | CEO Control Center | `routers/ceo.py` (1187L) | `/api/ceo/*` | `ceo_company_profiles`, `ceo_support_tickets`, `ceo_broadcasts`, `ceo_audit_logs` | `/ceo`, `/ceo/companies`, `/ceo/company/:companyId`, `/ceo/broadcasts`, `/ceo/alerts`, `/ceo/support`, `/ceo/reports` | P2 | PENDING |
| M34 | `support` | Support System | `routers/support.py` (328L) | `/api/support/*` | `ceo_support_tickets` | (SupportWidget) | P3 | PENDING |
| M35 | `infra` | Infrastructure (Flags, Cache, Perf, Snapshots) | `feature_flags.py`, `cache.py`, `hot_cache.py`, `snapshot_engine.py`, `report_jobs.py`, `pagination.py`, `report_budgets.py` | `/api/readyz`, `/api/livez`, `/api/metrics`, `/api/cache/*`, `/api/admin/feature-flags` | `report_snapshots_daily_v1`, `saved_filters` | (cross-cutting) | P2 | PENDING |
| M36 | `kpi` | KPI Fast Path | `routers/kpi.py` (259L) | `/api/kpi/pack` | (computed: reads dashboard + reports data) | (embedded in dashboard) | P1 | PENDING |
| M37 | `site_lifecycle` | Site Lifecycle | `routers/site_lifecycle.py` | `/api/sites/lifecycle/*` | `sites` | (embedded in site management) | P2 | PENDING |
| M38 | `uploads` | File Uploads & Attachments | `routers/uploads.py` | `/api/upload`, `/api/{module}/{entity_id}/attachments`, `/api/files/{company_id}/{filename}` | (filesystem-based, references in `challans`, `bills`, `payments`, `expenses`) | (cross-cutting) | P2 | PENDING |
| M39 | `summary_admin` | Summary Health & Reconciliation | `routers/summary_admin.py` | `/api/admin/summary-health`, `/api/admin/summary-rebuild` | `daily_summary` | (admin-only) | P2 | PENDING |
| M40 | `kpi_schema_backfill` | KPI Schema Backfill (Admin) | `routers/kpi_schema_backfill.py` | `/api/admin/kpi-schema-backfill/run` | `bills`, `parties` (writes `due_date`, `retention_amount`, `security_deposit_amount`) | (admin-only) | P3 | PENDING |

**EXCLUDED FROM AUDIT:**
- `company_insights` — Company Insights module (custom logic, 1666 lines) — excluded per user request
- `dashboard_widgets` current_status_* endpoints — Current Status module — excluded per user request

---

## AUDIT QUEUE (Priority Order — Money/Stock First)

| Order | module_slug | Reason |
|-------|-------------|--------|
| 1 | `core_masters` | Foundation for ALL modules. Party types, bill types, payment types — currently 40+ hardcoded locations. Every other module depends on correct masters. |
| 2 | `bills` | Money module. `grand_total` vs `total_amount` inconsistency. Hardcoded `bill_type` mappings. Direct impact on financials. |
| 3 | `payments` | Money module. Payment type validation missing. Bank linkage. Outstanding calculations depend on this. |
| 4 | `ledger` | Completeness issue — missing salary, loans, advances. Incorrect balance direction for some entry types. Core financial visibility. |
| 5 | `challans` | Stock entry point. Challan→Bill conversion has hardcoded mappings. Stock update correctness critical. |
| 6 | `inventory` | Stock tracking. Negative stock handling. Weighted average rate. Cross-module with challans and site transfers. |
| 7 | `site_transfers` | Inter-site stock movement. `site_transfer_bill` exclusion logic. Transfer accounting. |
| 8 | `outstanding` | Computed module — payables/receivables. Depends on correct bills + payments data. |
| 9 | `profit_engine` | Profit calculation. Hardcoded supplier classification. Site P&L accuracy. |
| 10 | `reports` | Largest module (3467+2309+847+366+356+340 = 7685 lines). 20+ hardcoded party type locations. |
| 11 | `roznamcha` | Cash book. Wallet balances. Daily cash tracking. |
| 12 | `p2` | Property deals. Separate financial tracking. |
| 13 | `expenses` | Category validation missing. Audit trail gaps. |
| 14 | `salary` | Dual module (v1+v2). Staff ↔ Party linkage issue. |
| 15 | `loans` | Lender validation. Interest calculation. Ledger integration missing. |
| 16 | `staff_advances` | Settlement tracking. Ledger integration missing. |
| 17 | `checking` | Verification system. Timer enforcement. Already well-built per initial audit. |
| 18 | `govt_receipts` | Receipt tracking. Missing edit API. |
| 19 | `auth_access` | JWT auth. RBAC. Cache. |
| 20 | `dashboard` | Materialization correctness. Widget data. |
| 21 | `materialization` | daily_summary integrity. |
| 22 | `company_report` | Aggregated reports. |
| 23 | `work_programme` | BOQ, stages, material planning. |
| 24+ | Remaining modules in P2/P3 order |

---

## PROGRESS SCOREBOARD

| module_slug | 300Q Created | PASS | FAIL | UNKNOWN | Completion | Approved |
|-------------|-------------|------|------|---------|------------|----------|
| `core_masters` | **300/300** | **142** | **155** | **0** | **100%** | 65 FAILs FIXED — 155 remaining (P2 validations + frontend refactors) |
| `bills` | 0/300 | - | - | - | 0% | NO |
| `payments` | 0/300 | - | - | - | 0% | NO |
| `ledger` | 0/300 | - | - | - | 0% | NO |
| `challans` | 0/300 | - | - | - | 0% | NO |
| `inventory` | 0/300 | - | - | - | 0% | NO |
| `site_transfers` | 0/300 | - | - | - | 0% | NO |
| `outstanding` | 0/300 | - | - | - | 0% | NO |
| `profit_engine` | 0/300 | - | - | - | 0% | NO |
| `reports` | 0/300 | - | - | - | 0% | NO |
| `roznamcha` | 0/300 | - | - | - | 0% | NO |
| `p2` | 0/300 | - | - | - | 0% | NO |
| `expenses` | 0/300 | - | - | - | 0% | NO |
| `salary` | 0/300 | - | - | - | 0% | NO |
| `loans` | 0/300 | - | - | - | 0% | NO |
| `staff_advances` | 0/300 | - | - | - | 0% | NO |
| `checking` | 0/300 | - | - | - | 0% | NO |
| `govt_receipts` | 0/300 | - | - | - | 0% | NO |
| `auth_access` | 0/300 | - | - | - | 0% | NO |
| `dashboard` | 0/300 | - | - | - | 0% | NO |
| Others... | 0/300 | - | - | - | 0% | NO |

---

## FILES & ARTIFACTS

| Artifact | Path | Status |
|----------|------|--------|
| Module Registry + Audit Master | `/app/memory/ERP_AUDIT_MASTER.md` | COMPLETE |
| Canonical Source Matrix | `/app/memory/erp_audit/CANONICAL_SOURCE_MATRIX.md` | COMPLETE (40+ entries, 7 SPLIT, 2 MISSING) |
| Failures Register | `/app/memory/erp_audit/FAILURES_REGISTER.md` | COMPLETE — 220 FAILs with fix specs |
| core_masters TESTBANK_300 | `/app/memory/erp_audit/modules/core_masters/TESTBANK_300.md` | COMPLETE |
| core_masters ACCEPTANCE_PACKET | `/app/memory/erp_audit/modules/core_masters/ACCEPTANCE_PACKET.md` | COMPLETE |
| core_masters MANIFEST | `/app/memory/erp_audit/modules/core_masters/TESTBANK_MANIFEST.json` | COMPLETE |
| Module Test Banks (remaining) | `/app/memory/erp_audit/modules/<module_slug>/TESTBANK_300.md` | PENDING |

---

## STAGE STATUS

| Stage | Status | Details |
|-------|--------|---------|
| Stage 0 — Discovery | **COMPLETE** | 40 modules, 91 DB collections, 105 routes, CANONICAL_SOURCE_MATRIX filled |
| Stage 1 — core_masters | **COMPLETE** | 300Q, 77 PASS, 220 FAIL, 0 UNKNOWN, ACCEPTANCE_PACKET ready |
| Stage 2 — bills | PENDING | Next in queue |
| Stage 3+ | PENDING | 38 modules remaining |
