# Phase1 source-to-close evidence — 2026-10-27

## Scope and authority
Latest approved user plan: sources first, Phase1 only. Original documented business
rules/worked examples prevail; no new tax/depreciation/rental/auth/storage feature.
Company Insights/Current Status formulas not redesigned. Actual source-input bugs
are corrected independently of custom formula definitions.

This document maps the20 applicable-effect locations; it is NOT a claim that every
old record or every report screen/export has now been manually checked. Broader
report catalogue work belongs to separately scoped Phase2.

## Completed defined exceptions, independent arithmetic

| Story | Recorded source path | Independently verified result |
|---|---|---|
|155 FD/BG|Bank1000, fundedFD100, lien60, release40+interest2−loss1, lien0, release60, reverse60, reclose60|Cash101, principal0, income2, loss1, profit1; interest/principal notdoublecost|
|155 record-only|Record100, nofundingposting, closewithzero financialamounts|No bank/income/cost; cannot serveasfundedBGcollateral; UIclosureconfirmed|
|155 loan|Draw100, repay40, unsafe full-drawreverse denied, repayreverse40, drawreverse100, close|Principal0, movementsnet0, no repaymentexpense; this storyshares155FD bank→combined1001|
|156 recovery|Advance30, gross100, recovery20, payout80; reverse recovery20; payout20/refund30; refundreverse/re-refund|Bank890 afterinitialpayout; reversalchangesliabilitiesnotcash/cost; finalbank900, advance0/salarydue0/combinedledger0|
|156 equipment|DatedassignmentA, charge25A; assignmentB, charge30B|Cost55, bank945from1000; earlier25stillA, no inventedusage or reallocation|
|Legacy P2|Frozen gross20000−withheld15000=net5000, actual5000, Officecost15000|Historical figures unchanged; financialCLOSED doesnot provecommercialsource; newdeals/collections blocked|
|P2 isolated cancellation|Originalcommission+30May10, uncollected, explicitcancelJune1|Originalkept; linkedcontra−30June1; no cash movement; collectedsource denied; commercialevidence stillunresolved|
|Legacyinterest scope regression|IsolatedA10,B20,unassigned30; foreign andclosed traps|A10,B20,both30,company60,empty0,foreign0; dateboundaries correct|

Frozen IDs: `test_reports/phaud155_manifest.json`, `phaud156_manifest.json`.
Original155failedreclose and retrykey remainvisible; no failedfinancialstate passed
ascompleted. Earlier151two-payroll setup variance remains separately documented in
`PHAUD151_EVIDENCE_AMENDMENT.md`, not silently rewritten into a one-staff proof.

##20-location applicable-effect contract map

“Contract” specifies whereeffects should occur, not20separatebookings or20executedUItests.
Tests asserting actualvalues are in155/156/157testfiles and inheritedbounded suite.

|#|Location|Phase1 treatment|
|---|---|---|
|1|Original entry/revision|OriginalFD/loan/advance/P2 retained; dated correction/contra; equipment assignmentevents|
|2|Linked documents/status|Explicit original-event references; zero principal/due or cancellation—not mereformsave—drives relevantclosure|
|3|Checking/history|Corrections resetchecked; automatic journal/audit records retained; no erased original|
|4|Party ledger/outstanding|Staff combinedentitlement/cash reconciles; advance reversal restoresasset+salarypayable without fakecash|
|5|Bill allocations|No new allocation fromFD/loanprincipal/equipmentassignment; existing material/supplier regressions retained|
|6|Advances/overpayments|Recovery/refund/reversal totals signed; final156advance0; no hidden balance overwrite|
|7|Bank|Real recordedsource movement once; mirror exclusion maintained; recordonlyFD0, loanroundtrip0|
|8|Cash/pettycash|No extra pettycash posting for bank-only trials; same nativecash/refund semantics retained, no inferred cash|
|9|Stock quantity/location|No effect fromFD/payroll/loanprincipal/assignment alone; existing material/fuel source tests rerun|
|10|Stock value/transit|No invented stockvalue fromequipmentcharge orfinancialcorrection; existing transfer/return sources retainownership|
|11|Site attribution|FDsource/loss site, actualinterest allocation; equipment datedsnapshot; payroll storedallocation; legacyinterest explicitsite only|
|12|Project/workpackage|Existing site/project relationship only; no new workpackage engine or claimallprojectreports reconciled|
|13|Deductions/liabilities|Recovery moves advanceasset/salarydue, notstatutorycost; no invented taxrates/deductionentitlement|
|14|Retention/deposits|FDprincipal vsfundingbasis vs lien separated; existingretainedreceipt reversal regressions retained|
|15|Budget actuals|Existing cashsalarybasis retained; sourcepayrollpayouts only; principal/recovery not addedasordinaryexpense|
|16|Income/cost/profit|ActualFDinterest2/loss1; principal0expense; recovery/refund0cost; equipment55; legacyinterest scoped|
|17|Period openings/closing|Dated signedmovements; FDwindowJan14–16 opening60/movement0/closing60; P2Mayoriginal/Junecontra|
|18|Dashboard summaries|Necessary existingFDamounts/readers updated; no generic replacement ofcustomdashboardformulas|
|19|Reports/exports|TargetFDledger/financialsummary/bank and inheritedpayroll/site/export checks; fullcatalogue explicitlynotcertified|
|20|References/authorisedvisibility|Exactparent/target companysite +sourceedit; recoveryrequiresallsalarysites+salaryedit; deniedwrites leavebusinesssourcesunchanged|

## Source integrity and safety changes
- Journal-protected sourceactions; repeatedsuccessful save replays same result.
  Unknown network outcome retainsidempotencykey. Confirmedrolledback attempt may
  use a newkey; oldfailedcommand remainsimmutable evidence.
- FD oldunique-per-type index preventedlegalpartial/reclose. Safe indexmigration
  installsuniqueevent and uniquecontra/income references before removing exactold
  constraint. No financialrecords were removed byindexmigration.
- Warnings distinguish missing/duplicate/inconsistent/restricted/unresolved; whole
  linkedset inspected, notfirst50previews. No extra reconciliationform orautorepair.
- NewP2financialcreation/collection fail409source_unresolved. Only verifiedexisting
  uncollectedpostingcan bevoided; this is NOTgenuinecommercialvalidation.
- Legacyinterest originally omittedsitefilter inparentlookup: fixedsameasV2, not
  compensatingnetprofit or zeroing allinterest. Companytotal unchanged.

## Verification and cleanup
- **188passed,11intentional skips,0failed**,199collected:
  `test_reports/pytest/iteration158_full_final.xml`.
- Reports155(initialFDfailure),156(recovery/equipment),158(final independenttests)
  retained. `test_iteration157_legacy_interest_scope.py` verifies exactscope traps,
  real155profit and publicmountedfinancialsummary/FDledger/bank.
- Latestfrontendbuild157served, backendready200.155UI actualrecord-onlyclosure,
  correctionforms, history/Escape/resize at1920x800 and390x844; no horizontaloverflow.
- Employee role/directgrants0/assignedsitesempty restored. IsolatedTEST157loans0;
  temporarymissing-warningfixture0. Newbusinessstaff only, NO newauthaccounts.
- BusinessAPI journeys REAL. **MOCKED** only controlledrollback/fault injection;
  synthetic legacy/corrupt fixtures explicitlyisolated andcleaned byexactnamespace.
- No production/secret/settings reset; no blanket operationalrecord cleanup.

## Explicit limits / next action items
- Genuinecommercialevidence forlegacyP2 and unsupportedlegacyloan openingbaselines
  can remainunresolved; names/matchingtotals do not certify them. No fabricated
  invoices, backdatedcash, or migration to invented sources.
- Existingmaterial/retention/fuel journeys reused/regression-tested; not everyold
  source or everypossiblecross-site dispute individuallycertified. Expand only
  specific source-evidenced gaps; no sourceerror hidden byreport compensation.
- Phase2broaderreportcatalogue is separate.2000simultaneouslyactiveusers remains
  unverified; privateobjectstorage/off-serverbackups INACTIVE. Lifecycle/CEO deferred.
- Possible enhancement: one-click authorized jump from a warning to its precise
  inconsistent movement, withoutnewdata-entry orautomaticfinancialrepair.