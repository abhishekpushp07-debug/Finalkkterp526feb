# T5 legacy-test triage — learnings (2026-12-13)
- Website GET pages make first-visit defaults (Tax Office type + "Income Tax (TDS)"/"GST" parties + tax_payment type; also party/bill types, budget rows, kharch defaults, BG purposes, roles).
  A "read-only" sweep in another company can therefore write. 2026-12-13 16:26 my F1 probes did this once in FU1750 and JO2026 (4 default records each, audit-logged). LO2600 untouched. Not deleted (no-delete rule; harmless system defaults the site makes on first visit anyway).
  Rule from now: never read LO2600; before reading FU1750/JO2026 count their non-login audit_logs, after reading count again, any change = stop and report.
- Lender interest grows daily: fixed dues figures must be pinned with date_to (FU1750 227,873.51 as of 2026-12-07, +Rs 20.53/day).
- TDS register leaves Opening TDS (opening_balances kind supplier_tax) and deposits against it OUT; Tax report and Audit book count them. Owner list item, not changed (business rule).
