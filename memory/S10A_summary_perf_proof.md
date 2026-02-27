# S10A — Summary Performance Proof

## Live Test Results (Golden Dataset, company_code=0001)

### Without Snapshot (snapshot_v1=DISABLED)
| Run | server_time_ms | db_time_ms | query_count | resp_bytes |
|-----|----------------|------------|-------------|------------|
| Cold | 3.5 | 3.4 | 4 | 1227 |
| Warm | 2.1 | 2.0 | 4 | 1227 |

### With Snapshot (snapshot_v1=ENABLED, daily snapshots pre-built)
| Run | server_time_ms | db_time_ms | query_count | resp_bytes | snapshot_used |
|-----|----------------|------------|-------------|------------|---------------|
| Cold | 0.9 | 0.8 | 1 | 1100 | true |
| Warm | 0.7 | 0.6 | 1 | 1100 | true |

### Improvement
- **Live → Snapshot**: 3.5ms → 0.7ms = **80% reduction**
- **Queries**: 4 → 1 = **75% reduction**
- **Budget compliance**: MED class (max 15 queries, max 200ms) → 4 queries, 3.5ms → **WELL WITHIN**

### Sections (all 7, warm)
| Section | server_time_ms | query_count | Budget Class | Status |
|---------|----------------|-------------|--------------|--------|
| cost_breakup | 1.6 | 1 | HEAVY (40/500) | PASS |
| party_summary | 3.4 | 3 | HEAVY (40/500) | PASS |
| site_comparison | 2.2 | 4 | HEAVY (40/500) | PASS |
| monthly_trend | 1.9 | 3 | MED (15/200) | PASS |
| outstanding | 1.9 | 2 | HEAVY (40/500) | PASS |
| expense_analysis | 1.3 | 1 | MED (15/200) | PASS |
| stock_overview | 2.1 | 1 | HEAVY (40/500) | PASS |
