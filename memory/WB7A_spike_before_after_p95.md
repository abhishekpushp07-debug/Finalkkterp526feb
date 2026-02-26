# WB7A Spike Isolation Test — ERP p95 Before vs During App Flood

| Metric | Value |
|--------|-------|
| ERP baseline p95 (cold) | 0.031s |
| ERP baseline avg | 0.009s |
| ERP during flood p95 | 0.004s |
| ERP during flood avg | 0.004s |
| App flood avg (10 req) | 0.006s |
| Regression | **NONE (improved)** |
| **Verdict** | **PASS** |

## Analysis
- First baseline call was cold (no cache) → 31ms. Subsequent calls hit cache → 3-4ms.
- During 10x app-api flood, ERP responded at 3-4ms consistently.
- App-api flood averaged 6ms per request on separate connection pool (maxPool=8).
- **ERP was NOT impacted by app traffic.** Separate pools, separate services, separate processes.

## Methodology
- 5 sequential ERP calls at rest → 10 concurrent app-api flood + 5 simultaneous ERP calls → compare p95
- Both services running on same machine (worst case for isolation testing)
- Cache enabled (kpi_cache=ENABLED, TTL=60s)
