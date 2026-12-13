# Phase 11 — Report-by-report verification, part 1 of 10

Version: phase-11 · Programme: `/app/memory/product/verify/programme.md` (R-1…R-10 checklist, rules) · Pocket list: `/app/memory/product/verify/pockets.md` (Phase 11 table).

## Goal
Prove the first 24 reports end-to-end against the pipeline and the website, fixing only app bugs found, and record every result in `/app/mobile/REPORTS-CHECK.md`.

## Pockets
1. `current-status` — Current Status: R-1…R-10
2. `current-status.entries` — Current Status · entries behind a tab: R-1…R-10
3. `current-status.fdbg` — Current Status · FD / BG (sirf jaankari): R-1…R-10
4. `total-party-dues` — Total Party Dues: R-1…R-10
5. `total-party-dues.type` — Total Party Dues · one Individual type: R-1…R-10
6. `total-party-dues.party` — Total Party Dues · one Individual: R-1…R-10
7. `company-insights` — Company Insights: R-1…R-10
8. `company-insights.kpi` — Company Insights · card detail: R-1…R-10
9. `company-insights.drill` — Company Insights · card popup (27 cards): R-1…R-10
10. `company-insights.suppliers` — Concurrent Supplier Report: R-1…R-10
11. `company-insights.parties` — Concurrent Party (Except Suppliers): R-1…R-10
12. `company-insights.site-suppliers` — Concurrent Site Report: R-1…R-10
13. `company-insights.site-parties` — Concurrent Party Report (Site-wise): R-1…R-10
14. `company-insights.loans` — Loan Aggregate Report: R-1…R-10
15. `company-insights.expenses` — Aggregate All Expense: R-1…R-10
16. `universal-report` — Universal Report (paanchon books): R-1…R-10
17. `dues-advance-book` — Dues & Advance Book: R-1…R-10
18. `bank-book` — Bank Book: R-1…R-10
19. `loan-interest` — Loan & Interest: R-1…R-10
20. `site-cost` — Site Cost: R-1…R-10
21. `cash-day-book` — Cash Day Book: R-1…R-10
22. `audit-book` — Audit (CA): R-1…R-10
23. `dues-advance-book.type` — Dues & Advance Book · one Individual type: R-1…R-10
24. `dues-advance-book.party` — Dues & Advance Book · one Individual: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows for all 24, screenshots index, list of app fixes (each its own pocket), website findings added to pending.md

## Functional requirements
- REQ-222 [event] When `current-status` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-223 [event] When `current-status.entries` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-224 [event] When `current-status.fdbg` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-225 [event] When `total-party-dues` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-226 [event] When `total-party-dues.type` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-227 [event] When `total-party-dues.party` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-228 [event] When `company-insights` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-229 [event] When `company-insights.kpi` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-230 [event] When `company-insights.drill` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-231 [event] When `company-insights.suppliers` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-232 [event] When `company-insights.parties` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-233 [event] When `company-insights.site-suppliers` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-234 [event] When `company-insights.site-parties` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-235 [event] When `company-insights.loans` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-236 [event] When `company-insights.expenses` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-237 [event] When `universal-report` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-238 [event] When `dues-advance-book` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-239 [event] When `bank-book` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-240 [event] When `loan-interest` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-241 [event] When `site-cost` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-242 [event] When `cash-day-book` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-243 [event] When `audit-book` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-244 [event] When `dues-advance-book.type` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-245 [event] When `dues-advance-book.party` is opened with default filters, the system shall show every value equal to the pipeline JSON formatted by its kind.
- REQ-246 [always] The system shall keep every Phase 1–10 behaviour unchanged except for fixes of bugs found here.

## Quality requirements
```
Q-43  Tag: Parity.Values
      Scale: on-screen values (24 reports, first page, default filters) differing from pipeline JSON + kind format
      Meter: automated full compare script
      Must: 0
      Plan: 0
Q-44  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run (or marked N/A with reason) for the 24 reports
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 %
```
