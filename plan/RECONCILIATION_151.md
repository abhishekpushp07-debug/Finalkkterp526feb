# Source reconciliation151 — custom-rule preservation contract

## User instruction
“Poora pending P0 scope”; “Shi me har entry ka end journey tk audit kr rhe ho na.
Mere banaye gye features jiska custom logic bi maine phle hinlikha tha documentation
se pdhe ho na ? Aisa toh nahi world ke hisab se sb barbad kr diye ?”

## Authority read before changing code
- plan/plan.md: feature intent before changes;20 applicable surfaces, no duplicate postings.
- memory/APP_DEVELOPMENT_GUIDE.md: original salary, P2, FD/BG workflows.
- memory/APP_BUILDER_GUIDE.md: percentage multi-site salary allocations.
- memory/PHASE_B_NATIVE_P2_AMENDMENT.md:20000 gross minus15000 withheld commission
  means5000 collection, NOT20000 receipt plus a second commission payment.
- plan/CONNECTED_AUDIT_116.md and memory/PRD.md: new V2 gross salary accrual,
  legacy cash basis retained; P2 expansion on hold; source-preserving corrections.
- memory/ERP_AUDIT_MASTER.md: custom Company Insights / Current Status exclusions.
  Those custom formulas/pages are NOT being rewritten in this slice.

These are the available documentation, not a claim to have read unavailable old chats
or manually completed every ERP feature. Historic report labels are not proof.

## Bounded fixes and nonchanges
1. Effects: read-only evidence checks using actual sources, not the first50 displayed
   rows. No operator input, automatic repair, posting, or changes to financial data.
   A genuinely unpaid bill/unpaid payroll/open P2 is NOT a missing-payment error.
   Warn only when a mandatory automatic receipt/mirror or a recorded paid/recovered/
   closed claim lacks matching links. Restricted checks reveal no amounts/counts/IDs.
   No green “ERP complete” signal; unsupported/deleted contracts remain unverified.
2. Profit: stop overriding the established canonical V2 salary accrual with current
   staff-allocation cash. Use immutable slip costs, source-classified non-supplier
   cost, scoped interest and receipt deductions already defined by source contracts.
3. Budget: preserve its existing CASH salary basis and editable/manual overrides,
   NOT replace these with payroll accrual. Bound actuals to the selected month,
   including December and first day. P2 Amount Sent has no authoritative cash source;
   expose unavailable rather than summing a nonexistent `amount` as a fake zero.
   Site expense and Daily Kharch rows overlap: preserve planning rows and expose
   total as overlapping planning-row sum, not consolidated company expense.
4. P2: existing records only, read-only reconciliation of net receipt and Office
   commission cost. Prefer original commission+linked cancellation contra; fallback
   explicitly labelled for legacy missing mirrors. No new deal/paper-invoice journey,
   source migration, tax assumptions, or expansion of the legacy workflow.
5. Mixed-site payroll: cost attribution and record-access are different. A limited
   actor needs ALL allocated sites to see a whole salary record or its KPI costs.
   Preserve company owners' selected-site cost attribution and existing rules.

## Independent story acceptance (before execution)
One named fictional payroll staff in existing preview XX0000; two dedicated sites,
one bank opening1000. Gross100.01 allocated50/50 =>50.01+50.00, no deductions.
January payroll date2028-01-31, payouts40 onJan31 +60.01 onFeb01 =>bank899.99,
salary due0. January cost100.01; February cost0. January cash40; February cash60.01.
Budget salary follows cash, not accrual. Current staff-allocation edits must NOT
redistribute the old slip. No stock/loan/P2/FD effects expected for this salary.
Freeze IDs immediately; setup opt-in once, readonly reruns. Preserve JO2026 unchanged.
P2 historical JO source20000/15000/5000 only read; no new public deal.

Test missing-link/duplicates/mismatched source identity in isolated test-only Mongo
records, NEVER delete real mirror postings to manufacture a warning. Include51+
children, permissions, no-GET-writes, and exact1920x800/390x844 browser checks.
Real business APIs are not mocked; fault/corrupt isolated fixtures must be labelled.

## Status before tests
Implementation in progress. Whole ERP/end-journey completeness, P2 commercial-source
validity, every report consumer,2000-user capacity and storage/backups NOT certified.

## Evidence correction after152
Original planned figures above retained. See memory/PHAUD151_EVIDENCE_AMENDMENT.md:
test setup accidentally created TWO distinct staff/payroll sources because it read
the wrong party-list envelope. Both are fully paid. Bank920Jan/799.98Feb correctly
reflects both, NOT duplicate mirrored cash. Existing deterministic largest-remainder
tie break allocates the extra paise toSiteB (lower ID), notSiteA. Application bank
and allocation algorithms unchanged. No source deletion or original oracle rewrite.

## Verified bounded closure154
- Final suite176passed/11explicit opt-in skipped,0failures. JUnit:
  `/app/test_reports/pytest/iteration154_full_final.xml`. Prior failed evidence retained.
- Actual corrupt-link warning UI tested using labelled temporary diagnostic source,
  not network stubs;1920x800 and390x844 finalOVERFLOW[]. Exact-ID cleanup confirmed.
- Effects full-set checks, real mixed-site source/ledger/bank/RBAC/CSV/audit, historical
  JO P2 read-only math, budget period/cash/override basis tested. Application business
  APIs real. Frozen double-setup variance above is NOT a clean single-staff scenario.
- All employee grants restored; no new auth accounts or production changes. See
  `test_reports/iteration154_main_final.json` for limits and remaining source families.
- P0/P1 next: remaining source contracts and report consumer matrix, lawful P2source
  migration contract. P2future: capacity/storage/backups/lifecycle remain unverified.