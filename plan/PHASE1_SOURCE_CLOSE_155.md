# Approved Phase1 execution — sources first (2026-10-26)

Authority: user's latest approved “SitePe ERP — Source-to-Close Completion aur
Report Reconciliation” plan. ONLY Phase1 now; no full report catalogue redesign,
capacity claim, storage/backups activation, new auth, depreciation or marketplace.
Original guides and worked examples retain authority; incorrect source behavior
is corrected with an explicit explanation, not preserved merely because old.

## Included exception contracts
- Funded FD versus record-only: record-only contributes NO bank/cash, interest or
  funded asset. Legacy unclassified funded records preserve established historic
  cash until reviewed; label the assumption. Explicit partial principal release,
  actual interest and principal loss/penalty. Net cash=principal released+interest
  minus principal loss. Principal is not expense; loss is noncash cost. Active
  lien amount must remain covered. Reverse a release with dated signed sources,
  never delete original cash/income. No inferred interest or tax entitlement.
- BG linked collateral defaults to full principal if amount was never recorded;
  an explicit lien change records date/reason/history and cannot over-release.
- Salary recovery reversal restores advance outstanding and salary payable,
  leaves gross accrued cost and bank cash unchanged. Original settlement remains,
  dated negative settlement links to it. Salary entitlement before advance
  recovery stays unchanged (combined party ledger already includes advance cash).
  Actual refund reversal has exactly one opposite signed cash posting.
- Loan draw correction is dated signed draw reversal in original bank. Cannot
  overdraw funded principal or invalidate later repayments/rate/refund history.
- Equipment assignments preserve old site facts; source charges link to actual
  equipment and transaction date, not today's site. No invented hours/utilization.
- P2: preserve20000-15000=5000/Office commission. Missing genuine commercial
  evidence is explicitly source_unresolved, not inferred from name/amount. No
  new fictitious-paper invoice path; no cancellation of collected cash. Existing
  financial facts remain readable, unresolved is a separate business status.
- Warnings distinguish missing/duplicate/inconsistent/restricted; no auto-repair
  or extra reconciliation form. Existing material/retention correction paths
  remain source-first; regression actual reversal/partial flows before closure.

## Independent acceptance examples (freeze before financial writes)
1. Dedicated bank opening1000; funded FD100 ->900. Lien60; release40 with
   interest2/loss1 ->cash41, bank941, remaining60, income2/cost1. Release denied
   below lien. Lien0; release remaining60 ->bank1001, principal0. Reverse latest
   release60 ->bank941/remaining60. Reclose60 ->bank1001/principal0. Record-only
   deposit100 -> no change to bank/cost/income. Historical periods preserved.
2. Advance30, salarygross100, recovery20, payout80: bank890 from1000; advance10,
   salarydue0, combined staff entitlement100-cash110=-10 (advance asset). Reverse
   recovery20: advance30/salarydue20, samebank890/cost100/combinedledger-10.
   Payout20 and refund advance30: bank900, salarydue0/advance0/ledger0.
3. Loan draw100 ->bank1100/principal100; repayment40 ->bank1060/principal60.
   Reverse draw100 denied while repayment active. Reverse repayment40 ->1100;
   reverse draw100 ->1000/principal0; rate0 means interest0; then close.
4. Equipment assignmentA thenB: existing charge25atA remainsA after reassignment;
   next supported charge30atB remainsB. Cost55/cash55 once, not rate*inventedhours.

Exact source IDs captured immediately; setup opt-in once, future verifiers read-only.
No broad cleanup: prior diagnostic151 sources can be removed only as a coherent
explicit exact-ID set if needed; no settings/permissions/operational records touched.
Test failures are evidence; do not change fixed expectations to match responses.

## Verified outcomes155–158 (2026-10-27)
- Final bounded suite188passed/11intentional opt-in skipped/0failed. Reports and
  frozen source manifests under test_reports; fullmatrix/limits in
  memory/PHASE1_SOURCE_EVIDENCE_158.md. Frontendbuild157 current, ready200.
- FD obsolete unique-per-movement-type index caused failedreclose; rollback
  evidence retained. Event-level identities installed before droppingobsolete
  constraint. Retry with recordednewkey succeeds/replayssameevent. Principal0,
  cash101/interest2/loss1/netprofit1.155loan usesSAMEbank andnets0; combinedbank1001.
- Recovery storyB finalbank900/due0/advance0; equipmentD bank945/cost55 with25A/30B.
- Newdependency bug found viaindependentprofitcheck: unrelatedlegacyloan interest
  was leaking intoselectedsite. Parentlegacyquery/count nowmatches explicit site;
  fullcompany totals preserved; unassigned stayscompany-level. Dedicatedtests prove.
- P2clarification: no newdeals/collections withoutgenuinesource. A SINGLE recorded
  originaluncollectedcommission may be cancelled with explicitdate/reason and
  exactdatedcontra; never erasecash or validatecommercialevidence by doingso.
- Definedsourceexceptions connected andtested; unresolved external/legacyopening
  evidence explicitlypending. Broaderreportcatalogue/scale/storage notcompleted.