# RCA — ceo-auth-refactor (sitepe.app) "app feels heavy/slow"

**Mode:** read-only investigation. No production changes were made.
**Deployment:** ceo-auth-refactor | active run `92faf8e7-2026-4ad6-8627-fec4dfb7dcc1` (redeploy, success) | tier_3 "Scale" | arm64 | frontend_type = **cloudflare** | cluster deployment-cluster-03 | image in ECR **us-west-2** | URL https://ceo-auth-refactor.emergent.host (custom domains sitepe.app, www.sitepe.app, both verified).

---

## IMPORTANT DATA LIMITATION — requested PERF numbers are not available

Ask #1 (per-endpoint server-side avg/p95/max from the `perf` logger) **could not be produced.** Across the full 24h Loki-retained window, the ONLY `PERF|...` lines and the ONLY uvicorn access lines are `GET /api/health` (3–5 ms, one 11 ms outlier). A server-side LogQL query for `PERF\|` excluding `/api/health` over 1440 min returned **total:0**. A query excluding `/api/health` entirely over 1440 min returned only startup lines.

Meaning: in the retained window the backend logged **no authenticated/business API requests** — the log stream is 100% liveness-probe traffic (2 replicas probing every few seconds saturates the window). Therefore I have **no production numbers** for `/api/auth/me`, `/api/auth/login`, `/api/sites`, `/api/projects`, `/api/party-types`, `/api/masters/smart/parties`, `/api/saved-filters`, `/api/dashboard/*`, `/api/kpi/pack`, `/api/dashboard/company-report/current_status_v1`, `/api/simple-reports/*`, or POST `/api/bills|/api/payments|/api/challans`.
- Only `/api/health`: avg ~4 ms, p95 ~5 ms, max 11 ms (healthy).
- To get real numbers: exercise the live app (login + the slow screens) and re-request within the log-retention window, OR confirm the `perf` logger is wired to the business routes the same way it is for `/api/health`.

---

## What IS confirmed from production state

### 2) Pod resources (get_tier + get_pod_events)
- tier_3 "Scale": CPU request **1** / limit **2**; memory **4Gi** request / **8Gi** limit; **2 replicas fixed** (HPA disabled, VPA enabled); ephemeral 10Gi.
- Both pods: `restart_count: 0`, state running/ready, **no OOMKilled, no CrashLoop, no evictions**. Resources are NOT the bottleneck and this is NOT a tier problem.
- Transient noise during the last redeploy only (19:58–19:59 UTC): `FailedScheduling` (Insufficient cpu/memory cluster-wide) + ~25s of startup-probe "connection refused" while the app booted + one `FailedCreatePodSandBox` (aws-cni). All self-resolved; both pods have been stable since.
- **Concurrency:** startup log shows `uvicorn server:app ... --workers 1` → **1 worker per pod, 2 workers total.** If the Mongo driver calls are blocking (pymongo sync rather than async motor), concurrent requests serialize behind a single worker per pod — a real "heavy under load" contributor independent of single-request latency. CPU limit=2 means there is headroom to run more workers per pod.

### 4) Startup hooks / schedulers (fetch_app_logs)
- `WARM|server_warm|2581ms` and `2592ms` — pool + query plans + index warmup take ~2.6 s per pod at boot (one-time cold-start cost; fine).
- `INDEXES|master_collections|created/verified` at startup (background index ensure).
- `CI_SCHEDULER|started|nightly_at_0200_IST` — **a background scheduler runs INSIDE the web pod, and it starts in BOTH replicas.** During the day it's an idle timer (not a steady CPU drain), but at 02:00 IST the nightly job (a) competes with web traffic on the same pod CPU and (b) **double-runs** (once per replica, no single-leader guard). `BACKUP_PROTECTION|blocked|secure_daily_setup_pending` also appears — a backup routine is pending/blocked.

### 2b/DB) MongoDB (mongo_query — read-only)
- db_name = **`sitepe-rbac-test_database`** (note the literal "test" in the production DB name — worth confirming this is intended).
- Index coverage on hot/large collections is GOOD: `bills` = 600,147 docs with 12 indexes (tenant/date/site/party/status all covered); `users` = 2,032 docs indexed on `{company_id,is_active,role}`, `{company_code,phone}`, unique `{id}`.
- The per-request guard/auth collections the user named are **tiny**, so their missing indexes are **negligible**, not the cause:
  - `business_read_versions` = **173 docs**, only `_id_` index (collection scan ~173 docs, sub-ms).
  - `business_locks` = **0 docs** (only `_id_`).
  - `saved_filters` = **0 docs** (only `_id_`).
  - `user_has_roles` indexed `{company_id,user_id}`; `role_has_permissions` indexed `{company_id,role_id}`; `companies` indexed on `{id}` and `{ceo_status}`.
- **Region / RTT could NOT be measured.** No available tool returns the MONGO_URL value or the Atlas cluster region, and I cannot time a round-trip from inside the pod. The pod runs in **us-west-2**. The user's own model — each GET issues ~6–10 sequential Mongo queries (auth user + roles + permissions + company guard + business_read_versions + business_locks + endpoint queries) — means per-query network latency is multiplied 6–10×. If Atlas is NOT co-located in us-west-2, cross-region RTT (~30–80 ms each) × 6–10 sequential queries = ~0.2–0.8 s added per endpoint, which matches the "heavy" feel. Same-region RTT (~1–2 ms) would make this negligible. **This must be confirmed by checking the Atlas cluster region.**

### 5) Frontend serving (describe_deployment_state + preview_health_check)
- `frontend_type = cloudflare`: static assets are served from **R2 via a Cloudflare worker at the edge**, NOT by the pod's nginx. Therefore gzip/brotli compression, Cache-Control/immutable headers, and whether `.map` source maps are publicly exposed are controlled at Cloudflare — and my tools can't read response headers (`preview_health_check` returns status + time only). `GET /` returned 200 in ~625 ms (TLS + first byte of HTML).
- These MUST be verified by the user with `curl -sI https://sitepe.app/static/js/<hashed>.js` / `curl --compressed` / browser DevTools → Network (check `content-encoding`, `cache-control`, and whether `*.js.map` is reachable).

---

## Root cause (best supported by evidence)
The slowness is **not** infra (pods healthy, no OOM/restarts, correct tier) and **not** missing indexes on large collections (bills/users well indexed) or on the tiny guard collections (173/0/0 docs). The supported drivers are **architectural / code-level**:
1. **~6–10 sequential Mongo round-trips per request** (user-confirmed pattern) — latency scales with DB network RTT. If Atlas is cross-region from the us-west-2 pod this dominates. (RTT not directly measurable with available tools.)
2. **Single uvicorn worker per pod** (`--workers 1`) — concurrent requests serialize if DB calls are blocking.
3. **In-pod nightly scheduler running in both replicas** — CPU contention + double-run at 02:00 IST.
These cannot be proven against live numbers because **no business-endpoint traffic exists in the log window** (see data limitation).

## Suggested fixes (NOT applied — read-only session)
- **[Code / E1]** Collapse the per-request guard/auth fan-out: parallelize the 6–10 lookups with `asyncio.gather` (requires async motor, not blocking pymongo) or a single aggregation/`$lookup`, and cache per-user RBAC (roles/permissions) + company-guard + business_read_versions per request/short TTL so they aren't re-fetched on every endpoint. Biggest lever given RTT amplification.
- **[Code / E1]** Raise uvicorn workers per pod (CPU limit=2 allows 2–4) and/or move all DB access to the async driver so one worker isn't blocked by serial DB I/O.
- **[Code / E1]** Move `CI_SCHEDULER`/nightly jobs out of the web pod (separate worker/cron) or gate them to a single leader replica so they don't double-run and contend with request traffic.
- **[Code / E1 — optional]** Add `{company_id, ...}` index on `business_read_versions` if it is expected to grow beyond a few hundred docs (currently negligible at 173).
- **[User / third-party — Atlas]** Confirm the MongoDB Atlas cluster region. If it is not us-west-2 (the pod region), co-locate it in us-west-2; cross-region RTT × 6–10 sequential queries per request is the most likely dominant cost.
- **[User / verify]** Check Cloudflare edge response headers for the frontend: gzip/brotli (`content-encoding`), long-lived `cache-control`/`immutable` on hashed assets, and that `*.js.map` source maps are NOT publicly served. Cannot be inspected from deployer tools.
- **[User / confirm]** Production `DB_NAME` is `sitepe-rbac-test_database` — verify this is the intended production database and not a test DB.
