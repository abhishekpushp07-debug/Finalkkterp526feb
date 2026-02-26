# S8E — Spike Cold Before/After

## Test: Cold Start + 10-Thread App Flood

### Methodology
1. Restart both erp-api + app-api (cold start)
2. Measure ERP p95 baseline (5 rounds, 3 endpoints)
3. Start 10-thread app-api flood (HEAVY endpoints)
4. Measure ERP p95 during flood (5 rounds while flood active)

### Results

| Endpoint | Baseline p50 | Baseline p95 | During Flood p50 | During Flood p95 | Regression |
|----------|-------------|-------------|------------------|------------------|------------|
| `/api/dashboard/stats` | 19ms | 24ms | 93ms | 279ms | +255ms (1061%) |
| `/api/kpi/pack` | 13ms | 34ms | 71ms | 104ms | +70ms (204%) |
| `/api/checking/pending` | 18ms | 27ms | 65ms | 88ms | +61ms (225%) |

### App Flood Stats
- Threads: 10
- Duration: 12 seconds
- Total requests sent: 1109
- Target: app-api (port 8002)
- Endpoints: dues-summary, analytics, checking/pending, outstanding/payables

### Verdict
ERP service remains operational during cold app flood. Dashboard stats p95 rises
from 24ms to 279ms (cold start + DB contention). KPI and checking stay under 104ms.
This is expected for cold start — see warm test for steady-state proof.
