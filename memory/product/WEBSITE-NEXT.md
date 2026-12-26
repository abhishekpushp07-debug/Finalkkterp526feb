# WEBSITE-NEXT — after the 21-JAWAB-5.6 answers (F-80, app side)

Checked live on 20 Dec 2026 (~10:13–10:25 UTC, guide 5.6.0, `21-JAWAB-5.6.md` read from the fresh guide ZIP), ST7301 Owner and WA2606 Owner, read-only GETs only.

## Resolved / confirmed
- **NC-24 · resolved** — `audit-book` › tile "Bank Book check" now opens `full.financial.bank-reconciliation` {date_from 2026-04-01, date_to 2026-12-20} → 200 (live). The other Audit Book bank opens (`audit-book.section` received in / out) → 200.
- **R-BUG-655 · confirmed** — `expense.summary` (All recorded history → 20 Dec 2026) › "Daily kharch" opens `register.daily-kharch` {date_from 1900-01-01, date_to 2026-12-20} → Daily kharch **3.0** = source 3.0; "P2 commission" opens `p2.commission-cost` (same dates) → Commission **7,290** = 7,290. The phone shows the period as "Shuru se – 20 Dec 2026" (never "1 Jan 1900"); params are sent unchanged.
- **P-57 · resolved** — `quick.sites.unchecked-control` blocks now note → tiles → table (live). Its tiles are all counts (no hero marker), drawn as the count chip row above the table; the table's hero column `total` leads each line.
- **P-56 · unchanged** (website's choice) — the app keeps ignoring position tones; meaning tones (rose = negative / alert) are kept.
- `company-insights.expenses` 200 · `company-insights.loans` 200 (live).
- Supplier advance (Owner ST7301): `expense.summary` › "Supplier advance — total me nahi …" **23 rows** (tile 1,90,453). The "exactly 30 days counts as 30+" change cannot be seen on ST7301 today: the oldest advance is 22 days.
- Check everything (job, read-only): ST7301 147 / 147 done in 31 s, WA2606 147 / 147 done in 6 s, both `ok: true`; the not-ok lines are all "nothing to compare". CROSS-REPORT (ST7301, refreshed): 54 shared figures, 11 differ — the same 11 as before, each explained earlier.

## New
- **NC-25 · a "from the start" target still says 1900** · priority: medium · **RESOLVED (live, 21 Dec, F-89)**: `register.daily-kharch` and `bank-book` now send `applied.period.text` "Shuru se – 21 Dec 2026" (kind / from / to unchanged, from 1900-01-01), and the app shows it as sent. Left over: `p2.commission-cost` still sends "1900-01-01 → 2026-12-21"; the app's 1900 guard shows "Shuru se – 21 Dec 2026" there (no 1900 on screen).
  - report A: `expense.summary` (period text "All recorded history → 2026-12-20") › opens with `date_from: "1900-01-01"`
  - report B: `register.daily-kharch` answers `applied.period.text` = "01 Jan 1900 to 20 Dec 2026"; `p2.commission-cost` answers "1900-01-01 → 2026-12-20"
  - figures: 3.0 = 3.0 · 7,290 = 7,290 (no figure differs) · difference: only the period words
  - dates: start → 20 Dec 2026 · live-confirmed: 20 Dec 2026
  - ask: when `date_from` is the 1900 marker, send the source's words ("All recorded history → 20 Dec 2026") in `applied.period.text`; the phone already shows "Shuru se – 20 Dec 2026" meanwhile
- **NC-26 · Lender Statements: Repaid sign differs between lines and tiles** (WA2606) · priority: low · **RESOLVED (live, 21 Dec, F-89)**: tile "Principal repaid" −8,960.00 (the app shows −₹8,960.00 in rose); "Interest paid" 0.00; note "Minus = paid off (reduces what you owe)…" shown.
  - report A: `lender-statements` table "Loans" › column `repaid` = −1,000.00 on `LOAN00001/2026-27` (its `check` says "Ties": 0 + 1,000 + (−1,000) = 0)
  - report B: same answer › tile "Principal repaid" = 8,960.00 (positive); "Closing owed" 26,072.39 = 0 + 35,000 − 8,960 + 32.39 (interest this month)
  - figures: line sign − vs tile sign + · difference: sign only
  - dates: 20 Dec 2026 · live-confirmed: 20 Dec 2026
  - ask: one sign for "repaid" in lines and tiles (or a note that lines show it as a minus and Closing owed includes this month's interest)
- Still pending from the website (21-JAWAB §9, guide 5.6.0e of 21 Dec): P-2, P-4, P-6, P-8, P-13.
- F-88 (21 Dec, live): no new website item. 21-JAWAB §8 / R-BUG-646 (hidden pins are kept only while they fit in 8): noted, nothing for the app to change.
