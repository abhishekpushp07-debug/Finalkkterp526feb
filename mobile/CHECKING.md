# CHECKING.md: Phase 55 (Checking dashboard deep pass, offline)

Run on 2026-12-16 with the preview website asleep. The answers are the recorded `.snapshot` (ST7301 Owner / Checker /
Supervisor, TE3200) plus labelled fixtures. Nothing was sent to the website, and every decision was intercepted.

- **Script:** `scripts/checking/deep.mjs` (rig `scripts/checking/rig55.mjs`). It has six groups: `list`, `filters`,
  `sheet`, `roles`, `states`, `looks`. Results go to `/tmp/checking55-<group>.json`.
- **Result:** 74 checks, 74 pass after two app fixes (F-55-1, F-55-2). 0 figure / rule / flow changes.

## Fixtures (each labelled `_fixture` in the answer)

| Fixture | Why | Built from |
|---|---|---|
| Header count asks (`limit=1&status=…`) | not recorded | the recorded page-1 answer's `total` for the same view |
| Page 3 of All Pending | not recorded; the guide sample would point `next` back to 2 | the recorded page 2 shape with `entries: []`, `next: null` |
| Site-filtered list | not recorded | recorded page 1 cut to that site's rows |
| `/open` with `can_decide: true` and a 3 s clock (sheet group only) | to drive the decision bar | the recorded entry |
| 2 photos | the recorded photo lists are empty | the recorded photo file |
| Decision answers: ok, `ok:false` errors, `wait`, 409, 423, no answer | never real writes | the guide §13 shapes |
| TE3200 2nd Opinion | not recorded | recorded TE3200 total = 0 |

## Surface × state matrix

| Surface | Normal (recorded) | Empty | Slow | Error / refused | Roles | Light/Dark · 360/390 · reduce motion |
|---|---|---|---|---|---|---|
| Home strip + tab badge | strip 4,455 = badge = `/checking?limit=1` ✓ | TE3200 shows 0 ✓ | — | Supervisor: no strip (403) ✓ | ✓ | ✓ |
| Header (total, view label, counts line) | 3,362 All Pending; "All Pending 3,362 · 2nd Opinion 77" ✓; rule header = unchecked ✓ | — | blank until the answer ✓ | — | ✓ | no clipped total ✓ |
| View tabs (All Pending / 2nd Opinion) | 2nd Opinion 77, label, flag reason + flagged by ✓ | TE3200 both views: calm lines ✓ | — | — | — | ✓ |
| Type chips | 32 chips = website counts ✓; each of 29 modules: total, type caption, first cards ✓ | — | — | — | — | ✓ |
| Filters (sites / dates) | rows = catalog filters ✓; 7 of 7 site choices ✓; Apply → list + both counts ask `sites=` ✓; pill shows 1 ✓ | — | sites row waits (skeleton) ✓ | — | — | — |
| Search | debounced: one ask ✓; result = website ✓; clear → full list ✓ | — | — | — | — | — |
| List cards | number, amount, status, party, site/date, by, Can decide = website (page 1 + every module) ✓ | — | 0 cards and no error while waiting ✓ | — | Can decide marks: Owner 0, Checker 6 of 6 ✓ | no sideways overflow, no clipped amount ✓ |
| Long list paging | page 2 asked once at the end ✓; rows appended, no duplicate keys ✓; `next: null` stops ✓ | — | footer loader | page error line + Try again (code, `checking-more-error`) | — | — |
| Entry sheet: facts | every website label ✓; money facts in ₹ Indian ✓; amount = card ✓ | — | loading card ✓ | `entry-sheet-error` (code) | — | ✓ shots |
| Entry sheet: photos | count line + 2 thumbs ✓; viewer opens at the tapped photo ✓ | strip hidden without photos | — | expired thumb re-asks (code) | — | — |
| Entry sheet: history | one card per website edit ✓ | — | — | — | — | — |
| Decision ring | Check closed while counting (no confirm box) ✓; opens at 0 ✓; `wait:true` restarts ✓ | — | — | — | — | — |
| Check / Flag / Reject | confirm No sends nothing ✓; Yes sends `{status: checked, confirmed: true}` + key ✓; toast = website message, list re-read ✓; reason needed ✓; `{status: flagged, reason}` ✓; `errors[]` in website words ✓ | — | — | 409 → website line, sheet stays, no resend ✓; 423 → same key again, then ok ✓ | Owner own entry: no bar ✓; Checker: bar ✓; Supervisor: no Checking ✓ | — |
| Idempotency | no answer ×3 → "Internet nahi hai" + Dobara bhejo ✓; resend uses the same key ✓ | — | — | — | — | — |
| Offline | "Internet nahi hai"; Check / Flag / Reject shut ✓ (**F-55-1**); back online → open ✓ | — | — | — | — | — |
| Checking list states | — | TE3200: "No unchecked entries pending verification." ✓ | skeleton then list ✓ | 500 with website line → that line + Try again ✓ (**F-55-2**); bare 502 → app line ✓; no answer → "Internet nahi hai" ✓; Try again → list ✓; 403 → website line, no Try again, tabs hidden ✓ | — | — |
| a11y | every control on the list and sheet has a name ✓; sheet targets ≥ 32 px ✓ | — | — | — | — | — |

Shots (snapshot data): `reports-check/p55/checking-{light,dark}-{360,390}.png` and
`reports-check/p55/sheet-{light,dark}-{360,390}.png`. The 360-wide runs were done with reduce motion on.

## Fixes

- **F-55-1:** `src/ui/Press.tsx`. On web, a shut Flag / Reject (offline or while sending) was not marked
  `aria-disabled`: react-native-web's Pressable writes it only from `disabled`. `Press` now also passes
  `disabled={state?.disabled}`; its callers already passed no `onPress` when shut, so behaviour is the same.
  - Before: `decision-flag:null`. After: `decision-flag:true`.
- **F-55-2:** `src/door.ts`. A 5xx that carried the website's own `detail` showed the app's "This report could not be
  read" instead. The website's line now shows; a bare 5xx (no detail, HTML) keeps the app's line. Unit test in
  `tests/unit/door.test.ts`.
  - Before: "This report could not be read". After: "Checking is being updated (fixture)".

## Observations (no change)

- **Pagination guard:** with an answer whose `next` does not move forward (only the guide sample does this), the list
  asks page 2 → 3 → 2 again. Rows stay de-duplicated. The website's `next` always moves forward, so the app was not
  changed.
- **W-33 (website):** `other_income` entries send every fact as `kind: "text"`, including dates, amounts and
  timestamps (`2026-12-13T18:32:11.979555+00:00`). The app shows them as sent; bills send `date` / `money2` /
  `datetime`.

## Pockets

| # | Pocket | Status |
|---|---|---|
| 1 | Inventory | the matrix above |
| 2 | Header counts | done |
| 3 | View tabs | done |
| 4 | Type chips | done |
| 5 | Filters | done |
| 6 | Search | done |
| 7 | List cards (all modules) | done (29 modules) |
| 8 | Long-list paging | done |
| 9 | Entry sheet facts | done |
| 10 | Photos | done (fixture) |
| 11 | History | done |
| 12 | Decision ring | done |
| 13 | Check + confirm + idempotency key | done (intercepted) |
| 14 | Flag / Reject reason | done |
| 15 | No answer → same key | done |
| 16 | 409 | done |
| 17 | `ok:false` / `wait` / 423 | done |
| 18 | Roles | done (recorded `can_decide`) |
| 19 | Badge vs strip vs header rule | done |
| 20 | Empty | done (TE3200 recorded) |
| 21 | Slow / error | done |
| 22 | Light / Dark · 360 / 390 · reduce motion | done |
| 23 | a11y labels | done |
| 24 | Offline | done, F-55-1 |
| 25 | Docs + regression | this file; offline suite + unit tests green |

## Live pending

- A real `/open` review clock and a real decision round trip (Checker on a test entry), when the preview wakes:
  Phase 24.
- Real photos on an unchecked entry (the recorded lists have none).
- The site / date filtered answers and page 3+ (not recorded).
- The saved checks already listed as live-only: `p23-checking-decision-intercepts-offline-photos`,
  `p23-checking-ring-check-flag-own`, `p23-checking-list-switch-chips-paging`.

## Phase 25: the live items, on the preview website (2026-12-17, guide 5.4.1)

Only reads from here. No Check / Flag / Reject reached the website: the one decision check answers its own POSTs, and the decision itself stays a Phase 24 item. Opening an entry in the app starts the website's own 30-second review clock (`POST …/open`), as the app always does; that is no entry data.

- **API side:** `scripts/verify/checking25.py` → `/tmp/p25/checking25.json`. 33 / 33 PASS.
  - **Header:** the strip / badge source `/checking?limit=1` is 4,455, the sum of `types[]`. All Pending (unchecked) is 3,360 and 2nd Opinion (flagged) 79.
  - **Type chips:** 32 chip counts, each equal to its own type total. All Pending per type stops at 500 for Bills and Payments (website, **W-39**).
  - **Filters:** 7 sites, each with rows inside the site. Date range 01 Apr – 17 Dec: 3,358 rows, dates inside. Site + range: 165.
  - **Search:** "L4786713" answers 1,675.
  - **Paging:** pages 1–5 (page 3+ was live pending in Phase 55), 125 entries, 0 repeated, `next` always forward.
  - **Entry sheet:** 12 modules, read by `GET /checking/{module}/{id}`. Every fact has a label and a kind.
  - **Photos:** the photos list answers 200, or 400 for salary slips / salary TDS deposits, which the app hides (website, **W-40**). One real photo on a Kiraya entry.
  - **Roles:** the Checker sees 3,359 entries and can decide 25 of 25 on page 1. The Owner can decide 0 (his own entries). The Site Supervisor gets 403 with the website's line, so the strip is hidden.
  - **Errors:** `status=x` → 400 with the line. `page=0` and `limit=500` now answer 200 (info, W-39); the app never sends them.
- **App side, live:** `scripts/offline-checks/live.mjs` → `/tmp/p25/chk_live2.json`. 5 / 5 PASS.
  - `p23-checking-list-switch-chips-paging`: badge = strip = list total; 2nd Opinion; chips; paging.
  - `p4-checking-filters-owner-checker`.
  - `p8-smoke-checking-filter-404`.
  - `p37-live-roles-checker`.
  - `p23-checking-decision-intercepts-offline-photos`: `ok:false`, `wait`, no answer → same key, offline shut, photo strip. Every decision POST was answered by the check itself.
- **Still live pending:** none of the Phase 55 list except the real decision round trip, which Phase 24 already did. Real photos were seen live: 1 on a Kiraya entry.
