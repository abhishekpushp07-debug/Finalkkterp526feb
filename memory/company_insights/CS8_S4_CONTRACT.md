# CS8-S4 Contract: Insights v1 — Operational Summary (8 Real KPIs)

**Stage:** CS8-S4
**Date:** 2026-02-28
**Scope:** Populate real values for `operational_summary` section (8 KPIs)
**Unchanged:** financial_summary, financial_kpis, adhoc sections

---

## Sub-Flag: FF_DASH_INSIGHTS_V1_REALDATA_O1

| FF_INSIGHTS_V1 | REALDATA_O1 | operational_summary | Extra DBQ |
|---|---|---|---|
| OFF | any | disabled response | 0 |
| ON | OFF | placeholder | 0 |
| ON | ON | real (8 KPIs) | 7 |

---

## KPI Definitions (operational_summary)

| # | kpi_key | Label | Format | Source | New Query? | Notes |
|---|---------|-------|--------|--------|------------|-------|
| 1 | active_sites | Active Sites | count | Part-B company_totals.active_sites | No | Parity with summary_v1 |
| 2 | inactive_sites | Inactive Sites | count | sites $group by status | Yes (1 query) | Does NOT filter out historical sites |
| 3 | total_parties | Total Parties | count | parties.count_documents | Yes (1 query) | All parties for company |
| 4 | total_challans | Total Challans | count | challans $group by status | Yes (1 query, shared with #5) | In FY period |
| 5 | pending_challans | Pending Challans | count | total_challans - converted | No (shared with #4) | Non-converted = pending |
| 6 | unchecked_bills | Unchecked Bills | count | bills.count_documents | Yes (1 query) | checked_status != "checked" |
| 7 | unchecked_expenses | Unchecked Expenses | count | expenses.count_documents | Yes (1 query) | checked_status != "checked" |
| 8 | last_activity_days | Days Since Last Activity | days | max(latest bill_date, latest payment_date) vs today | Yes (2 queries) | Days since last transaction |

---

## Query Budget (all flags ON)

| Component | Queries | Notes |
|---|---|---|
| compute_partb_site_table (shared) | 12 | Shared with S1+S2 |
| Financial KPIs (S2) | 3 | bills+bank+payments |
| sites $group (inactive) | 1 | Single aggregate |
| parties count | 1 | Single count |
| challans $group | 1 | Single aggregate |
| bills unchecked count | 1 | Single count |
| expenses unchecked count | 1 | Single count |
| latest bill_date | 1 | find_one sort desc |
| latest payment_date | 1 | find_one sort desc |
| **Total** | **22** | **Gate: <= 50 ✓** |

## No N+1 Proof
- All operational queries are single aggregates or count_documents
- No per-site or per-party loops
- Part-B call shared across all financial + operational sections (called ONCE)
