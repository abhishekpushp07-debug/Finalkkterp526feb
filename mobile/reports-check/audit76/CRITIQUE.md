# Phase 76 design critique — 30 screenshots (snapshot answers, 390 × 844)

Shots: `after/light/*.jpg`, `after/dark/*.jpg` (and `before/…` from the Phase 75 renderer), made by `scripts/p76/shots76.mjs`.
Reviewer: vision model (analyze-image tool), one call per screenshot, the anchored rubric below, presentation only
(the website's numbers, signs, words and order are fixed and not judged).

## Rubric (0–10 each, overall = mean)
- **H Hierarchy** — 10: one hero figure clearly larger (≥ 1.5×) than all others and first; 5: all figures alike.
- **C Colour meaning** — 10: accents only on meaningful items (negative in red tone, warnings), the rest neutral; 4: assorted colours with no meaning.
- **D Density** — 10: cards hug their content, counts compact; 5: tall cards with empty space, counts in big cards.
- **A Alignment** — 10: one grid, figures level per row; 5: ragged.
- **T Typography** — 10: clear 3–4 step scale, sentence-case labels, readable dates; 5: flat scale, lowercase / ISO text.
- **K Consistency** — 10: one spacing and radius scale, same card styles; 5: mixed.
(Tab screens: H = clear focal point; C = colour only for status / negative / brand action.)

## Scores
| Screen | Light | Dark |
|---|---|---|
| Bank book (a bank) | 7.10 (before 6.75: H 5 → 10, C 4 → 4) | 8.50 |
| Party Summary | 9.17 | 8.70 |
| Site Performance | 7.83 | 8.00 |
| Total Party Dues | 7.83 | 7.50 |
| Current Status | 8.50 | 7.67 |
| Payments Register | 9.00 | 8.50 |
| Cash Flow | 9.67 | 8.33 |
| Staff Ledger Summary | 8.00 | 7.67 |
| Credit Analysis | 7.50 | 8.17 |
| Company Insights | 7.33 | 8.00 |

| App screen (light) | Score |
|---|---|
| Home | 7.83 |
| Bill | 7.67 |
| Payment | 7.92 |
| Checking | 7.50 |
| All Reports | 7.83 |
| Story (Ledgers) | 8.17 |
| Settings | 7.57 |
| + sheet | 7.17 |
| Filter panel | 7.50 |
| Facts sheet | 7.50 |

**30 shots: every one ≥ 7 (lowest 7.10), median 7.83, mean 7.99, 7 at ≥ 8.5.** Must (≥ 7 each) met; Plan (median ≥ 8.5) **not met**.

## What the reviews said and what changed (iterations)
1. Phase 75 → 76: equal tiles (H 5) → full-width 38 px hero; counts in big tiles (D) → compact chip row; rotation colours (C 4) → accents only by meaning; lowercase labels / ISO dates (T) → capital first letter, "1 Jan – 20 Dec 2026".
2. "Lone count hero is empty" (Site Performance H 5) → a block without money has no hero; its count is a chip (7.67 → 7.83 light, 8.0 dark).
3. "Negative sign / colour" (Bank book) → a negative hero gets the rose glass background; only a negative figure is rose (a website rose / green / gold stays on the edge only).
4. "Cards not hugging content" → no minimum tile height, 12 / 16 padding, figures level at the foot of each row, long table titles one step smaller.

## What still holds the score down (honest)
- **C on Total Party Dues, Current Status, Bank book**: the website sends real, non-rotation tones (green "Recognised Income", rose "Total Expense", gold "TDS") — kept as the website's meaning (REQ-1182); the reviewer reads them as decoration. Website could confirm (WEBSITE-FINAL P-56).
- **Tab screens ~7.5–7.9**: not touched in this phase (presentation of the shared report renderer only); reviewer notes "typography scale", "spacing".
- The reviewer is a fast vision model: the same unchanged image scored 7.1–7.8 across calls; scores are a guide, not a measurement.
