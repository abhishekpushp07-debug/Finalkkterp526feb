# Scale report — Phase 1 B (plan 11 Dec 2026) — read-only audit, Preview

Measured with `tests/scale_audit.py` (Mongo profiler on only during the run) over 699 GET requests of ST7301, plus code reading.
Baseline / golden numbers: `tests/safety_net.py` (`base_1211`). Pod now: 16 CPU, 64 GB, 1 uvicorn worker (+ `--reload`), Mongo local.

## Today, one request alone
- Daily screens are fast on the server: /auth/me 2 ms, /sites 3 ms, /bills?limit=50 7 ms, /dashboard/stats 3 ms (p50, Server-Timing).
- Of 2,083 golden requests (both companies) the median is 4–7 ms, p95 41–60 ms; 31 routes > 150 ms, 8 > 300 ms, 2 > 1 s.
- Isolation: 0 leaks (481 cross-company id requests both ways + every JSON answer scanned for any other company's id).

## Blockers for 10 lakh staff / 10,000 companies (biggest first)

| # | What | Measured | Why it breaks at scale | Fix pocket (one each) |
|---|---|---|---|---|
| S1 | **Full-collection scans** on company queries | 97 collections, 316 query shapes run with COLLSCAN (opening_balances 187 scans in one pass, p2_receipts 145, p2_expenses 145, fd_master 121, bg_master 94, bg_charges 87, stock_counts 44, site_works, verification_audit, permissions, designations, client_portal_*, wp_* …) | Today the collections are tiny. With 10,000 companies every such query reads every company's rows: opening_balances alone ≈ 2 M rows per read | **F1** company-first indexes for every company-scoped collection, through `tools/create_indexes.py` (index tool). Tally register / Day Book indexes move there too. Money untouched. |
| S2 | **Many small queries per screen** (N+1) | /home/showcase 416 queries, /dues-advance-book 302, /simple-reports/company/* 278–301, /site-inactive/* ~200, /owner-app/v1/check 253 queries + 140k docs = 2.6 s | Grows with parties / sites per company; DB round trips dominate under load | **F2…** one route per pocket: batch the per-party / per-site loops (`$in` / one aggregate). Golden numbers must stay identical. |
| S3 | **Heavy reports on the request** | owner-app check 2.3 s, audit-trail 490 ms, user-activity 454 ms, financial summary 315 ms, site-trace 308 ms, dues-advance-book 339 ms — on test-size data | Linear in data; years of data = many seconds, blocks a worker | **F3** heavy reports → background job + "ban rahi hai" (existing universal-book job pattern), behind a switch |
| S4 | **One save at a time per company** | `business_locks` _id = company: a second save of the same company gets 423 "Another company save is in progress" (Retry-After 2) | 100 staff saving together queue up; p95 save time = waits | **Measure first** (LOADTEST lock stage). Rule: money first — the lock stays unless a smaller scope is proven 100% safe |
| S5 | **Sign-in check on every request** | 3 concurrent DB reads (user + grants, company save-guard, emergency gate) + access load, fresh per request by design | ~70k req/s → ~250k DB reads/s only for "who is this" | **F5** per-user access cache keyed by an access revision (bumped on role / grant / PIN / status change), behind a switch; Redis when available |
| S6 | **Morning sign-in rush** | bcrypt cost 12 = 221 ms CPU per PIN check (already off the event loop); token lasts 24 h, so everyone signs in daily | 10 lakh sign-ins in 30 min ≈ 555/s ≈ 120 CPU cores just for PIN checks | **Aapke aane par / design**: remembered device (longer, revocable session) or separate sign-in workers. No security change in Phase 1. |
| S7 | **Background work not fair** | `heavy_work` = 1 big file at a time per process, others wait 45 s then 503; no per-company turn | One company's big Excel delays every other company | **F7** per-company queue with fair turns + a cap per company |
| S8 | **Caches** | Report / bank caches are per company and keyed by that company's read revision (one company's save does NOT clear others' — A39 done). In-process only; Redis level-2 exists but is off (215 ms away) | Many servers = each warms its own cache; correctness fine | Redis in the right region (Phase 1 F, Phase 2 switch-on) |
| S9 | **Sharding readiness** | 26 unique indexes not company-first: per-company `id` uniques on bills, challans, payments, expenses, govt_receipts, items, parties, salary_slips, salary_staff, p2_deals, monthly_budgets, users, universal_book_parts, dues_book_file_parts; global ones on companies.code, ca_shares.token, client_portal codes/keys/sessions, owner_app_links, company_emergency, upload_sessions, ceo tickets | A collection sharded by company_id can only keep uniques that start with company_id | **F9** add (company_id, id) uniques beside the old ones (then the old go in Phase 3); list the global collections for an unsharded "global" DB |
| S10 | **Data growth** | audit_logs 63k docs / 146 MB, business_commands 28k / 55 MB (with pre-images), no archive / TTL | Years × 10,000 companies = TBs of history in hot collections | **F10** archive design (move old history to archive collections; entries never deleted) |
| S11 | **List paging** | 17 offset (`skip`) pagers (wallet ledger, salary v2, opening balances, p2, roznamcha, inventory, finance, loans, reports detailed …); 303 `to_list(None)` reads (most date-bounded reports) | "Page 5000" = reading 5000 pages first | **F11** cursor paging for the long lists, one list per pocket |
| S12 | **Phone first load** | Login page: 18 scripts, 1.43 MB decoded (of which PostHog 558 KB is the platform's script, not the app); app main.js 473 KB (148 KB gz); dashboard opens with 15 API calls, 2.0 s on Preview | 15 calls × India distance; big main bundle on 4G | **F12** dashboard first view in 1–2 calls; move rarely used code out of main.js |
| S13 | **Workers** | Preview: 1 uvicorn worker with `--reload` | Capacity per worker is the unit for the capacity model | LOADTEST measures it |

## Not blockers (checked)
- Transaction lists (bills, challans, payments, expenses, receipts) already have company + date cursor indexes and bounded pages.
- PIN checks already run off the event loop; bank cache fence is per company.
- Every daily-screen request starts with company_id (isolation sweep 0 leaks).
