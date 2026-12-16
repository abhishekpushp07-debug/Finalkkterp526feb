# Phase 19 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 19 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `quick.suppliers.rate-compare` — Supplier Rate Compare: R-1…R-10
2. `quick.suppliers.unchecked` — Supplier Unchecked List: R-1…R-10
3. `quick.sites.money-snapshot` — Site Money Snapshot: R-1…R-10
4. `quick.sites.cost-split` — Site Cost Split: R-1…R-10
5. `quick.sites.material-summary` — Site Material Summary: R-1…R-10
6. `quick.sites.due-snapshot` — Site Due Snapshot: R-1…R-10
7. `quick.sites.unchecked-control` — Site Unchecked Control: R-1…R-10
8. `quick.people.party-summary` — Party Summary: R-1…R-10
9. `quick.people.transactions` — Party Transactions: R-1…R-10
10. `quick.people.staff-advance` — Staff Salary & Advance: R-1…R-10
11. `quick.people.labour-subcontract` — Labour / Subcontract Summary: R-1…R-10
12. `quick.people.lender-interest` — Lender & Interest: R-1…R-10
13. `quick.company.money-summary` — Company Money Summary: R-1…R-10
14. `quick.company.gross-profit` — Simple Gross Profit: R-1…R-10
15. `quick.company.net-profit` — Simple Net Profit: R-1…R-10
16. `quick.company.where-money-went` — Where Money Went: R-1…R-10
17. `quick.company.cashflow` — Cashflow Simple: R-1…R-10
18. `quick.company.detailed-analysis` — Detailed Company Analysis: R-1…R-10
19. `quick.payments.summary` — Payment Summary: R-1…R-10
20. `quick.payments.by-bank` — Payments by Bank: R-1…R-10
21. `quick.payments.by-party-type` — Payments by Party Type: R-1…R-10
22. `quick.payments.due-vs-paid` — Due vs Paid: R-1…R-10
23. `quick.payments.recent` — Recent Payments: R-1…R-10
24. `wp.S1-stock-vs-planned` — Stock vs Planned Requirement: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-580 [event] When `quick.suppliers.rate-compare` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-581 [event] When `quick.suppliers.unchecked` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-582 [event] When `quick.sites.money-snapshot` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-583 [event] When `quick.sites.cost-split` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-584 [event] When `quick.sites.material-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-585 [event] When `quick.sites.due-snapshot` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-586 [event] When `quick.sites.unchecked-control` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-587 [event] When `quick.people.party-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-588 [event] When `quick.people.transactions` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-589 [event] When `quick.people.staff-advance` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-590 [event] When `quick.people.labour-subcontract` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-591 [event] When `quick.people.lender-interest` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-592 [event] When `quick.company.money-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-593 [event] When `quick.company.gross-profit` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-594 [event] When `quick.company.net-profit` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-595 [event] When `quick.company.where-money-went` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-596 [event] When `quick.company.cashflow` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-597 [event] When `quick.company.detailed-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-598 [event] When `quick.payments.summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-599 [event] When `quick.payments.by-bank` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-600 [event] When `quick.payments.by-party-type` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-601 [event] When `quick.payments.due-vs-paid` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-602 [event] When `quick.payments.recent` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-603 [event] When `wp.S1-stock-vs-planned` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-604 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-145  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-146  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
