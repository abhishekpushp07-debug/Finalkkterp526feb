# Phase 14 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 14 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `stock-ledger` — Stock Ledger: R-1…R-10
2. `register.other-expenses` — Other Expenses (Total Expense): R-1…R-10
3. `register.roznamcha` — Roznamcha Register: R-1…R-10
4. `register.salary-payments` — Salary Payments Register: R-1…R-10
5. `register.p2-deals` — P2 Deals Register: R-1…R-10
6. `register.loans` — Loans Register: R-1…R-10
7. `register.fd-bg` — FD & BG Register: R-1…R-10
8. `register.inventory-transactions` — Inventory Transactions Register: R-1…R-10
9. `expense.summary` — Total Expense Summary: R-1…R-10
10. `expense.by-site` — Site-wise Comparison: R-1…R-10
11. `expense.by-category` — Category Breakdown: R-1…R-10
12. `expense.monthly-trend` — Monthly Trend: R-1…R-10
13. `expense.cash-vs-accrual` — Cash vs Accrual Split: R-1…R-10
14. `expense.top-expenses` — Top Expenses: R-1…R-10
15. `expense.by-party` — Party-wise Expense: R-1…R-10
16. `expense.checking-status` — Verification Status: R-1…R-10
17. `expense.daily` — Daily Report: R-1…R-10
18. `inventory.valuation` — Stock Valuation: R-1…R-10
19. `inventory.movement` — Stock Movement: R-1…R-10
20. `inventory.low-stock` — Low Stock Alert: R-1…R-10
21. `inventory.by-item` — Item-wise Summary: R-1…R-10
22. `inventory.by-site` — Site-wise Distribution: R-1…R-10
23. `inventory.rate-history` — Rate History: R-1…R-10
24. `inventory.supplier-purchase` — Supplier Purchase: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-430 [event] When `stock-ledger` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-431 [event] When `register.other-expenses` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-432 [event] When `register.roznamcha` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-433 [event] When `register.salary-payments` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-434 [event] When `register.p2-deals` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-435 [event] When `register.loans` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-436 [event] When `register.fd-bg` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-437 [event] When `register.inventory-transactions` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-438 [event] When `expense.summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-439 [event] When `expense.by-site` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-440 [event] When `expense.by-category` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-441 [event] When `expense.monthly-trend` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-442 [event] When `expense.cash-vs-accrual` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-443 [event] When `expense.top-expenses` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-444 [event] When `expense.by-party` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-445 [event] When `expense.checking-status` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-446 [event] When `expense.daily` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-447 [event] When `inventory.valuation` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-448 [event] When `inventory.movement` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-449 [event] When `inventory.low-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-450 [event] When `inventory.by-item` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-451 [event] When `inventory.by-site` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-452 [event] When `inventory.rate-history` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-453 [event] When `inventory.supplier-purchase` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-454 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-107  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-108  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
