# CLEANUP160 Evidence (Post-Apply Baseline Update)

## Scope
- Company only: `XX0000` (`014a960f-19ad-41ef-9348-f27d67d563a1`)
- Action already applied by maintenance command `328edc39582142651b993a664c6a4c8cb38fd3124c2e4e487367cbc2ca447c5e`
- Verified source of truth: `/app/test_reports/cleanup160_applied.json` + `/app/test_reports/cleanup160_reviewed_plan.json`

## What changed
- Exact-ID deletion batch executed with plan-hash gate and private local preimage snapshot.
- Removed total: **634** docs (targeted transactional + derived daily summary cache rows).
- Retained target-company docs remain hash-locked unchanged (**16507** rows) except expected new maintenance command/audit emissions.

## Intentional fixture baseline correction (PHAUD151)
- Removed duplicate first payroll branch (7 docs):
  - duplicate staff/party pair and linked first-branch slip/native/mirror payment rows.
- Retained second/primary payroll branch only.

## New expected payroll verification state (documented baseline)
- Bank (PHAUD151 story):
  - Jan opening `1000.00` → closing `960.00`
  - Feb opening `960.00` → closing `899.99`
  - Payments count: 1 each month (`40.00`, `60.01`)
- Primary source slip:
  - cost `100.01`, paid `100.01`, balance `0`
  - site split Jan: SiteA `50.00`, SiteB `50.01`, total `100.01`
  - February cost `0`
- Budget cash actuals: Jan `40.00`, Feb `60.01`

## Why this baseline update is required
- Previous test assumptions still expected both duplicate payroll branches and therefore double-counted bank/source totals.
- Cleanup160 explicitly removed only the known redundant first branch while preserving proven journeys and protected records.
- Test contracts must now assert the removed branch is absent rather than querying it as active fixture state.

## Final verification and corrections
- Initial agent broad run:191passed20skipped. This is not universal historical certification.
- Main corrected the broad PhaseC skip:7 retained JO2026 date/bank/stock/access/export checks run independently; only the deliberately removed conversion diagnostic skips.
- Main corrected cleanup-verifier reference projection (full source fields, not ID-only), command succeeded/preimage scope checks, and exact200/403 P2site expectations. Retained-source hash drift is forbidden; post-test metadata changes must match original preimages after removing a narrowly enumerated timestamp/revision/open-count field set. Effective permissions and financial values remain equal.
- Four old material tests were creating new records despite WRITE_SETUP=0. Main added explicit opt-in guards. Two previous verification runs had created36rows (6bills,2challans,2payments,2projects,2transfers,20stock movements,2units). These were removed with exact IDs and hashes, and4 stock/workprogramme documents restored from exact original journal preimages. No history/counters/permission revisions were rolled back.
- Followup journal:92be86dd20d50a6a5d3e62e73cc90e96e2f1e45f50a570fc44429ba5ffab78d1. `/app/test_reports/cleanup160_test_residue_applied.json`; private preimages gitignored. These36 newly created-and-removed test rows are separate from634 originally removed rows.
- Final focused rerun:36passed8intentional skips0fail in `/app/test_reports/pytest/iteration160_final_readonly.xml`. No new nonhistory business rows remain relative to cleanup baseline. Locks0. Employee roles/direct grants/site assignments empty.
- Desktop/mobile P2view and2normal mobile menu open/close cycles pass with existing stable testIDs, overflowempty. Screenshot logs `/root/.emergent/automation_output/20261027_102745_23978d023559/`. No UI change was necessary; earlier missing-testID observation was a selector mistake.
- No financial formulas changed. Supporting P2documents still pending; neither deletion nor financial closure certifies original evidence. Other report catalogue, UPI/cash/multi-bank acceptance, capacity and inactive storage/backups remain separate backlog.
