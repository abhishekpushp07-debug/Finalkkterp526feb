# S10A — Rounding & Parity Guarantee Rules

---

## Global Rounding Policy

| Data Type | Precision | Function | Example |
|-----------|-----------|----------|---------|
| Money (₹) | 2 decimal places | `round(value, 2)` | 106884.00 |
| Quantity | 2 decimal places | `round(value, 2)` | 1000.50 |
| Rates | 2 decimal places | `round(value, 2)` | 150.75 |
| Percentages | 1 decimal place | `round(value, 1)` | 18.0 |
| Counts | Integer | `int(value)` | 9 |

## Rounding Location
- **ALL rounding happens on the backend.** Period.
- Clients (Web ERP, Mobile App) display values as-is from API responses.
- No client-side recalculation of totals, subtotals, or derived values.

## "No Recalculation in Clients" Statement
> **RULE**: Frontends MUST NOT compute any totals, subtotals, net values, or derived metrics.
> All values displayed in the Company Report are taken directly from the backend response.
> The backend is the single source of truth. This guarantees:
> 1. No floating-point drift between platforms
> 2. No rounding inconsistency between web and app
> 3. No divergence when snapshot_v1 changes aggregation paths

## Tie-Break Sorting Rules

| List | Primary Sort | Secondary Sort | Direction |
|------|-------------|----------------|-----------|
| Parties (party_summary) | billed | party_name | desc, asc |
| Sites (site_comparison) | billed | site_name | desc, asc |
| Months (monthly_trend) | month | — | asc |
| Categories (expense_analysis) | total | category | desc, asc |
| Stock items | current_qty / total_qty | item_name | desc, asc |
| Outstanding | party_type enum order | — | supplier→customer→contractor→sub_contractor |

## Parity Guarantee

### Same Request → Same Output
```
erp-api: GET /api/report/company/v1/summary?from=2026-01-01&to=2026-03-01
app-api: GET /api/report/company/v1/summary?from=2026-01-01&to=2026-03-01
(same auth token for same company)

Result:
  filters_hash: e20b779c9f259400 (identical)
  bills_total: 106884 (identical)
  payments_total: 113656 (identical)
  net_outstanding: -6772 (identical)
```

### Why Parity is Guaranteed
1. Both services use the same `server.py` → same router → same code path
2. Both connect to the same MongoDB instance
3. Filter normalization is deterministic (sorted keys, SHA-256)
4. Rounding is applied server-side with identical `round(2)` calls
5. No client-side computation → no platform divergence

### Proof
See `/app/memory/S10A_parity_erp_vs_app.md` — field-by-field comparison showing 100% match.
