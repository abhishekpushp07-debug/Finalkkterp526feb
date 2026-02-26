# S9 — Server-Side Before/After p95 (PERF Logs)

**Source:** Server-side PERF middleware (no network overhead)
**Before:** STEP 8 baseline (before query optimizations)
**After:** STEP 8+9 (query optimizations + warmup + caching)

| Endpoint | Before p50 | Before p95 | After p50 | After p95 | Improvement |
|----------|-----------|-----------|----------|----------|-------------|
| `GET /api/kpi/pack` | 24ms | 164ms | 2ms | 21ms | -87% |
| `GET /api/dashboard/stats` | 14ms | 100ms | 1ms | 3ms | -97% |
| `GET /api/dashboard/analytics` | 159ms | 192ms | 9ms | 14ms | -93% |
| `GET /api/parties` | 84ms | 188ms | 4ms | 9ms | -95% |
| `GET /api/items` | 47ms | 87ms | 7ms | 12ms | -86% |
| `GET /api/reports/dues-summary` | 131ms | 144ms | 6ms | 12ms | -92% |
| `GET /api/checking/pending` | 44ms | 236ms | 6ms | 13ms | -94% |

## Key Changes (STEP 8+9)

1. **STEP 8 Query Optimizations:** N+1 elimination, asyncio.gather parallelism, aggregation pipelines
2. **STEP 9 Warmup:** Auto-runs post-deploy, pre-heats DB caches + query plans + connection pools
3. **STEP 9 Cache Headers:** Masters (60s), KPI/stats (10s) — browser caches reduce repeat requests
4. **STEP 9 Readiness Gate:** `/api/readyz` returns 503 until warmup complete