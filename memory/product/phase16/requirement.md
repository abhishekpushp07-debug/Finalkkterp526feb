# Phase 16 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 16 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `full.financial.summary` — Financial Summary Dashboard: R-1…R-10
2. `full.financial.bills-analysis` — Bills Analysis: R-1…R-10
3. `full.financial.payments-analysis` — Payments Analysis: R-1…R-10
4. `full.financial.receipts-analysis` — Govt Receipts Analysis: R-1…R-10
5. `full.financial.expenses-analysis` — Expenses Analysis: R-1…R-10
6. `full.financial.cash-flow` — Cash Flow Statement: R-1…R-10
7. `full.financial.profitability` — Profitability Analysis: R-1…R-10
8. `full.financial.tax-summary` — Tax Summary: R-1…R-10
9. `full.financial.bank-reconciliation` — Bank Reconciliation: R-1…R-10
10. `full.financial.outstanding-payables` — Outstanding Payables: R-1…R-10
11. `full.financial.outstanding-receivables` — Outstanding Receivables: R-1…R-10
12. `full.inventory.stock-summary` — Stock Summary: R-1…R-10
13. `full.inventory.movement-summary` — Stock Movement: R-1…R-10
14. `full.inventory.grn-register` — GRN Register: R-1…R-10
15. `full.inventory.consumption-analysis` — Consumption Analysis: R-1…R-10
16. `full.inventory.transfer-register` — Transfer Register: R-1…R-10
17. `full.inventory.reorder-analysis` — Reorder Analysis: R-1…R-10
18. `full.inventory.abc-analysis` — ABC Analysis: R-1…R-10
19. `full.inventory.dead-stock` — Dead Stock: R-1…R-10
20. `full.inventory.rate-variance` — Rate Variance: R-1…R-10
21. `full.inventory.supplier-wise-purchase` — Supplier-wise Purchase: R-1…R-10
22. `full.inventory.site-wise-stock` — Site-wise Stock: R-1…R-10
23. `full.inventory.expiry-tracking` — Expiry Tracking: R-1…R-10
24. `full.projects.overview` — Project Overview: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-490 [event] When `full.financial.summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-491 [event] When `full.financial.bills-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-492 [event] When `full.financial.payments-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-493 [event] When `full.financial.receipts-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-494 [event] When `full.financial.expenses-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-495 [event] When `full.financial.cash-flow` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-496 [event] When `full.financial.profitability` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-497 [event] When `full.financial.tax-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-498 [event] When `full.financial.bank-reconciliation` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-499 [event] When `full.financial.outstanding-payables` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-500 [event] When `full.financial.outstanding-receivables` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-501 [event] When `full.inventory.stock-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-502 [event] When `full.inventory.movement-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-503 [event] When `full.inventory.grn-register` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-504 [event] When `full.inventory.consumption-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-505 [event] When `full.inventory.transfer-register` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-506 [event] When `full.inventory.reorder-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-507 [event] When `full.inventory.abc-analysis` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-508 [event] When `full.inventory.dead-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-509 [event] When `full.inventory.rate-variance` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-510 [event] When `full.inventory.supplier-wise-purchase` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-511 [event] When `full.inventory.site-wise-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-512 [event] When `full.inventory.expiry-tracking` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-513 [event] When `full.projects.overview` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-514 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-122  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-123  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
