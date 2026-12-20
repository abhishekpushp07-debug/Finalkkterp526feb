# Iteration Phase 71 — Bills / Payments / Parties reports one by one (offline; preview asleep, /version 404)

## What was done
- Review: `scripts/p71/review71.py` (reuses `scripts/p70/review70.py`) → `REPORTS-REVIEW.md` › Bills / Payments / Parties, 38/38 rows. Owner reads the page hero first: yes 18 · partly 8 · no 8 · n/a 4. 46 weak card heroes in 22 reports → WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 71) + page-hero ask (position reports, registers' Count first, Party Summary).
- Sense checks (test-side only): `scripts/p71/sense71.py` (Phase 70 totals / flows + bill − paid − TDS / retention = due on rows, totals and tiles; "difference equals another shown figure" hint) + `scripts/p71/cross71.py` (net paid across 8 places, bills, payables, retention / TDS, per bank, per party payments, per party dues net (TPD › Supplier, Party Transactions, ledgers, Credit Analysis −net) and gross (Party Summary, Money Summary, Credit Analysis we owe)). 148 pass / 10 fail / 13 skip / 6 info → NC-7…NC-10 (+3 info) in WEBSITE-FINAL; NC-8 and NC-9 are marked likely / maybe by design with the website's note quoted.
- Shared-renderer fixes:
  - `src/report/tileFit.ts` `tileRows`: a sentence tile (kind text over 24 letters) gets its own full-width row and wraps whole (size 0 = no fit); figures pair up in order. Tiles uses `wide`.
  - `src/ui/HeadTitle.tsx`: width estimate 0.56 → 0.6 em ("Recent Payments" was cut by 2 px).
- Website asks P71-1 (count tiles sent as money2) and P71-2 (send basis sentences as facts).
- `scripts/p70/shot70.mjs` takes LIST / DIR / SHOTS env; pictures in `reports-check/review71/` (38 × light + dark).
- Units: `tests/unit/p71.test.ts` (4), p70 test floor case changed to a long number (a long text is now prose).

## Deferred / blocked
- Live (record.py refresh incl. summary-dashboard + 8 choice-first; Phase 70 + 71 sense checks live; which NC hold live) — /version 404.
- Per-party gross payables compare is partial (600 of 797 lines recorded) → info until live.
