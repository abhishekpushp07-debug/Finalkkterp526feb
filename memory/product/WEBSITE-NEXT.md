# WEBSITE-NEXT — after the 20 Dec answers (Phase 78, app side)

Checked on the website's 20 Dec answers (ST7301 Owner; snapshot refreshed live at the start of Phase 78 — the preview went to sleep, /version 404, mid-phase).
All 23 old NC items are resolved (4) or explained (19) — see WEBSITE-FINAL "Answered by the website, 20 Dec". New items:

- **NC-24 · Audit Book "Bank book" tile opens Bank Book without a bank** · priority: medium
  - report A: `audit-book` › tile 5 (block 0, tile 4) `open` = {report: `bank-book`, params: {date_from: 2026-04-01, date_to: 2026-12-20}}
  - report B: `bank-book` needs `bank` (required filter) → the phone shows its "choose a bank" card, no figures
  - figures: — (no answer) · difference: the open lacks the required `bank`
  - dates: 1 Apr – 20 Dec 2026 · live-confirmed: 20 Dec 2026 (snapshot answer of that day)
  - ask: send `bank` in the open (or open `full.financial.bank-reconciliation`)
- **P-56 (still open) · tile tones are a position rotation** · priority: low — 20 Dec answers still give tiles navy, teal, blue, green, purple, rose, gold, slate by position (e.g. expense.summary); the app ignores the rotation and colours only negatives / non-rotation tones
- **P-57 (still open) · `quick.sites.unchecked-control` tiles after the table** · priority: low
- Not checked (website asleep): `company-insights.expenses`, `company-insights.loans` answered 404 at 20 Dec ~14:40 IST together with /version 404 — re-ask when awake; WA2606 Check everything not re-run live.
