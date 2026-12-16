# Phase 17 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 17 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `full.projects.site-performance` — Site Performance: R-1…R-10
2. `full.projects.cost-analysis` — Cost Analysis: R-1…R-10
3. `full.projects.progress-tracking` — Progress Tracking: R-1…R-10
4. `full.projects.resource-utilization` — Resource Utilization: R-1…R-10
5. `full.projects.material-consumption-vs-budget` — Material vs Budget: R-1…R-10
6. `full.projects.labour-analysis` — Labour Analysis: R-1…R-10
7. `full.projects.equipment-utilization` — Equipment Utilization: R-1…R-10
8. `full.projects.subcontractor-performance` — Subcontractor Performance: R-1…R-10
9. `full.projects.daily-progress` — Daily Progress: R-1…R-10
10. `full.projects.weekly-summary` — Weekly Summary: R-1…R-10
11. `full.projects.monthly-review` — Monthly Review: R-1…R-10
12. `full.parties.supplier-analysis` — Supplier Analysis: R-1…R-10
13. `full.parties.ledger.party` — Party Ledger: R-1…R-10
14. `full.parties.subcontractor-analysis` — Subcontractor Analysis: R-1…R-10
15. `full.parties.labour-contractor-analysis` — Labour Contractor Analysis: R-1…R-10
16. `full.parties.outstanding-summary` — Outstanding Summary: R-1…R-10
17. `full.parties.payment-history` — Payment History: R-1…R-10
18. `full.parties.credit-analysis` — Credit Analysis: R-1…R-10
19. `full.parties.new-parties` — New Parties: R-1…R-10
20. `full.parties.inactive-parties` — Inactive Parties: R-1…R-10
21. `full.parties.rate-comparison` — Rate Comparison: R-1…R-10
22. `full.parties.compliance-status` — Compliance Status: R-1…R-10
23. `full.parties.transaction-summary` — Transaction Summary: R-1…R-10
24. `full.operations.challan-register` — Challan Register: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-520 [event] When `full.projects.site-performance` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-521 [event] When `full.projects.cost-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-522 [event] When `full.projects.progress-tracking` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-523 [event] When `full.projects.resource-utilization` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-524 [event] When `full.projects.material-consumption-vs-budget` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-525 [event] When `full.projects.labour-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-526 [event] When `full.projects.equipment-utilization` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-527 [event] When `full.projects.subcontractor-performance` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-528 [event] When `full.projects.daily-progress` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-529 [event] When `full.projects.weekly-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-530 [event] When `full.projects.monthly-review` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-531 [event] When `full.parties.supplier-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-532 [event] When `full.parties.ledger.party` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-533 [event] When `full.parties.subcontractor-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-534 [event] When `full.parties.labour-contractor-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-535 [event] When `full.parties.outstanding-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-536 [event] When `full.parties.payment-history` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-537 [event] When `full.parties.credit-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-538 [event] When `full.parties.new-parties` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-539 [event] When `full.parties.inactive-parties` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-540 [event] When `full.parties.rate-comparison` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-541 [event] When `full.parties.compliance-status` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-542 [event] When `full.parties.transaction-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-543 [event] When `full.operations.challan-register` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-544 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-130  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-131  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
