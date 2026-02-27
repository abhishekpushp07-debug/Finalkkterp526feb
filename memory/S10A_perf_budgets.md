# S10A — Performance Budgets Per Section

---

## Budget Tiers

| Tier | Max Queries | Max db_time_ms | Target Warm p95 |
|------|-------------|----------------|-----------------|
| LIGHT | 5 | 50 | < 50ms |
| MED | 15 | 200 | < 200ms |
| HEAVY | 40 | 500 | < 600ms |
| ULTRA | 80 | 2000 | < 2000ms |

## Per-Endpoint Budgets

| Endpoint | Budget Tier | Target Warm p95 | Max Queries | Max db_ms | Actual (Golden) |
|----------|-------------|-----------------|-------------|-----------|-----------------|
| **summary** | MED | < 200ms | 15 | 200 | 3.5ms / 4 queries |
| **summary (snapshot)** | LIGHT | < 50ms | 5 | 50 | 0.7ms / 1 query |
| **section/cost_breakup** | HEAVY | < 600ms | 40 | 500 | 1.6ms / 1 query |
| **section/party_summary** | HEAVY | < 600ms | 40 | 500 | 3.4ms / 3 queries |
| **section/site_comparison** | HEAVY | < 600ms | 40 | 500 | 2.2ms / 4 queries |
| **section/monthly_trend** | MED | < 200ms | 15 | 200 | 1.9ms / 3 queries |
| **section/outstanding** | HEAVY | < 600ms | 40 | 500 | 1.9ms / 2 queries |
| **section/expense_analysis** | MED | < 200ms | 15 | 200 | 1.3ms / 1 query |
| **section/stock_overview** | HEAVY | < 600ms | 40 | 500 | 2.1ms / 1 query |
| **export (create)** | LIGHT | < 50ms | 5 | 50 | 4.8ms / 1 query |

## Headroom Analysis (Golden Dataset = small)
All endpoints currently run at < 5ms with < 5 queries.
At production scale (10K+ bills, 1K+ parties):
- summary: ~50-100ms (4 aggregate queries on indexed fields)
- party_summary: ~100-300ms (3 queries + 5K party lookup)
- site_comparison: ~50-200ms (4 queries + site lookup)
- Others: proportionally similar

## Fallback Behavior (Budget Exceeded)

```
IF server_time_ms > budget.target_p95 * 3:
  # Section status changes to hint client
  section.status = "needs_job"
  # Response still returns data (no blocking)
  # But meta includes budget_exceeded: true
```

### Client Behavior on `needs_job`
1. Show data (it's still returned)
2. Display hint: "This report is large. Consider using Export for faster results."
3. Offer export button → `POST /export` → async job

### No Blocking Policy
- **NEVER** block a response due to budget overrun
- Always return data, always return meta with timing info
- Logging: `BUDGET_WARN|request_id|service|endpoint|...` (from 9I report_budgets.py)
- ERP protection: app-api gets stricter logging but same data

## Future: Automatic Degradation (not yet implemented)
- If db_time_ms > 5000: return cached snapshot instead of live
- If query_count > 100: return partial data with `status: "partial"` + export hint
