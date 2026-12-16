# Phase 12 — Report-by-report verification, part 2 of 10

Version: phase-12 · Programme: `/app/memory/product/verify/programme.md` (R-1…R-10 checklist, rules) · Pocket list: `/app/memory/product/verify/pockets.md` (Phase 12 table) · Harness: `/app/mobile/scripts/verify/` (built in Phase 11).

## Goal
Prove the next 24 reports end-to-end against the pipeline and the website, fixing only app bugs found (each its own pocket), and record every result in `/app/mobile/REPORTS-CHECK.md`. Runs on top of the Phase 26 sign-in and Phase 28 Flux look; the preview test website is https://construction-books-5--6d50sbnr.preview.emergentagent.com.

## Pockets
1. `cash-day-book.site` — Cash Day Book · one site: R-1…R-10
2. `audit-book.section` — Audit (CA) · one section: R-1…R-10
3. `audit-book.master` — CA Master Book: R-1…R-10
4. `ledger` — Individual ledger (har type): R-1…R-10
5. `lender-statements` — Lender Statements (monthly): R-1…R-10
6. `lender-statements.loan` — Lender Statement · one loan: R-1…R-10
7. `p2.deal-summary` — P2 Deal Summary: R-1…R-10
8. `p2.pending` — P2 Pending (Outstanding): R-1…R-10
9. `p2.receipts` — P2 Receipts Register: R-1…R-10
10. `p2.commission-cost` — P2 Commission Cost: R-1…R-10
11. `p2.party-statement` — P2 Party Statement: R-1…R-10
12. `pc.register` — PC Register: R-1…R-10
13. `pc.site-wise` — Site-wise PC: R-1…R-10
14. `pc.officer-wise` — Officer-wise PC: R-1…R-10
15. `pc.summary` — PC Summary: R-1…R-10
16. `pc.group` — PC · one site / officer: R-1…R-10
17. `subcontract.report` — Subcontract Report: R-1…R-10
18. `subcontract.cards` — Subcontract cards: R-1…R-10
19. `subcontract.contractor` — Subcontract Report · one subcontractor: R-1…R-10
20. `real-stock-status` — Real Stock Status: R-1…R-10
21. `work-programme` — Work Programme: R-1…R-10
22. `tds-register` — TDS Register: R-1…R-10
23. `salary-tds-pending` — Salary TDS — Govt ko dena baaki: R-1…R-10
24. `tax-summary` — Tax Summary (GST + TDS): R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows for all 24, screenshots index, list of app fixes (each its own pocket), website findings added to pending.md

## Functional requirements
- REQ-320 [event] When `cash-day-book.site` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-321 [event] When `audit-book.section` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-322 [event] When `audit-book.master` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-323 [event] When `ledger` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-324 [event] When `lender-statements` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-325 [event] When `lender-statements.loan` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-326 [event] When `p2.deal-summary` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-327 [event] When `p2.pending` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-328 [event] When `p2.receipts` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-329 [event] When `p2.commission-cost` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-330 [event] When `p2.party-statement` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-331 [event] When `pc.register` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-332 [event] When `pc.site-wise` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-333 [event] When `pc.officer-wise` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-334 [event] When `pc.summary` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-335 [event] When `pc.group` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-336 [event] When `subcontract.report` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-337 [event] When `subcontract.cards` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-338 [event] When `subcontract.contractor` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-339 [event] When `real-stock-status` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-340 [event] When `work-programme` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-341 [event] When `tds-register` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-342 [event] When `salary-tds-pending` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-343 [event] When `tax-summary` is opened with default filters (or through its parent for a level), the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-344 [always] The system shall keep every Phase 1–11, 26–28 behaviour unchanged except for fixes of bugs found here.

## Quality requirements
```
Q-80  Tag: Parity.Values
      Scale: on-screen values (24 reports, all auto-paged rows, default filters) differing from pipeline JSON + kind format
      Meter: scripts/verify harness full compare
      Must: 0
      Plan: 0
Q-81  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run (or marked N/A with reason) for the 24 reports
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 %
```
