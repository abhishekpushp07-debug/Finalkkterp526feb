# RIGHTS.md: Phase 22 (roles and rights)

Run on 2026-12-16. The API part ran live (guide 5.2.0). The preview website then slept (404), so the app part ran
first in snapshot mode on that day's recorded answers. When the website woke again (guide 5.3.0), the app part was
**re-run live** with the same results. No writes were made (0 blocked attempts). Tokens were reused; app sign-ins
were spaced out.

**Result: 0 leaks or mismatches attributable to the app (Q-820).** No app fix was needed. One website finding: W-31.

## Role matrix (what the website gives, live)

From `scripts/verify/rights_more.py` → `/tmp/verify/rights_more.json`.

| Company / role | Catalog reports | Naye lines | Universal options | Sites list | Masters see / add / change | Checking `can_decide` (12 Owner entries asked) |
|---|---|---|---|---|---|---|
| ST7301 Owner | 94 | 25 | 200 (5 books) | 7 | 17 / 17 / 16 | own-entries rule: 10 false, 1 true, 1 400 |
| ST7301 Checker | 15 | 7 | 403 | 403 | 0 / 0 / 0 | 11 true, 1 400 |
| ST7301 Site Supervisor | 0 | 0 | 403 | 1 (only his site) | 9 / 0 / 0 | 403 on every entry |
| WA2606 Owner | 94 | 25 | 200 (5) | 2 | 17 / 17 / 16 | — |
| TE3200 Owner (single owner) | 94 | 25 | 200 (5) | 1 | 17 / 17 / 16 | — |

**Forced GET of every catalog report** (`scripts/verify/rights_api.py` with all 94 ids, live):
- **Site Supervisor:** 94 of 94 answer 403 "This report is not in your access."
- **Checker:** 79 answer 403 with the same line, and 13 of the 15 in its catalog answer 200 with the Owner's blocks. The
  other two:
  - `wallet-ledger` answers 400: the Owner's wallet is not in the Checker's list. The app shows that line.
  - `register.salary` answers 200 without the "Salary payments" table (W-31).

## App follows the rights (`scripts/verify/rights_app.py` → `/tmp/verify/rights_app.json`)

Run in snapshot mode, then live after the website woke. Both runs gave the same results.

| Check | Owner | Checker | Site Supervisor |
|---|---|---|---|
| Home grid / other books targets outside the catalog | 0 | 0 | 0 |
| Naye shown iff the catalog has Naye lines | shown ✓ | shown ✓ | not shown ✓ |
| Universal maker (`books-open`) iff options answer 200 | shown ✓ | hidden ✓ | hidden ✓ |
| Masters list = masters with `can.see` | 17 ✓ | none, "none" line ✓ | 9 ✓ |
| "+ add" on a master iff `can.add` (every master the role sees) | 17 / 17 ✓ | — | 0 of 9 ✓ |
| Plus sheet = masters with `can.add` | ✓ | none ✓ | none ✓ |
| A report outside the catalog opened by address | (all 94 in catalog) | website line "This report is not in your access." ✓ | same ✓ |
| Rights taken away mid-session (next answer 403, intercepted) | the app shows the website's line ✓ | — | — |

0 page errors and 0 writes. Screens: `reports-check/p22-<role>-last.png`.

## Pockets

| # | Pocket | Status |
|---|---|---|
| 1 | Catalog / home / naye / stories / grid per role | done (API and app live) |
| 2 | Forced GET of every non-catalog report per role → 403 line | done (live: 94 Supervisor + 79 Checker; app line live) |
| 3 | Checking: Checker decides; Owner own-entries rule; Supervisor none | done (live `can_decide` per role). The app shows the decision bar iff `can_decide && !read_only` (EntrySheet). |
| 4 | Decision ring rights per module (intercepted writes) | `can_decide` was checked across other_income, challans and bills (live). The ring needs the website's POST `/open` review session, which is a write → **live pending** |
| 5 | Masters view / add / edit / status rights per role (17) | done |
| 6 | Plus sheet offers only allowed masters | done |
| 7 | Universal options per role | done (live: Owner 200, Checker and Supervisor 403; the app hides the maker) |
| 8 | Files per role | Only the Owner's catalog has file blocks; the file reads in Phase 21 were company-scoped. Role-scoped file asks: **live pending** |
| 9 | Filter options per role (sites limited) | done (live: sites list Owner 7, Supervisor 1, Checker 403) |
| 10 | Supervisor "only his sites" | done: 1 site (W-17 still holds as recorded earlier) |
| 11 | Rights change mid-session | done (intercepted 403 followed) |
| 12 | Custom role | none in the test companies (recorded) |
| 13 | Join user pending / rejected lines | covered by the offline suite's rejected-join fixture (`p26-*` checks, green) |
| 14 | TE3200 single owner | done |
| 15 | WA2606 roles | Owner done. WK Checker has no PIN listed for app testing, so no PIN was guessed → **live pending** (W-31) |
| 16 | This matrix | done |
| 21 | Re-run | the app part ran on the snapshot, then live |
| 22 | Website findings | W-31 |
| 23 | Docs | done |
| 24 | Unit tests for rights gating | Not added. The gating is inline filters on the website's `can` / `can_decide` flags; a unit test would need a refactor. The same rules are checked above for every master and role. |
| 25 | Wrap-up | phones `[]` and sign-out: see PARITY.md, Wrap-up |
