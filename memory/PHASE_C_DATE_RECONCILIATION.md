# Phase C1 — frozen date correction plan (2026-10-25)

Scope PREVIEW JO2026 only, exact IDs from clean_story/manifest.json. No reset,
new financial transactions, altered expected money, or production writes.

## Defect and expectation, before correction
The conversion endpoint previously had NO way to supply a financial bill date:
all conversions used runtime UTC today. A04/A10 fixtures therefore posted in
October, contrary to the already-frozen January story. All-time ledgers passing
did not establish January correctness. Adding an explicit invoice/due-date
dialog and optional validated API body preserves no-body legacy clients.

## Authorized story correction protocol
1. Record original real GET outputs, source/checking/audit IDs and before-period
   ledger/list/summary evidence. Preserve original manifest records, don't rewrite
   historical outputs. Fail on unexpected source IDs, amounts, party/site or dates.
2. As actual Meera9000000202 (not owner), use existing PUT /api/bills/{id} for ONLY:
   - A04_cement_bill: bill_date2026-01-04, amount48380; same A02 source.
   - A10_steel_bill: bill_date2026-01-08, amount70000; same A09 source.
   Preserve all business fields and line values from original record. If no
   due_date existed, native flag may fill new bill_date; don't invent terms.
3. These edits must reset checking. Actual Iqbal9000000203 opens both bills via
   normal /api/checking/bills/{id}/open, waits actual30seconds, verifies via normal
   verify API. No clock bypass/token impersonation/owner fallback. Stop if denied.
4. Save separate correction evidence with old/new date, actor, audit, source ID,
   and explicit allowed audit/checking metadata changes. Setup opt-in, idempotent;
   normal verifier performs zero writes. Do not rerun full story setup.

## Frozen checks
- January lists contain SAME A04/A10 IDs datedJan04/Jan08; October excludes both.
- January billed amount moves UP118380, October DOWN118380, siteA and company
  summary cross-checks; source challan receipt dates/IDs and physical stock unchanged.
- January Suresh48380−10000advance−20000payment=18380; Farida70000+36000−30000=76000.
  February opening balances equal January closing. All-time dues remain identical.
- Bank Jan565600/Feb528100/Mar528100 unchanged (no cash payment changed).
- CementA50/B15/value26000, steel1450/value106000, sand200/value20000 unchanged.
- Converted bills retain one original source each and Iqbal checked identity;
  no duplicate receipt stock or new company. Actor-specific source checks for
  Ravi/Iqbal/Mohan/Nisha and actual Dev read/export evidence required.
- Verify export dates/totals against API values, not just a200 or row count.

## Separate conversion regression probes
Use existing diagnostic tenant XX0000 (or isolated test company), NEVER JO2026
or LO2600 for negative/concurrency/UI probes. New dated conversion should honor
explicit date/due date, reject malformed/invalid dates and due-before-bill,
preserve no-body today fallback, stock quantity/value and source linkage. Repeat
conversion must not create a second bill. Simultaneous-conversion atomicity is
not certified by a sequential retry test; retain as an open hardening item.