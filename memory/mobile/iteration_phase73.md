# Iteration Phase 73 — Labour / Salary / Wallet / Kharch / P2 / Govt reports one by one (offline; preview asleep, /version 404)

## What was done
- Review: `scripts/p73/review73.py` (from review72) → `REPORTS-REVIEW.md` › Labour / Salary / Wallet / Kharch / P2 / Govt, 48/48 rows. Page hero owner-first: yes 26 · partly 20 · no 1 · n/a 1. 36 weak card heroes in 29 reports → WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 73) + page-hero ask.
- Sense checks (test-side only): `scripts/p73/sense73.py` (Phase 70 totals / flows; Phase 71 machinery with group-73 specs: the Staff Salary & Advance formulas as stated, payslip net / residual, CTC, TDS lines, wallet, kharcha splits, P2, PC, roznamcha) + `scripts/p73/cross73.py` (salary due / paid / gross / CTC / advance / TDS, total cost in 9 reports, P2, govt, wallets; per staff across 4 reports, per wallet across 2). 156 pass / 24 fail / 11 skip / 4 info → NC-15…NC-22 + 3 info.
- Pictures `reports-check/review73/` 48 × light + dark (`scripts/p72/list72.py 73` + `scripts/p70/shot70.mjs`); probe 0 / 0 / 0.
- App code: no change (no new presentation issue in this group).

## Deferred / blocked
- Live (record.py refresh incl. summary-dashboard + 8 choice-first; Phase 70–73 sense checks live; which NC-1…22 hold) — /version 404.

## Live part (preview woke ~08:40 UTC 19 Dec)
- Snapshot refreshed read-only: `record.py owner-core` (FORCE) + `owner-deep` (FORCE, SINCE) + summary-dashboard (default, period=year, /check) + quick.people.transactions?party_types=supplier + p2.party-statement. The 8 choice-first reports use their first valid choice.
- A recorder crash (json.dump of the manifest while lanes added answers) truncated manifest.json. I rebuilt it from the answer files with the new `scripts/offline-checks/remanifest.py`; `record.py save()` now dumps a copy atomically (tmp + os.replace). Backup of the old snapshot: /tmp/p73/snapshot-before.
- Phase 70–73 sense checks re-run live: NC-1…22 all hold (NC-15 now 65,403.00); new NC-23 (challans to bill, same end date).
- Tester check p68-dark-long-figures pins the 17 Dec figure 3,90,77,572.55 (live is 3,90,77,575.55). I restored only the 2 full.operations.checking-status answers (default, period=fy) from the 17 Dec backup. The live copies are kept in /tmp/p73/live-kept. The check was not edited.
- Phones [] and pins [] (GET only) for ST7301 / WA2606 / TE3200.
- Fix: remanifest.py now keeps the newest answer when two files share a path (catalog-5.5.0.json had hijacked /catalog → pins vanished, check69 JRN-1044 failed). Re-ran everything after the fix.
- register.daily-kharch default also kept at 17 Dec (check67 REQ-1009 needs an empty day).
- Final: check65 72,314/0 differ; order69 dev[] over[]; offline 83/0; check67 14/14, check68 8/8, check69 6/6; phones [] pins [].
