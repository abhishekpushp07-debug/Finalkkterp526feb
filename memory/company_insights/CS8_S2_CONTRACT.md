# CS8-S2 Contract: Insights v1 — Real Data Compute (Financial Summary Only)

**Stage:** CS8-S2
**Date:** 2026-02-28
**Scope:** Populate real values for `financial_summary` section via `compute_partb_site_table()` wrapper
**Other sections:** Remain as placeholders (status="placeholder")

---

## Sub-Flag Behavior

| FF_DASH_INSIGHTS_V1 | FF_DASH_INSIGHTS_V1_REALDATA_S1 | Result |
|---|---|---|
| OFF | any | "DISABLED" (no DB work) |
| ON | OFF | All sections = placeholder (0 DB queries) |
| ON | ON | financial_summary = real data (12 DB queries); others = placeholder |

---

## KPI-to-Canonical Mapping (financial_summary)

| KPI Key | Formula | Source |
|---|---|---|
| total_revenue | `gross_received + income_from_source` | compute_partb_site_table → company_totals |
| total_expenditure | `total_expense` (bills + non_supplier_cost + other_cost) | compute_partb_site_table → company_totals |
| net_position | `status_value` (canonical net of inflows - outflows) | compute_partb_site_table → company_totals |

---

## Performance

| Metric | Value | Gate |
|---|---|---|
| db_queries (REALDATA ON) | 12 | <= 50 ✓ |
| perf_ms (REALDATA ON) | ~6.7ms | No N+1 ✓ |
| db_queries (REALDATA OFF) | 0 | Placeholder only ✓ |

## No N+1 Proof
- `compute_partb_site_table()` uses bulk `$group` aggregations (1 per data type)
- Fixed query count: 12 queries for all sites (not per-site)
- No additional queries added by insights wrapper

---

## Code Architecture
```
insights_v1()
  └─ if REALDATA_S1=ON:
       └─ _compute_financial_summary()
            └─ compute_partb_site_table()  ← canonical, unchanged
                 └─ returns (sites, company_totals, db_queries)
            └─ Maps: total_revenue, total_expenditure, net_position
  └─ else: placeholder_section() (0 DB)
```
