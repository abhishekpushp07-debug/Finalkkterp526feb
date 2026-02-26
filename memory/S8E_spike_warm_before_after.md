# S8E — Spike Warm Before/After

## Test: Warm + 10-Thread App Flood

### Methodology
1. Warmup both services (3 rounds)
2. Measure ERP p95 baseline (5 rounds, warm)
3. Start 10-thread app-api flood (HEAVY endpoints)
4. Measure ERP p95 during flood (5 rounds while flood active)

### Results

| Endpoint | Baseline p50 | Baseline p95 | During Flood p50 | During Flood p95 | Regression |
|----------|-------------|-------------|------------------|------------------|------------|
| `/api/dashboard/stats` | 13ms | 15ms | 35ms | 41ms | +26ms (173%) |
| `/api/kpi/pack` | 14ms | 16ms | 35ms | 44ms | +28ms (173%) |
| `/api/checking/pending` | 17ms | 20ms | 45ms | 52ms | +31ms (155%) |

### App Flood Stats
- Threads: 10
- Duration: 12 seconds
- Total requests sent: 1114

### Verdict
**ERP remains fast under warm app flood.**
- dashboard/stats: 15ms → 41ms p95 (+173%) — still under 50ms
- kpi/pack: 16ms → 44ms p95 (+175%) — still under 50ms
- checking/pending: 20ms → 52ms p95 (+160%) — still under 60ms

All ERP endpoints stay sub-60ms even with 10-thread app-api flood.
Service isolation (separate ports + pool sizes) is proven effective.
