# SitePe Speed Map — baseline (Pocket 1 of the Speed Plan, 2026-12-05, PREVIEW)

The "before" numbers. Every later pocket is measured against these (same tools, same data, same person).
Tools: `backend/tests/tools/speed_map.py` (every GET route, one call at a time, cold first call after a fresh data revision + 2 warm calls),
`backend/tests/tools/speed_writes.py` (everyday saves in throwaway PR1212), the Playwright mobile check (412 px wide, 4x slower CPU).
Raw files: `ops_ST7301_owner.json` (trips), `base_ST7301_owner.json`, `base_WA2606_owner.json`, `base_FU1750_siteA.json`, `base_writes_PR1212.json` (this folder).

## 1. Server, every GET route (599 routes), one person at a time
| Person | answered OK | warm median | warm p95 | slowest | first call > 1 s |
|---|---|---|---|---|---|
| ST7301 Owner (biggest data: ~60k records) | 503 | 7.3 ms | 130 ms | 6.6 s (all-entries Excel) | 4 |
| WA2606 Owner | 493 | 5.4 ms | 56 ms | 1.5 s (all-entries Excel) | 3 |
| FU1750 Site A Viewer (site-limited) | 387 | 4.6 ms | 21 ms | 0.25 s (owner-app check) | 0 |

ST7301 heaviest (first / warm ms): all-entries Excel 7811 / 6563; backup Excel 4811 / 5665; owner-app Report check 2353 / 2202;
photo thumbnail 1054; site-trace Excel 899; site-trace 761 / 804; audit trail 386; user activity 354; Dues book 309 / 234;
Total party dues 265 / 309; financial summary 246 / 289; employee tracking 242; home showcase 230; Site parties 228;
KPI dashboard 222; summary dashboard 208; party aggregate 198; money summary 187.
82 routes are above 50 ms warm (ST7301); 9 above 300 ms.

Biggest answers (plain / gzip): checking/pending 3.1 MB / 282 KB (!); payment register 1.7 MB / 129 KB; document ageing 1.7 MB / 138 KB;
approval workflow 1.25 MB / 133 KB; cash vs accrual 1.25 MB / 101 KB; exception report 1.1 MB / 97 KB; sites money snapshot 1.0 MB / 123 KB;
labour register entries 960 KB / 71 KB. The server itself sends answers uncompressed (no gzip in the app); the preview edge (Cloudflare)
compresses on the way. Whether Live's edge compresses is not checked (Live not touched).

## 2. Everyday saves (PR1212, small company; median of 3, client / server ms)
project 28 / 23, site 33 / 29, unit 29 / 24, category 35 / 31, item 32 / 29, party 31 / 25, bank 25 / 20, challan 53 / 49,
challan approve 28 / 20, challan -> bill 41 / 37, payment 39 / 36; ledger after save 17 / 14; bills list 11 / 8; payments list 11 / 7.
Not measured: saves in a big company (writing test entries into ST7301 would move its checked totals). Pocket 7 load test will fill PR1212
to a big size first and measure there.

## 3. App screens (mobile 412 px, 4x CPU slowdown, cache off; preview URL)
| Step | Fast 4G (9 Mbps, 60 ms) | Slow 4G (1.6 Mbps, 150 ms) |
|---|---|---|
| Login page first paint | 0.89 s | 2.54 s |
| Login form ready | 1.21 s | 3.49 s |
| Sign In -> Dashboard ready (ST7301 Owner) | 1.8 s | not measured |
Login page: 16 requests, 297 KB on the wire, JS 233 KB (main.js 212 KB gzip = 704 KB plain; dashboard chunk is pre-loaded).
Build: 176 JS files, 7.75 MB plain / 2.26 MB gzip in total (pages already split and loaded on demand).
After sign-in the dashboard makes 11 API calls (login 484 ms, then ~360 ms each over Fast 4G: tracking summary, alerts summary,
widget settings, KPI pack, sites, projects, haazri alert, direct bill, low stock, auth/me).
Caching: the app's own server marks hashed files "1 year, immutable" and gzips them; the preview proxy overrides this to "no-store",
so repeat-open caching cannot be measured on preview.

## 6. Database trips per request (ST7301 Owner, warm; `speed_ops.py`, profiler on only for the run, then off)
Every request first makes **6 trips** before its own work: users, user_has_roles, user_has_direct_permissions, company_emergency,
business_read_versions, business_locks (auth/me: 6; widget settings 7; sites 9; projects 8; parties 8; bills 11; payments 11).
Median route 9 trips, p95 99. Heaviest: owner-app Report check **2821**, site-trace 862 (also its Excel), Total party dues 539,
home showcase 438, Dues book 428, Site parties 427, party aggregate 417, live Excel 206, summary dashboard 200, financial summary 190.

Why this matters more on Live than on Preview: Preview's database is on the same machine (a trip ~0.1 ms). Live (from the deployer
report in /app/deployer-agent-docs/RCA_92faf8e7…): 2 pods, 1 uvicorn worker each (2 workers in total), CPU 1-2 and 4-8 GB per pod,
frontend files served by Cloudflare (R2) at the edge — not by our static server — and MongoDB over the network (region not known).
So on Live each trip costs a network round trip. The 6 guard trips are already asked together (one round trip, checked in
deps.get_current_user), but heavy reports ask one after another in places, and the Report check's 2821 trips can add seconds. Cutting trips is the biggest Live lever; Preview timings understate Live.
Also from that report: Live already runs two server copies. Checked in pocket 6: login / phone / CA-link limits, PIN locks,
one-time jobs and the client-portal re-check are already shared through MongoDB (shared_state.py, unique indexes, atomic swaps);
the one-Excel-at-a-time gate and remembered reports are per copy on purpose (remembered answers are tied to the data revision).

## 4. Targets (from the approved plan; "5x" or the floor, whichever is stricter)
- Normal list / detail / save: 5x faster or < 50 ms server time (p95).
- Heavy reports: from memory 0.3 s, first time within 2 s. Owner-app Report check ~0.5 s.
- App first open on a 4G phone within 1.5 s; second open within 0.5 s.
- All-entries Excel within 5 s, no effect on the website.
- 1 lakh logged-in people (~5,000 requests a second at the busiest second): no errors, the above limits hold.
- Wrong numbers: zero.

## 5. What this map says to do first
1. Big answers: checked in pocket 3 — the screens already ask for the light copies (Checking: light=true 1.2 MB / ~100 KB gzip
   for 2,362 waiting entries; Home low stock: card=true < 1 KB); the 3.1 MB / 512 KB sizes were the full report copies. No change.
2. main.js 704 KB: the first screen should need far less (pocket 2).
3. Heavy reports above 200 ms: owner-app check, site-trace, Dues book, Total party dues, financial / KPI summaries (pocket 5).
4. Dashboard: 11 calls after sign-in -> fewer, smaller, in parallel (pocket 2/3).
5. The 6 guard trips: already one concurrent round trip; not cached (a role's grants changing does not bump the person's
   access revision, so a remembered permission could go stale — not worth that risk).

## 7. Phase 1 results (2026-12-06, PREVIEW; same tools, same data)
| Pocket | What changed | Before -> After | Same answer |
|---|---|---|---|
| 1 Map | speed_map / speed_ops / speed_writes / screens_check.pw.txt | (this file) | read-only |
| 2 App files | App frame (Layout: sidebar, search, history) in its own file, fetched at once for a signed-in visit or while the phone number is typed | main.js 704 KB / 212 KB gzip -> 482 KB / 144 KB gzip. Login page Slow 4G: first paint 2.46 -> 1.99 s, form ready 2.55 -> 2.11 s; Fast 4G first paint 0.70 -> 0.61 s, form ready 0.95 s (same). Sign In -> dashboard and re-open: same (1.0-1.5 s) | screens unchanged |
| 3 Answers | measured only (see 5.1 / 5.5) | — | — |
| 4 Indexes | profiler over all 599 GET routes for reads that look at far more rows than they use. One real case: sign-in count / last sign-in (User activity) read the whole company history. New index `audit_signins_by_user` | 2 x 88 ms reads -> ~0 (32,081 rows looked at -> only sign-in rows) | index only |
| 5 Work once | Part-B site table worked out once per read (Site trace asked for it 14 times); lender loans + events and site names read once per read; no reads for a lender with no loans; a lender's independent reads asked together | trips: Site trace 862 -> 277, Home showcase 438 -> 243, Dues book 428 -> 233, Total party dues 539 -> 260, Site parties 427 -> 232, party aggregate 417 -> 222, Report check 2821 -> 1957. Time: Site trace 836 -> 254 ms, Home showcase 345 -> 205 ms, Report check 2.4 -> 2.0 s | 10/10 saved answers identical (speed_same.py); traced lines = their own drill-downs; every lender = its own ledger |
| 6 Shared rules | audited (section 6): already shared | — | — |
| 7 Load | `speed_load.py` (closed loop, everyday mix) and app CPU per request | see below | read-only |
| 8 Guards | `tests/test_speed_guards_iter416.py` (4 tests: same answers, trip budgets, login code size) | — | — |

Load on ONE server worker (preview, ST7301 Owner, everyday mix of 17 screens' calls, no pause between asks):
10 people 106 answers/s (p50 76 ms, p95 225 ms); 30 people ~92/s (p50 300 ms, p95 590 ms); with 2% heavy reports mixed in: 30 people
43/s (light p50 514 ms, heavy p50 4.7 s); 100 people 54/s (light p50 1.3 s, heavy p50 11.9 s). No errors in any run.
App CPU per request: health 1.0 ms, auth/me 3.1, sites 4.4, parties 4.7, payments 6.6, bills 8.3 ms (MongoDB another 2-5 ms).

What it means for "1 lakh logged-in, all working": ~5,000 answers/s at the busiest second needs about 25-50 such workers
(plus a database sized for ~45,000 reads/s). Live today has 2 workers. Code alone cannot close that gap; Phase 2 must add server
copies (the platform decides workers / pods — asked of Emergent support) and keep heavy reports off the workers that answer screens.
