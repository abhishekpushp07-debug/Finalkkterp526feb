# STEP11 — Dashboard Summary (Part-B) Canonical Contract

## Endpoints

### 1. Summary Card (NEW)
```
GET /api/dashboard/company-report/summary_v1
Feature Flag: FF_DASH_SUMMARY_V1 (default DISABLED)
```

### 2. Widget-1 (backward compat)
```
GET /api/dashboard/company-report/widget1_site_summary_v2
Feature Flag: FF_DASH_WIDGET1_V2 (default DISABLED)
```

### 3. Drilldown (existing, now with enum validation)
```
GET /api/simple-reports/company/partb-drilldown?site_id=X&field=Y
```

## Single Source of Truth
Both endpoints call the same canonical function:
```python
compute_partb_site_table(company_id, from_date, to_date, site_ids=None)
```
Located in: `backend/routers/dashboard_widgets.py`

## Input Filters
| Param | Type | Default |
|-------|------|---------|
| site_id | string | "all" |
| from_date | YYYY-MM-DD | Current FY start |
| to_date | YYYY-MM-DD | Today |
| party_type | string | null (passthrough) |

## Response (summary_v1)
```json
{
  "version": "summary_v1",
  "filters": {...},
  "company_totals": {Data#1..#10 + active_sites},
  "site_table": [{site row with Data#1..#10 + counts + is_office + transfer_sent/received}],
  "drilldown_fields": ["bg_amount", "bill_value", ...],
  "drilldown_base": "/api/simple-reports/company/partb-drilldown",
  "meta": {"computed_at": "ISO8601", "perf": {"time_ms": N, "db_queries": 12}}
}
```

## Canonical Formulas (Data #1 — #10)

| # | Field | Formula |
|---|-------|---------|
| #1 | total_bill_value | SUM(bills.grand_total) WHERE bill_type != site_transfer_bill AND site=X AND bill_date IN [from,to] |
| #2 | non_supplier_cost | SUM(payments.amount) WHERE party_type != supplier AND site=X AND payment_date IN [from,to] |
| #3 | other_cost | DK + Salary(allocated) + Wallet + P2 + BG (all site-tagged) |
| #4 | transfer_net_effect | SUM(sent) - SUM(received) FROM site_transfers_v2 WHERE status="completed" AND (from=X OR to=X) AND date IN [from,to] |
| #5 | total_cost | non_supplier_cost + other_cost |
| #6 | gross_received | SUM(govt_receipts.gross_amount) WHERE site=X AND date IN [from,to] |
| #7 | cheque_received | SUM(govt_receipts.net_amount) WHERE site=X AND date IN [from,to] |
| #8 | income_from_source | SUM(other_income.total_amount) WHERE site=X AND date IN [from,to] |
| #9 | status_value | If transfer>=0: (cheque + income + transfer) - total_expense. If transfer<0: (cheque + income) - (total_expense + abs(transfer)) |
| #10 | total_expense | total_bill_value + total_cost |

> Canonical Spec #4: Only completed/effective transfers counted. Draft/cancelled NEVER counted.

## Drilldown Field Enum (strict — reject unknown)
```
bill_value, non_supplier_cost, other_cost, transfer_net, total_cost,
gross_received, cheque_received, income_from_source, total_expense,
retention_money, p2_receivables, bg_amount, interest_accrued
```

## Drilldown Field → Data Mapping
| Drilldown field | Maps to Data# | Note |
|-----------------|---------------|------|
| bill_value | #1 total_bill_value | Supplier-wise aggregate |
| non_supplier_cost | #2 | Party-wise aggregate (excl. supplier) |
| other_cost | #3 | Category-wise (DK+Sal+Wallet+P2) |
| transfer_net | #4 transfer_net_effect | Transfer list with from/to/amount |
| total_cost | #5 | Payments + Other expenses combined |
| gross_received | #6 | Govt receipts (before deductions) |
| cheque_received | #7 | Govt receipts (after deductions) |
| income_from_source | #8 | Other income by source |
| total_expense | #10 | Bills + Payments + Expenses combined |
| retention_money | Company KPI | Retention deductions from receipts |
| p2_receivables | Company KPI | P2 deal pending amounts |
| bg_amount | Company KPI | Active BG outstanding |
| interest_accrued | Company KPI | Loan schedule interest due |

## Sorting
Sites: (is_office ASC, name ASC) — non-office first alphabetically, office last

## Rounding
All monetary values: round(x, 2)

## Type Stability
All company_totals monetary fields: always float(0.0), never None
active_sites: always int

## Performance
- No N+1: All queries use $group by site_id (bulk)
- DB Queries: 12 (fixed, not proportional to site count)
- p95: <10ms (measured 6-9ms)

## Rollback
- summary_v1: Set FF_DASH_SUMMARY_V1 → "DISABLED"
- widget1: Set FF_DASH_WIDGET1_V2 → "DISABLED"
