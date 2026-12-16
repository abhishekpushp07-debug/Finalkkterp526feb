# STATES.md: Phase 36 (error, empty and slow states, offline)

Run on 2026-12-16, website asleep. Answers come from `.snapshot`; every non-200 state is a labelled fixture in
`scripts/states/states.mjs` (groups `door`, `lock`, `paging`, `empty`, `books`, `version` → `/tmp/states36-<group>.json`,
shots in `reports-check/p36/`). Rule REQ-820: the website's own line first; the app's line only when the website
sent none. The guide's own words are kept where the guide gives them (05-APP-RULES §4: 423/503 "Thodi der me
dobara", "Internet nahi hai", 429 shows nothing).

**Result:** 34 fixture checks across the six groups, all passing, plus the Checking states in CHECKING.md. Three app
fixes: F-36-1, F-36-2, and F-55-2 (carried over from Phase 55). One addition asked by the pockets: P5 auto-retry and
P6 slow line.

## Inventory: every status line (pockets 1, 2)

| Answer | What the person sees | Line from | Try again | Check |
|---|---|---|---|---|
| 401 | Darshan; nothing else | — | — | `lock` P15, and `paging` 401 mid-scroll ✓ |
| 403 `Unlinked` | Darshan; device key forgotten | — | — | unit `door.test.ts` |
| 403 | the website's `detail` | website | no | `door` ✓, Checking 403 ✓ |
| 400 / 404 / 409 with `detail` | the website's `detail` | website | yes | `door` ✓ |
| 404 / 405 without `detail` | "This report could not be read" | app (fallback) | yes | `door` ✓ |
| 5xx with `detail` | the website's `detail` (**F-55-2**) | website | yes | `door` ✓, unit ✓ |
| 5xx bare (HTML) | "This report could not be read" | app | yes | Checking 502 ✓, unit ✓ |
| 423 | asked again silently after 2 s, 3 times; then "Thodi der me dobara" | guide | yes | `door` (4 asks) ✓; once then OK ✓ |
| 429 + Retry-After ≤ 30 s | waited silently, then continues | — | — | unit |
| 429 + Retry-After > 30 s | nothing shown; that address is not asked again until then | guide | — | `door` (1 ask, no line) ✓ |
| 451 | Darshan; token + memory cleared, device key kept | — | — | `lock` P17 ✓; saved check `p7-offline-451-dark-shots` |
| 503 | retried after 2 + 4 + 8 s, then the website's detail (or "Thodi der me dobara") | website / guide | yes | `door` (4 asks) ✓ |
| no answer / offline | "Internet nahi hai" | guide | yes | `door` ✓ |
| no answer for 20 s (REQ-213 reads; saves 25 s) | "Internet nahi hai" | guide | yes | `door` (20 s) ✓ |

## Pockets

| # | Pocket | Result |
|---|---|---|
| 1 | Inventory | table above |
| 2 | Website words kept; app line only when empty | done. **F-55-2** (5xx detail). **F-36-2:** a failed book job / book file with no `error` showed an empty card / nothing; it now shows the app's line (`app/(shell)/book/[id]/index.tsx`, `src/books/BookFile.tsx`) |
| 3 | 409 read retry (W-25): Try again keeps scroll | done (`paging`): line under the table, the button reads Try again, the scroll stays at 9000 px |
| 4 | 423 on paged tables | done: waited, asked again, rows added, no jump |
| 5 | Offline line + auto-retry when back | done: "Internet nahi hai" + Try again. When the phone is back online, `Problem` asks once by itself. Only the offline line does this, never refusals (`src/ui/Problem.tsx`) |
| 6 | Slow (> 3 s) skeleton then a line | done: "Thoda waqt lag raha hai…" under the skeleton after 3 s. Its space is kept, so nothing jumps. On the report, Home and Checking skeletons (`src/ui/SlowLine.tsx`) |
| 7 | Timeout line + retry | done: the door's limit is **20 s** for reads (REQ-213), not 30 s; measured 20 s |
| 8 | TE3200 empty company | Home has no error; Current Status is drawn from its recorded answer; Checking has calm empty lines in both views (CHECKING.md). The masters rows for TE3200 are not recorded → **live pending** |
| 9 | Supervisor with no reports | Home has no error; All Reports shows "Aapke liye abhi koi report nahi" |
| 10 | Checker with nothing pending | header 0, calm empty line (fixture) |
| 11 | Report with 0 rows | headings still drawn, no error card (fixture) |
| 12 | Level with no rows | same table drawing as 11; levels come from the same blocks. A recorded empty level → **live pending** |
| 13 | Files not ready | book 404 "no longer kept" shows the website's line. The file-level 409 "not ready" → saved check `p6-prepare-outline-chapter-files` (live only) |
| 14 | Book prepare failed | done: the website's error, or the app's line (F-36-2). 429 → saved check `p6-prepare-429-and-again` |
| 15 | Session expired mid-scroll | done: 401 on the next page → Darshan |
| 16 | Version mismatch screen | there is no such screen, and the guide defines none. 5.3.0 → Settings shows "Guide 5.3.0" + info dot (D-41); 6.0.0 → no dot, app keeps working (owner decision whether a major needs a screen). **F-36-1** found here |
| 17 | Emergency lock | done: 451 → Darshan |
| 18 | Sign-in errors | saved checks, green offline: `p26-signin-quickpin-signout`, `p26-join-intercepted-pending-rejected` (rejected 403 line), `p26-fresh-hold-welcome-sheet`, `link-and-open-pin` (live only) |
| 19 | Masters refuse | saved checks: `p7-checker-no-master-rights` (green), `p7-item-409-then-status-fresh` / `p7-item-add-resend-change-409-band` (live only) |
| 20 | Fixture tests | `scripts/states/states.mjs`: door 15, lock 2, paging 4, empty 8, books 3, version 2 = 34 |
| 21 | This file | — |
| 22, 23 | Fix pockets | F-36-1, F-36-2 |
| 24 | Regression | offline suite + unit tests green |
| 25 | Wrap-up | release check below |

## F-36-1: a shell read could stay "loading" forever (`src/door.ts`)

- **Cause:** identical GETs share one request (REQ-215). When a screen unmounted and mounted again in the same moment,
  the new caller joined the shared read that had just been aborted. It got the aborted read's empty answer and never
  asked again.
- **Seen on:** Settings showed the app's "Guide 5.2.0" instead of the website's 5.3.0, because `/version` was never
  re-read. Catalog, the Checking count and Universal options went through the same aborted reads.
- **Fix:** an aborted shared read is not joined; the new caller gets its own read.
- **Evidence:**
  - Unit test in `tests/unit/door.test.ts`: it fails without the fix and passes with it.
  - Probe: the `/version` request is asked again; Settings reads "Guide 5.3.0".

## Live pending

- TE3200 masters rows, an empty level and a "file not ready" 409: not recorded.
- Real 423 / 429 / 503 from the website (all fixture here).
- The saved checks listed as live only in OFFLINE-SUITE.md.

## Release check (JRN-821)
`scripts/release_check.sh`: Live base present, preview host absent. Release JS 3,340,711 B (+1,185 B over Phase 35,
mostly the slow line and the auto-retry); assets 3,879,480 B (unchanged).
