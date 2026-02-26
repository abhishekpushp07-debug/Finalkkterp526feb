# S8D — Replica Guardrails

## Which Endpoints CAN Use Replica (when flag ON)

These are read-heavy, non-critical-consistency endpoints:

| Endpoint | Class | Why Safe |
|----------|-------|----------|
| `/api/reports/*` | HEAVY | Historical data, 1-2s staleness acceptable |
| `/api/dashboard/analytics` | HEAVY | Aggregated stats, eventual consistency OK |
| `/api/outstanding/*` | HEAVY | Summary reports, not real-time |
| `/api/inventory/stock` | MEDIUM | Stock snapshot, periodic updates |
| `/api/kpi/pack` | MEDIUM | Dashboard KPIs, already cached (60s TTL) |

## Which Endpoints MUST NOT Use Replica

| Endpoint | Why |
|----------|-----|
| `/api/auth/*` | User authentication — must be consistent |
| `/api/bills` (POST/PUT/DELETE) | All writes — ALWAYS primary |
| `/api/challans` (POST/PUT/DELETE) | All writes — ALWAYS primary |
| `/api/checking/*` | Verification state must be real-time |
| `/api/ledgers/*` | Financial ledgers — consistency critical |
| `/api/parties/*` | Master data — must reflect latest changes |
| ANY POST/PUT/DELETE | All writes go to primary, no exceptions |

## Safety Rules

1. **Writes ALWAYS to primary** — `db` is always the primary connection
2. **Flag OFF by default** — `db_replica_reads = DISABLED`
3. **ERP service stays on primary** — even when flag is ON, erp-api ignores replica
4. **Staleness budget** — replica lag must be < 2 seconds for acceptable UX
5. **Monitoring** — if replica lag > 5s, auto-disable via health check
6. **No data loss** — reads from stale replica never affect write paths
