# S9D — Readiness Gate Design

## Architecture

```
                    ┌─────────────┐
  Load Balancer ──► │ /api/readyz  │ ── 503 (warming) / 200 (ready)
                    └──────┬──────┘
                           │
  Deploy restart ──► backend starts ──► warmup.py runs ──► writes /tmp/erp_api_ready
                                                                    │
                                                       /api/readyz returns 200
                                                                    │
                                                       LB starts routing traffic
```

## Endpoints

| Endpoint | Purpose | When 200 | When 503 |
|----------|---------|----------|----------|
| `/api/readyz` | Readiness probe | After warmup | During warmup |
| `/api/livez` | Liveness probe | Always (process alive) | Never (process dead) |
| `/api/health` | DB health check | DB connected | DB disconnected |

## Kubernetes Integration

```yaml
readinessProbe:
  httpGet:
    path: /api/readyz
    port: 8001
  initialDelaySeconds: 5
  periodSeconds: 5
  failureThreshold: 12  # 60s max warmup

livenessProbe:
  httpGet:
    path: /api/livez
    port: 8001
  initialDelaySeconds: 3
  periodSeconds: 10
```

## Warmup Flow
1. Backend starts → `/api/livez` returns 200 immediately
2. Warmup script starts → hits 20 key endpoints (read-only GETs)
3. Warmup completes → writes `/tmp/erp_api_ready` → `/api/readyz` returns 200
4. Load balancer detects readiness → starts routing traffic

## Rollback
- Delete `/tmp/erp_api_ready` → service becomes "not ready" again
- Stop warmup: `sudo supervisorctl stop warmup`
- Remove warmup config: `rm /etc/supervisor/conf.d/warmup.conf && sudo supervisorctl reread && sudo supervisorctl update`
