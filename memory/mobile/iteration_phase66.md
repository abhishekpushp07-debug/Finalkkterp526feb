# Iteration Phase 66: every tap answers; every website `open` kind; no invented links (offline, preview asleep)

## App
- `src/report/route.ts` (new): `targetOf(open, listed)` returns one of report (+ params as sent; ledger views are reports), entry (`/entries/…` path), checking (`{checking:{module,id}}` or a `/checking/` path → `/entries/<module>/<id>`), master (`{master:{key,id}}`) or unknown. Also `opensHere`, `openCount` and `NOT_ON_PHONE` ("Yeh rasta abhi phone par nahi hai").
- `src/report/drill.ts`: `useMakeDrill(depth, listed)` routes every kind. An unknown kind shows a toast and stays. Callers: ReportScreen (listed) and entry.tsx (default).
- Tiles / Rows: a chevron and a tap-drill only when `opensHere`. Otherwise a tap opens the facts sheet, and so does a long press on any card. `openFacts(title, facts, drill)` lets sheet link lines navigate.
- Rows now all glow on press (`glow={16}`). Press feedback is about 81 ms on web; RN-web's `delayPressIn` is 50 ms by default.
- `anatomy.ts`:
  - `Fact` has `open` and `tech`.
  - The card's own open is the first line, "Aage" (website title, or "Kholo").
  - Ids are fields with an `_id(s)` key or a uuid value. They sort last and are marked tech.
- `FactsSheet.tsx`:
  - each line is an `Item`: a link line with a chevron when it has an open, and a long press copies its value ("Copy ho gaya");
  - a collapsed `Technical (n)` section (`facts-sheet-technical`).
- `src/report/OpenCount.tsx` (new): "N cards open aage" (`report-open-count`) in the ReportBody Top.
- No existing file grew. The lint count is the same (2 old errors).

## Test side
- `scripts/verify/anatomy65.py`: `opens_here`, the link and tech ordering, and `open` / `tab` on cards. `check65.py` opens the Technical section before reading the sheet.
- `scripts/verify/check66.py`: 100 drills (PER=12), traced to the open (report + exact params minus paging, or the entry path), and Back to the same card ± 80 px. Taps on cards without a drill must open the sheet and make no report or entry request.
- `scripts/verify/check66b.py`: a fixture with all 5 kinds on a card, a chip (tab tile), a row and a facts-sheet field (21 checks).
- `scripts/verify/check65b.py`: adds JRN-984 (site-filtered drill).
- `scripts/verify/tap66.py`: press-to-feedback time over 20 taps.
- `scripts/p66/needs_open.py`: the WEBSITE-FINAL "needs open target" section, with catalogue-name suggestions (≥ 2 shared words, main reports only). Its compact source is `reports-check/audit64/needs-open.json`.
- WEBSITE-FINAL has a new section "open shapes and params (Phase 66)": P66-1 (the Current Status site filter is not in the opens), P66-2 (confirm the master / checking shapes), P66-3 (page-path-only opens).

## Known
- `p59-nav-safety` (tester check) still fails by design since Phase 65: a tap opens the facts sheet over the back button. It is left alone.
- Live parts are pending: the preview is asleep (404).
