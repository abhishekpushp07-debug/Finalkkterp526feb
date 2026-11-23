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
