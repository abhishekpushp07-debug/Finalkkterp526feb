# CS8-S6 Contract — Operational KPIs Real Data (9 KPIs #22-30)

## What Changed

### 1. New Feature Flag
- `FF_DASH_INSIGHTS_V1_REALDATA_O2` added to `feature_flags.py` (default: DISABLED)
- Controls computation of operational_kpis section only

### 2. New Function: `_build_operational_kpis()`
Added to `company_insights.py`. Computes 9 KPIs matching catalog ids #22-30:

| # | kpi_key | Source | DB Queries |
|---|---------|--------|------------|
| 22 | avg_payment_days | payments + bills lookup | 1-2 |
| 23 | bills_per_month_avg | Derived from #7 | 0 |
| 24 | payments_per_month_avg | Derived from #8 | 0 |
| 25 | expenses_per_month_avg | Derived from Part-B | 0 |
| 26 | top_party_outstanding | bills+payments $facet + party lookup | 2+1 |
| 27 | top_site_expenditure | bills+expenses aggregate + sites lookup | (shared with #26)+1+1 |
| 28 | stock_items_count | inventory $facet | 1 |
| 29 | low_stock_alerts | inventory $facet (shared with #28) | 0 |
| 30 | challan_conversion_rate | Derived from #17 | 0 |

### 3. Query Optimizations
- `$facet` used to combine bills GROUP BY party + GROUP BY site in **1 query**
- `$facet` used to combine inventory distinct items + low stock count in **1 query**
- Shared data from prior sections (bills_count, payments_count, total_challans, pending_challans) avoids redundant queries

### 4. Endpoint Changes
- `insights_v1` now checks `o2_on` flag
- O2 included in Part-B call condition
- Shared data extracted from prior sections for derived KPIs
- Conditional real/placeholder rendering for operational_kpis
- O2 flag added to `meta.flags` response

### 5. Placeholder Fix
- operational_kpis placeholder now lists all 9 KPIs (was 1)
- adhoc_summary placeholder now lists all 5 KPIs (was 2)
- adhoc_kpis placeholder now lists all 6 KPIs (was 1)

## Gates Table

| Gate | Description | Status |
|------|-------------|--------|
| G1 | Flag O2 default OFF | PASS |
| G2 | O2 OFF → placeholders + 0 extra DB | PASS |
| G3 | O2 ON → real values present | PASS |
| G4 | db_queries <= 50, no N+1 | PASS (29/50) |
| G5 | Schema stability | PASS |
| G6 | Headers + auth + isolation | PASS |
| G7 | Rollback 1-step | PASS |

## Artifacts
1. `/app/memory/company_insights/CS8_S6_CONTRACT.md` (this file)
2. `/app/memory/company_insights/CS8_S6_DIFF.patch`
3. `/app/memory/company_insights/CS8_S6_ROLLBACK.md`
4. `/app/memory/company_insights/proofs/CS8_S6_FLAGS_OFF.txt`
5. `/app/memory/company_insights/proofs/CS8_S6_PLACEHOLDER_NO_DB.txt`
6. `/app/memory/company_insights/proofs/CS8_S6_REALDATA_RESPONSE.json`
7. `/app/memory/company_insights/proofs/CS8_S6_PERF_DBQ.txt`
8. `/app/memory/company_insights/proofs/CS8_S6_HEADERS.txt`
9. `/app/memory/company_insights/proofs/CS8_S6_SCHEMA_STABILITY.txt`

## Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_O2` to `DISABLED`. No code changes. Hot reload.
