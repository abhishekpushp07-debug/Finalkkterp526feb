# S10A-KPI31-45 Contract — Sections: monthly_trend, outstanding, expense_analysis, stock_overview
# Status: P0-LOCKED | Feature Flag: FF_REPORT_SECTIONS_V1 (DISABLED by default)
# Date: 2026-02-28

## Endpoints

| Endpoint | KPIs | Budget Class | Max DB Queries |
|---|---|---|---|
| `GET /api/report/company/v1/section/monthly_trend` | #30-33 | MED | 3 (+1 if party_type) |
| `GET /api/report/company/v1/section/outstanding` | #34-37 | HEAVY | 2 |
| `GET /api/report/company/v1/section/expense_analysis` | #38-41 | MED | 1 (+1 if party_type) |
| `GET /api/report/company/v1/section/stock_overview` | #42-45 | HEAVY | 1 (primary) or 2 (fallback) |

## Feature Flag Behavior
| FF_REPORT_SECTIONS_V1 | Behavior |
|---|---|
| DISABLED (default) | Legacy builders — old response shapes, no P0 locks |
| ENABLED | P0-locked builders — new response shapes, exclusions, security headers |

## Response Shapes (v1 stable — FF ON)

### monthly_trend
```json
{"rows": [{"month":"YYYY-MM", "month_billed":0.0, "month_paid":0.0, "month_expenses":0.0, "month_bill_count":0}]}
```

### outstanding
```json
{"rows": [{"party_type":"supplier", "os_billed":0.0, "os_paid":0.0, "os_outstanding":0.0, "os_bill_count":0}]}
```

### expense_analysis
```json
{"rows": [{"exp_category":"X", "exp_total":0.0, "exp_count":0}], "exp_grand_total":0.0}
```

### stock_overview
```json
{"rows": [{"stock_item_name":"X", "stock_qty":0.0, "stock_unit":"X", "stock_source":"inventory_stock|challans_derived"}]}
```

## KPI Formulas

### KPI #30 month_billed: SUM(bills.grand_total) GROUP BY YYYY-MM(bill_date)
- Excl: bill_type = "site_transfer_bill"
### KPI #31 month_paid: SUM(payments.amount) GROUP BY YYYY-MM(payment_date)
### KPI #32 month_expenses: SUM(expenses.amount) GROUP BY YYYY-MM(expense_date)
- party_type → allowed_party_ids (expenses.party_id null → 0 when filtered)
### KPI #33 month_bill_count: COUNT(bills) GROUP BY YYYY-MM — shared pipeline with #30

### KPI #34 os_billed: SUM(bills.grand_total) WHERE bill_date ≤ to, GROUP BY party_type
- CUMULATIVE: from date IGNORED
- Excl: bill_type = "site_transfer_bill"
### KPI #35 os_paid: SUM(payments.amount) WHERE payment_date ≤ to, GROUP BY party_type
- CUMULATIVE: from date IGNORED
### KPI #36 os_outstanding: derived = os_billed - os_paid per type (0 extra query)
### KPI #37 os_bill_count: COUNT(bills) WHERE bill_date ≤ to, GROUP BY party_type — shared with #34

### KPI #38 exp_category: expenses.category (as-is, no normalization)
### KPI #39 exp_total: SUM(expenses.amount) GROUP BY category
### KPI #40 exp_count: COUNT(expenses) GROUP BY category
### KPI #41 exp_grand_total: SUM(all categories) — derived from #39 (0 extra query)
- PARITY: exp_grand_total == expenses_total (KPI #5) for same filters

### KPI #42 stock_item_name: inventory_stock.item_name (primary) | challans.line_items.item_name (fallback)
### KPI #43 stock_qty: inventory_stock.quantity (primary) | SUM(challans.line_items.quantity) where status != converted (fallback)
### KPI #44 stock_unit: inventory_stock.unit
### KPI #45 stock_source: "inventory_stock" | "challans_derived"

## Filter Semantics (P0 LOCK)

| Filter | bills | payments | expenses | challans | inventory_stock |
|---|---|---|---|---|---|
| site_id | direct | direct | direct | direct | direct |
| party_type | direct $match | direct $match | allowed_party_ids | N/A | N/A |
| from/to | bill_date | payment_date | expense_date | N/A (stock = point-in-time) | N/A |

## Status Exclusion Rules
| Collection | Include | Exclude |
|---|---|---|
| bills | all checked_status | bill_type = "site_transfer_bill" |
| payments | all | none |
| expenses | all | none |
| challans (stock fallback) | submitted, office_edited | status = "converted" |
| inventory_stock | all rows | none (no status field) |

## Outstanding Date Semantics
- `from` is IGNORED — Outstanding is CUMULATIVE from genesis to `to` date
- Only bill_date ≤ to and payment_date ≤ to applied

## Zero-Fill Policy
- Backend returns present months only (no zero-fill)
- Frontend must zero-fill missing IST FY months for chart continuity

## Ranking/Sorting
- monthly_trend: month key ASC
- outstanding: os_outstanding DESC, party_type ASC
- expense_analysis: exp_total DESC, category ASC, limit 50
- stock_overview: stock_qty DESC, item_name ASC, limit 50

## Security
- Auth required (401 without token)
- Cache-Control: no-store, no-cache, must-revalidate
- Vary: Authorization, Cookie, X-Client
- Tenant isolation: company_id from JWT token (never from query)
