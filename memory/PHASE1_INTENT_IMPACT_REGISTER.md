# Approved Phase 1 — intent, conflicts and acceptance register

Authority: user-approved `/app/plan/plan.md` (full original plan,197 lines).
Target is now200,000 simultaneously ACTIVE users, not2,000 or registered accounts.
Only Phase1 is current build scope. Phase2 journeys/capacity and Phase3 catalogue
are separate; none are certified by small functional tests.

## Audit evidence and consequential conflicts

1. `canonical_logic.md` sections4/7/10/11 contradict one another: net receipts
   called revenue; salary cash described as cost; transfer sign reverses twice.
   They are historical evidence, NOT authority to perpetuate double booking.
2. Legacy freeze list predates this explicit Phase1 approval. Preserve identities,
   familiar workflows and data. Modify ONLY the approved foundation; do not
   rewrite salary/P2/loans/profit catalogue under this authorization.
3. `site_transfers.py` dispatch bypasses approval, reads stock by name without
   stage, creates internal purchase-like bills and income/cost records dated today,
   assumes full receipt and uses user transfer price rather than carrying value.
   Authentication exists but source/destination authorization is incomplete.
4. `inventory.py` has independently callable GRN and receipt paths; a source
   challan can be received twice. Consumption writes its document before validating
   all stock, ignores stage, and records no actual carrying cost. Stock period
   openings start at zero. Several inventory reads are unbounded or site-unscoped.
5. Payments store only bill reference IDs, no amounts per bill. Bill-wise
   settlements cannot be inferred by counting every referenced payment in full.
   Payment edits validate fewer references than creates; downstream allocations
   cannot presently be protected or unwound on reversal.
6. Runtime `hello`: standalone Mongo, sessions supported, NO replica set/mongos.
   Repo contains atomic individual stock counters, NOT a multi-document
   transaction manager despite older handoff claims. Ordinary failure can leave
   a document and some stock movements written. No topology change authorized.
7. Native-backup/large-file capability remains gated. Secrets were skipped;
   do not ask again, invent configuration or mark protection active.
8. Last pre-plan work: dated conversion and period ledger carry-forward fixed;
   incomplete dashboard summaries now fail closed to canonical aggregation.
   Dashboard mobile margin/chart fixes compiled but final smoke was paused.

## Shared business definitions

- Physical receipt is authoritative ONCE: challan receipt OR direct purchase-bill
  receipt OR standalone GRN. Conversion is invoicing, not another receipt.
- Supplier purchase/liability = external invoice gross, preserving configured
  taxes/charges. Cash paid and material consumed are different measures.
- Supplier net position = opening + invoices − payments/contra. Allocations
  describe settlement of specific invoices; unallocated money remains advance.
- Company internal transfer never creates external payable, purchase, revenue,
  bank movement or profit. Any retained internal voucher is explicitly nonfinancial.
- Actual stock value travels at captured carrying cost; a quoted/internal transfer
  rate is not permission to manufacture company value/profit.
- Consumption reduces available stock/value and attributes actual material use
  to site/work package. Linked unused-material return reverses that use at the
  original issue cost, not today's user-entered rate.
- Financial effective date, physical movement date, save time and checking time
  are separate. Checked correction resets checking and records a reason.
- Operational totals include unchecked posted entries, labelled provisional;
  checked-only views must explicitly filter. No pending/failed save is completed.

##20 effect surfaces (mandatory test matrix, not20 postings)

01 document/revision;02 upstream/downstream links;03 checking/history;
04 party ledger;05 dues;06 bill allocations;07 advance/overpayment;
08 bank;09 cash;10 stock quantity/location;11 stock value/transit;
12 site;13 project/work package;14 tax/deductions;15 budget actuals;
16 purchase/use/cash/profit distinction;17 opening/movement/closing;
18 dashboard/drilldown;19 existing ledger/export;20 attachments/access.

| Family | Effects to establish | Explicit no-effect |
|---|---|---|
| Supplier advance |01–09,12,17–20; reference party/site/payment source; unallocated balance |No stock, invoice cost, tax or income merely because cash left bank |
| Challan/GRN receipt |01–03,10–13,17–20; receipt at source date/stage |No supplier invoice liability, payment, bank/cash, profit; no second receipt from linked GRN |
| Partial/full conversion |01–07,12–19; each invoiced source quantity bounded by receipt remainder |No duplicate stock receipt or bank movement |
| Direct supplier bill |01–07,10–19; receipt exactly once, independently traceable |No cash movement until actual payment |
| Payment/allocations |01–09,12,17–20; allocations sum≤payment, each bill≤eligible outstanding |No new purchase/consumption, stock or profit; internal transfer voucher ineligible |
| Transfer dispatch |01–03,10–13,17–20; source→transit at carrying value |No external purchase/payable/income/cash/tax; destination stock not yet available |
| Partial receipt/dispute |01–03,10–13,17–20; accepted quantities→destination; unresolved cargo remains pending |No company value creation; damaged/disputed quantity not silently usable |
| Transfer return/close |01–03,10–13,17–20; pending cargo returned at original carrying value; close only settled |No new invoice/payable, refund or company profit |
| Consumption/unused return |01–03,10–13,15–19; actual issue cost; original movement linked; return≤issued−returned |No purchase or cash paid again; never arbitrary current-rate return value |
| Corrections/reversals |Preserved source/number, before/after+reason, revised effects once, checking pending |No deletion of original history; no duplicated positive posting |

Phase2 intent retained, NOT marked implemented: labour/subcontractor gross vs
net payable/retention; salary cost vs cash/recovery; loans principal vs interest;
government/customer gross vs deductions/net cash; FD/security record vs funded
asset; cash funding vs spend; vehicle assignment/fuel use vs invoice expense.

## Safe execution strategy (current runtime)

- Persist authenticated company/creator-bound command identity, payload hash,
  exact document preimages BEFORE writes, terminal result and rollback status.
- Non-expiring company lock, no blind stealing. Ordinary errors compensate;
  killed worker/rollback failure remains visibly pending/recovery-required.
- Reject concurrent company reads/writes while a command is incomplete rather
  than expose partial ledger/stock results. Other companies remain independent.
- This is a conservative standalone-Mongo foundation, NOT native ACID and NOT
  the200k scaling solution. Phase2 needs resource-scoped/native transaction
  infrastructure and a controlled migration before concurrency certification.
- No automatic journal deletion, reset, topology migration or recovery of an
  unproven stale lock. Operator recovery requires verifying worker termination,
  exact journal state and protected before-state; never an owner global-wipe API.

## Frozen coherent Phase1 acceptance journey (before new test data)

Separate labelled sample company; preserve JO2026/LO2600 and every existing
company/configuration. One reproducible setup, subsequent verifiers read-only.
Use actual owner/accounts/checker/source-store/receiving-store/auditor roles.
All figures below assume existing configured no-tax diagnostic items for this
specific fixture, not a change to company/global tax policy.

1. Bank opening100000; supplier advance10000 → bank90000, supplier−10000.
2. Receive100units×400 → siteA100/value40000; cash/payable unchanged.
3. Invoice60 then40 units → invoices24000+16000, NO new stock. Allocate original
   advance10000 to invoice1; open invoices14000 and16000.
4. Direct receipt/invoice20units×500 → physical120/value50000; invoices50000,
   supplier40000; no extra cash paid.
5. Dispatch20 fromA at carrying value8333.33 → A100/value41666.67, transit20.
6. Accept12/value5000 atB, then5/value2083.33. Return3/value1250 toA after
   inspecting disputed cargo. A103/value42916.67, B17/value7083.33, transit0.
   Company120/value50000; external invoice/party/bank positions unchanged.
7. Consume7 atB/value2916.67 to work package; return2/value833.33 linked to that
   issue → B12/value4999.99, net use5/value2083.34. Company115/value47916.66.
   This explicitly allocates currency rounding by recorded issue/return values:
   2916.67−833.33=2083.34; never manufacture a one-paisa gain to match raw averages.
8. Pay20000 against invoice1 remainder14000 + invoice2 part6000; bank70000,
   supplier20000. Pay final20000 (invoice2 remainder10000 + direct bill10000)
   → bank50000, supplier0, all three invoice balances0.
9. AFTER downstream use, attempting to rewrite direct receipt20→22 must FAIL
   without changes: retroactively repricing transfers/consumption would be unsafe.
   Post a LINKED additional receipt/invoice adjustment2×500 dated AFTER the use,
   with correction reason. Original invoice identity/20units remain; child1000
   is a fourth linked invoice, not an unrelated random bill. Parent checking
   resets; real checker reviews parent+adjustment. Pay additional1000 → bank49000,
   supplier0; physical117, stock48916.66 + net consumed2083.34 = purchase51000.
10. Failure, repeated-key and concurrent-action probes use this separate fixture's
    defined journey only; no random financial entries. Invalid second stock line
    must restore first line/document/numbering. Same save key produces one result.

Cases require explicit evidence: partial invoice/remainders, partial receipt,
dispute prevents close, linked returns, period openings, allocations, edit/recheck,
wrong-site denial, no second receipt, old-vs-new authority, repeated keys,
rollback, pending status and mobile controls. Explain any blocked case rather
than weakening assertions or announcing whole-phase completion.