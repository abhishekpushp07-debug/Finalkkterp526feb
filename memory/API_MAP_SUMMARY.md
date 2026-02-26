# API Map Summary — SitePe ERP

**Generated:** 2026-02-26T18:32Z | **Service:** erp-api | **Total:** 567 endpoints

## 1) Endpoint Count by Class

| Class | Count | Description |
|-------|-------|-------------|
| AUTH | 5 | Login, signup, refresh, me |
| LIGHT | 125 | Masters, smart selectors, health, docs, cache, flags |
| MEDIUM | 64 | CRUD lists (bills, payments, parties, items, ledgers) |
| HEAVY | 207 | KPI, dashboard, analytics, all report endpoints |
| WRITES | 153 | POST/PUT/DELETE data mutations |
| EXPORTS | 13 | Async exports, report exports, seed operations |
| **TOTAL** | **567** | |

## 2) Top 10 Heaviest Endpoints (Expected)

| # | Path | Why Heavy |
|---|------|-----------|
| 1 | `/api/kpi/pack` | 7 parallel aggregation pipelines ($group × sites/months/categories/parties), ~25 queries |
| 2 | `/api/reports/dues-summary` | Aggregates billed+paid per party across bills+payments collections |
| 3 | `/api/dashboard/analytics` | N+1 site spending + 12-month trend (legacy, replaced by /kpi/pack) |
| 4 | `/api/reports/financial/cash-flow` | Full cash flow computation across bills+payments+expenses+receipts |
| 5 | `/api/reports/financial/profitability` | P&L aggregation across all transaction types |
| 6 | `/api/checking/pending` | Multi-collection scan (5 modules) + join site/party/user names |
| 7 | `/api/simple-reports/company/detailed-analysis` | 60-point company analysis with multi-aggregate |
| 8 | `/api/inventory/dashboard` | Stock aggregation across items × sites with movement calculations |
| 9 | `/api/salary-v2/home-kpis` | Staff count + slip totals + payment aggregation |
| 10 | `/api/ceo/overview` | Cross-company aggregation for CEO dashboard |

## 3) List Endpoints with Pagination Status

| Path | Pagination | Contract | Max Limit |
|------|-----------|----------|-----------|
| `/api/bank-accounts` | Yes | cursor_v1 | 200 |
| `/api/bills` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/bills` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/challans` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/expenses` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/export/bills` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/govt-receipts` | Yes | cursor_v1 | 200 |
| `/api/ceo/company/{company_id}/payments` | Yes | cursor_v1 | 200 |
| `/api/challans` | Yes | cursor_v1 | 200 |
| `/api/designations` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/bills` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/challans` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/filter-options/expense-categories` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/filter-options/items` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/filter-options/staff` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/loans` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/payments` | Yes | cursor_v1 | 200 |
| `/api/detailed-reports/receipts` | Yes | cursor_v1 | 200 |
| `/api/expenses` | Yes | cursor_v1 | 200 |
| `/api/govt-receipts` | Yes | cursor_v1 | 200 |
| `/api/inventory-reports/transfers` | Yes | cursor_v1 | 200 |
| `/api/inventory/transactions` | Yes | cursor_v1 | 200 |
| `/api/inventory/transfers` | Yes | cursor_v1 | 200 |
| `/api/items` | Yes | cursor_v1 | 200 |
| `/api/loans` | Yes | cursor_v1 | 200 |
| `/api/loans-v2/{loan_id}/payments` | Yes | cursor_v1 | 200 |
| `/api/masters/cost-centers` | Yes | cursor_v1 | 200 |
| `/api/masters/departments` | Yes | cursor_v1 | 200 |
| `/api/masters/equipment` | Yes | cursor_v1 | 200 |
| `/api/masters/expense-categories` | Yes | cursor_v1 | 200 |
| `/api/masters/hsn-codes` | Yes | cursor_v1 | 200 |
| `/api/masters/item-categories` | Yes | cursor_v1 | 200 |
| `/api/masters/item-supplier-mappings` | Yes | cursor_v1 | 200 |
| `/api/masters/item-unit-mappings` | Yes | cursor_v1 | 200 |
| `/api/masters/labour-categories` | Yes | cursor_v1 | 200 |
| `/api/masters/rate-contracts` | Yes | cursor_v1 | 200 |
| `/api/masters/site-party-mappings` | Yes | cursor_v1 | 200 |
| `/api/masters/smart/expense-categories` | Yes | cursor_v1 | 200 |
| `/api/masters/smart/items` | Yes | cursor_v1 | 200 |
| `/api/masters/smart/parties` | Yes | cursor_v1 | 200 |
| `/api/masters/smart/vehicles` | Yes | cursor_v1 | 200 |
| `/api/masters/units` | Yes | cursor_v1 | 200 |
| `/api/masters/vehicles` | Yes | cursor_v1 | 200 |
| `/api/other-income/entries` | Yes | cursor_v1 | 200 |
| `/api/p2-reports/receipts` | Yes | cursor_v1 | 200 |
| `/api/p2/deals` | Yes | cursor_v1 | 200 |
| `/api/p2/receipts` | Yes | cursor_v1 | 200 |
| `/api/parties` | Yes | cursor_v1 | 200 |
| `/api/payment-types` | Yes | cursor_v1 | 200 |
| `/api/payments` | Yes | cursor_v1 | 200 |
| `/api/projects` | Yes | cursor_v1 | 200 |
| `/api/roznamcha/expense-categories` | Yes | cursor_v1 | 200 |
| `/api/roznamcha/expenses` | Yes | cursor_v1 | 200 |
| `/api/roznamcha/wallets` | Yes | cursor_v1 | 200 |
| `/api/salary-v2/dropdown/staff` | Yes | cursor_v1 | 200 |
| `/api/salary-v2/payments` | Yes | cursor_v1 | 200 |
| `/api/salary-v2/slips` | Yes | cursor_v1 | 200 |
| `/api/salary-v2/staff` | Yes | cursor_v1 | 200 |
| `/api/salary-v2/templates` | Yes | cursor_v1 | 200 |
| `/api/salary/entries` | Yes | cursor_v1 | 200 |
| `/api/saved-filters` | Yes | cursor_v1 | 200 |
| `/api/simple-reports/people/transactions` | Yes | cursor_v1 | 200 |
| `/api/simple-reports/suppliers/transactions` | Yes | cursor_v1 | 200 |
| `/api/work-programme/templates` | Yes | cursor_v1 | 200 |

**Total list endpoints with pagination:** 64

## 4) Write Endpoints (Data Mutations)

| Method | Path | Module |
|--------|------|--------|
| POST | `/api/admin/backups/cleanup` | Backup & Restore |
| POST | `/api/admin/backups/restore` | Backup & Restore |
| POST | `/api/admin/backups/restore-yesterday` | Backup & Restore |
| POST | `/api/admin/backups/run` | Backup & Restore |
| POST | `/api/admin/backups/wipe` | Backup & Restore |
| POST | `/api/admin/summary-rebuild` | Admin Summary |
| POST | `/api/bank-accounts` | uncategorized |
| PUT | `/api/bank-accounts/{account_id}` | uncategorized |
| POST | `/api/bills` | Transactions |
| PUT | `/api/bills/{bill_id}` | Transactions |
| POST | `/api/budget/categories` | Budget |
| PATCH | `/api/budget/monthly/{budget_id}` | Budget |
| POST | `/api/budget/recalculate` | Budget |
| POST | `/api/cache/flush` | uncategorized |
| POST | `/api/ceo/broadcasts` | CEO Control Center |
| DELETE | `/api/ceo/broadcasts/{broadcast_id}` | CEO Control Center |
| PATCH | `/api/ceo/company/{company_id}` | CEO Control Center |
| POST | `/api/ceo/company/{company_id}/archive` | CEO Control Center |
| POST | `/api/ceo/company/{company_id}/delete` | CEO Control Center |
| POST | `/api/ceo/company/{company_id}/disable` | CEO Control Center |
| POST | `/api/ceo/company/{company_id}/enable` | CEO Control Center |
| POST | `/api/ceo/company/{company_id}/revoke-sessions` | CEO Control Center |
| PATCH | `/api/ceo/support/tickets/{ticket_id}` | Support Tickets |
| POST | `/api/ceo/support/tickets/{ticket_id}/reply` | Support Tickets |
| POST | `/api/challans` | Transactions |
| PUT | `/api/challans/{challan_id}` | Transactions |
| POST | `/api/challans/{challan_id}/approve` | Transactions |
| POST | `/api/challans/{challan_id}/convert-to-bill` | Transactions |
| POST | `/api/checking/{module}/{entry_id}/open` | Transactions |
| POST | `/api/checking/{module}/{entry_id}/verify` | Transactions |
| POST | `/api/designations` | Auth |
| PUT | `/api/designations/{designation_id}` | Auth |
| POST | `/api/expenses` | Transactions |
| PUT | `/api/expenses/{expense_id}` | Transactions |
| POST | `/api/fd-bg/bg` | FD & BG |
| POST | `/api/fd-bg/bg/{bg_id}/charges` | FD & BG |
| POST | `/api/fd-bg/bg/{bg_id}/close` | FD & BG |
| POST | `/api/fd-bg/fd` | FD & BG |
| POST | `/api/fd-bg/fd/{fd_id}/close` | FD & BG |
| POST | `/api/govt-receipts` | Transactions |
| POST | `/api/inventory/adjustment` | Inventory |
| POST | `/api/inventory/consumption` | Inventory |
| POST | `/api/inventory/grn` | Inventory |
| PUT | `/api/inventory/stock/{stock_id}/reorder` | Inventory |
| POST | `/api/inventory/transfer` | Inventory |
| POST | `/api/inventory/transfer/{transfer_id}/approve` | Inventory |
| POST | `/api/items` | uncategorized |
| PUT | `/api/items/{item_id}` | uncategorized |
| POST | `/api/loans` | Finance |
| POST | `/api/loans-v2` | Loans |
| PUT | `/api/loans-v2/{loan_id}` | Loans |
| POST | `/api/loans-v2/{loan_id}/disbursements` | Loans |
| POST | `/api/loans-v2/{loan_id}/payments` | Loans |
| PATCH | `/api/loans-v2/{loan_id}/schedule/{schedule_id}` | Loans |
| POST | `/api/loans/{loan_id}/interest-entries` | Finance |
| POST | `/api/masters/cost-centers` | Masters |
| POST | `/api/masters/departments` | Masters |
| POST | `/api/masters/equipment` | Masters |
| POST | `/api/masters/expense-categories` | Masters |
| PUT | `/api/masters/expense-categories/{category_id}` | Masters |
| POST | `/api/masters/hsn-codes` | Masters |
| POST | `/api/masters/item-categories` | Masters |
| PUT | `/api/masters/item-categories/{category_id}` | Masters |
| POST | `/api/masters/item-supplier-mappings` | Masters |
| PUT | `/api/masters/item-supplier-mappings/{mapping_id}` | Masters |
| POST | `/api/masters/item-unit-mappings` | Masters |
| DELETE | `/api/masters/item-unit-mappings/{mapping_id}` | Masters |
| POST | `/api/masters/labour-categories` | Masters |
| POST | `/api/masters/rate-contracts` | Masters |
| POST | `/api/masters/site-party-mappings` | Masters |
| DELETE | `/api/masters/site-party-mappings/{mapping_id}` | Masters |
| POST | `/api/masters/units` | Masters |
| DELETE | `/api/masters/units/{unit_id}` | Masters |
| PUT | `/api/masters/units/{unit_id}` | Masters |
| POST | `/api/masters/vehicles` | Masters |
| PUT | `/api/masters/vehicles/{vehicle_id}` | Masters |
| POST | `/api/other-income/entries` | Other Income |
| DELETE | `/api/other-income/entries/{entry_id}` | Other Income |
| PUT | `/api/other-income/entries/{entry_id}` | Other Income |
| POST | `/api/outstanding/receivable-entries` | Outstanding |
| PUT | `/api/outstanding/receivable-entries/{entry_id}` | Outstanding |
| POST | `/api/p2/deals` | P2 |
| POST | `/api/p2/deals/{deal_id}/cancel` | P2 |
| POST | `/api/p2/receipts` | P2 |
| POST | `/api/parties` | uncategorized |
| PUT | `/api/parties/{party_id}` | uncategorized |
| POST | `/api/payment-types` | Payment Types |
| POST | `/api/payment-types/seed` | Payment Types |
| PUT | `/api/payment-types/{type_id}` | Payment Types |
| POST | `/api/payments` | Transactions |
| PUT | `/api/payments/{payment_id}` | Transactions |
| PUT | `/api/profit-settings` | Profit Settings |
| POST | `/api/projects` | uncategorized |
| PUT | `/api/projects/{project_id}` | uncategorized |
| POST | `/api/roznamcha/adjustment` | Roznamcha |
| POST | `/api/roznamcha/expense` | Roznamcha |
| POST | `/api/roznamcha/expenses/{expense_id}/check` | Roznamcha |
| POST | `/api/roznamcha/transfer` | Roznamcha |
| POST | `/api/roznamcha/wallets` | Roznamcha |
| PUT | `/api/roznamcha/wallets/{wallet_id}` | Roznamcha |
| PUT | `/api/roznamcha/wallets/{wallet_id}/toggle` | Roznamcha |
| POST | `/api/salary-v2/payments` | Salary V2 |
| POST | `/api/salary-v2/payroll/run` | Salary V2 |
| PUT | `/api/salary-v2/slips/{slip_id}` | Salary V2 |
| POST | `/api/salary-v2/slips/{slip_id}/lock` | Salary V2 |
| POST | `/api/salary-v2/slips/{slip_id}/unlock` | Salary V2 |
| POST | `/api/salary-v2/staff` | Salary V2 |
| DELETE | `/api/salary-v2/staff/{staff_id}` | Salary V2 |
| PUT | `/api/salary-v2/staff/{staff_id}` | Salary V2 |
| POST | `/api/salary-v2/templates` | Salary V2 |
| DELETE | `/api/salary-v2/templates/{template_id}` | Salary V2 |
| PUT | `/api/salary-v2/templates/{template_id}` | Salary V2 |
| POST | `/api/salary/entries` | Salary |
| POST | `/api/saved-filters` | Auth |
| DELETE | `/api/saved-filters/{filter_id}` | Auth |
| POST | `/api/site-transfers` | Site Transfers |
| POST | `/api/site-transfers/{transfer_id}/approve` | Site Transfers |
| POST | `/api/site-transfers/{transfer_id}/close` | Site Transfers |
| POST | `/api/site-transfers/{transfer_id}/dispatch` | Site Transfers |
| POST | `/api/site-transfers/{transfer_id}/quick-complete` | Site Transfers |
| POST | `/api/site-transfers/{transfer_id}/receive` | Site Transfers |
| POST | `/api/sites` | uncategorized |
| PUT | `/api/sites/{site_id}` | uncategorized |
| POST | `/api/staff-advances` | Finance |
| POST | `/api/staff-advances/{advance_id}/settle` | Finance |
| POST | `/api/stock-count/sessions` | Stock Count |
| POST | `/api/stock-count/sessions/{session_id}/approve` | Stock Count |
| POST | `/api/support/tickets` | Support Tickets |
| POST | `/api/support/tickets/{ticket_id}/reply` | Support Tickets |
| POST | `/api/upload` | Uploads |
| PUT | `/api/user/widget-settings` | Auth |
| POST | `/api/users/approve` | Auth |
| PUT | `/api/users/{user_id}` | Auth |
| POST | `/api/users/{user_id}/reject` | Auth |
| POST | `/api/work-programme/materials/manual-executed` | Work Programme |
| POST | `/api/work-programme/materials/recalc-executed` | Work Programme |
| PUT | `/api/work-programme/site-config` | Work Programme |
| POST | `/api/work-programme/sites/{site_id}/apply-template/{template_id}` | Work Programme |
| POST | `/api/work-programme/sites/{site_id}/auto-progress` | Work Programme |
| POST | `/api/work-programme/sites/{site_id}/cascade-check` | Work Programme |
| POST | `/api/work-programme/sites/{site_id}/run-alerts` | Work Programme |
| POST | `/api/work-programme/stage-materials/quick-add` | Work Programme |
| POST | `/api/work-programme/stages` | Work Programme |
| DELETE | `/api/work-programme/stages/{stage_id}` | Work Programme |
| PATCH | `/api/work-programme/stages/{stage_id}` | Work Programme |
| PUT | `/api/work-programme/stages/{stage_id}/achieved-monthly` | Work Programme |
| POST | `/api/work-programme/stages/{stage_id}/materials` | Work Programme |
| DELETE | `/api/work-programme/stages/{stage_id}/materials/{material_id}` | Work Programme |
| PATCH | `/api/work-programme/stages/{stage_id}/materials/{material_id}` | Work Programme |
| PUT | `/api/work-programme/stages/{stage_id}/plan-monthly` | Work Programme |
| POST | `/api/work-programme/templates` | Work Programme |
| POST | `/api/{module}/{entity_id}/attachments` | Uploads |
| DELETE | `/api/{module}/{entity_id}/attachments/{filename}` | Uploads |

**Total write endpoints:** 153

## 5) Legacy/Duplicate Endpoints to Watch

| Legacy Path | Replacement | Notes |
|-------------|-------------|-------|
| `/api/dashboard/stats` | `/api/kpi/pack` | Replaced by KPI pack (STEP 5). Still functional for backward compat. |
| `/api/dashboard/recent-activity` | `/api/kpi/pack` | Activities included in KPI pack. Legacy still works. |
| `/api/dashboard/analytics` | `/api/kpi/pack` | Analytics included in KPI pack. Legacy has N+1 queries. |
| `/api/salary (GET)` | `/api/salary-v2/staff` | Legacy salary endpoint. V2 is canonical. |
| `/api/loans (GET/POST)` | `/api/loans-v2` | Legacy loan CRUD. V2 is canonical with full features. |
| `/api/reports/challan-register` | `/api/detailed-reports/challans` | Legacy report, detailed-reports has richer filters. |
| `/api/reports/bill-register` | `/api/detailed-reports/bills` | Legacy report, detailed-reports has richer filters. |
| `/api/reports/payment-register` | `/api/detailed-reports/payments` | Legacy report, detailed-reports has richer filters. |
| `/api/reports/expense-register` | `/api/detailed-reports/total-expense` | Legacy report, detailed-reports is canonical. |
| `/api/fd (GET)` | `/api/fd-bg/fd` | Legacy FD list. fd-bg router is canonical. |
| `/api/bg (GET)` | `/api/fd-bg/bg` | Legacy BG list. fd-bg router is canonical. |

## 6) Endpoints That MUST Remain on ERP-API Only

| Path | Reason |
|------|--------|
| `/api/seed/golden-v1/*` | Staging-only data seeder. Must never be on public app API. |
| `/api/admin/backups/*` | Backup/restore/wipe operations. Admin infrastructure only. |
| `/api/cache/flush` | Cache management. Internal admin only. |
| `/api/admin/summary-rebuild` | Materialization rebuild. Heavy infra operation. |
| `/api/checking/*` | Operator verification flow with 30s timer. ERP workflow only. |
| `/api/ceo/*` | CEO control center. Separate auth boundary. |

## 7) Endpoint Distribution by Consumer

| Consumer | Count |
|----------|-------|
| app | 30 |
| both | 522 |
| erp | 15 |

---
**Proof:** Route list generated via `curl http://localhost:8001/openapi.json` FastAPI introspection.
See `/app/memory/API_ROUTE_DUMP.txt` for raw output.