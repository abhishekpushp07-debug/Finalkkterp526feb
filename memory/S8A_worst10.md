# S8A — Worst 10 Endpoints (by p95 total_ms)

**Excluding test endpoints (web6p/burst)**

These endpoints have the highest p95 latency and are the primary targets for TASK C optimization.

| Rank | Endpoint | p50 ms | p95 ms | Avg Bytes | Action |
|------|----------|--------|--------|-----------|--------|
| 1 | `GET /api/checking/pending` | 44 | 236 | 26,468 | EXPLAIN + Optimize |
| 2 | `GET /api/dashboard/analytics` | 159 | 192 | 1,978 | EXPLAIN + Optimize |
| 3 | `GET /api/dashboard/recent-activity` | 59 | 189 | 1,560 | EXPLAIN + Optimize |
| 4 | `GET /api/parties` | 84 | 188 | 45,650 | EXPLAIN + Optimize |
| 5 | `GET /api/outstanding/receivables` | 85 | 167 | 246 | EXPLAIN + Optimize |
| 6 | `GET /api/kpi/pack` | 24 | 164 | 3,224 | Monitor |
| 7 | `GET /api/reports/dues-summary` | 131 | 144 | 806 | Monitor |
| 8 | `GET /api/payments` | 17 | 126 | 3,521 | Monitor |
| 9 | `GET /api/reports/checking-summary` | 98 | 114 | 393 | Monitor |
| 10 | `GET /api/sites` | 67 | 104 | 1,497 | Monitor |

## Worst 5 — Scheduled for TASK C (EXPLAIN-driven optimization)

### #1: `GET /api/checking/pending`
- p95: 236ms, p50: 44ms
- Response size: 26,468 bytes (large — returns full entry details)
- High variance indicates N+1 or unindexed scan

### #2: `GET /api/dashboard/analytics`
- p95: 192ms, p50: 159ms
- Multiple aggregations on bills, payments, expenses

### #3: `GET /api/dashboard/recent-activity`
- p95: 189ms, p50: 59ms
- Scans multiple collections for recent entries

### #4: `GET /api/parties`
- p95: 188ms, p50: 84ms
- Response size: 45,650 bytes (large party list)
- Likely full collection scan with sort

### #5: `GET /api/outstanding/receivables`
- p95: 167ms, p50: 85ms
- Cross-collection aggregation for receivable balances
