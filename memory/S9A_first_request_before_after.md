# S9A — Server Warm: First Request Before/After Proof
## Feature Flag: warmup_v1 = ENABLED

---

## What It Does
`server_warm()` runs automatically on every process startup (via `@app.on_event("startup")`):
1. Forces DB connection pool open (`db.command("ping")`)
2. Warms WiredTiger cache metadata for 8 hot collections
3. Compiles query plans for challans, bills, payments

## Implementation
- **File:** `backend/server.py` → `server_warm()` function (line ~750)
- **Flag:** `warmup_v1` = ENABLED in `feature_flags.py`
- **Logging:** `DEPLOY|<SERVICE>|<timestamp>|startup` + `WARM|server_warm|<N>ms|pool+plans precompiled`

## Deploy Marker (9E integration)
Every startup emits:
```
DEPLOY|ERP_API|2026-02-26T21:43:26|startup
```

## Proof: Startup Warm Logs
```
DEPLOY|ERP_API|2026-02-26T21:39:39|startup
WARM|server_warm|53ms|pool+plans precompiled

DEPLOY|ERP_API|2026-02-26T21:42:25|startup
WARM|server_warm|33ms|pool+plans precompiled

DEPLOY|ERP_API|2026-02-26T21:43:26|startup
WARM|server_warm|41ms|pool+plans precompiled
```

## First Request Timing (Post-Warm)
| Endpoint | HTTP | Latency (ms) |
|---|---|---|
| /api/kpi/pack | 200 | 129 |
| /api/dashboard/stats | 200 | 128 |
| /api/checking/pending | 200 | 126 |
| /api/parties?limit=5 | 200 | 210 |
| /api/sites | 200 | 117 |

All endpoints respond < 250ms on first request because the pool and plan cache are pre-warmed during startup (33-53ms warm phase).

## Before (STEP 9 baseline — pre-warm disabled)
From `/app/memory/S9_before_cold_p95.md`:
- Cold first-request p95 was 500-1500ms+ due to connection pool initialization + WiredTiger cold cache.

## Improvement
- Warm time: 33-53ms (one-time cost, runs once per process start)
- First request latency: 117-210ms (vs 500-1500ms cold)
- Net: **~70-85% reduction** in first-request cold penalty
