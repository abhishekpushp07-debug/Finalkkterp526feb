# S10A — Drill-Down Endpoint Map

---

## Company Card Drills

| click_id | KPI_id | Target Endpoint | Required Params | Default Filters | Row-Level Drill |
|----------|--------|-----------------|-----------------|-----------------|-----------------|
| `cc_bills` | bills_total | `section/cost_breakup` | from, to | carry all current filters | Opens cost breakup table with material/labour/transport/other rows |
| `cc_bills_count` | bills_count | `section/cost_breakup` | from, to | carry all | Same as above |
| `cc_payments` | payments_total | `section/party_summary` | from, to | carry all | Opens party list sorted by paid desc |
| `cc_payments_count` | payments_count | `section/party_summary` | from, to | carry all | Same |
| `cc_expenses` | expenses_total | `section/expense_analysis` | from, to | carry all | Opens category breakdown table |
| `cc_expenses_count` | expenses_count | `section/expense_analysis` | from, to | carry all | Same |
| `cc_challans` | challans_total | `section/stock_overview` | from, to | carry all | Opens item stock table |
| `cc_challans_count` | challans_count | `section/stock_overview` | from, to | carry all | Same |
| `cc_outstanding` | net_outstanding | `section/outstanding` | from, to | carry all | Opens party_type breakdown |

## Site Card Drills (per site row in site_comparison)

| click_id | KPI_id | Target Endpoint | Required Params | Row-Level Drill |
|----------|--------|-----------------|-----------------|-----------------|
| `sc_billed` | site_billed | `summary?site_id=X` | site_id, from, to | Full site report summary |
| `sc_paid` | site_paid | `section/party_summary?site_id=X` | site_id, from, to | Party list for site |
| `sc_expenses` | site_expenses | `section/expense_analysis?site_id=X` | site_id, from, to | Category breakdown for site |
| `sc_bill_count` | site_bill_count | `/api/bills?site_id=X` | site_id, from, to, limit=50 | Paginated bills list (cursor) |
| `sc_outstanding` | — | `section/outstanding?site_id=X` | site_id, from, to | Outstanding by party_type for site |
| `sc_challans` | — | `section/stock_overview?site_id=X` | site_id, from, to | Stock items for site |
| `sc_site_name` | — | `summary?site_id=X` | site_id | Full site summary |

## Section-Level Drills

| Section | Row Click | Target | Params |
|---------|-----------|--------|--------|
| cost_breakup | Any cost row | `/api/bills?from=&to=&site_id=` | Paginated bills filtered by date+site |
| party_summary | Party row | `/api/bills?party_id=X&from=&to=` | Bills for specific party |
| site_comparison | Site row | `summary?site_id=X` | Full site report |
| monthly_trend | Month row | `summary?from=MONTH-01&to=MONTH-END` | Summary scoped to month |
| outstanding | Type row | `/api/outstanding/{payables\|receivables}` | Existing outstanding endpoint |
| expense_analysis | Category row | `/api/expenses?category=X&from=&to=` | Filtered expenses list (future) |
| stock_overview | Item row | `/api/inventory/stock-ledger?item_id=X` | Stock ledger for item |

## Pagination Rules for Row-Level Drills
- Default limit: 50, max: 200
- Cursor: `cursor` param (last item's sort key)
- Sort: by date desc (bills, payments, expenses), by amount desc (parties)
