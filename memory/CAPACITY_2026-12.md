# SitePe capacity — Phase 1 evidence (Preview, 9 Dec 2026)

Measured in the Preview pod (2 CPU / 8 GB container quota, local MongoDB, one API process). Preview numbers are NOT proof of
10 lakh staff at once; they give the cost per request that the extrapolation below uses. India phone network (200–300 ms) is extra.

## Final ladder (all Phase-1 switches as shipped; LOADTEST companies, mixed routine screens + Daily Kharch saves)
| Companies | Req/s | Read p95 (server) | Save p95 (server) | Errors | Money exact | Other-company rows |
|---|---|---|---|---|---|---|
| 1 | 6.8 | 14 ms | 57 ms | 0% | yes | 0 |
| 10 | 66.8 | 14 ms | 68 ms | 0% | yes | 0 |
| 50 | 117.7 | 43 ms | 251 ms | 0% | yes | 0 |
| 100 | 113.2 | 24 ms | 132 ms | 0% | yes | 0 |
| 200 | 100.4 | 31 ms | 169 ms | 0% | yes | 0 |
(50/100/200 companies at ~120 req/s total = what one API process carries healthily. Same companies at 7 req/s each = 350–1400 req/s
overloads one process: st50/st100/st200 runs had 85–95% errors and 8 s p95 — the single-process wall, not a correctness problem:
after the settle step every unanswered save was pressed again with the same key and money stayed exact.)

## Before / after Phase 1 (one process)
- Healthy throughput: ~100 req/s (knee15) -> ~140 req/s (all4on20 / p2on20) = +40%.
- API CPU per request: ~7.0 ms -> ~5.7 ms. Sign-in/access check: 1.58 ms -> 0.40 ms app CPU, 5 DB trips -> 1.
- MongoDB CPU per request: ~5.0 ms -> ~4.9 ms. Full scans: 286 of 699 audited requests -> 10 (COMPANY_INDEXES_V1, 81 collections).
- Busy-read retries (423 after a save): up to 40% of reads -> 0 (READ_REPLAY_V1).
- One company's heavy reports beside 10 companies' work: ordinary read p95 1982 ms / 41% errors -> 507 ms / 0% (FAIR_SHARE_V1)
  -> 112 ms / 0% with REPORT_LANE_V1 (kept at 20% canary; a reply-token fix for a found mix-up risk was added 9 Dec).

## Extrapolation to 70,000 req/s (10,000 companies x 100 staff), peaks 2 lakh req/s
- API: 70,000 x 5.7 ms = ~400 CPU cores busy; at 65% target use ~615 cores (~500 processes of ~140 req/s). Peak x3: ~1,800 cores (autoscale).
- MongoDB: 70,000 x 4.9 ms = ~343 cores busy; ~530 cores at 65% -> sharded by company_id (e.g. 10–16 shards x 3-node replica sets).
- Rough monthly cost (on-demand list prices, to verify before any decision): API ~$18k–28k; database ~$60k–150k; Redis cache cluster
  ~$2k–6k. Next pockets (cache for read-mostly screens, one-trip reads per screen, precomputed summaries) target 2–3x lower.

## Region evidence
- Preview pod: Google front-ends 2 ms, AWS us-east-2 21 ms, us-east-1 29 ms, us-west-2 41 ms, Mumbai 242 ms -> pod in US central (GCP us-central1 likely).
- Configured Redis: 229–247 ms from the app -> far away; stays OFF (MongoDB kept) until a Redis in the app's own region (< 30 ms) is given.
- Production region not measured (Preview only).

## Rollback
Every switch can be turned back without a code change: env `FLAG_<NAME>=DISABLED` (e.g. FLAG_REPORT_LANE_V1) + backend restart.
