# S8C — Fix Notes: Query Optimization Results

**Measurement:** 10 warm rounds, server-side PERF timing

## Before/After Comparison

| Endpoint | Before p50 | Before p95 | After p50 | After p95 | p50 Δ | p95 Δ | Queries Before | Queries After |
|----------|-----------|-----------|----------|----------|-------|-------|----------------|---------------|
| `GET /api/checking/pending` | 44ms | 236ms | 6ms | 14ms | -86% | -94% | 20 (5×4) | 8 (5+3) |
| `GET /api/dashboard/analytics` | 159ms | 192ms | 9ms | 12ms | -94% | -94% | 54+ (N×3+12×4) | 10 (3+4+3) |
| `GET /api/dashboard/recent-activity` | 59ms | 189ms | 4ms | 6ms | -93% | -97% | 3 sequential | 3 parallel |
| `GET /api/parties` | 84ms | 188ms | 5ms | 7ms | -94% | -96% | 2 sequential | 2 parallel |
| `GET /api/outstanding/receivables` | 85ms | 167ms | 5ms | 8ms | -94% | -95% | 5 sequential | 5 parallel |

## Optimization Details

### checking/pending
- Eliminated N+1 lookups. Was: 5 modules × (1 query + 3 lookups per module) = 20 queries. Now: 5 module queries + 3 batch lookups = 8 queries (60% reduction). All lookups use batch $in.

### dashboard/analytics
- Eliminated per-site N+1 and per-month N+1. Was: sites×3 + months×4 = 54+ queries. Now: 3 site aggs ($group by site_id) + 4 monthly aggs ($group by month substr) + 3 extras = 10 queries (80% reduction).

### dashboard/recent-activity
- Sequential → parallel. Was: 3 find queries run sequentially. Now: asyncio.gather runs all 3 in parallel. Wall time ≈ max(3) instead of sum(3).

### parties
- Sequential → parallel. Was: count_documents then find. Now: both run in parallel via asyncio.gather. Wall time ≈ max(count, find).

### outstanding/receivables
- Sequential → parallel. Was: site_map → party_map → govt → recv → p2 (5 sequential). Now: all 5 fetched in parallel. Wall time ≈ max(5).
