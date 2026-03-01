# SitePe ERP — CANONICAL SOURCE MATRIX
## For every computed field/total/metric: one canonical source, all dependents
**Last Updated:** Feb 2026

---

## LEGEND
- **Canonical Source**: The ONE authoritative place where this value is calculated/stored
- **Dependents**: All consumers that read or re-derive this value
- **Status**: OK = single canonical source | SPLIT = multiple conflicting sources | MISSING = no canonical source defined

---

## FINANCIAL TOTALS

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| F01 | Bill Grand Total | `bills.grand_total` (backend sets on create/update, falls back to `total_amount`) | `reports_simple.py`, `reports_comprehensive.py`, `reports_expense.py`, `reports_detailed.py`, `outstanding.py`, `profit_engine.py`, `company_report_v1.py`, `dashboard_widgets.py`, `kpi.py`, `LedgersPage.js`, `BillDetailPage.js` | **SPLIT** — some endpoints use `grand_total`, others use `total_amount`. Frontend sends `grand_total` but backend does NOT validate/recalculate. |
| F02 | Bill Subtotal | `bills.subtotal` (sum of line_items amounts) | `BillFormPage.js` (frontend calculates), backend stores | **SPLIT** — frontend computes, backend trusts blindly. No server-side recalc. |
| F03 | Bill Tax Amount | `bills.tax_amount` (sum of line_items tax) | `BillFormPage.js`, `BillDetailPage.js` | **SPLIT** — same as F02. |
| F04 | Payment Amount | `payments.amount` | `reports_simple.py`, `reports_comprehensive.py`, `outstanding.py`, `ledger`, `profit_engine.py` | OK — single field, no derivation conflict. |
| F05 | Expense Amount | `expenses.amount` | `reports_expense.py`, `profit_engine.py`, `dashboard.py` | OK |
| F06 | Challan Total Amount | `challans.total_amount` (sum of line_items) | `ChallanDetailPage.js`, `transactions.py` (convert to bill) | **SPLIT** — frontend computes, backend trusts. |
| F07 | Govt Receipt Net Amount | `govt_receipts.net_amount` = gross - (tds + gst + retention + other) | `ReceiptFormPage.js`, `outstanding.py` | OK — formula explicit. |
| F08 | Salary Net Pay | `salary_slips.net_pay` = gross - deductions | `salary_v2.py` (backend computed) | OK — backend is canonical. |
| F09 | Loan Interest | `interest_entries.interest_amount` = principal * rate * days / 365 | `loans.py` | OK — backend computed. |

---

## OUTSTANDING / DUE AMOUNTS

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| O01 | Party Outstanding (Payables) | `SUM(bills.grand_total) - SUM(payments.amount) + party.opening_balance` | `outstanding.py`, `reports_simple.py` (party due), `reports_comprehensive.py` (supplier/subcon analysis), `ledger`, `company_report_v1.py`, `dashboard_widgets.py` | **SPLIT** — each consumer re-computes with slightly different filters (some exclude `site_transfer_bill`, some don't). No single endpoint. |
| O02 | Party Outstanding (Receivables) | `SUM(govt_receipts.expected_amount) - SUM(govt_receipts.net_amount)` | `outstanding.py`, `reports_simple.py` | OK — single computation path. |
| O03 | Site-wise Outstanding | Aggregation of O01 grouped by site | `reports_comprehensive.py` (site money snapshot), `dashboard_widgets.py` | **SPLIT** — different report endpoints compute differently. |
| O04 | Total Company Dues | `SUM(all party outstandings)` | `reports_simple.py` (KPI total dues), `company_report_v1.py`, `dashboard` | **SPLIT** — some include all party types, some only supplier/subcon/labour. |

---

## STOCK / INVENTORY

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| S01 | Item Stock Qty (per site) | `inventory_stock.quantity` (materialized view, updated by `update_stock()` in `deps.py`) | `inventory.py` (stock page), `reports_inventory.py`, `real_stock_status.py`, `work_programme.py` (material exec) | OK — single materialized source. |
| S02 | Item Avg Rate (per site) | `inventory_stock.avg_rate` (weighted average on inbound) | Same as S01 | OK |
| S03 | Item Stock Value (per site) | `inventory_stock.value` = qty * avg_rate | Same as S01 | OK |
| S04 | Stock Movement | `stock_transactions` collection (individual entries) | `inventory.py` (stock ledger), `reports_inventory.py` | OK — append-only log. |
| S05 | Site Transfer Stock | `stock_transfers` + `transfer_accounting` | `site_transfers.py`, `kpi_site_transfer.py`, `reports_site_transfer.py` | OK |

---

## PROFIT / P&L

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| P01 | Site Profit | `profit_engine.py:calculate_profit_by_site()` | `reports_comprehensive.py` (site profit), `company_report_v1.py`, `dashboard_widgets.py` | **SPLIT** — profit_engine is canonical but some reports may not call it directly. |
| P02 | Company Net Profit | `profit_engine.py:calculate_company_profit()` | `company_report_v1.py`, `dashboard` | OK — routed through engine. |
| P03 | Expense Classification (Accrual vs Cash) | **MISSING** — currently hardcoded as `supplier bills = accrual`, `non-supplier payments = cash` in `profit_engine.py` | `profit_engine.py`, `reports_comprehensive.py` | **MISSING** — no configurable classification source. Hardcoded to party_type == "supplier". |

---

## DASHBOARD / MATERIALIZED

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| D01 | Daily Summary (per site per day) | `daily_summary` collection (materialized by `materialization.py`) | `dashboard.py`, `dashboard_widgets.py` | OK — materialized source. |
| D02 | KPI Pack | `/api/kpi/pack` endpoint (aggregated) | `DashboardPage.js` | OK — single endpoint. |

---

## PARTY TYPE / BILL TYPE / PAYMENT TYPE MAPPINGS

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| T01 | Valid Party Types | `party_types` collection (per company) | **SHOULD BE**: every dropdown, every filter, every report query. **ACTUALLY**: 40+ hardcoded locations bypass this. | **SPLIT** |
| T02 | Party Type -> Bill Type Mapping | **MISSING** — no `bill_types` master collection exists | `transactions.py:267` (hardcoded map), `BillFormPage.js:97-103` (hardcoded), `reports_simple.py:1378` (hardcoded) | **MISSING** |
| T03 | Party Type -> Payment Type Mapping | `payment_types` collection (exists, has `applicable_party_types`) | `PaymentFormPage.js` (fetches from API but has hardcoded fallback), `transactions.py` (no validation) | **SPLIT** — collection exists but not enforced. |
| T04 | Valid Expense Categories | `expense_categories` collection (exists) | `ExpenseFormPage.js`, `transactions.py` (expense create) — **not validated** on backend | **SPLIT** |
| T05 | Valid Item Units | `units` collection (exists) | `ItemsPage.js`, `server.py` (item create) — **not validated** on backend | **SPLIT** |

---

## SALARY / STAFF

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| SA01 | Staff Member Record | `salary_staff` collection | `salary_v2.py`, `SalaryModulePage.js` | **SPLIT** — `salary_staff` is separate from `parties` (type=staff). `party_id` field often null. Dual record for same person. |
| SA02 | Salary Slip Net Pay | `salary_slips.net_pay` (backend computed) | `salary_v2.py`, `SalarySlipsPage.js` | OK |
| SA03 | Salary Payment Outstanding | `salary_slips.total - SUM(salary_payments for that slip)` | `salary_v2.py` | OK |

---

## LOANS / INTEREST

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| L01 | Loan Principal Outstanding | `loans_v2.principal_amount - SUM(loan_payments_v2.principal_component)` | `loans.py`, loan detail page | OK — backend computed |
| L02 | Loan Interest Accrued | `interest_entries` collection (computed by interest engine: principal * rate * days / 365) | `loans.py`, `loan_interest_audit` | OK |
| L03 | Loan Disbursement Total | `SUM(loan_disbursements_v2.amount)` per loan | `loans.py` | OK |
| L04 | Loan Schedule | `loan_schedule_v2` (pre-computed EMI/interest/principal split) | `loans.py` | OK |
| L05 | Lender Party Ledger | **MISSING** — ledger endpoint does NOT query loans_v2 / loan_payments_v2 | `transactions.py` (ledger section) | **MISSING** — lender ledger incomplete |

---

## ROZNAMCHA / WALLET

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| R01 | Wallet Balance | `roznamcha_wallets.balance` (materialized, updated on each entry) | `roznamcha.py`, `RoznamchaWalletsPage.js` | OK — single materialized source |
| R02 | Wallet Daily Summary | Aggregation of `roznamcha_entries` by date | `roznamcha_reports.py` | OK |
| R03 | Roznamcha Expense Total | `SUM(roznamcha_expenses.amount)` per wallet per period | `roznamcha_reports.py` | OK |

---

## BUDGET

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| BG01 | Monthly Budget Amount | `monthly_budgets.amount` per category per month | `budget.py`, `BudgetPage.js` | OK |
| BG02 | Budget vs Actual Variance | `monthly_budgets.amount - SUM(actual_expenses)` | `budget.py` | **SPLIT** — actual expense computation may vary by report |
| BG03 | Budget Category Hierarchy | `budget_categories` collection with `parent_id` | `budget.py` | OK |

---

## P2 (PROPERTY/LAND DEALS)

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| P2_01 | Deal Total Expense | `SUM(p2_expenses.amount)` per deal | `p2.py`, `p2_reports.py` | OK |
| P2_02 | Deal Total Receipt | `SUM(p2_receipts.amount)` per deal | `p2.py`, `p2_reports.py` | OK |
| P2_03 | Deal P&L | `P2_02 - P2_01` | `p2_reports.py` | OK — computed on read |

---

## FD / BG (FIXED DEPOSITS & BANK GUARANTEES)

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| FB01 | FD Maturity Amount | `fd_master.maturity_amount` or computed from principal + interest | `fd_bg.py`, `fd_bg_reports.py` | OK |
| FB02 | FD Interest Earned | `SUM(fd_income.amount)` per FD | `fd_bg.py` | OK |
| FB03 | BG Exposure | `bg_master.amount` per active BG | `fd_bg.py`, `fd_bg_reports.py` | OK |
| FB04 | BG Charges Total | `SUM(bg_charges.amount)` per BG | `fd_bg.py` | OK |

---

## WORK PROGRAMME

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| WP01 | Stage Plan Qty (monthly) | `wp_stage_plan_monthly.quantity` | `work_programme.py`, WP matrix page | OK |
| WP02 | Stage Achieved Qty (monthly) | `wp_stage_achieved_monthly.quantity` | `work_programme.py`, WP matrix page | OK |
| WP03 | Material Plan Qty | `wp_stage_material_plan.quantity` per stage per item | `work_programme.py` | OK |
| WP04 | Material Execution Qty | `wp_stage_material_exec.quantity` | `work_programme.py` | OK |
| WP05 | BOQ Total Value | `SUM(wp_stage.quantity * wp_stage.rate)` per site | `work_programme.py`, `wp_reports.py` | OK — computed on read |
| WP06 | Real Stock Status | `inventory_stock.quantity` vs `wp_stage_material_plan.quantity` | `real_stock_status.py` | OK — computed on read |

---

## OTHER INCOME / OTHER EXPENSES

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| OI01 | Other Income Total | `SUM(other_income.amount)` per period | `other_income.py`, `profit_engine.py` | OK |
| OE01 | Other Expenses Total | `SUM(other_expenses.amount)` per period | `other_expenses.py`, `profit_engine.py` | OK |

---

## NUMBER SERIES / INFRA

| # | computed_field | canonical_source | dependents | status |
|---|---------------|-----------------|------------|--------|
| N01 | Next Document Number | `number_series.current_number + 1` (per company, per type) | `deps.py:get_next_number()`, all transaction create endpoints | **SPLIT** — `find_one` then `update_one` is non-atomic. Race condition produces duplicate numbers. |
| N02 | Report Snapshot | `report_snapshots_daily_v1` (idempotent daily snapshot) | `snapshot_engine.py`, `kpi.py` | OK |
| N03 | Export Job Status | `export_jobs.status` | `async_export.py` | OK |

---

## CROSS-MODULE CANONICAL GAPS (HIGH RISK)

| # | Gap Description | Impact | Fix Priority |
|---|----------------|--------|-------------|
| G01 | No bill_types master collection. Party→Bill type mapping hardcoded in 4+ locations. | Adding custom party type → bill creation fails or defaults to wrong type. | P0 |
| G02 | Party type not validated on bill/payment/challan create. | Invalid party_type strings can pollute DB, break reports. | P0 |
| G03 | Ledger excludes salary, loans, advances. | Staff/lender party ledger is incomplete. Financial visibility broken. | P0 |
| G04 | Frontend computes bill totals, backend trusts blindly. | Client-side manipulation can insert wrong financial data. | P1 |
| G05 | Profit engine classifies expenses by hardcoded party_type == "supplier". | Custom party types break profit calculation. | P0 |
| G06 | 40+ hardcoded party type locations in backend reports. | Reports miss data for custom party types. | P0 |
| G07 | salary_staff separate from parties. | Staff have dual identity — breaks ledger integration. | P1 |
| G08 | Inconsistent date filter param names (from_date vs date_from). | Developer confusion, potential filter bypass. | P2 |

---

**Matrix Status:** STAGE 0 COMPLETE — All cross-module computed fields mapped. 40 modules registered. 91 DB collections. 105 frontend routes.
**Canonical Health:** 12 OK | 7 SPLIT | 2 MISSING — Detailed per-module analysis in TESTBANK_300.md files.
