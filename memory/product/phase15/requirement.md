# Phase 15 — Report-by-report verification

Programme: `/app/memory/product/verify/programme.md` (R-1…R-10, rules) · Pockets: `verify/pockets.md` (Phase 15 table) · Harness: `/app/mobile/scripts/verify/` · Snapshot: `/app/mobile/.snapshot/` (Phase 29) · Master plan: `master-plan.md`.

## Goal
Prove these 24 reports end-to-end, app vs pipeline answer, and record each in `/app/mobile/REPORTS-CHECK.md`. When the preview sleeps, run R-1…R-3, R-5, R-7 on the snapshot (the recorded pipeline answers) and mark live-only lines `live pending`; finish them the next time the preview is awake. Fix only proven app bugs, each its own pocket.

## Pockets
1. `inventory.consumption` — Consumption Analysis: R-1…R-10
2. `inventory.dead-stock` — Dead Stock: R-1…R-10
3. `inventory.transfers` — Transfer Summary: R-1…R-10
4. `transfer.summary` — Transfer Summary: R-1…R-10
5. `transfer.in-transit` — In Transit: R-1…R-10
6. `transfer.by-source` — By Source Site: R-1…R-10
7. `transfer.by-destination` — By Destination Site: R-1…R-10
8. `transfer.by-item` — Item-wise Transfers: R-1…R-10
9. `transfer.register` — Transfer Register: R-1…R-10
10. `transfer.value-impact` — Value Impact: R-1…R-10
11. `transfer.warehouse-movement` — Warehouse Movement: R-1…R-10
12. `transfer.delayed-receipts` — Delayed Receipts: R-1…R-10
13. `transfer.exceptions` — Exceptions: R-1…R-10
14. `fdbg.fd-summary` — FD Summary: R-1…R-10
15. `fdbg.fd-maturity` — FD Maturity Calendar: R-1…R-10
16. `fdbg.fd-ledger` — FD Ledger (In/Out): R-1…R-10
17. `fdbg.bg-summary` — BG Summary: R-1…R-10
18. `fdbg.bg-charges` — BG Charges Register: R-1…R-10
19. `fdbg.fd-bg-linked` — FD Linked to BG: R-1…R-10
20. `roznamcha.wallet-balances` — Wallet Balances: R-1…R-10
21. `roznamcha.transfers-summary` — Transfers Summary: R-1…R-10
22. `roznamcha.site-expenses` — Site Cash Spent: R-1…R-10
23. `roznamcha.staff-expenses` — Staff Cash Spent: R-1…R-10
24. `roznamcha.pending-expenses` — Pending Unchecked: R-1…R-10
25. Wrap-up: REPORTS-CHECK.md rows, screenshots, fixes list, website findings to pending.md, list of `live pending` lines

## Functional requirements
- REQ-460 [event] When `inventory.consumption` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-461 [event] When `inventory.dead-stock` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-462 [event] When `inventory.transfers` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-463 [event] When `transfer.summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-464 [event] When `transfer.in-transit` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-465 [event] When `transfer.by-source` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-466 [event] When `transfer.by-destination` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-467 [event] When `transfer.by-item` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-468 [event] When `transfer.register` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-469 [event] When `transfer.value-impact` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-470 [event] When `transfer.warehouse-movement` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-471 [event] When `transfer.delayed-receipts` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-472 [event] When `transfer.exceptions` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-473 [event] When `fdbg.fd-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-474 [event] When `fdbg.fd-maturity` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-475 [event] When `fdbg.fd-ledger` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-476 [event] When `fdbg.bg-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-477 [event] When `fdbg.bg-charges` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-478 [event] When `fdbg.fd-bg-linked` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-479 [event] When `roznamcha.wallet-balances` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-480 [event] When `roznamcha.transfers-summary` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-481 [event] When `roznamcha.site-expenses` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-482 [event] When `roznamcha.staff-expenses` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-483 [event] When `roznamcha.pending-expenses` is opened (directly, or through its parent for a level), the system shall show every value equal to the pipeline answer formatted by its kind.
- REQ-484 [always] The system shall keep every earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-115  Tag: Parity.Values
      Scale: on-screen values differing from the pipeline answer + kind format
      Meter: scripts/verify harness (live or snapshot)
      Must: 0
      Plan: 0
Q-116  Tag: Coverage.Checklist
      Scale: R-1…R-10 lines run, N/A with reason, or `live pending`
      Meter: REPORTS-CHECK.md
      Must: 100 %
      Plan: 100 % live
```
