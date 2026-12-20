# Phase 71 journeys

- id: JRN-1080
  steps: Open REPORTS-REVIEW.md Bills/Payments/Parties section.
  expected: One row per group-71 screen (38) with hero, reason, owner-first, fixes.
- id: JRN-1081
  steps: Open Bill register, Payment register, Total Party Dues, Party Summary, a party ledger.
  expected: Calm cards/tables, no cut text light/dark; chevrons only where website opens.
- id: JRN-1082
  steps: Run group-71 sense checks.
  expected: Totals = sum of lines; bill − paid − TDS/retention = due where shown; same party dues equal across reports; failures listed as NC-n in WEBSITE-FINAL with figures.
- id: JRN-1083
  steps: Verify harness + offline suite.
  expected: 0 value differences; ≥83 PASS / 0 FAIL, no tester check edited.
