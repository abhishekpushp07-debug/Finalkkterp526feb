# Phase 18 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 18 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `full.operations.checking-status` — Checking Status: R-1…R-10
2. `full.operations.approval-workflow` — Approval Workflow: R-1…R-10
3. `full.operations.audit-trail` — Audit Trail: R-1…R-10
4. `full.operations.user-activity` — User Activity: R-1…R-10
5. `full.operations.data-quality` — Data Quality: R-1…R-10
6. `full.operations.document-aging` — Document Aging: R-1…R-10
7. `full.operations.exception-report` — Exception Report: R-1…R-10
8. `full.operations.compliance-checklist` — Compliance Checklist: R-1…R-10
9. `full.operations.kpi-dashboard` — KPI Dashboard: R-1…R-10
10. `full.operations.mismatch-report` — Challan-Bill Mismatch: R-1…R-10
11. `full.operations.summary-dashboard` — Operations Summary: R-1…R-10
12. `salary.salary-register` — Salary Register: R-1…R-10
13. `salary.site-cost-summary` — Site-wise Salary Cost: R-1…R-10
14. `salary.staff-ledger-summary` — Staff Salary Ledger: R-1…R-10
15. `salary.payment-status` — Payment Status: R-1…R-10
16. `salary.components-breakdown` — Components Breakdown: R-1…R-10
17. `salary.designation-summary` — Designation Summary: R-1…R-10
18. `salary.total-report` — Total Report: R-1…R-10
19. `salary.ctc-site-wise` — Site-wise CTC: R-1…R-10
20. `salary.ctc-month-wise` — Month-wise CTC: R-1…R-10
21. `salary.ctc-period-wise` — Period-wise CTC: R-1…R-10
22. `quick.suppliers.due-summary` — Supplier Due Summary: R-1…R-10
23. `quick.suppliers.transactions` — Supplier Transactions: R-1…R-10
24. `quick.suppliers.item-spend` — Supplier Item Spend: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-550 [event] When `full.operations.checking-status` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-551 [event] When `full.operations.approval-workflow` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-552 [event] When `full.operations.audit-trail` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-553 [event] When `full.operations.user-activity` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-554 [event] When `full.operations.data-quality` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-555 [event] When `full.operations.document-aging` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-556 [event] When `full.operations.exception-report` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-557 [event] When `full.operations.compliance-checklist` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-558 [event] When `full.operations.kpi-dashboard` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-559 [event] When `full.operations.mismatch-report` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-560 [event] When `full.operations.summary-dashboard` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-561 [event] When `salary.salary-register` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-562 [event] When `salary.site-cost-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-563 [event] When `salary.staff-ledger-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-564 [event] When `salary.payment-status` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-565 [event] When `salary.components-breakdown` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-566 [event] When `salary.designation-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-567 [event] When `salary.total-report` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-568 [event] When `salary.ctc-site-wise` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-569 [event] When `salary.ctc-month-wise` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-570 [event] When `salary.ctc-period-wise` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-571 [event] When `quick.suppliers.due-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-572 [event] When `quick.suppliers.transactions` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-573 [event] When `quick.suppliers.item-spend` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-574 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-137  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-138  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
