# Phase 73 — Labour, Salary, Wallet, Kharch, P2, Govt reports, one by one (25 pockets)

Same method as `phase70/`–`phase72/`, for group 73 in `/app/mobile/REPORT-GROUPS.md` (48 screens, incl. TDS/GST). Context `../overview.md`. Version: phase-73.

## Functional requirements
- REQ-1120 [always] The system shall add a Labour/Salary/Wallet/Kharch/P2/Govt section to `REPORTS-REVIEW.md` with one row per group-73 screen.
- REQ-1121 [event] When the first-money-column rule picks a weak hero, the system shall use a website hint if any; else add the column to WEBSITE-FINAL.md "needs hero hint" PRIORITY.
- REQ-1122 [always] The system shall run read-only sense checks (recordings; live when awake): totals = sum of lines; salary opening due + entitlement − recovered − paid = closing due and advance opening + given − settled = outstanding where shown (Staff Salary & Advance states this formula); wallet opening + in − spend = closing; Category Kharch totals equal Daily Kharch + Wallet Spend lines for the same period; TDS deducted = TDS deposited + TDS pending where shown; same staff/wallet figures equal across Salary Register, Staff Ledger, Wallet Ledger, Current Status.
- REQ-1123 [unwanted] If a sense check fails, then the system shall add NC-n (figures, difference, possible by-design note quoting website text) to WEBSITE-FINAL.md and change nothing on screen.
- REQ-1124 [always] The system shall fix only presentation issues in the shared renderer and screenshot every group-73 screen light + dark into `reports-check/review73/`.

## Quality requirements
```
Q-1120 Tag: Coverage.Group73
       Scale: % group-73 screens with a review row
       Meter: count vs REPORT-GROUPS
       Must: 100   Plan: 100
Q-1121 Tag: Trust.SenseChecks
       Scale: group-73 reports with totals/ledgers that have results
       Meter: script output
       Must: 100% on recordings   Plan: + live when awake
Q-1122 Tag: Money.Fidelity
       Scale: displayed values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
