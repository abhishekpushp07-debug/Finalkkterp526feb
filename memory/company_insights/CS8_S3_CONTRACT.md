# CS8-S3 Contract: Insights v1 — Financial KPIs (10 Real KPIs)

**Stage:** CS8-S3
**Date:** 2026-02-28
**Scope:** Populate real values for `financial_kpis` section (10 KPIs)
**Other tabs:** Remain placeholders. `financial_summary` unchanged (CS8-S2).

---

## Sub-Flag Behavior

| FF_INSIGHTS_V1 | REALDATA_S1 | REALDATA_S2 | financial_summary | financial_kpis | Total DBQ |
|---|---|---|---|---|---|
| OFF | any | any | disabled response | disabled response | 0 |
| ON | OFF | OFF | placeholder | placeholder | 0 |
| ON | ON | OFF | real (3 KPIs) | placeholder | 12 |
| ON | OFF | ON | placeholder | real (10 KPIs) | 15 |
| ON | ON | ON | real (3 KPIs) | real (10 KPIs) | 15 (shared Part-B) |

---

## KPI Definitions (financial_kpis)

| # | kpi_key | Label | Format | Source | New Query? | Parity |
|---|---------|-------|--------|--------|------------|--------|
| 1 | outstanding_payables | Outstanding Payables | money | bills aggregate (grand_total - paid_amount) | Yes (1 query) | Insights-only |
| 2 | outstanding_receivables | Outstanding Receivables | money | Part-B: total_bill_value - gross_received | No | summary_v1 derived ✓ |
| 3 | cash_in_hand | Cash in Hand | money | bank_accounts.balance | Yes (1 query) | Insights-only |
| 4 | total_bills_count | Total Bills | count | bills aggregate (count) | No (shared with #1) | Insights-only |
| 5 | total_payments_count | Total Payments | count | payments.count_documents | Yes (1 query) | Insights-only |
| 6 | avg_bill_value | Avg Bill Value | money | derived: total_bill_value / bills_count | No | Insights-only |
| 7 | collection_efficiency_pct | Collection Efficiency | percent | derived: (gross_received / total_bill_value) * 100 | No | Insights-only |
| 8 | cost_ratio_pct | Cost to Revenue Ratio | percent | derived: (total_expense / total_revenue) * 100 | No | Insights-only |
| 9 | transfer_net_effect | Transfer Net Effect | money | Part-B: company_totals.transfer_net_effect | No | summary_v1 ✓ |
| 10 | other_cost_total | Other Costs | money | Part-B: company_totals.other_cost | No | summary_v1 ✓ |

---

## Query Budget

| Component | Queries | Notes |
|---|---|---|
| compute_partb_site_table (shared) | 12 | Bulk aggregations, no N+1 |
| bills aggregate | 1 | Single $group for payables + count |
| bank_accounts find | 1 | Single find for cash |
| payments count | 1 | Single count_documents |
| **Total** | **15** | **Gate: <= 50 ✓** |

## No N+1 Proof
- Part-B: 12 queries (fixed, bulk $group by site_id)
- Financial KPIs: 3 new queries (each single aggregate/count)
- No per-site or per-bill loops
- Part-B call shared between S1 and S2 (called ONCE)

---

## Error Handling
- If _build_financial_kpis() throws, section returns status="degraded" with null values
- Individual KPIs use try/except: None on failure, not crash
