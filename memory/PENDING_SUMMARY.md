# SitePe — Pending reports & features (deep summary, 2026-11-14)

## A. Speed work (DONE, preview pe ready)
- Backend: login/me, access guards, bill/payment/challan save paths parallel (asyncio.gather). Internal in-process cache (`cache.py`, `bank_read_cache.py`) — no Redis.
- Frontend: xlsx/jspdf lazy (`utils/exportLibs.js`), duplicate GET dedupe (`managedAxios.js`), 423 busy-read auto retry (`busyReadRetry.js`), mobile blur/shadow light.
- Measured 2026-11-14 (preview, FU1750): desktop pages 0.78–1.12s, mobile (4G+4x CPU throttle) 1.19–1.45s, login→dashboard 1.44s desktop / 1.55s mobile, JS on login 182 KB. Evidence `test_reports/perf/final_fork.json`.
- Challan save: unknown party now 404 "Party not found" (earlier an orphan challan could save). 40/40 perf+regression tests pass.
- Production note: agar live pe abhi bhi slow lage → MongoDB Atlas region pod se alag ho sakta hai (har query pe extra round-trip).

## B. Reports — 15 batch plan (175 reports) status
| Batch | Area | Reports | Status |
|---|---|---:|---|
| 1 | Individual ledgers (Q02, V38, Q12, S03 + /ledgers 5 party types) | 4 | DONE (iter 187–196) |
| 2 | Compiled totals (suppliers/sites/materials/staff) | 19 | Current Status popups + Suppliers DONE (Q01, L01, V37, V39, V40, Q14, Q03, V48, supplier part of V41/L06/F11). Pending: Sites Q06, E02 → Materials Q08, N04, N05, I23 → Staff Q11, Q13 + staff/loan/receipt/P2 parts of V41/L06/F11 |
| 3 | Site cards + site cost/due/profit | 8 | Pending: Q07, Q09, Q10, J25, J26, J27, L02, R03 |
| 4 | Site transfers | 13 | Pending: T01–T10, I17, N10, D09 |
| 5 | P2 deals | 6 | Pending: P01–P05, D10 |
| 6 | Wallets / fund transfers | 2 | Pending: Z01, Z02 |
| 7 | Salary / payroll / CTC | 10 | Pending: S01, S02, S04–S07, CTC01–03, D07 |
| 8 | Roznamcha / site cash | 4 | Pending: Z03, Z04, Z05, D06 |
| 9 | Stock / consumption / valuation | 19 | Pending: N01–N03, N06–N09, I13, I14, I16, I18–I22, I24, D13, Q04, V46 |
| 10 | Bills/challans/GRN/payment registers | 17 | Pending: Q22–Q26, F02, F03, I15, D01, D02, D04, V42, L03, L04, L09, O49, O59 |
| 11 | Govt receipts / other income / tax | 5 | Pending: F04, F09, F12, D03, D08 (Other Income delete fix is a dependency) |
| 12 | Banks / loans / FD / BG | 13 | Pending: Q15, F10, D11, D12, G01–G06, R01, R02, L07 |
| 13 | Company expenses / profit / cash flow | 20 | Pending: Q16–Q21, F01, F05–F07, D05, E01, E03–E09, L05 |
| 14 | Work programme / budget / progress | 19 | Pending: J28–J36, WPS1–5, WPT1–2, WPM1–3 |
| 15 | Audit / checking / admin controls | 16 | Pending: Q05, V43–V45, V47, O50–O58, O60, L08 |
Total: 175. Fully closed = Batch1 (4) + Batch2 supplier part. Older work on many later reports exists (partial proofs) but each still needs its own batch sign-off.

## C. Features left / to be tested (parked till after Batch15 unless user says)
1. Government & Bank party-type ledgers on `/ledgers` (generic path, unverified).
2. Attachment uploads (bill photos/proofs) — storage key not configured, INACTIVE.
3. Site cards traced to source entries (extra source view; numbers checked in Batch3).
4. One-click monthly lender interest statement per loan.
5. Other Income dated reversal instead of physical delete (P0 dependency for Batch11).
6. Backups off-server — INACTIVE.
7. 2000 simultaneous users capacity — NOT certified (needs external load test path).

## D. Wrong / clutter features (remove only with user approval) — `/app/plan/wrong_features_list.md`
Old salary screen `/salary/old`, old loan API `/api/loans`, Other Income hard delete, Seed Center, CI Pipeline in app, old reports page, 7 report menus, site picker showing out-of-scope names, Backup menu while inactive.
