# Phase 20 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 20 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `wp.S2-upcoming-need` — Next 30/60/90 Day Need vs Stock: R-1…R-10
2. `wp.S3-availability-risk` — Stage-wise Material Availability Risk: R-1…R-10
3. `wp.S4-movement-variance` — Stock Movement vs Plan Variance (Monthly): R-1…R-10
4. `wp.S5-excess-stock` — Excess / Dead Stock vs Plan: R-1…R-10
5. `wp.T1-planned-vs-achieved` — Planned% vs Achieved% (Stage-Month): R-1…R-10
6. `wp.T2-slippage` — Slippage & Critical Stages: R-1…R-10
7. `wp.M1-target-vs-executed` — Stage-wise Target vs Executed: R-1…R-10
8. `wp.M2-material-by-stage` — Material-wise Consumption by Stage (Pivot): R-1…R-10
9. `wp.M3-monthly-trend` — Monthly Consumption Trend vs Target: R-1…R-10
10. `wp.R1-stage-stock-summary` — Stage-wise Stock Summary: R-1…R-10
11. `wp.R2-stage-material-inflow` — Stage-wise Material Inflow: R-1…R-10
12. `wp.R3-stage-consumption-vs-target` — Stage-wise Consumption vs WP Target: R-1…R-10
13. `outstanding.payables` — Outstanding Payables: R-1…R-10
14. `outstanding.receivables` — Outstanding Receivables: R-1…R-10
15. `category-kharch` — Category Kharch Report: R-1…R-10
16. `owner-alerts` — Owner Alerts: R-1…R-10
17. `audit-trail` — Audit Trail: R-1…R-10
18. `market-rates` — Rate Intelligence: R-1…R-10
19. `wallet-ledger` — Wallet ledger: R-1…R-10
20. `staff-ledger` — Staff ledger: R-1…R-10
21. `insights.material-rates` — Material Rates: R-1…R-10
22. `insights.low-stock` — Low Stock Alert: R-1…R-10
23. `insights.stock-table` — Stock Table: R-1…R-10
24. `reports-hub` — Reports Hub: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-610 [event] When `wp.S2-upcoming-need` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-611 [event] When `wp.S3-availability-risk` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-612 [event] When `wp.S4-movement-variance` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-613 [event] When `wp.S5-excess-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-614 [event] When `wp.T1-planned-vs-achieved` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-615 [event] When `wp.T2-slippage` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-616 [event] When `wp.M1-target-vs-executed` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-617 [event] When `wp.M2-material-by-stage` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-618 [event] When `wp.M3-monthly-trend` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-619 [event] When `wp.R1-stage-stock-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-620 [event] When `wp.R2-stage-material-inflow` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-621 [event] When `wp.R3-stage-consumption-vs-target` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-622 [event] When `outstanding.payables` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-623 [event] When `outstanding.receivables` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-624 [event] When `category-kharch` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-625 [event] When `owner-alerts` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-626 [event] When `audit-trail` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-627 [event] When `market-rates` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-628 [event] When `wallet-ledger` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-629 [event] When `staff-ledger` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-630 [event] When `insights.material-rates` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-631 [event] When `insights.low-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-632 [event] When `insights.stock-table` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-633 [event] When `reports-hub` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-634 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-152  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-153  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
