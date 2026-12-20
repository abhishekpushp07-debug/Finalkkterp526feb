# Phase 70 journeys

- id: JRN-1060
  steps: Open REPORT-GROUPS.md.
  expected: Every catalogue main report + view in exactly one of 4 groups; counts add up to the catalogue.
- id: JRN-1061
  steps: Open REPORTS-REVIEW.md Finance section.
  expected: One row per Finance report/view: hero, reason, owner-first yes/no, fixes made.
- id: JRN-1062
  steps: Open Bank Book (a bank), Current Status, a ledger.
  expected: Calm cards/tables; hero is balance/closing where the website marks it; no cut text light or dark.
- id: JRN-1063
  steps: Run Finance sense checks.
  expected: Each total = sum of lines; opening+in−out=closing where shown; bank balance same in Bank Book and Current Status; any failure listed in WEBSITE-FINAL "numbers to check" with figures.
- id: JRN-1064
  steps: Verify harness on Finance reports.
  expected: 0 value differences.
- id: JRN-1065
  steps: Regression offline suite.
  expected: 83 PASS / 0 FAIL (or more), no tester check edited.
