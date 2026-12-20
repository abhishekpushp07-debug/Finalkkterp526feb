# Phase 73 journeys

- id: JRN-1120
  steps: Open REPORTS-REVIEW.md group-73 section.
  expected: One row per group-73 screen (48).
- id: JRN-1121
  steps: Open Staff Salary & Advance, Salary Register, Category Kharch, a wallet ledger, a P2 report, a TDS report.
  expected: Calm cards/tables, no cut text light/dark; chevrons only where website opens.
- id: JRN-1122
  steps: Run group-73 sense checks.
  expected: Salary/advance/wallet formulas hold where all parts shown; Category Kharch = Daily Kharch + Wallet Spend; TDS deducted = deposited + pending; same staff/wallet equal across reports; failures listed as NC-n.
- id: JRN-1123
  steps: Verify harness + offline suite.
  expected: 0 value differences; ≥83 PASS / 0 FAIL.
