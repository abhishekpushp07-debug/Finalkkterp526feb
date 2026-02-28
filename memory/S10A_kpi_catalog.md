# S10A — KPI Catalog (Canonical)
## Company Report v1 — All KPIs by Section

---

### SUMMARY (Top-Level Totals) — 9 KPIs

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill Target |
|---|---|---|---|---|---|---|---|
| 1 | `bills_total` | Total Billed | Sum of grand_total for all bills in range | `bills.grand_total` | round(2) | ₹ | section/cost_breakup |
| 2 | `bills_count` | Bill Count | Count of bills in range | `count(bills)` | int | # | section/cost_breakup |
| 3 | `payments_total` | Total Paid | Sum of amount for all payments in range | `payments.amount` | round(2) | ₹ | section/party_summary |
| 4 | `payments_count` | Payment Count | Count of payments in range | `count(payments)` | int | # | section/party_summary |
| 5 | `expenses_total` | Total Expenses | Sum of amount for all expenses in range | `expenses.amount` | round(2) | ₹ | section/expense_analysis |
| 6 | `expenses_count` | Expense Count | Count of expenses in range | `count(expenses)` | int | # | section/expense_analysis |
| 7 | `challans_total` | Total Challans | Sum of grand_total for all challans in range | `challans.grand_total` | round(2) | ₹ | section/stock_overview |
| 8 | `challans_count` | Challan Count | Count of challans in range | `count(challans)` | int | # | section/stock_overview |
| 9 | `net_outstanding` | Net Outstanding | bills_total − payments_total | derived | round(2) | ₹ | section/outstanding |

---

### Section 1: COST BREAKUP — 8 KPIs

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 10 | `material_total` | Material Cost | Sum of total_amount (line items base) | `bills.total_amount` | round(2) | ₹ | bills list filtered |
| 11 | `labour_total` | Labour Charges | Sum of labour_charge across bills | `bills.labour_charge` | round(2) | ₹ | bills list filtered |
| 12 | `transport_total` | Transport Charges | Sum of transport_charge across bills | `bills.transport_charge` | round(2) | ₹ | bills list filtered |
| 13 | `other_total` | Other Charges | Sum of other_charge across bills | `bills.other_charge` | round(2) | ₹ | bills list filtered |
| 14 | `gst_total` | GST Amount | Sum of gst_amount across bills | `bills.gst_amount` | round(2) | ₹ | — |
| 15 | `discount_total` | Discount Amount | Sum of discount_amount across bills | `bills.discount_amount` | round(2) | ₹ | — |
| 16 | `grand_total` | Grand Total (Bills) | Sum of grand_total across bills | `bills.grand_total` | round(2) | ₹ | — |
| 17 | `cost_bill_count` | Bill Count (Cost) | Count of bills | `count(bills)` | int | # | /api/bills list |

---

### Section 2: PARTY SUMMARY — 7 KPIs per party row (×50 rows)

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 18 | `party_name` | Party Name | Party display name | `parties.name` | — | text | party ledger |
| 19 | `party_type` | Party Type | supplier/customer/contractor | `parties.party_type` | — | enum | — |
| 20 | `party_billed` | Billed to Party | Sum of grand_total for party's bills | `bills.grand_total WHERE party_id` | round(2) | ₹ | party bills list |
| 21 | `party_paid` | Paid to Party | Sum of amount for party's payments | `payments.amount WHERE party_id` | round(2) | ₹ | party payments list |
| 22 | `party_outstanding` | Party Outstanding | billed − paid | derived | round(2) | ₹ | outstanding/payables |
| 23 | `party_bill_count` | Bills Count | Count of bills for party | `count(bills WHERE party_id)` | int | # | — |
| 24 | `party_pay_count` | Payments Count | Count of payments for party | `count(payments WHERE party_id)` | int | # | — |

---

### Section 3: SITE COMPARISON — 5 KPIs per site row

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 25 | `site_billed` | Site Billed | Sum of grand_total for site's bills | `bills.grand_total WHERE site_id` | round(2) | ₹ | summary?site_id= |
| 26 | `site_paid` | Site Paid | Sum of amount for site's payments | `payments.amount WHERE site_id` | round(2) | ₹ | summary?site_id= |
| 27 | `site_expenses` | Site Expenses | Sum of amount for site's expenses | `expenses.amount WHERE site_id` | round(2) | ₹ | section/expense_analysis?site_id= |
| 28 | `site_bill_count` | Bill Count (Site) | Count of bills for site | `count(bills WHERE site_id)` | int | # | — |
| 29 | `site_name` | Site Name | Site display name | `sites.name` | — | text | — |

---

### Section 4: MONTHLY TREND — 4 KPIs per month row

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 30 | `month_billed` | Monthly Billed | Sum of grand_total in month | `bills.grand_total WHERE bill_date[:7]` | round(2) | ₹ | summary?from=month-01&to=month-end |
| 31 | `month_paid` | Monthly Paid | Sum of amount in month | `payments.amount WHERE payment_date[:7]` | round(2) | ₹ | — |
| 32 | `month_expenses` | Monthly Expenses | Sum of amount in month | `expenses.amount WHERE expense_date[:7]` | round(2) | ₹ | — |
| 33 | `month_bill_count` | Monthly Bill Count | Count of bills in month | `count(bills WHERE bill_date[:7])` | int | # | — |

---

### Section 5: OUTSTANDING — 4 KPIs per party_type

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 34 | `os_billed` | Cumulative Billed | Sum of all bills up to to_date by type | `bills.grand_total WHERE bill_date<=to` | round(2) | ₹ | outstanding/payables or /receivables |
| 35 | `os_paid` | Cumulative Paid | Sum of all payments up to to_date by type | `payments.amount WHERE payment_date<=to` | round(2) | ₹ | — |
| 36 | `os_outstanding` | Outstanding | billed − paid by type | derived | round(2) | ₹ | — |
| 37 | `os_bill_count` | Bill Count (OS) | Count of bills by type | `count(bills)` | int | # | — |

---

### Section 6: EXPENSE ANALYSIS — 3 KPIs per category row

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 38 | `exp_category` | Category | Expense category name | `expenses.category` | — | text | expenses list filtered |
| 39 | `exp_total` | Category Total | Sum of amount for category | `expenses.amount WHERE category` | round(2) | ₹ | — |
| 40 | `exp_count` | Category Count | Count of expenses for category | `count(expenses WHERE category)` | int | # | — |
| 41 | `exp_grand_total` | Grand Total (Expenses) | Sum of all expense categories | derived | round(2) | ₹ | — |

---

### Section 7: STOCK OVERVIEW — 4 KPIs per item row

| # | id | Label | Definition | Formula Source | Rounding | Unit | Drill |
|---|---|---|---|---|---|---|---|
| 42 | `stock_item_name` | Item Name | Item display name | `items.name` or `challans.line_items.item_name` | — | text | stock ledger |
| 43 | `stock_qty` | Quantity | Current stock or challan-derived qty | `stock_status.current_qty` or `sum(challans.line_items.qty)` | round(2) | unit | — |
| 44 | `stock_unit` | Unit | Measurement unit | `items.unit` | — | text | — |
| 45 | `stock_source` | Data Source | stock_status or challans_derived | computed | — | enum | — |

---

**Total: 45 KPIs across 7 sections + summary.**

---

### Footnote: Filter Semantics (P0 LOCK)

**party_type:**
- `party_type` filter, when active, MUST use `allowed_party_ids` (precomputed from `parties.distinct("id", {party_type: X})`) and apply `{"party_id": {"$in": allowed_ids}}` uniformly to ALL collections (bills, payments, challans, expenses).
- Reason: `expenses` collection does NOT store `party_type` field. Direct `$match` on `party_type` would silently skip expenses, causing totals to drift. Canonical = precompute + uniform apply.
- Exception: Party Summary section (bills+payments only) may use direct `$match` since both collections have `party_type`.

**site_id:**
- All transactional collections are site-scoped. If `site_id` is provided, apply uniformly: `bills.site_id`, `payments.site_id`, `challans.site_id`, `expenses.site_id`.
- Each company has exactly one site with `is_office=true`. Office transactions use `site_id = OFFICE_SITE_UUID` (never null). Selecting a construction site auto-excludes office entries.
- `site_id` is UUID string, must always be non-null. Any legacy nulls must be migrated to OFFICE site.

**Status/Exclusion:**
- Bills: include all `checked_status`, exclude `bill_type = "site_transfer_bill"`.
- Payments: include all. No reverse/refund in current model.
- Expenses: include all.
- Challans: exclude `status = "converted"` (already counted as bills). Only unbilled challans in totals/counts.

**Ranking:**
- Party Summary: top 50 by `party_billed DESC`, tie-break `party_id ASC`.
- Site Comparison: sort by `(site_billed + site_expenses) DESC`, tie-break `site_id ASC`.

**Zero-fill:**
- Monthly Trend: backend returns present months only. Frontend zero-fills missing IST FY months for chart continuity.
