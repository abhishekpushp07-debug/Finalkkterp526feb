# Phase 72 journeys

- id: JRN-1100
  steps: Open REPORTS-REVIEW.md Sites/Projects/Stock section.
  expected: One row per group-72 screen (31).
- id: JRN-1101
  steps: Open Site Performance, Project Overview, Site Material Summary, a stock report.
  expected: Calm cards/tables, no cut text light/dark; chevrons only where website opens.
- id: JRN-1102
  steps: Run group-72 sense checks.
  expected: Totals = sum of lines; stock opening+in−out=closing; same site's figures equal across reports; failures and implausible figures (e.g. −25,877.4 % margin) listed in WEBSITE-FINAL.
- id: JRN-1103
  steps: Verify harness + offline suite.
  expected: 0 value differences; ≥83 PASS / 0 FAIL.
