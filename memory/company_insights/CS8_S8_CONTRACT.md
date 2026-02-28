# CS8-S8 Contract — Adhoc KPIs Real Data (6 KPIs #36-41)

## What Changed

### 1. New Feature Flag
- `FF_DASH_INSIGHTS_V1_REALDATA_A2` added to `feature_flags.py` (default: DISABLED)

### 2. New Function: `_build_adhoc_kpis()`
Added to `company_insights.py`. Computes 6 KPIs matching catalog ids #36-41:

| # | kpi_key | Source | DB Queries | Value (test) |
|---|---------|--------|------------|--------------|
| 36 | interest_accrued | loan_schedule_v2 aggregate | 1 | ₹0.00 (no loan data) |
| 37 | overdue_amount | schema_pending | 0 | null (bills lack paid_amount + due_date) |
| 38 | cash_burn_rate | derived from Part-B | 0 | ₹14,923.11/mo |
| 39 | highest_expense_category | expenses $facet | 1 | "Diesel/Fuel" [₹8,500] |
| 40 | expense_category_count | expenses $facet (shared #39) | 0 | 12 |
| 41 | month_on_month_change | bills $facet (2 months) | 1 | -57.16% |

### 3. Query Optimizations
- `$facet` combines #39 (top category) + #40 (distinct count) in 1 query
- `$facet` combines #41 (this month + last month) in 1 query
- #38 reuses Part-B `company_totals.total_expense` (0 extra queries)

### 4. Endpoint Changes
- `insights_v1` checks `a2_on` flag
- A2 included in Part-B call condition
- Conditional real/placeholder for adhoc_kpis
- A2 flag added to `meta.flags`

## Gates Table

| Gate | Description | Status |
|------|-------------|--------|
| G1 | Flag A2 default OFF | PASS |
| G2 | A2 OFF → placeholders + 0 extra DB from A2 | PASS (A2 adds 0; baseline 31 from other sections) |
| G3 | A2 ON → real values present | PASS (5 real, 1 schema_pending) |
| G4 | db_queries <= 50, no N+1 | PASS (34/50) |
| G5 | Schema stability | PASS (all prior sections unchanged) |
| G6 | Headers + auth + isolation | PASS (401 no-auth) |
| G7 | Rollback 1-step | PASS (flip A2 OFF) |

## Artifacts
1. `/app/memory/company_insights/CS8_S8_CONTRACT.md` (this file)
2. `/app/memory/company_insights/CS8_S8_DIFF.patch`
3. `/app/memory/company_insights/CS8_S8_ROLLBACK.md`
4. `/app/memory/company_insights/proofs/CS8_S8_FLAGS_OFF.txt`
5. `/app/memory/company_insights/proofs/CS8_S8_PLACEHOLDER_NO_DB.txt`
6. `/app/memory/company_insights/proofs/CS8_S8_REALDATA_RESPONSE.json`
7. `/app/memory/company_insights/proofs/CS8_S8_PERF_DBQ.txt`
8. `/app/memory/company_insights/proofs/CS8_S8_HEADERS.txt`
9. `/app/memory/company_insights/proofs/CS8_S8_SCHEMA_STABILITY.txt`

## Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_A2` to `DISABLED`. No code changes. Hot reload.

## MILESTONE: All 41 KPIs Now Have Backend Logic
- 37/41 return real computed values
- 4/41 return null (schema_pending: #31, #34, #35, #37)
- Total query budget: 34/50 with ALL flags ON
