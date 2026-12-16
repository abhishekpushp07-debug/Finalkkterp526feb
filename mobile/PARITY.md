# PARITY.md: Phase 23 (the same figure on every screen)

Run on 2026-12-16. The website slept (404) partway through and woke again. The final runs below are **live** on the
preview website, which by then answered **guide 5.3.0**; the app accepts it under D-41 (newer minor). No writes were
made. The app never calculates: every comparison is website number against what the app shows.

**Result: 0 figure mismatches left on screen (Q-830).** One app bug was found and fixed: F-23-1. One website finding:
W-32.

## Figure inventory (pocket 1)

| Figure | Surfaces | Source |
|---|---|---|
| Checking pending | Home strip, tab badge, Checking header, Checking counts line | `/checking?limit=1` total; `status=unchecked` / `flagged` totals |
| Report tiles | report screen at Light / Dark and 390 / 360 wide; the tile that opens another report | `/reports/<id>` `tiles` |
| Report period | report header (Frame sub) | `applied.period.text` |
| Level / table totals | report tables and level rows | the website's own `/check` (sums = totals) |
| Names | Home grid, Naye cards, All Reports search, report header | catalog `name` / answer `report.name` |

Home grid tiles, story cards and Naye cards show **names only, no figures**.

## Results

| # | Check | Result |
|---|---|---|
| 2 | Home strip vs tab badge vs Checking header | strip **4,455** = badge **4,455** = website total 4455. The header shows **All Pending 3,362** = website `status=unchecked` 3362, and "2nd Opinion 77". This is the known rule (All Pending = unchecked; strip = server total). ✓ |
| 3, 4, 9, 10 | Home tile / story card / Naye card / search result vs report | names only. Catalog name = answer name for all 94; Naye names = catalog names: 0 differences (live) ✓ |
| 5 | Report total vs level rows | the website's `/check`: 0 not ok (ST7301 Owner 1,389 checks, Checker 40, WA2606 1,357, TE3200 732) ✓ |
| 6, 7 | Book chapter / Universal estimate vs outline | Making a book is a POST (a write) → **live pending**. Audit (CA) book tiles are covered in the tile rows below. |
| 8 | Drill / Dikhao figures | 24 drill tiles: 20 values reappear in the report they open; 4 differ **on the website** (W-32). 185 shared tile labels across report views: 165 equal; the other 20 are different scopes by design (site vs staff expenses, recent vs all payments, payables vs receivables), except the cash-flow "Opening" split (W-32). |
| 11 | Light vs Dark same values | 6 reports, 160 tile values: identical strings ✓ |
| 12 | 360 vs 390 wide: no truncation hiding digits | **F-23-1 found and fixed**: before, 8 values were clipped at 360 wide (e.g. "₹1,37,44,957...."); after, 0 ✓ |
| 13 | Format same kind everywhere | 0 values break the Indian money pattern. All number formatting goes through `src/format.ts` (no `toFixed` / `toLocaleString` elsewhere) ✓ |
| 14 | Date labels same | report header = website `period.text` for 6 of 6 ✓ |
| 15 | Negative / credit display | `-₹96,15,567.77`, `-₹95,88,837.77` same on every look ✓ |
| 24 | Unit tests | `tests/unit/parity.test.ts`: float noise rounding, minus before ₹, shared count format, pct one decimal, dates ✓ |

Tile values are checked against the website's own value (digits for money with 2 decimals; pct with 1 decimal per
REQ-66). Every website tile was found on screen: current-status 31, company-insights 67, total-party-dues 5,
expense.summary 12, register.payments 15, audit-book 6. Before the check scrolled, virtualised blocks below the fold
were simply not mounted yet, which looked like missing tiles; that was a harness issue, not an app one.

## F-23-1: long tile figure cut off on the web preview at 360 wide

- **Cause:** `Txt fit` relies on `adjustsFontSizeToFit`, which react-native-web ignores. A long figure at 360 wide
  got ellipsis: "₹1,37,44,957...." (Salary earned, Current Status) and ₹1,22,25,917.77 / ₹1,85,26,054.02 on Company
  Insights and Total Party Dues.
- **Fix** (`src/ui/Txt.tsx` only): on web, a `fit` text measures itself and shrinks its font to the same 0.6 floor
  until the whole figure fits. Phones keep the native fit. Nothing else changes.
- **Evidence:** before, clipped `light-360` = 8 values; after, 0. `reports-check/p23-clip-360-after.png` shows
  "₹1,37,44,957.58" at 16.4 px instead of 17 px. Light/Dark/width strings stay the same.

## Pockets

1–15 done as above, except 6 and 7 (**live pending**: making a book is a write). 16 is this table. 17 is F-23-1;
18–20 had no other fixes. 21 re-run done (snapshot first, then live). 22: W-32. 23: docs. 24: unit tests. 25: wrap-up
below.

## Wrap-up (all three phases)

- **phones:** `GET /api/owner-app-links` → ST7301 `phones: []`, WA2606 `phones: []`, TE3200 `phones: []`.
- **Sign-in:** every app session signed out at the end of its script. The saved website tokens were deleted.
- **Suites:** tsc 0 · jest 9 suites / 98 tests passed · offline suite PASS 70 FAIL 0 (live-only 25) of 95 · eslint
  clean on changed files.
- **Scripts:** `scripts/verify/separation*.py`, `rights_more.py`, `rights_app.py`, `parity_api.py`, `parity_app.py`.
  Results are in `/tmp/verify/*.json`, and every answer was recorded into `.snapshot`.
