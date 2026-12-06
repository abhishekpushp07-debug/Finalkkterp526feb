# Read-only production report — SitePe (ceo-auth-refactor)

Deployment: ceo-auth-refactor | Live URL: https://ceo-auth-refactor.emergent.host
Active run: c13f3a1a-f8e1-45c6-b263-e3cd97bfab17 (redeploy, success)
Last deploy finished: **2026-12-06 17:10:21 UTC** (pod boot DEPLOY|ERP_API|2026-12-06T17:09:54|startup; a later replica scaled up at 18:23:25 UTC).
Nothing was changed, deployed, or edited. READ-ONLY.

---

## 1. Cloud provider + region

### Production backend pods — AWS **us-west-2 (Oregon)**  — confirmed
Evidence:
- Run image registry: `287883095218.dkr.ecr.us-west-2.amazonaws.com/customers-app-3@sha256:d738…` → ECR region **us-west-2**.
- Pod node is an EC2 instance: `Scheduled … to i-005165a7eaf1ab0eb` (nodeclaim `node-class-large-8ctzk`) → AWS EC2.
- Target cluster `deployment-cluster-05`; eph sandbox for this run reports cluster `aws-deployment-cluster-05`, namespace `customers-app`.
- **Availability zone**: not exposed by the available read-only tools (no node-label/kubectl access). Region us-west-2 is certain; the exact AZ (us-west-2a/b/c) could not be read.

### Production MongoDB (Atlas) region — **NOT readable**
- `MONGO_URL` is a platform-managed, encrypted system secret; its value (and therefore the Atlas hostname that encodes the region) is never returned by any tool.
- `mongo_query` resolves the connection server-side and returns only `db_name`, never the host → Atlas cluster region cannot be derived.
- Recommendation: read the Atlas cluster region from the MongoDB Atlas UI / the MONGO_URL host directly (owner-side). It cannot be surfaced from here.

---

## 2. SHARED_STATE| line in latest startup logs — **NONE emitted**

Latest startup logs for the active run (health-probe noise excluded) contain a clean boot and **no `SHARED_STATE|` line**:
```
Starting FastAPI backend: uvicorn server:app --host 0.0.0.0 --port 8001 --workers 1  in /app/backend
INFO:     Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)
INFO:     Application startup complete.
DEPLOY|ERP_API|2026-12-06T17:09:54|startup
```
A targeted filter (`SHARED_STATE|ensure_ready|redis|mongo`) over the last 24h returned 0 matches.

### Why — the running build is OLDER than the change you described, AND Redis is wired to the wrong env var
I inspected the deployed source for this exact run (`backend/shared_state.py`):
- There is **no `REDIS_MAX_RTT_MS`** anywhere in the build, and **no "redis too far (N ms > 30 ms)"** / no `redis connected (N ms)` RTT logging. So the running production build **predates** the `ensure_ready` + `REDIS_MAX_RTT_MS` change.
- The deployed `ensure_ready()` only logs `SHARED_STATE|redis connected` (no ms) or `SHARED_STATE|redis not reachable (...)`, and **only inside `if _redis:`**.
- `_redis` is created **only when `os.environ.get("REDIS_URL")` is set**:
  ```python
  _redis = None
  if os.environ.get("REDIS_URL"):
      _redis = RedisStore(os.environ["REDIS_URL"])
  ```
- The deployment's secrets include `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` (both non-empty) — but **there is no `REDIS_URL` secret**. So `_redis` stays `None`, the `if _redis:` branch is skipped, and `ensure_ready()` logs nothing about Redis.

Net: the shared cache / rate-limit store is currently running on **MongoDB**, not Redis. That is the direct, proven reason there is no `SHARED_STATE|` line.

Additional note (code concern, for the owner/E1): even if a `REDIS_URL` were set, the deployed `RedisStore` uses `redis.asyncio.from_url(...)` — a `redis://`/`rediss://` TCP client (port 6379 TLS). The `UPSTASH_REDIS_REST_URL` is an HTTPS REST endpoint (port 443), which this client cannot use. A TCP Upstash endpoint (`rediss://…:6379`) wired into `REDIS_URL` would be needed, plus the newer RTT-gating code if the owner wants the distance check.

---

## 3. Round-trip from a production pod to the Upstash host — **NOT measurable here**
- There is no shell into live production pods, so an in-pod RTT cannot be taken.
- The eph sandbox has **no app secrets injected**, so the `UPSTASH_REDIS_REST_URL` hostname is not available there, and the sandbox image has no curl/wget (python3 only) — I cannot resolve or dial the host.
- The running build itself does not measure/log RTT (no `REDIS_MAX_RTT_MS`), so there is no app-emitted number to read either.
- To get the RTT: deploy the newer build that contains the `ensure_ready` + `REDIS_MAX_RTT_MS` instrumentation (it will print `SHARED_STATE|redis connected (N ms)` or `redis too far (N ms > 30 ms); MongoDB kept`), OR have the owner time a TCP connect to the Upstash host:6379 from a pod in us-west-2.

---

## Summary for the owner's goal (put Upstash in the same region as the backend)
- Backend lives in **AWS us-west-2 (Oregon)** → provision the Upstash Redis in a **us-west-2 / AWS Oregon** region for lowest latency.
- MongoDB Atlas region could not be read from here — check it in Atlas; ideally it is also us-west-2.
- The currently-live build will NOT use Upstash as-is: (a) it keys Redis off `REDIS_URL`, which is not set (only `UPSTASH_REDIS_REST_*` exist), and (b) it predates the RTT-gating code, so no `SHARED_STATE|` diagnostics are produced. A redeploy of the newer shared_state build + correct `REDIS_URL` (TCP `rediss://…:6379`) secret is required before any Redis path or RTT line becomes active.
