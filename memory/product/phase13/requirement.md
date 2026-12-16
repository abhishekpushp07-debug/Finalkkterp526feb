# Phase 13 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 13 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `employee-tracking` — Employee Tracking · Roz ki report: R-1…R-10
2. `employee-tracking.team` — Employee Tracking · Sab employees: R-1…R-10
3. `employee-tracking.weekly` — Employee Tracking · Monday report: R-1…R-10
4. `employee-tracking.me` — Employee Tracking · Mera samay: R-1…R-10
5. `employee-tracking.score` — Employee Tracking · Mahine ka score: R-1…R-10
6. `employee-tracking.person` — Employee Tracking · one employee (Roz ki report): R-1…R-10
7. `employee-tracking.days` — Employee Tracking · one employee's days: R-1…R-10
8. `employee-tracking.day` — Employee Tracking · one day: R-1…R-10
9. `employee-tracking.checks` — Employee Tracking · checking decisions of a day: R-1…R-10
10. `employee-tracking.activity` — Employee Tracking · edits and photos of a day: R-1…R-10
11. `global-history` — Global history: R-1…R-10
12. `checking` — Checking dashboard (sirf dekhna): R-1…R-10
13. `register.bills` — Bills Register: R-1…R-10
14. `register.payments` — Payments Register: R-1…R-10
15. `register.challans` — Supplier Challan Register: R-1…R-10
16. `register.govt-receipts` — Govt Receipts (RA) Register: R-1…R-10
17. `register.other-income` — Other Income Register: R-1…R-10
18. `register.daily-kharch` — Daily Kharch Register: R-1…R-10
19. `register.site-transfers` — Site Transfer Register: R-1…R-10
20. `register.salary` — Salary Register: R-1…R-10
21. `register.labour` — Labour Register: R-1…R-10
22. `register.fee` — Fee Register: R-1…R-10
23. `register.kiraya` — Kiraya Register: R-1…R-10
24. `register.trip` — Trip Register: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-400 [event] When `employee-tracking` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-401 [event] When `employee-tracking.team` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-402 [event] When `employee-tracking.weekly` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-403 [event] When `employee-tracking.me` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-404 [event] When `employee-tracking.score` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-405 [event] When `employee-tracking.person` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-406 [event] When `employee-tracking.days` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-407 [event] When `employee-tracking.day` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-408 [event] When `employee-tracking.checks` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-409 [event] When `employee-tracking.activity` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-410 [event] When `global-history` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-411 [event] When `checking` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-412 [event] When `register.bills` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-413 [event] When `register.payments` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-414 [event] When `register.challans` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-415 [event] When `register.govt-receipts` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-416 [event] When `register.other-income` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-417 [event] When `register.daily-kharch` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-418 [event] When `register.site-transfers` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-419 [event] When `register.salary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-420 [event] When `register.labour` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-421 [event] When `register.fee` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-422 [event] When `register.kiraya` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-423 [event] When `register.trip` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-424 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-100  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-101  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
