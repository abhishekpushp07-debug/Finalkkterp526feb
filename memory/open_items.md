# Open items needing the owner's decision

## Leftover synthetic test rows in the PREVIEW database (not production)
- When: Phase 2 speed work, first run of tests/speed/parity_site_profit.py (it stopped half way on a unique-index error).
- What: 1,318 made-up rows under company_id `parity-a4fd135a-d492-4498-9238-3c5f4e6b3ada`
  (bills 700, govt_receipts 260, other_income 160, fd_income 160, payments 24, sites 14) in database `test_database`.
- Effect: none on any company. There is no company row and no user for that id, and every screen reads by company.
- Not deleted by the agent: a hard delete needs the owner's explicit yes. Ask before removing.
- The script was changed afterwards: it no longer writes to or deletes from the app database.

## Speed-probe test challans in PREVIEW company ST7301 (throwaway test company)
- When: Phase 2/3 speed work, `tests/speed/seq_write.py` (measures the database round trips of one save).
- What: 2 challans with company challan no "SPD-<time>" (CH00009, CH00010 of 2026-27) + their stock rows. Made through the normal API.
- Not deleted: hard delete needs the owner's yes.

## Photo-archive test leftovers in PREVIEW (pocket 14, 2026-11-28)
- ST7301: 1 TEST original "TEST p14 brk kK2 brk65b412.png" still in the archive bucket although its row says "deleted for ever" (the independent tester's first break suite bent the row by hand); a few made-up file rows "TEST p14 brk orphan / emg / drv …" with no stored file, marked deleted.
- NI0901: 5 old removed files "TEST_iter240…jpg" whose bytes are not in storage.
- Effect: none on any entry or real photo. Read by `backend/tests/tools/p14_storage_check.py` (reads only).
- Not deleted: no clean-up deletion without the owner's yes.

- 2026-12-07 test fixture drift (NOT app bugs, seen in Pocket 2 regression): BILL00228 2nd-opinion fixture is now final Rejected (iter364 'flagged' + iter365 checking-status fail); BILL00127 now unchecked (test_p10_iter296); /checking/pending returns 502 vs 500 cap (iter315); bank-book test IndexError for a bank without today's lines (iter307). Need owner/fixture decision before touching.

## 2026-12-07 Same UTC-date pattern outside loans (not changed; one small pocket each if owner sees it)
- date.today() / UTC today in: bank_book_report.py:70, receipt_lifecycle.py:14, equipment_sources.py:27-29, opening_settlements.py:26, wp_sources.py:22,
  routers/kpi.py::_date_today, routers/dashboard.py::_date_today, routers/company_insights.py:852. Between 00:00–05:30 IST these may treat "today" as yesterday.
