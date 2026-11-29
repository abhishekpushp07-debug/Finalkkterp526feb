# SitePe — Performance Audit (read-only) — 2026-11-29

Rules for this audit: I only looked, measured, sorted and wrote. **I changed no app code, data or settings.** Production was only *read* through its public login page and public files (no sign-in).
Every finding says **why it happens**, **what should happen**, the **evidence** (MEASURED or ESTIMATED), the **files**, the **fix**, **how to prove the fix worked**, and the **risk of the fix itself**.

Categories (owner's order): **Ultra risk → High risk → Risky → Medium risk → Low risk**.

---

## 0. How it was measured (so every number can be repeated)

| Item | Value |
|---|---|
| Build | The same production build (`yarn build`) on both Preview and Production. Main JS 659 KB raw / 203–208 KB gzip, CSS 174 KB / 30 KB gzip, 312 split chunks |
| Desktop profile | Chromium 1920×800 (navigation tests 1366×768), no throttling |
| Phone profile | 390×844, **Slow 4G (150 ms RTT, 1.6 Mbps down, 750 kbps up) + CPU 4× slower** (this is close to a mid-range Android) |
| Data | Preview company **ST7301** (largest preview company: 616 payments, 216 bills, 242 challans, 1,097 entries waiting in Checking, 9.5k history rows). Real companies may be bigger, so scale effects are ESTIMATED |
| Web vitals | LCP, CLS, long tasks and Event Timing (INP) read in the browser with `PerformanceObserver`. These are **lab numbers**, not field data from real phones |
| Server | Timings from the backend's own `Server-Timing` header, `curl` to localhost (5 runs), and a concurrency test (1 / 5 / 20 people opening the same screen at the same second) |
| Caching | **Preview** gateway sends `no-store` for everything, so on Preview every visit behaves like a first visit. **Production** correctly sends hashed JS/CSS as `public, max-age=31536000, immutable` (checked) |
| Not measured | Real phones in India, production server worker count / CPU, production company sizes, signed-in pages on Production |
| Scripts & raw results | `/app/memory/perf_audit/` → `observer.js`, `collect.js`, `concurrency.py`, `map_attr.py`, `m_*.json` |

---

## 1. Page-by-page baseline (MEASURED)

### 1a. Desktop, first visit (Preview, ST7301 owner)
| Page | FCP | LCP (element) | CLS | API calls | DOM nodes | Notes |
|---|---|---|---|---|---|---|
| Login (Production) | 776 ms | 776 ms (H1) | 0.0004 | 0 | 198 | good |
| Dashboard / Home | 212–260 ms | 640–800 ms (Universal silk image) | 0.03 | 11 | ~1,160 | good |
| **Checking** | 236 ms | 884 ms | 0.06 | 7 | **47,004** | one long task 472 ms even on a fast PC |
| Payments | 508 ms | 1,180 ms | 0.006 | 10 | 5,116 | 100 rows |
| Bills | 312 ms | 888 ms | 0.059 | 11 | 4,559 | |
| Challans | 280 ms | 1,056 ms | 0.006 | 9 | 4,824 | |
| Govt Receipts | 360 ms | 700 ms | 0.021 | 8 | 846 | |
| Company Report (Current Status) | 232 ms | 844 ms | 0.027 | 9 | 1,980 | |
| Universal Report | 260 ms | 580 ms | 0.023 | 8 | 1,226 | |
| Dues & Advance Book | 216 ms | 536 ms | 0.036 | 8 | 3,745 | |
| Cash Day Book | 268 ms | 748 ms | 0.03 | 7 | 1,174 | |
| Ledgers | 216 ms | 628 ms | 0.027 | 8 | 674 | |
| Reports Hub | 240 ms | 720 ms | 0.023 | 10 | 1,503 | |
| Drive | 288 ms | 544 ms | 0.026 | 7 | 749 | |
| BG | 224 ms | 696 ms | 0.067 | 10 | 2,360 | |
| `/` (root address) | — | — | — | 6 | 606 | **stays on "Access not assigned"** (see H3) |

On most screens the LCP element is the **red owner-alert text**, which means the alert banners arrive late and push the page down (see H2).

### 1b. Phone, Slow 4G + CPU 4× (first visit)
| Page | FCP | LCP | CLS | Long tasks (count / total / longest) | Worst interaction |
|---|---|---|---|---|---|
| Login (Production, first visit) | 2,484 ms | 2,484 ms | 0.0013 | 0 | 32 ms |
| Login (Production, repeat visit, cached) | 488 ms | 488 ms | 0.0013 | 2 / 113 ms / 63 ms | 32 ms |
| Home | 1,608 ms | 2,344 ms | **0.263** | 5 / 344 ms / 94 ms | — |
| **Checking** | 1,580 ms | 2,656 ms | **0.266** | **13 / 14,498 ms / 3,806 ms** | **typing one letter: 4,088 ms** |
| Payments | 2,628 ms | **3,936 ms** | **0.147** | 2 / 265 ms / 179 ms | — |

### 1c. Moving between screens inside the app (CPU 4×, already signed in)
| Click | Rows visible after | Main-thread blocking after the click |
|---|---|---|
| → Payments | 0.24 s | 686 ms (longest 429 ms) |
| → Bills | 1.24 s | 589 ms (longest 219 ms) |
| → Challans | 0.27 s | 683 ms (longest 266 ms) |
| → **Checking** | 0.29 s | **4,974 ms (longest 2,345 ms)** |
| → Dashboard | 0.99 s | 467 ms (longest 301 ms) |
| → Govt Receipts | 0.64 s | 117 ms |

Good: moving between screens does **not** re-ask the shared calls (sign-in, sites, alerts). Only the screen's own data is fetched, and those calls run side by side. **No duplicate API call was found on any measured screen.**

### 1d. Interaction delay (INP, CPU 4×)
| Interaction | Delay | Rating |
|---|---|---|
| Home period chip (3M / 1Y) | 72 ms | good |
| Sidebar "Page dhoondhiye" typing | 88 ms | good |
| Payments kind chip | 216 ms | needs improvement |
| Checking: switch "All Pending" ↔ "2nd Opinion" | **3,848 ms** | poor |
| Checking: type one letter in search | **2,600 ms** (4,088 ms on the phone profile) | poor |
| Checking: change module filter | **2,128 ms** | poor |

### 1e. Server (MEASURED)
One person, localhost, 5 runs: sign-in check 4 ms · sites 6 ms · KPI pack 5 ms · payments page 9 ms · bills 13 ms · Checking list 59 ms · Current Status 44 ms · Company Insights 67 ms · bank book 40 ms · **Home showcase 139 ms (max 196)** · **Dues & Advance Book 141 ms (max 245)**.

Many people opening at the same second (Preview = 1 server worker):
| Screen | 1 person | 5 at once | 20 at once |
|---|---|---|---|
| Home (all its calls) | 222 ms | 1,264 ms | **5,776 ms** |
| Checking (all its calls) | 102 ms | 633 ms | 2,485 ms |

Database commands for one call: Home showcase ≈ **505** (Dues 392 + Insights 99 + Cash 14) · Checking list 54.

---

## 2. Core Web Vitals assessment (lab, MEASURED)
Targets: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1.
- **LCP:** good on desktop everywhere. On the phone profile: Home 2.34 s (just inside), Checking 2.66 s (needs improvement), **Payments 3.94 s (needs improvement)**, Production login first visit 2.48 s (right on the line). A repeat visit on Production is fast (0.49 s) because JS is cached for a year.
- **INP:** good on Home, sidebar and most clicks. **Poor on Checking (2.1–4.1 s)**. Payments chips need improvement (216 ms).
- **CLS:** good on desktop (≤ 0.067). **Poor on the phone profile: Home 0.263, Checking 0.266; Payments 0.147 needs improvement.** The cause is the same everywhere: banners and skeletons that change height after the data arrives.

---

## 3–5. Findings by risk

### ULTRA RISK

#### U1. Checking draws every waiting entry at once, and every filter or keystroke redraws all of them
- **What the user feels:** on a phone the Checking page freezes for seconds; typing in search, switching tabs or changing the module filter takes 2–4 seconds to respond. Pressing **Verify** can feel stuck.
- **Why it happens:**
  1. `CheckingPage.js` (line ~636) runs `filteredEntries.map(...)` over **every** waiting entry: 1,097 cards ≈ **47,004 DOM nodes** in ST7301.
  2. The search box (line ~581) updates state on every key. `useMemo` (lines 463–484) then filters all entries again and React rebuilds all cards inside the same key press.
  3. `GET /api/checking/pending` (`routers/transactions.py` lines 1104–1160) returns whole documents (only `line_items` removed): **1.53 MB raw / 128 KB gzip** for 1,097 entries. Fields the cards never show (attachments 110 KB, attendance arrays 46 KB, many ids) are included.
  4. The cap is 500 entries **per type**, and there are 7 classic types plus about 13 newer ones. A bigger company can reach several thousand cards (ESTIMATED 3–10× today's DOM). That can crash a low-memory phone.
- **What should happen:** the screen should only draw what fits plus a little more (about 30–60 cards), with "Load more" or a virtual list. Search should wait about 200 ms after the last key and never block typing. The list call should send only what the cards show.
- **Evidence (MEASURED):** 47,004 DOM nodes; phone profile: 13 long tasks totalling 14.5 s, longest 3.8 s, a key press took 4,088 ms, CLS 0.266; desktop 4× CPU: tab switch 3,848 ms, key press 2,600 ms, filter 2,128 ms.
- **Files:** `frontend/src/pages/CheckingPage.js` (list render ~636–700, filter memo 463–484, search input 581), `backend/routers/transactions.py` `get_pending_entries` / `_pending_module_entries` (1104–1180), `backend/checking_types.py` `pending`.
- **Fix (exact):** (a) Window the list with `react-window` (already installed, v2) or draw the first 50 cards and add a "Show 50 more" button. (b) Wrap the search text in `useDeferredValue` or a 200 ms debounce. (c) Project only the card fields in `_fetch_docs` and `checking_types.pending` (no, ref, date, amount, site, party, remarks, status, created_by, kind fields).
- **Must stay exactly the same:** oldest-first order, the 500 cap and the "616 waiting · 500 shown · 116 more" counts, the deep search past 500, the popup, the 30-second timer, and the Pass/Flag rules.
- **Expected benefit:** DOM below ~3,000 nodes; interactions below 200 ms; payload about 70–80% smaller (ESTIMATED).
- **How to prove it:** rerun `m_inp` (tab / key / filter at 4× CPU), the DOM node count, and the phone run in `m_preview_mobile.json`; compare counts and order with today's response for ST7301.
- **Risk of the fix:** medium. This is the most important daily workflow, so do it as its own pocket with full Checking regression tests.

### HIGH RISK

#### H1. Every Home open recomputes the whole Dues & Advance Book and the whole Company Insights
- **What the user feels:** the royal figures appear late. When many staff open Home at the same time (morning), every screen slows down: 5 people → 1.3 s, 20 people → 5.8 s for Home data on Preview.
- **Why it happens:** `backend/home_showcase.py` `figures()` calls `dues_book.book(...)` (the full book, **392 database commands**, ~141–204 ms) and `company_detailed_analysis(...)` (all 41 KPIs, **99 commands**) to show 4 numbers. The Dues book asks the database party by party (an N+1 pattern: `trade_ledger.trade_rows` runs 179 times). The cost grows with the number of parties and entries. The Dues & Advance Book page itself has the same cost.
- **What should happen:** a Home open should cost a few database commands. The 4 numbers should come from one light summary query each, or from a short per-company cache that the existing save fence (`report_versions`, already used by the bank book) clears on any related save. The Dues book should read all parties' rows in a few batched queries.
- **Evidence (MEASURED):** showcase 139 ms (max 196) for one user on Preview; ≈505 DB commands per call; concurrency 222 → 1,264 → 5,776 ms (1 → 5 → 20 users).
- **Files:** `backend/home_showcase.py`, `backend/dues_book.py`, `backend/trade_ledger.py`, `backend/party_ledger_rows.py`, `backend/routers/reports_simple.py` `company_detailed_analysis`.
- **Fix (exact):** batch the per-party reads in `dues_book` (`$in` over party ids, group in Python), and give `home_showcase` a 60-second per-company cache keyed by the `report_versions` revision (same pattern as `bank_read_cache.py`).
- **Expected benefit:** DB commands per Home open from ~505 to < 30; 20 people at once from 5.8 s to under 1 s (ESTIMATED).
- **How to prove it:** run `concurrency.py` (same 1/5/20 test) and the DB-command counter. The **numbers must match the pages exactly** (owner rule) for 5 companies before and after.
- **Risk of the fix:** medium. These are money figures, so prove "same numbers" first. A cache must never show stale money after a save.

#### H2. Alert banners arrive late and push the whole page down (layout shift)
- **What the user feels:** the page jumps just as the user is about to tap. A tap can land on the wrong row or button.
- **Why it happens:** `components/Layout.js` (lines 675–679) renders `CommandStatusBanner`, `TrackingAlert`, `HaazriAlert` and `OwnerAlertBanner` **above** the page content. Each one appears only after its own API answers (`/api/employee-tracking/summary`, `/api/labour-register/haazri-alert`, `/api/owner-alerts/summary`). Two red banners are about 120 px on desktop and taller on a phone, and everything below moves down. The Payments skeleton also has a different height from the real table.
- **What should happen:** the page should not move after it is drawn. Either keep the banners' space reserved at their last known height (the same trick already used for the low-stock card in Pocket D1), show them below the page header, or show them as a fixed overlay strip.
- **Evidence (MEASURED):** phone CLS Home 0.263, Checking 0.266, Payments 0.147 (source `page-skeleton`); desktop BG 0.067, Checking 0.06, Bills 0.059. The LCP element on most screens is `owner-red-alert-text`.
- **Files:** `frontend/src/components/Layout.js`, `components/alerts/OwnerAlertBanner.jsx`, `components/tracking/TrackingAlert.js`, the HaazriAlert component, `components/PageSkeleton.js`.
- **Fix:** reserve the space with a remembered height (localStorage, like `LowStockAlertCard.jsx`) and make skeleton heights match the real table header and toolbar.
- **How to prove it:** phone-profile CLS ≤ 0.1 on Home, Checking and Payments with the same alerts present.
- **Risk of the fix:** low to medium (visual only; alert colours and text stay the same).

#### H3. Opening the plain address `/` while signed in shows "Access not assigned" forever
- **Found while measuring.** Not a speed problem, but the first thing a returning user may see.
- **Why it happens:** `components/access/AccessBoundary.jsx` checks the page rule for `/` **before** the index route can redirect to `/dashboard`. `/` has no page rule (`services/pagePolicies.js`), so it renders "Access not assigned · unassigned · view" and never renders the redirect. It only auto-redirects for `/dashboard`.
- **What should happen:** `/` should open the Dashboard, or the first allowed screen for staff without the Dashboard.
- **Evidence (MEASURED):** on Preview, `/` stayed on `page-access-denied` for 6 s and never moved. The same code is in the Production bundle (`main.dfd7e10e.js` contains the same component). The issue has been in this code since at least 2026-11-21.
- **Fix:** in `AccessBoundary`, treat `pathname === '/'` like `/dashboard`: `Navigate` to `/dashboard` or the first allowed `HOME_PAGES` entry.
- **How to prove it:** open `/` as owner, checker and site supervisor; each lands on a screen they may open.
- **Risk of the fix:** low.

### RISKY (real cost, but the fix touches platform or infrastructure)

#### R1. Platform analytics scripts in Production cost as much JavaScript as the whole app shell
- **Why it happens:** Production's `index.html` (injected by the platform, not from the repo; its key differs from the repo's) loads PostHog `array.js` (**128 KB br / 396 KB raw**), `surveys.js` (**50 KB / 150 KB**) and `web-vitals` (7 KB / 27 KB) from `ap.emergent.sh` on every page. They are cached only 5 minutes (`max-age=300`). That is ~572 KB of extra JavaScript to parse on a phone; the app's own main bundle is 659 KB.
- **What should happen:** analytics should load only after the app is usable (on idle), without surveys and autocapture if they are not used. Money screens should not have click text auto-captured.
- **Evidence:** sizes and cache headers MEASURED; main-thread cost on a phone ESTIMATED (~300–600 ms on a mid-range Android).
- **Fix:** ask Emergent support whether production analytics, surveys and autocapture can be turned off or delayed. Do not edit the injected snippet yourself.
- **Risk of the fix:** may affect platform features (preview tools, error monitoring). Needs platform confirmation.

#### R2. Server capacity in Production is unknown; Preview runs one worker
- **Why it matters:** Preview runs `uvicorn --workers 1 --reload`. Measured queueing is linear (H1 table). If Production also runs one worker, every heavy call (Home showcase, Dues book, big reports, PDF export at 3.3 s) makes everyone wait.
- **What should happen:** Production should run several workers (or replicas) sized for the 2,000-user goal.
- **Evidence:** Preview MEASURED; Production NOT visible from code (needs the deployer's read-only check).
- **Fix:** verify the production worker / replica count. In-process caches (photo thumbs, bank-read cache) are already designed to be safe across workers (`report_versions` fence).
- **Risk of the fix:** infrastructure change, so only with owner approval.

#### R3. The Checking list sorts in memory because one index is missing
- **Why it happens:** `_fetch_docs` sorts by `created_at`, but payments, bills and challans only have `(company_id, checked_status, <date>)` indexes. MongoDB reads every waiting document of that type and sorts in memory (payments: 616 read to return 100 in the test).
- **What should happen:** an index on `(company_id, checked_status, created_at)` per type makes this read only what it returns.
- **Evidence:** MEASURED with `explain()`. The cost at scale (tens of thousands waiting) is ESTIMATED.
- **Fix:** add the three indexes (labour_register already has `lr_checking`).
- **Risk of the fix:** building an index on a large Production collection uses resources briefly, so do it in a quiet hour.

### MEDIUM RISK

#### M1. Home low-stock line downloads the whole low-stock report
- **Why it happens:** `components/home/LowStockAlertCard.jsx` calls `/api/inventory-reports/low-stock`, which returns the full report (**275 KB raw**) to show one sentence and a few chips. It also starts after the first Home calls.
- **What should happen:** ask only for the count and the top 5 low rows (a `summary=1` / `top=5` option on the same route, with the same rule).
- **Evidence:** MEASURED, 275 KB on every Home open.
- **Expected benefit:** ~270 KB less per Home open.
- **Verify:** same words and chips on Home; payload < 5 KB.
- **Risk of the fix:** low.

#### M2. List screens draw 100 full rows, and the Payments skeleton jumps
- **Why it happens:** Payments, Bills and Challans ask `limit=100`. Each row has many cells and chips (DOM 4.5–5.1k nodes; 116–184 KB raw / 8–17 KB gzip). Clicking a kind chip re-renders all rows (216 ms at 4× CPU). The skeleton has a different height (phone CLS 0.147).
- **What should happen:** chip clicks under 100 ms. Show 50 rows first, or memoise row components, and keep the skeleton the same height as the table.
- **Files:** `pages/PaymentsPage.js`, `pages/BillsPage.js`, `pages/ChallansPage.js`, `components/PageSkeleton.js`.
- **Risk of the fix:** low to medium (exports and CSV "current page" counts must stay correct).

#### M3. The static file server: no brotli, no ETag, and short cache on non-hashed files
- **Why it happens:** `frontend/scripts/static_server.mjs` gzips every response again on each request (level 6), offers no brotli, and sends no ETag/Last-Modified. `env-config.js`, `/home/*.webp` and the logo get `max-age=300`, so after 5 minutes they are downloaded again in full. `env-config.js` is a **blocking** script in `<head>`, so that becomes one extra round trip before anything paints. No CDN cache hit was seen (`cf-cache-status` missing; static TTFB 0.3–0.5 s).
- **What should happen:** pre-compressed `.br`/`.gz` files made at build time, ETag on everything, long cache for images with versioned names, and the tiny runtime config inlined into `index.html` at startup.
- **Expected benefit:** ~15% smaller JS transfer with brotli (ESTIMATED: main ~208 → ~175 KB) and one less blocking round trip on repeat visits.
- **Risk of the fix:** this server starts both Preview and Production, so it needs a careful pocket and a rollback plan.

#### M4. Five font families with 19 weights
- **Why it happens:** `public/index.html` loads Inter, Manrope, JetBrains Mono, Plus Jakarta Sans and Cormorant Garamond. Plus Jakarta and Cormorant are used only on Home (`components/home/homeTheme.js`). On the phone profile Home downloaded 6 font files (~197 KB).
- **What should happen:** load only the weights actually used; move Home-only fonts to Home; self-host the subsets.
- **Risk of the fix:** visual. Every heading and number must look the same, so compare screenshots.

#### M5. First visit on a slow phone is right at the LCP limit
- **Why it happens:** the main bundle (203 KB gzip) takes ~2.1 s to download on Slow 4G. It holds react-dom 180 KB, react-router 45 KB, axios 37 KB, sonner 34 KB, tailwind-merge 26 KB, App 28 KB, **LoginPage 27 KB + PIN screens + input-otp 9 KB (not needed by signed-in users)**, Layout 20 KB, Radix menus / scroll-area / dialog ~40 KB, and a `ScrollDebugBanner` (3.7 KB) in the production bundle.
- **What should happen:** keep the first visit LCP ≤ 2.5 s on Slow 4G. Lazy-load the Login/PIN code for people already signed in, and drop debug-only code from production.
- **Expected benefit:** ~10–15% smaller main bundle (ESTIMATED).
- **Risk of the fix:** the login screen is critical, so test sign-in, PIN creation and join-team again.

### LOW RISK

- **L1.** `sitepe-logo.png` is 28 KB (192×192 PNG) but shown at 44–48 px on Login and the loader. A ~3 KB WebP would do.
- **L2.** After sign-in, the app warms the code of 13 common screens (~340 KB gzip on desktop). It skips slow / data-saver networks and on Production happens once (cached for a year). It could also skip low-memory phones (`navigator.deviceMemory ≤ 2`).
- **L3. Preview only:** the gateway rewrites every response to `no-store` (JS, CSS, thumbnails). Preview is always a "first visit"; Production is not. This affects testing, not users.
- **L4.** The first view of each Drive or entry photo thumbnail takes ~1.2 s (the server fetches it from storage). A repeat is 0.13 s (server memory) and then 1 day in the browser on Production. Tiles already lazy-load and keep a fixed square (no jump).
- **L5.** Web fonts cause only tiny text shifts (CLS 0.0003–0.0013).
- **L6.** The heavy libraries (Excel 421 KB, PDF 406 KB, html2canvas 92 KB, charts 371 KB) load only when an export or chart is used. Correct; keep it that way.
- **L7 (correctness, already in backlog):** `/api/employee-tracking/summary` is asked for the **UTC** date (e.g. 28 Nov while it is already 29 Nov in India before 05:30). This is one of the known "13 UTC today places".

### Checked and fine (no action)
Indexed, paginated list queries (payments, bills, challans examine 100 to return 100) · screen-to-screen navigation re-uses the shell data · no duplicate API calls · API calls on a screen run in parallel · hashed JS/CSS cached 1 year on Production, HTML never cached · sign-in check starts while code downloads (early auth) · Home images have sizes, lazy loading, and the hero has high priority · photo tiles are lazy and fixed-size.

---

## 6. Expected benefits and how to validate (summary)
| Fix | Main metric | Today (MEASURED) | Target | Proof |
|---|---|---|---|---|
| U1 Checking list | INP on Checking, DOM | 2.1–4.1 s, 47,004 nodes | < 200 ms, < 3,000 | `m_inp` script + DOM count, same counts/order |
| H1 Home showcase / Dues | DB commands, 20-user Home | ~505 cmds, 5.8 s | < 30 cmds, < 1 s | `concurrency.py` + same figures on 5 companies |
| H2 Banners / skeleton | Phone CLS | 0.26 / 0.26 / 0.15 | ≤ 0.1 | phone-profile CLS script |
| H3 Root address | Lands on Dashboard | stuck on "Access not assigned" | Dashboard / first allowed screen | open `/` as 3 roles |
| R3 Index | docs examined | 616 for 100 | ≈ returned | `explain()` |
| M1 Low stock | Home payload | 275 KB | < 5 KB | network list |
| M3 Brotli / ETag | JS transfer, repeat round trips | 208 KB gz | ~175 KB br | curl headers + sizes |

Each fix is measured **before and after with the same profile, 3 runs, median**.

## 7. Prioritised plan (small isolated pockets, one at a time)
1. **H3** Root address → Dashboard (tiny, safe, big first impression).
2. **U1** Checking list: draw a window and debounce search (frontend only); then a slimmer list response (backend) as a separate pocket.
3. **H2** Reserve banner space and match skeleton heights.
4. **H1** Batch the Dues book reads, then the Home showcase cache, proving the same numbers first.
5. **M1** Low-stock summary for Home.
6. **R3** Checking indexes (quiet hour).
7. **M2** List-screen polish (chip clicks, skeleton).
8. **M3 / M4 / M5 / L1** Static server (brotli, ETag, cache), fonts, Login code split, logo.
9. **R1 / R2** Ask the platform about analytics scripts and the production worker count (read-only check first).

### Proposed performance budgets (CI can enforce some via `scripts/ci_budgets.mjs`)
- Phone lab (Slow 4G + 4× CPU): LCP ≤ 2.5 s, CLS ≤ 0.1, any interaction ≤ 200 ms.
- Main JS ≤ 210 KB gzip (today 208; the current CI budget of 300 KB is loose). No route chunk above 60 KB gzip except export / chart libraries.
- ≤ 3,000 DOM nodes on any screen.
- API: one screen's data p95 ≤ 300 ms for 1 user and ≤ 1 s for 20 at once; list calls ≤ 200 KB raw; ≤ 30 DB commands per call.

### Fixes that could break things (be careful)
- U1 (Checking counts, order, timer, deep search), H1 (money figures must be identical; a cache must never serve stale money), M3 (the same server starts Preview and Production), M4 (visual identity), R2/R3 (infrastructure and indexes on live data).
