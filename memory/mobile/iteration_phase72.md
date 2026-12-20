# Iteration Phase 72 — Sites / Projects / Stock reports one by one (offline; preview asleep, /version 404)

## What was done
- Review: `scripts/p72/review72.py` → `REPORTS-REVIEW.md` › Sites / Projects / Stock, 31/31 rows. Page hero owner-first: yes 5 · partly 15 · no 10 · n/a 1. 22 weak card heroes in 17 reports → WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 72) + page-hero ask (inventory reports open with "total positions"; Site Performance has no profit tile).
- Sense checks (test-side only): `scripts/p72/sense72.py` (Phase 70 totals / flows; Phase 71 row / tile machinery with group-72 specs: revenue − expense = profit, recognised + other income = total revenue, material flows (7 in / 4 out), reconciliation, cost kinds, money movement, transfers, due split; margin = profit / revenue; implausible margins → info) + `scripts/p72/cross72.py` (stock value in 10 places, in / out / purchased / consumed, total cost and parts, per-site expense across 5 reports incl. Current Status, per-site closing stock across 3). 133 pass / 8 fail / 4 skip / 2 info → NC-11…NC-14 (all likely by design, website text quoted) + 2 info (−25,877.4 % margin; 0 % on no revenue) in WEBSITE-FINAL.
- `scripts/p72/list72.py` (group screen list for pictures, any group). Pictures `reports-check/review72/` 31 × light + dark.
- Shared-renderer fix: `src/report/TableParts.tsx` HeadLine — a table name over 22 letters takes the whole line (flexBasis 100 %); line count unchanged (178).

## Deferred / blocked
- Live (record.py refresh incl. summary-dashboard + 8 choice-first; Phase 70–72 sense checks live; which NC hold live) — /version 404.
- 4 long source tables skipped for the sum check (600–700 of 797–2,227 lines recorded).
