# S8A — Worst 10 Endpoints (by p95 total_ms)

These endpoints have the highest p95 latency and are the primary targets for TASK C optimization.

| Rank | Endpoint | p50 ms | p95 ms | Avg Bytes | Class | Action |
|------|----------|--------|--------|-----------|-------|--------|
| 1 | `GET /api/web6p/burst` | 402 | 2002 | 48 | UNKNOWN | EXPLAIN + Optimize |
| 2 | `GET /api/checking/pending` | 44 | 236 | 26,468 | HEAVY | EXPLAIN + Optimize |
| 3 | `GET /api/dashboard/analytics` | 159 | 192 | 1,978 | HEAVY | EXPLAIN + Optimize |
| 4 | `GET /api/dashboard/recent-activity` | 59 | 189 | 1,560 | HEAVY | EXPLAIN + Optimize |
| 5 | `GET /api/parties` | 84 | 188 | 45,650 | MEDIUM | EXPLAIN + Optimize |
| 6 | `GET /api/outstanding/receivables` | 85 | 167 | 246 | HEAVY | Monitor |
| 7 | `GET /api/kpi/pack` | 24 | 164 | 3,224 | HEAVY | Monitor |
| 8 | `GET /api/reports/dues-summary` | 131 | 144 | 806 | HEAVY | Monitor |
| 9 | `GET /api/payments` | 17 | 126 | 3,521 | MEDIUM | Monitor |
| 10 | `GET /api/reports/checking-summary` | 98 | 114 | 393 | HEAVY | Monitor |

## Worst 5 — Scheduled for TASK C (EXPLAIN-driven optimization)

### #1: `GET /api/web6p/burst`
- p95: 2002ms, p50: 402ms
- Response size: 48 bytes
- Classification: UNKNOWN

### #2: `GET /api/checking/pending`
- p95: 236ms, p50: 44ms
- Response size: 26,468 bytes
- Classification: HEAVY

### #3: `GET /api/dashboard/analytics`
- p95: 192ms, p50: 159ms
- Response size: 1,978 bytes
- Classification: HEAVY

### #4: `GET /api/dashboard/recent-activity`
- p95: 189ms, p50: 59ms
- Response size: 1,560 bytes
- Classification: HEAVY

### #5: `GET /api/parties`
- p95: 188ms, p50: 84ms
- Response size: 45,650 bytes
- Classification: MEDIUM
